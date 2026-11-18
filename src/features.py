"""Préparation des données et définition des variables du modèle de lead scoring.

Principe clé : on n'utilise QUE des informations disponibles au moment où le
commercial doit décider qui appeler (formulaire + comportement web + engagement
marketing). Les colonnes remplies par l'équipe commerciale APRÈS le contact
(Tags, Lead Quality, Lead Profile, Asymmetrique*, Last Notable Activity, Last Activity)
créent une fuite de données (data leakage) et sont exclues du modèle de production.

Cas subtil : « Last Activity » est la DERNIÈRE activité connue au moment de l'export, donc souvent
une action de l'équipe commerciale (« SMS Sent » = 63 % de conversion, « Had a Phone Conversation »,
« Unreachable »...). Elle est conservée pour l'affichage dans le CRM (colonne INFO_ONLY) mais
n'entre plus dans le modèle : train.py mesure l'écart (fuite « niveau 2 »).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

TARGET = "Converted"
ID_COL = "Lead Number"

# Colonnes remplies après le contact commercial -> fuite de données
LEAKY_COLS = [
    "Tags",
    "Lead Quality",
    "Lead Profile",
    "Asymmetrique Activity Index",
    "Asymmetrique Profile Index",
    "Asymmetrique Activity Score",
    "Asymmetrique Profile Score",
    "Last Notable Activity",
    "Last Activity",  # dernière activité à la date d'export : souvent une action du commercial
]

NUMERIC = ["visits", "time_on_site_min", "pages_per_visit"]
BINARY = ["do_not_email", "free_copy_requested", "country_known"]
CATEGORICAL = ["lead_origin", "lead_source", "occupation", "specialization"]
FEATURES = NUMERIC + BINARY + CATEGORICAL
# Construites par build_features mais exclues du modèle (fuite) : affichage CRM / analyse uniquement
INFO_ONLY = ["last_activity"]

# Libellés français pour l'affichage (CRM, API, tableau de bord)
FR_LABELS = {
    "visits": "Nombre de visites",
    "time_on_site_min": "Temps passé sur le site",
    "pages_per_visit": "Pages vues par visite",
    "do_not_email": "Refus des e-mails",
    "free_copy_requested": "Guide gratuit téléchargé",
    "country_known": "Pays renseigné",
    "lead_origin": "Origine du lead",
    "lead_source": "Source d'acquisition",
    "last_activity": "Dernière activité",
    "occupation": "Situation professionnelle",
    "specialization": "Spécialisation visée",
}

VALUE_FR = {
    # origine
    "Landing Page Submission": "Formulaire landing page",
    "API": "API / site web",
    "Lead Add Form": "Formulaire publicitaire",
    "Lead Import": "Import de fichier",
    # source
    "Google": "Google Ads / SEA",
    "Direct Traffic": "Trafic direct",
    "Olark Chat": "Chat en ligne",
    "Organic Search": "Recherche organique (SEO)",
    "Reference": "Recommandation",
    "Welingak Website": "Site partenaire",
    "Referral Sites": "Sites référents",
    "Social Media": "Réseaux sociaux",
    # activité
    "Email Opened": "E-mail ouvert",
    "SMS Sent": "SMS reçu",
    "Olark Chat Conversation": "Conversation chat",
    "Page Visited on Website": "Page visitée",
    "Converted to Lead": "Devenu lead",
    "Email Bounced": "E-mail rejeté (bounce)",
    "Email Link Clicked": "Lien e-mail cliqué",
    "Form Submitted on Website": "Formulaire soumis",
    # occupation
    "Unemployed": "Sans emploi",
    "Working Professional": "Professionnel en poste",
    "Student": "Étudiant",
    # spécialisation
    "Finance": "Finance",
    "Management": "Management",
    "Marketing & Digital": "Marketing & digital",
    "Tech & Ops": "Tech & opérations",
    # génériques
    "Unknown": "Non renseigné",
    "Other": "Autre",
}

SPEC_GROUPS = {
    "Finance Management": "Finance",
    "Banking, Investment And Insurance": "Finance",
    "Human Resource Management": "Management",
    "Business Administration": "Management",
    "Operations Management": "Tech & Ops",
    "IT Projects Management": "Tech & Ops",
    "Supply Chain Management": "Tech & Ops",
    "Marketing Management": "Marketing & Digital",
    "Media and Advertising": "Marketing & Digital",
    "E-Business": "Marketing & Digital",
    "E-COMMERCE": "Marketing & Digital",
}


def fr(value) -> str:
    return VALUE_FR.get(str(value), str(value))


def _group_rare(s: pd.Series, keep: list[str]) -> pd.Series:
    return s.where(s.isin(keep), "Other")


def build_features(raw: pd.DataFrame) -> pd.DataFrame:
    """Transforme le fichier brut (format X Education) en variables du modèle."""
    df = raw.copy()
    # "Select" = valeur par défaut du formulaire non modifiée -> non renseigné
    df = df.replace("Select", np.nan)

    out = pd.DataFrame(index=df.index)
    out["visits"] = df["TotalVisits"].fillna(0).clip(upper=30)
    out["time_on_site_min"] = (df["Total Time Spent on Website"].fillna(0) / 60).round(1)
    out["pages_per_visit"] = df["Page Views Per Visit"].fillna(0).clip(upper=15)

    out["do_not_email"] = (df["Do Not Email"] == "Yes").astype(int)
    out["free_copy_requested"] = (df["A free copy of Mastering The Interview"] == "Yes").astype(int)
    out["country_known"] = df["Country"].notna().astype(int)

    origin = df["Lead Origin"].replace({"Quick Add Form": "Lead Add Form"})
    out["lead_origin"] = origin.fillna("Unknown")

    src = df["Lead Source"].replace({"google": "Google", "Facebook": "Social Media",
                                     "youtubechannel": "Social Media"})
    out["lead_source"] = _group_rare(src.fillna("Unknown"), [
        "Google", "Direct Traffic", "Olark Chat", "Organic Search", "Reference",
        "Welingak Website", "Referral Sites", "Social Media", "Unknown"])

    out["last_activity"] = _group_rare(df["Last Activity"].fillna("Unknown"), [
        "Email Opened", "SMS Sent", "Olark Chat Conversation", "Page Visited on Website",
        "Converted to Lead", "Email Bounced", "Email Link Clicked",
        "Form Submitted on Website", "Unknown"])

    occ = df["What is your current occupation"].fillna("Unknown")
    out["occupation"] = _group_rare(occ, ["Unemployed", "Working Professional", "Student", "Unknown"])

    spec = df["Specialization"].map(SPEC_GROUPS)
    spec = spec.where(df["Specialization"].isna() | spec.notna(), "Other")
    out["specialization"] = spec.fillna("Unknown")

    for c in CATEGORICAL + INFO_ONLY:
        out[c] = out[c].astype(str)
    return out


def load_dataset(path: str) -> tuple[pd.DataFrame, pd.Series, pd.DataFrame]:
    raw = pd.read_csv(path)
    X = build_features(raw)
    y = raw[TARGET].astype(int)
    return X, y, raw
