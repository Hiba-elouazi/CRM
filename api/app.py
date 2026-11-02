"""Service de scoring temps réel (FastAPI).

  uvicorn api.app:app --port 8000      puis ouvrir http://localhost:8000

Routes :
  GET  /                         landing page de démo (formulaire prospect)
  POST /api/score                score seul, sans écrire dans le CRM
  POST /api/leads                score + création/mise à jour du lead dans EspoCRM (+ tâche si Chaud)
  POST /webhooks/espocrm/lead    webhook EspoCRM « Lead.create » : score les leads saisis dans le CRM
  GET  /health                   état du modèle et de la connexion EspoCRM
"""
from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Literal

import pandas as pd
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse
from pydantic import BaseModel, EmailStr, Field

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from crm_mapping import hot_lead_task, lead_payload, utc_now  # noqa: E402
from espocrm_client import EspoCRM, load_env  # noqa: E402
from features import CATEGORICAL, FEATURES, VALUE_FR  # noqa: E402
from push_leads import note_text  # noqa: E402
from scoring import LeadScorer  # noqa: E402

load_env()
app = FastAPI(title="Lead scoring IA — Équipe 12", version="1.0")
scorer = LeadScorer()
FR_TO_RAW = {v: k for k, v in VALUE_FR.items()}


class Behaviour(BaseModel):
    visits: float = Field(3, ge=0, le=100)
    time_on_site_min: float = Field(8, ge=0, le=120)
    pages_per_visit: float = Field(2, ge=0, le=50)
    last_activity: str = "Email Opened"


class LeadIn(BaseModel):
    first_name: str = Field(..., min_length=1, max_length=60)
    last_name: str = Field(..., min_length=1, max_length=60)
    email: EmailStr
    phone: str | None = None
    occupation: Literal["Working Professional", "Unemployed", "Student", "Unknown"] = "Unknown"
    specialization: Literal["Finance", "Management", "Marketing & Digital", "Tech & Ops", "Other", "Unknown"] = "Unknown"
    lead_source: str = "Google"
    lead_origin: str = "Landing Page Submission"
    do_not_email: bool = False
    free_copy_requested: bool = False
    consent: bool = Field(..., description="Consentement loi 09-08")
    behaviour: Behaviour = Behaviour()


def to_frame(lead: LeadIn) -> pd.DataFrame:
    b = lead.behaviour
    row = {"visits": b.visits, "time_on_site_min": b.time_on_site_min, "pages_per_visit": b.pages_per_visit,
           "do_not_email": int(lead.do_not_email), "free_copy_requested": int(lead.free_copy_requested),
           "country_known": 1, "lead_origin": lead.lead_origin, "lead_source": lead.lead_source,
           "last_activity": b.last_activity, "occupation": lead.occupation, "specialization": lead.specialization}
    X = pd.DataFrame([row])[FEATURES]
    for c in CATEGORICAL:
        X[c] = X[c].astype(str)
    return X


def result_json(s: pd.Series) -> dict:
    return {"score": int(s.score), "band": s.band, "probability": round(float(s.probability), 4),
            "sla": s.sla, "reasons": s.reasons, "next_best_action": s.next_best_action}


@app.get("/")
def home():
    return FileResponse(ROOT / "api" / "static" / "index.html")


@app.get("/health")
def health():
    status = {"model": scorer.meta.get("model"), "test_auc": round(scorer.meta.get("test_auc", 0), 4)}
    try:
        status["espocrm"] = EspoCRM().me()["userName"]
    except Exception as e:  # noqa: BLE001
        status["espocrm"] = f"indisponible ({e.__class__.__name__})"
    return status


@app.post("/api/score")
def score(lead: LeadIn):
    return result_json(scorer.score_frame(to_frame(lead)).iloc[0])


@app.post("/api/leads")
def create_lead(lead: LeadIn):
    if not lead.consent:
        raise HTTPException(422, "Consentement requis (loi 09-08)")
    X = to_frame(lead)
    s = scorer.score_frame(X).iloc[0]
    out = result_json(s)
    try:
        crm = EspoCRM()
        owner = crm.get("User", maxSize=1, **{"where[0][type]": "equals", "where[0][attribute]": "userName",
                                              "where[0][value]": os.getenv("ESPO_ASSIGNEE", "admin")})["list"]
        owner_id = owner[0]["id"] if owner else None
        payload = lead_payload(X.iloc[0], s, lead.first_name, lead.last_name, str(lead.email), lead.phone)
        if owner_id:
            payload["assignedUserId"] = owner_id
        existing = crm.find_lead_by_email(str(lead.email))
        if existing:
            lead_id = existing["id"]
            crm.update_lead(lead_id, payload)
            out["crm_action"] = "mis à jour"
        else:
            lead_id = crm.create_lead(payload, skip_duplicate_check=True)["id"]
            out["crm_action"] = "créé"
        crm.post_note("Lead", lead_id, note_text(s))
        if s.band == "Chaud":
            crm.create_task(hot_lead_task(lead_id, f"{lead.first_name} {lead.last_name}", s, owner_id))
            out["task_created"] = True
        public = os.getenv("ESPO_PUBLIC_URL", os.getenv("ESPO_URL", "http://localhost:8080")).rstrip("/")
        out["crm_url"] = f"{public}/#Lead/view/{lead_id}"
        out["crm_id"] = lead_id
    except Exception as e:  # noqa: BLE001  -> le score reste utile même si le CRM est coupé
        out["crm_error"] = str(e)[:200]
    return out


@app.post("/webhooks/espocrm/lead")
async def espocrm_webhook(request: Request):
    """EspoCRM envoie une liste d'enregistrements créés. On score ceux qui n'ont pas encore de score."""
    secret = os.getenv("WEBHOOK_TOKEN")
    if secret and request.query_params.get("token") != secret:
        raise HTTPException(403, "token invalide")
    records = await request.json()
    records = records if isinstance(records, list) else [records]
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
            "last_activity": FR_TO_RAW.get(get("cDerniereActivite", ""), get("cDerniereActivite", "Unknown")),
            "occupation": FR_TO_RAW.get(get("cSituationPro", ""), get("cSituationPro", "Unknown")),
            "specialization": FR_TO_RAW.get(get("cSpecialisation", ""), get("cSpecialisation", "Unknown")),
        }])[FEATURES]
        for c in CATEGORICAL:
            X[c] = X[c].astype(str)
        s = scorer.score_frame(X).iloc[0]
        crm.update_lead(lead["id"], {
            "cScoreIa": int(s.score), "cSegmentIa": s.band, "cActionRecommandee": s.next_best_action,
            "cRaisonsScore": "\n".join(f"{'↑' if r['direction'] == '+' else '↓'} {r['text']}" for r in s.reasons),
            "cDateScore": utc_now()})
        crm.post_note("Lead", lead["id"], note_text(s))
        done.append({"id": lead["id"], "score": int(s.score), "band": s.band})
    return {"scored": done}
