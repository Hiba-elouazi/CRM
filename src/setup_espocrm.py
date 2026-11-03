"""Configure EspoCRM pour le lead scoring (à lancer une fois, avec un compte administrateur).

  python src/setup_espocrm.py --url http://localhost:8080
  (identifiants lus dans .env : ESPOCRM_ADMIN_USERNAME / ESPOCRM_ADMIN_PASSWORD,
   sinon --user / --password, sinon le mot de passe est demandé au clavier)

Étapes (toutes idempotentes) :
  1. crée les champs personnalisés du lead (Score IA, Segment IA, Raisons, Action recommandée...)
  2. ajoute un panneau « Scoring IA » à la fiche lead, met le score dans la vue liste et les filtres
  3. trie la liste des leads par Score IA décroissant
  4. crée un rôle et un utilisateur API « lead-scoring-bot » et écrit sa clé dans .env
  5. (option --webhook-url) crée le webhook Lead.create -> API de scoring, pour scorer
     automatiquement les leads saisis à la main dans EspoCRM. Conseil : importer les leads de démo
     (push_leads.py import) AVANT de créer le webhook, sinon EspoCRM met 300 envois en file
     (par paquets de 20 environ toutes les 2 minutes) et la démo du webhook attend la fin de la file.
"""
from __future__ import annotations

import argparse
import getpass
import os
import secrets
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from crm_mapping import CUSTOM_FIELDS  # noqa: E402
from espocrm_client import EspoCRM, load_env  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
PANEL_LABEL = "Scoring IA"


def ensure_fields(crm: EspoCRM) -> None:
    existing = crm.get("Metadata", key="entityDefs.Lead.fields") or {}
    for f in CUSTOM_FIELDS:
        name = "c" + f["name"][0].upper() + f["name"][1:]
        if name in existing:
            print(f"  = {name} existe déjà")
            continue
        crm.post("Admin/fieldManager/Lead", f)
        print(f"  + {name}")


def ensure_layouts(crm: EspoCRM) -> None:
    crm.put("Lead/layout/list", [
        {"name": "name", "link": True, "width": 17},
        {"name": "cScoreIa", "width": 9},
        {"name": "cSegmentIa", "width": 10},
        {"name": "cSituationPro", "width": 15},
        {"name": "cSourceAcquisition", "width": 16},
        {"name": "cTempsSite", "width": 11},
        {"name": "status", "width": 9},
        {"name": "createdAt"},
    ])
    detail = [p for p in crm.get("Lead/layout/detail") if p.get("label") != PANEL_LABEL]
    detail.insert(0, {"label": PANEL_LABEL, "rows": [
        [{"name": "cScoreIa"}, {"name": "cSegmentIa"}],
        [{"name": "cActionRecommandee", "fullWidth": True}],
        [{"name": "cRaisonsScore", "fullWidth": True}],
        [{"name": "cTempsSite"}, {"name": "cVisites"}],
        [{"name": "cPagesParVisite"}, {"name": "cDerniereActivite"}],
        [{"name": "cOrigineLead"}, {"name": "cSourceAcquisition"}],
        [{"name": "cSituationPro"}, {"name": "cSpecialisation"}],
        [{"name": "cRefusEmail"}, {"name": "cGuideTelecharge"}],
        [{"name": "cUtmSource"}, {"name": "cUtmCampaign"}],
        [{"name": "cDateScore"}, {"name": "cConsentementDate"}],
    ]})
    crm.put("Lead/layout/detail", detail)
    filters = crm.get("Lead/layout/filters")
    for f in ["cScoreIa", "cSegmentIa", "cSourceAcquisition", "cSituationPro"]:
        if f not in filters:
            filters.insert(0, f)
    crm.put("Lead/layout/filters", filters)
    print("  ✓ vues liste, fiche et filtres")


def ensure_sorting(crm: EspoCRM) -> None:
    try:
        crm.post("EntityManager/action/updateEntity", {"name": "Lead", "sortBy": "cScoreIa", "sortDirection": "desc"})
        print("  ✓ tri par défaut : Score IA décroissant")
    except RuntimeError as e:  # dépend de la version d'EspoCRM
        print("  ! tri par défaut non modifié :", e)


def ensure_api_user(crm: EspoCRM) -> str | None:
    roles = crm.get("Role", maxSize=50, **{"where[0][type]": "equals", "where[0][attribute]": "name",
                                           "where[0][value]": "Lead scoring API"})["list"]
    role = {"name": "Lead scoring API", "assignmentPermission": "all", "userPermission": "all",
            "data": {
                "Lead": {"create": "yes", "read": "all", "edit": "all", "delete": "no", "stream": "all"},
                "Task": {"create": "yes", "read": "all", "edit": "all", "delete": "no"},
                "Note": {"create": "yes", "read": "all", "edit": "own", "delete": "no"},
                "User": {"read": "all"}}, "fieldData": {}}
    if roles:
        role_id = roles[0]["id"]
        crm.put(f"Role/{role_id}", role)
    else:
        role_id = crm.post("Role", role)["id"]
    users = crm.get("User", maxSize=5, **{"where[0][type]": "equals", "where[0][attribute]": "userName",
                                          "where[0][value]": "lead-scoring-bot"})["list"]
    if users:
        print("  = utilisateur API lead-scoring-bot existe déjà (clé dans .env)")
        return None
    user = crm.post("User", {"userName": "lead-scoring-bot", "lastName": "Lead scoring bot", "type": "api",
                             "authMethod": "ApiKey", "rolesIds": [role_id]})
    key = user.get("apiKey")
    print(f"  + utilisateur API lead-scoring-bot (clé : {key[:6]}…)")
    return key


