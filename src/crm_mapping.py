"""Correspondance entre un lead scoré et les champs EspoCRM (standards + personnalisés)."""
from __future__ import annotations

import hashlib
from datetime import datetime, timedelta, timezone

import pandas as pd

from features import fr

# Champs personnalisés créés par setup_espocrm.py (EspoCRM préfixe les champs custom par « c »)
CUSTOM_FIELDS = [
    {"name": "scoreIa", "type": "int", "label": "Score IA", "min": 0, "max": 100,
     "tooltipText": "Probabilité d'inscription estimée par le modèle (0-100)"},
    {"name": "segmentIa", "type": "enum", "label": "Segment IA", "options": ["Chaud", "Tiède", "Froid"],
     "style": {"Chaud": "danger", "Tiède": "warning", "Froid": "info"}, "default": "Froid"},
    {"name": "raisonsScore", "type": "text", "label": "Raisons du score", "rowsMin": 3},
    {"name": "actionRecommandee", "type": "text", "label": "Action recommandée", "rowsMin": 2},
    {"name": "dateScore", "type": "datetime", "label": "Scoré le"},
    {"name": "tempsSite", "type": "float", "label": "Temps sur le site (min)"},
    {"name": "visites", "type": "int", "label": "Visites du site"},
    {"name": "pagesParVisite", "type": "float", "label": "Pages par visite"},
    {"name": "origineLead", "type": "varchar", "label": "Origine du lead"},
    {"name": "sourceAcquisition", "type": "varchar", "label": "Source d'acquisition"},
    {"name": "derniereActivite", "type": "varchar", "label": "Dernière activité"},
    {"name": "situationPro", "type": "varchar", "label": "Situation professionnelle"},
    {"name": "specialisation", "type": "varchar", "label": "Spécialisation visée"},
    {"name": "refusEmail", "type": "bool", "label": "Refus des e-mails"},
    {"name": "guideTelecharge", "type": "bool", "label": "Guide gratuit téléchargé"},
    {"name": "utmSource", "type": "varchar", "label": "UTM source"},
    {"name": "utmMedium", "type": "varchar", "label": "UTM medium"},
    {"name": "utmCampaign", "type": "varchar", "label": "UTM campagne"},
    {"name": "consentementDate", "type": "datetime", "label": "Consentement (loi 09-08) le"},
]

# Source d'acquisition -> liste standard « source » d'EspoCRM
STD_SOURCE = {"Google": "Campaign", "Organic Search": "Web Site", "Direct Traffic": "Web Site",
              "Olark Chat": "Web Site", "Reference": "Existing Customer", "Welingak Website": "Partner",
              "Referral Sites": "Partner", "Social Media": "Campaign"}

FIRST = ["Yasmine", "Omar", "Salma", "Youssef", "Imane", "Mehdi", "Kawtar", "Anas", "Hajar", "Ayoub",
         "Nisrine", "Hamza", "Meryem", "Bilal", "Oumaima", "Zakaria", "Ikram", "Amine", "Siham", "Reda",
         "Ghita", "Othmane", "Chaimae", "Ilyas", "Douae", "Soufiane", "Asmae", "Karim", "Rim", "Taha"]
LAST = ["El Amrani", "Benali", "Tazi", "Alaoui", "Bennani", "El Idrissi", "Chraibi", "Berrada",
        "Ouazzani", "El Fassi", "Lahlou", "Kettani", "Ziani", "Mansouri", "Amrani", "Saidi",
        "Bouzidi", "Haddad", "Naciri", "Sqalli", "Filali", "Jaidi", "Rami", "Benjelloun"]


def pseudonym(lead_number) -> tuple[str, str, str]:
    """Nom fictif déterministe (le jeu de données est anonyme) — uniquement pour la démo."""
    h = int(hashlib.md5(str(lead_number).encode()).hexdigest(), 16)
    first, last = FIRST[h % len(FIRST)], LAST[(h // 97) % len(LAST)]
    email = f"{first}.{last.replace(' ', '')}.{lead_number}@example.com".lower()
    return first, last, email


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


def reasons_text(scored: pd.Series) -> str:
    return "\n".join(f"{'↑' if r['direction'] == '+' else '↓'} {r['text']}" for r in scored["reasons"])


def score_fields(row: pd.Series, scored: pd.Series) -> dict:
    """Champs mis à jour à chaque (re)scoring : score + comportement, jamais l'identité du lead."""
    return {
        "cScoreIa": int(scored["score"]), "cSegmentIa": scored["band"],
        "cRaisonsScore": reasons_text(scored), "cActionRecommandee": scored["next_best_action"],
        "cDateScore": utc_now(),
        "cTempsSite": float(row["time_on_site_min"]), "cVisites": int(row["visits"]),
        "cPagesParVisite": float(row["pages_per_visit"]),
    }


def lead_payload(row: pd.Series, scored: pd.Series, first: str, last: str, email: str,
                 phone: str | None = None, utm: dict | None = None, consent: bool = True) -> dict:
    utm = utm or {}
    return {
        "firstName": first, "lastName": last, "emailAddress": email,
        **({"phoneNumber": phone} if phone else {}),
        "status": "New", "source": STD_SOURCE.get(row["lead_source"], "Other"),
        "description": "Lead scoré automatiquement par le modèle IA (équipe 12).",
        **({"cConsentementDate": utc_now()} if consent else {}),
        **{f"cUtm{k.capitalize()}": v for k, v in utm.items() if v},
        "cScoreIa": int(scored["score"]), "cSegmentIa": scored["band"],
        "cRaisonsScore": reasons_text(scored), "cActionRecommandee": scored["next_best_action"],
        "cDateScore": utc_now(),
        "cTempsSite": float(row["time_on_site_min"]), "cVisites": int(row["visits"]),
        "cPagesParVisite": float(row["pages_per_visit"]),
        "cOrigineLead": fr(row["lead_origin"]), "cSourceAcquisition": fr(row["lead_source"]),
        "cDerniereActivite": fr(row.get("last_activity", "Unknown")), "cSituationPro": fr(row["occupation"]),
        "cSpecialisation": fr(row["specialization"]),
        "cRefusEmail": bool(row["do_not_email"]), "cGuideTelecharge": bool(row["free_copy_requested"]),
    }


def hot_lead_task(lead_id: str, name: str, scored: pd.Series, assigned_user_id: str | None) -> dict:
    due = (datetime.now(timezone.utc) + timedelta(hours=1)).strftime("%Y-%m-%d %H:%M:%S")
    return {"name": f"Appeler {name} (score {scored['score']}/100)", "status": "Not Started",
            "priority": "Urgent", "dateEnd": due, "parentType": "Lead", "parentId": lead_id,
            "description": scored["next_best_action"],
            **({"assignedUserId": assigned_user_id} if assigned_user_id else {})}
