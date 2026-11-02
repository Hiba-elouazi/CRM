"""Chargement du modèle, calcul du score 0-100, explication et prochaine action.

Utilisé à la fois par l'API temps réel (api/app.py) et par la synchronisation
en lot vers EspoCRM (src/push_leads.py).
"""
from __future__ import annotations

from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from features import CATEGORICAL, FEATURES, FR_LABELS, NUMERIC, fr

ROOT = Path(__file__).resolve().parents[1]
MODEL_PATH = ROOT / "models" / "lead_scoring_model.joblib"

BANDS = [  # (seuil bas, libellé, délai de rappel)
    (70, "Chaud", "Appeler dans l'heure"),
    (40, "Tiède", "Relance e-mail + appel sous 48 h"),
    (0, "Froid", "Nurturing automatique (séquence e-mail)"),
]


def band_for(score: int) -> tuple[str, str]:
    for low, name, sla in BANDS:
        if score >= low:
            return name, sla
    return BANDS[-1][1], BANDS[-1][2]


class LeadScorer:
    def __init__(self, path: Path = MODEL_PATH):
        bundle = joblib.load(path)
        self.pipe = bundle["pipeline"]
        self.pre = self.pipe.named_steps["pre"]
        self.model = self.pipe.named_steps["model"]
        self.feature_groups = bundle["feature_groups"]  # index colonne transformée -> variable d'origine
        self.meta = bundle.get("meta", {})

    # ------------------------------------------------------------------
    def predict_proba(self, X: pd.DataFrame) -> np.ndarray:
        return self.pipe.predict_proba(X[FEATURES])[:, 1]

    def contributions(self, X: pd.DataFrame) -> pd.DataFrame:
        """Contributions (log-odds) de chaque variable d'origine, via TreeSHAP de LightGBM."""
        Xt = self.pre.transform(X[FEATURES])
        Xt = Xt.toarray() if hasattr(Xt, "toarray") else Xt
        contrib = self.model.booster_.predict(Xt, pred_contrib=True)[:, :-1]
        grouped = pd.DataFrame(0.0, index=X.index, columns=FEATURES)
        for j, feat in enumerate(self.feature_groups):
            grouped[feat] += contrib[:, j]
        return grouped

    # ------------------------------------------------------------------
    @staticmethod
    def _describe(feat: str, value) -> str:
        label = FR_LABELS[feat]
        if feat in NUMERIC:
            unit = " min" if feat == "time_on_site_min" else ""
            return f"{label} : {float(value):g}{unit}"
        if feat in CATEGORICAL:
            return f"{label} : {fr(value)}"
        return f"{label} : {'oui' if int(value) else 'non'}"

    def explain_row(self, row: pd.Series, contrib: pd.Series, k: int = 3) -> list[dict]:
        top = contrib.reindex(contrib.abs().sort_values(ascending=False).index)[:k]
        return [
            {"feature": f, "text": self._describe(f, row[f]), "impact": round(float(v), 3),
             "direction": "+" if v > 0 else "-"}
            for f, v in top.items()
        ]

    @staticmethod
    def next_best_action(row: pd.Series, score: int, reasons: list[dict]) -> str:
        band, sla = band_for(score)
        if row.get("do_not_email", 0) == 1:
            channel = "par téléphone ou WhatsApp (refus des e-mails)"
        elif row.get("last_activity") == "Email Bounced":
            channel = "par téléphone (e-mail invalide : à corriger dans la fiche)"
        else:
            channel = "par téléphone puis e-mail récapitulatif"
        if band == "Chaud":
            hook = "proposer un entretien d'orientation et le calendrier de la prochaine session"
            if row.get("occupation") == "Working Professional":
                hook = "proposer le format week-end/soir et une prise en charge employeur"
            return f"{sla} {channel} : {hook}."
        if band == "Tiède":
            if float(row.get("time_on_site_min", 0)) < 5:
                return ("Sous 48 h : envoyer un témoignage d'ancien et inviter à un webinaire découverte, "
                        "puis appeler s'il s'inscrit.")
            return (f"Appeler sous 48 h {channel} : répondre aux objections (prix, durée) "
                    "et partager la brochure.")
        return ("Ne pas appeler pour l'instant : séquence de nurturing e-mail (contenus gratuits), "
                "re-scorer à la prochaine visite.")

    # ------------------------------------------------------------------
    def score_frame(self, X: pd.DataFrame, k: int = 3) -> pd.DataFrame:
        proba = self.predict_proba(X)
        contrib = self.contributions(X)
        rows = []
        for i, idx in enumerate(X.index):
            score = int(round(proba[i] * 100))
            band, sla = band_for(score)
            reasons = self.explain_row(X.loc[idx], contrib.loc[idx], k)
            rows.append({
                "probability": float(proba[i]),
                "score": score,
                "band": band,
                "sla": sla,
                "reasons": reasons,
                "next_best_action": self.next_best_action(X.loc[idx], score, reasons),
            })
        return pd.DataFrame(rows, index=X.index)