def ensure_webhook(crm: EspoCRM, url: str, token: str) -> str:
    """Webhook Lead.create -> API. Retourne la clé secrète qu'EspoCRM utilise pour signer chaque envoi.

    L'URL porte un jeton (WEBHOOK_TOKEN) et chaque envoi est signé (en-tête X-Signature, HMAC-SHA256) :
    l'API vérifie les deux.
    """
    full = f"{url}{'&' if '?' in url else '?'}token={token}"
    hooks = crm.get("Webhook", maxSize=50)["list"]
    route = url.split("?")[0].rstrip("/").rsplit("/", 3)[-3:]  # .../webhooks/espocrm/lead
    for h in list(hooks):  # supprime les anciens webhooks vers notre route (autre adresse, jeton périmé...)
        same_route = h["url"].split("?")[0].rstrip("/").rsplit("/", 3)[-3:] == route
        if h["event"] == "Lead.create" and same_route and h["url"] != full:
            crm.delete(f"Webhook/{h['id']}")
            hooks.remove(h)
            print("  - ancien webhook supprimé")
    current = next((h for h in hooks if h["event"] == "Lead.create" and h["url"] == full), None)
    if current:
        print("  = webhook déjà présent")
        return crm.get(f"Webhook/{current['id']}")["secretKey"]
    hook = crm.post("Webhook", {"event": "Lead.create", "url": full, "isActive": True})
    print(f"  + webhook Lead.create -> {url}?token=… (envois signés HMAC-SHA256)")
    return hook["secretKey"]


def ensure_webhook_job(crm: EspoCRM) -> None:
    """Traite la file des webhooks chaque minute (au lieu de toutes les 2 min par défaut)."""
    jobs = crm.get("ScheduledJob", maxSize=5, **{"where[0][type]": "equals", "where[0][attribute]": "job",
                                                  "where[0][value]": "ProcessWebhookQueue"})["list"]
    for j in jobs:
        if j.get("scheduling") != "* * * * *":
            crm.put(f"ScheduledJob/{j['id']}", {"scheduling": "* * * * *"})
    print("  ✓ file des webhooks traitée chaque minute")


def write_env(values: dict[str, str]) -> None:
    env = ROOT / ".env"
    lines = [ln for ln in (env.read_text().splitlines() if env.exists() else [])
             if not ln.startswith(tuple(f"{k}=" for k in values))]
    lines += [f"{k}={v}" for k, v in values.items()]
    env.write_text("\n".join(lines) + "\n")
    print("  ✓ .env mis à jour (" + ", ".join(values) + ")")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="http://localhost:8080")
    load_env()
    ap.add_argument("--user", default=os.getenv("ESPOCRM_ADMIN_USERNAME", "admin"))
    ap.add_argument("--password", default=os.getenv("ESPOCRM_ADMIN_PASSWORD"),
                    help="déconseillé (reste dans l'historique du terminal) : préférer .env")
    ap.add_argument("--webhook-url", help="ex. http://scoring-api:8000/webhooks/espocrm/lead")
    a = ap.parse_args()
    if not a.password:
        a.password = getpass.getpass(f"Mot de passe EspoCRM de {a.user} : ")
    crm = EspoCRM(a.url, api_key="", user=a.user, password=a.password)
    print(f"Connecté à {a.url} en tant que {crm.me()['userName']}")
    print("1. Champs personnalisés"); ensure_fields(crm)
    print("2. Mise en page"); ensure_layouts(crm)
    print("3. Tri"); ensure_sorting(crm)
    print("4. Utilisateur API")
    key = ensure_api_user(crm)
    if key:
        write_env({"ESPO_URL": a.url, "ESPO_API_KEY": key})
    if a.webhook_url:
        print("5. Webhook")
        token = os.getenv("WEBHOOK_TOKEN") or secrets.token_urlsafe(24)
        if not os.getenv("WEBHOOK_TOKEN"):
            write_env({"WEBHOOK_TOKEN": token})
        secret = ensure_webhook(crm, a.webhook_url, token)
        ensure_webhook_job(crm)
        if secret != os.getenv("WEBHOOK_SECRET"):
            write_env({"WEBHOOK_SECRET": secret})
    try:
        crm.post("Admin/rebuild", {})
    except RuntimeError:
        pass
    print("Terminé.")


if __name__ == "__main__":
    main()
