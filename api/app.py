"""Service de scoring temps réel (FastAPI).

  uvicorn api.app:app --port 8000      puis ouvrir http://localhost:8000  (ajouter ?demo=1 pour la vue commerciale)

Routes :
  GET  /                         site vitrine de l'école fictive + formulaire (landing page)
  GET  /programme                page détail du programme (pour le tracking des pages vues)
  POST /api/score                score seul, sans écrire dans le CRM
  POST /api/leads                score + création (ou mise à jour du score) du lead dans EspoCRM (+ tâche si Chaud)
  POST /webhooks/espocrm/lead    webhook EspoCRM « Lead.create » : score les leads saisis dans le CRM (jeton obligatoire)
  GET  /health                   état du modèle, de la connexion EspoCRM et de la file d'attente

Sécurité et robustesse :
  * consentement explicite obligatoire (loi 09-08), champ piège anti-robots, limite de débit par adresse IP ;
  * un lead déjà présent n'est jamais écrasé (seuls le score et le comportement sont mis à jour) ;
  * pas de tâche « appeler » en double ; erreurs internes journalisées mais jamais renvoyées au visiteur ;
  * si EspoCRM est indisponible, le lead est mis en file d'attente locale et renvoyé automatiquement ;
  * le score n'est renvoyé au navigateur qu'en mode démo (DEMO_MODE=1) : un vrai visiteur ne voit pas son score.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import logging
import os
import re
import sys
import threading
import time
from collections import defaultdict, deque
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal

import pandas as pd
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, EmailStr, Field, field_validator

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from crm_mapping import hot_lead_task, lead_payload, score_fields, utc_now  # noqa: E402
from espocrm_client import EspoCRM, load_env  # noqa: E402
from features import CATEGORICAL, FEATURES, VALUE_FR  # noqa: E402
from push_leads import note_text  # noqa: E402
from scoring import LeadScorer  # noqa: E402

load_env()
log = logging.getLogger("lead-scoring")
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")


class _HideTokens(logging.Filter):
    """Masque le jeton du webhook dans les journaux d'accès (il est passé dans l'URL par EspoCRM)."""

    def filter(self, record: logging.LogRecord) -> bool:
        if record.args:
            record.args = tuple(re.sub(r"token=[^ &\"]+", "token=***", a) if isinstance(a, str) else a
                                for a in record.args)
        return True


logging.getLogger("uvicorn.access").addFilter(_HideTokens())

scorer = LeadScorer()
FR_TO_RAW = {v: k for k, v in VALUE_FR.items()}
STATIC = ROOT / "api" / "static"
QUEUE = Path(os.getenv("LEAD_QUEUE", ROOT / "data" / "queue" / "pending_leads.jsonl"))
_queue_lock = threading.Lock()


def demo_mode() -> bool:
    return os.getenv("DEMO_MODE", "1").strip().lower() in ("1", "true", "yes", "oui")


# --------------------------------------------------------------------------- limite de débit
class RateLimiter:
    """Fenêtre glissante en mémoire, par adresse IP (suffisant pour un seul serveur)."""

    def __init__(self, max_calls: int, per_seconds: int):
        self.max_calls, self.per = max_calls, per_seconds
        self.calls: dict[str, deque] = defaultdict(deque)
        self.lock = threading.Lock()

    def check(self, key: str) -> None:
        now = time.monotonic()
        with self.lock:
            q = self.calls[key]
            while q and now - q[0] > self.per:
                q.popleft()
            if len(q) >= self.max_calls:
                raise HTTPException(429, "Trop de demandes, réessayez dans une minute.")
            q.append(now)


lead_limiter = RateLimiter(int(os.getenv("RATE_LIMIT_LEADS", "10")), 60)
score_limiter = RateLimiter(int(os.getenv("RATE_LIMIT_SCORE", "60")), 60)


def client_ip(request: Request) -> str:
    return request.client.host if request.client else "inconnu"


# --------------------------------------------------------------------------- schémas
SOURCES = Literal["Google", "Organic Search", "Direct Traffic", "Olark Chat", "Reference",
                  "Welingak Website", "Referral Sites", "Social Media", "Unknown"]
ORIGINS = Literal["Landing Page Submission", "API", "Lead Add Form", "Lead Import"]
PHONE_RE = re.compile(r"^\+?[0-9 ().-]{8,20}$")


class Behaviour(BaseModel):
    visits: float = Field(1, ge=0, le=100)
    time_on_site_min: float = Field(1, ge=0, le=240)
    pages_per_visit: float = Field(1, ge=0, le=50)
    last_activity: str | None = Field(None, max_length=60,
                                      description="Affichée dans le CRM, ignorée par le modèle (fuite)")


class Utm(BaseModel):
    source: str | None = Field(None, max_length=80)
    medium: str | None = Field(None, max_length=80)
    campaign: str | None = Field(None, max_length=120)


class LeadIn(BaseModel):
    first_name: str = Field(..., min_length=1, max_length=60)
    last_name: str = Field(..., min_length=1, max_length=60)
    email: EmailStr
    phone: str | None = Field(None, max_length=25)
    occupation: Literal["Working Professional", "Unemployed", "Student", "Unknown"] = "Unknown"
    specialization: Literal["Finance", "Management", "Marketing & Digital", "Tech & Ops", "Other", "Unknown"] = "Unknown"
    lead_source: SOURCES = "Unknown"
    lead_origin: ORIGINS = "Landing Page Submission"
    do_not_email: bool = False
    free_copy_requested: bool = False
    consent: bool = Field(..., description="Consentement loi 09-08")
    behaviour: Behaviour = Behaviour()
    utm: Utm = Utm()
    website: str = Field("", max_length=200, description="Champ piège invisible : rempli = robot")

    @field_validator("first_name", "last_name")
    @classmethod
    def clean_name(cls, v: str) -> str:
        v = " ".join(v.split())
        if not v or re.search(r"[<>{}\\/@]|https?:", v):
            raise ValueError("nom invalide")
        return v

    @field_validator("phone")
    @classmethod
    def clean_phone(cls, v: str | None) -> str | None:
        if v in (None, ""):
            return None
        if not PHONE_RE.match(v):
            raise ValueError("numéro de téléphone invalide")
        return v.strip()


def to_frame(lead: LeadIn) -> pd.DataFrame:
    b = lead.behaviour
    row = {"visits": b.visits, "time_on_site_min": b.time_on_site_min, "pages_per_visit": b.pages_per_visit,
           "do_not_email": int(lead.do_not_email), "free_copy_requested": int(lead.free_copy_requested),
           "country_known": 1, "lead_origin": lead.lead_origin, "lead_source": lead.lead_source,
           "occupation": lead.occupation, "specialization": lead.specialization,
           "last_activity": b.last_activity or "Form Submitted on Website"}
    X = pd.DataFrame([row])[FEATURES + ["last_activity"]]
    for c in CATEGORICAL + ["last_activity"]:
        X[c] = X[c].astype(str)
    return X


def result_json(s: pd.Series) -> dict:
    return {"score": int(s.score), "band": s.band, "probability": round(float(s.probability), 4),
            "sla": s.sla, "reasons": s.reasons, "next_best_action": s.next_best_action}


# --------------------------------------------------------------------------- écriture dans EspoCRM
def owner_id(crm: EspoCRM) -> str | None:
    res = crm.get("User", maxSize=1, **{"where[0][type]": "equals", "where[0][attribute]": "userName",
                                        "where[0][value]": os.getenv("ESPO_ASSIGNEE", "admin")})["list"]
    return res[0]["id"] if res else None


def has_open_task(crm: EspoCRM, lead_id: str) -> bool:
    res = crm.get("Task", maxSize=1, **{
        "where[0][type]": "equals", "where[0][attribute]": "parentId", "where[0][value]": lead_id,
        "where[1][type]": "notIn", "where[1][attribute]": "status", "where[1][value][]": ["Completed", "Canceled"]})
    return bool(res.get("list"))


def push_to_crm(lead: LeadIn, X: pd.DataFrame, s: pd.Series) -> dict:
    """Crée ou met à jour le lead dans EspoCRM. Lève une exception si le CRM est injoignable."""
    crm = EspoCRM()
    uid = owner_id(crm)
    row = X.iloc[0]
    existing = crm.find_lead_by_email(str(lead.email))
    out: dict = {}
    if existing:
        # Ne jamais écraser l'identité d'un lead existant à partir d'un formulaire public :
        # on ne met à jour que le score et le comportement, et on trace la nouvelle demande.
        lead_id = existing["id"]
        crm.update_lead(lead_id, score_fields(row, s))
        crm.post_note("Lead", lead_id, "Nouvelle demande via le site web.\n" + note_text(s))
        out["crm_action"] = "mis à jour"
    else:
        payload = lead_payload(row, s, lead.first_name, lead.last_name, str(lead.email), lead.phone,
                               utm=lead.utm.model_dump())
        if uid:
            payload["assignedUserId"] = uid
        lead_id = crm.create_lead(payload, skip_duplicate_check=True)["id"]
        crm.post_note("Lead", lead_id, note_text(s))
        out["crm_action"] = "créé"
    if s.band == "Chaud" and not has_open_task(crm, lead_id):
        crm.create_task(hot_lead_task(lead_id, f"{lead.first_name} {lead.last_name}", s, uid))
        out["task_created"] = True
    public = os.getenv("ESPO_PUBLIC_URL", os.getenv("ESPO_URL", "http://localhost:8080")).rstrip("/")
    out["crm_url"] = f"{public}/#Lead/view/{lead_id}"
    out["crm_id"] = lead_id
    return out


def enqueue(lead: LeadIn) -> None:
    QUEUE.parent.mkdir(parents=True, exist_ok=True)
    with _queue_lock, QUEUE.open("a", encoding="utf-8") as f:
        f.write(lead.model_dump_json() + "\n")


def queue_size() -> int:
    return sum(1 for _ in QUEUE.open(encoding="utf-8")) if QUEUE.exists() else 0


def flush_queue() -> int:
    """Renvoie vers EspoCRM les leads mis en attente. Retourne le nombre de leads envoyés."""
    if not QUEUE.exists():
        return 0
    with _queue_lock:
        lines = [ln for ln in QUEUE.read_text(encoding="utf-8").splitlines() if ln.strip()]
        sent, remaining = 0, []
        for i, ln in enumerate(lines):
            try:
                lead = LeadIn.model_validate_json(ln)
                X = to_frame(lead)
                push_to_crm(lead, X, scorer.score_frame(X).iloc[0])
                sent += 1
            except Exception as e:  # noqa: BLE001
                log.warning("file d'attente : EspoCRM toujours indisponible (%s)", e.__class__.__name__)
                remaining = lines[i:]
                break
        if remaining:
            QUEUE.write_text("\n".join(remaining) + "\n", encoding="utf-8")
        else:
            QUEUE.unlink(missing_ok=True)
    if sent:
        log.info("file d'attente : %d lead(s) envoyé(s) dans EspoCRM", sent)
    return sent


def _retry_loop() -> None:
    while True:
        time.sleep(int(os.getenv("QUEUE_RETRY_SECONDS", "60")))
        try:
            flush_queue()
        except Exception:  # noqa: BLE001
            log.exception("file d'attente : erreur inattendue")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    if os.getenv("QUEUE_RETRY_SECONDS", "60") != "0":
        threading.Thread(target=_retry_loop, daemon=True).start()
    yield


app = FastAPI(title="Lead scoring IA — Équipe 12", version="2.0", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=STATIC), name="static")


# --------------------------------------------------------------------------- routes
@app.get("/", include_in_schema=False)
def home():
    return FileResponse(STATIC / "index.html")


@app.get("/programme", include_in_schema=False)
def programme():
    return FileResponse(STATIC / "programme.html")


@app.get("/health")
def health():
    status = {"model": scorer.meta.get("model"), "test_auc": round(scorer.meta.get("test_auc", 0), 4),
              "demo_mode": demo_mode(), "queued_leads": queue_size()}
    try:
        status["espocrm"] = EspoCRM().me()["userName"]
    except Exception as e:  # noqa: BLE001
        status["espocrm"] = f"indisponible ({e.__class__.__name__})"
    return status


@app.post("/api/score")
def score(lead: LeadIn, request: Request):
    score_limiter.check(client_ip(request))
    return result_json(scorer.score_frame(to_frame(lead)).iloc[0])


@app.post("/api/leads")
def create_lead(lead: LeadIn, request: Request):
    lead_limiter.check(client_ip(request))
    if not lead.consent:
        raise HTTPException(422, "Consentement requis (loi 09-08)")
    if lead.website:  # champ piège rempli : robot. On répond comme si tout allait bien, sans rien enregistrer.
        log.info("robot ignoré (champ piège rempli)")
        return {"status": "ok"}
    X = to_frame(lead)
    s = scorer.score_frame(X).iloc[0]
    out = {"status": "ok"}
    try:
        out.update(push_to_crm(lead, X, s))
    except Exception as e:  # noqa: BLE001 -> le lead n'est jamais perdu
        log.error("EspoCRM indisponible, lead mis en file d'attente : %s", e)
        enqueue(lead)
        out["crm_action"] = "en file d'attente"
    if demo_mode():
        out.update(result_json(s))
    else:  # un vrai visiteur ne voit ni son score ni les détails internes
        out = {"status": "ok"}
    return out


def valid_signature(body: bytes, header: str | None, secret: str) -> bool:
    """Vérifie l'en-tête X-Signature d'EspoCRM : base64(idWebhook + ':' + HMAC-SHA256(corps, clé secrète))."""
    try:
        webhook_id, _, mac = base64.b64decode(header or "").partition(b":")
    except ValueError:
        return False
    expected = hmac.new(secret.encode(), body, hashlib.sha256).digest()
    return bool(webhook_id) and hmac.compare_digest(mac, expected)


@app.post("/webhooks/espocrm/lead")
async def espocrm_webhook(request: Request):
    """EspoCRM envoie une liste d'enregistrements créés. On score ceux qui n'ont pas encore de score.

    Deux protections : le jeton dans l'URL (WEBHOOK_TOKEN) et, si WEBHOOK_SECRET est défini,
    la signature HMAC-SHA256 qu'EspoCRM calcule avec la clé secrète du webhook.
    """
    token = os.getenv("WEBHOOK_TOKEN")
    if not token or not hmac.compare_digest(request.query_params.get("token", ""), token):
        raise HTTPException(403, "jeton invalide")
    body = await request.body()
    secret = os.getenv("WEBHOOK_SECRET")
    if secret and not valid_signature(body, request.headers.get("X-Signature"), secret):
        raise HTTPException(403, "signature invalide")
    records = json.loads(body or b"[]")
    records = records if isinstance(records, list) else [records]
    log.debug("webhook EspoCRM : %s", [r.get("id") for r in records])
    crm, done = EspoCRM(), []
    for rec in records:
        lead = crm.get(f"Lead/{rec['id']}")
        if lead.get("cScoreIa") is not None and lead.get("cDateScore"):
            continue
        get = lambda k, d: lead.get(k) if lead.get(k) not in (None, "") else d  # noqa: E731
        X = pd.DataFrame([{
            "visits": get("cVisites", 0), "time_on_site_min": get("cTempsSite", 0),
            "pages_per_visit": get("cPagesParVisite", 0), "do_not_email": int(bool(lead.get("cRefusEmail"))),
            "free_copy_requested": int(bool(lead.get("cGuideTelecharge"))), "country_known": 1,
            "lead_origin": FR_TO_RAW.get(get("cOrigineLead", ""), get("cOrigineLead", "Lead Import")),
            "lead_source": FR_TO_RAW.get(get("cSourceAcquisition", ""), get("cSourceAcquisition", "Unknown")),
            "occupation": FR_TO_RAW.get(get("cSituationPro", ""), get("cSituationPro", "Unknown")),
            "specialization": FR_TO_RAW.get(get("cSpecialisation", ""), get("cSpecialisation", "Unknown")),
        }])[FEATURES]
        for c in CATEGORICAL:
            X[c] = X[c].astype(str)
        s = scorer.score_frame(X).iloc[0]
        update = {k: v for k, v in score_fields(X.iloc[0], s).items()
                  if k in ("cScoreIa", "cSegmentIa", "cActionRecommandee", "cRaisonsScore", "cDateScore")}
        assignee = lead.get("assignedUserId") or owner_id(crm)
        if not lead.get("assignedUserId") and assignee:
            update["assignedUserId"] = assignee  # un lead saisi sans responsable est attribué au conseiller
        crm.update_lead(lead["id"], update)
        crm.post_note("Lead", lead["id"], note_text(s))
        if s.band == "Chaud" and not has_open_task(crm, lead["id"]):
            name = f"{lead.get('firstName') or ''} {lead.get('lastName') or ''}".strip() or "le prospect"
            crm.create_task(hot_lead_task(lead["id"], name, s, assignee))
        done.append({"id": lead["id"], "score": int(s.score), "band": s.band})
    log.info("webhook EspoCRM : %d lead(s) reçu(s), %d scoré(s)", len(records), len(done))
    return {"scored": done}


@app.get("/api/queue/flush", include_in_schema=False)
def manual_flush(token: str = ""):
    """Relance manuelle de la file d'attente (protégée par le même jeton que le webhook)."""
    if not os.getenv("WEBHOOK_TOKEN") or token != os.getenv("WEBHOOK_TOKEN"):
        raise HTTPException(403, "jeton invalide")
    return {"sent": flush_queue(), "remaining": queue_size()}

