"""Synchronisation en lot entre le modèle et EspoCRM (utilise la clé API de .env).

  python src/push_leads.py import --limit 300   # crée des leads du jeu de TEST (jamais vus par le modèle)
  python src/push_leads.py rescore              # relit les leads dans EspoCRM, re-score, met à jour

Les leads chauds reçoivent une tâche « Appeler dans l'heure » et une note expliquant le score.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from crm_mapping import hot_lead_task, lead_payload, pseudonym, utc_now  # noqa: E402
from espocrm_client import EspoCRM  # noqa: E402
from features import CATEGORICAL, FEATURES, INFO_ONLY, VALUE_FR  # noqa: E402
from scoring import LeadScorer  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
FR_TO_RAW = {v: k for k, v in VALUE_FR.items()}


def note_text(scored) -> str:
    lines = [f"**Score IA : {scored['score']}/100 — segment {scored['band']}**", "Principaux facteurs :"]
    lines += [f"- {'↑' if r['direction'] == '+' else '↓'} {r['text']}" for r in scored["reasons"]]
    lines.append(f"Action recommandée : {scored['next_best_action']}")
    return "\n".join(lines)


def cmd_import(crm: EspoCRM, scorer: LeadScorer, limit: int, max_tasks: int) -> None:
    df = pd.read_csv(ROOT / "data" / "processed" / "test_scored.csv")
    df = df.sample(n=min(limit, len(df)), random_state=12)  # échantillon représentatif (tous segments)
    X = df[FEATURES + INFO_ONLY].copy()  # last_activity : affichée dans le CRM, ignorée par le modèle
    for c in CATEGORICAL + INFO_ONLY:
        X[c] = X[c].astype(str)
    scored = scorer.score_frame(X)
    owner = crm.get("User", maxSize=1, **{"where[0][type]": "equals", "where[0][attribute]": "userName",
                                          "where[0][value]": "admin"})["list"]
    owner_id = owner[0]["id"] if owner else None
    created = tasks = 0
    for idx in df.sort_values("score", ascending=False).index:
        row, s = X.loc[idx], scored.loc[idx]
        first, last, email = pseudonym(df.loc[idx, "lead_number"])
        if crm.find_lead_by_email(email):
            continue
        payload = lead_payload(row, s, first, last, email)
        if owner_id:
            payload["assignedUserId"] = owner_id
        lead = crm.create_lead(payload, skip_duplicate_check=True)  # e-mail unique déjà vérifié
        created += 1
        if s["band"] == "Chaud" and tasks < max_tasks:
            crm.create_task(hot_lead_task(lead["id"], f"{first} {last}", s, owner_id))
            crm.post_note("Lead", lead["id"], note_text(s))
            tasks += 1
    print(f"{created} leads créés, {tasks} tâches « appeler dans l'heure ».")
    print(scored["band"].value_counts().to_string())


def cmd_rescore(crm: EspoCRM, scorer: LeadScorer) -> None:
    offset, updated = 0, 0
    while True:
        res = crm.get("Lead", maxSize=100, offset=offset,
                      select="id,cTempsSite,cVisites,cPagesParVisite,cRefusEmail,cGuideTelecharge,"
                             "cOrigineLead,cSourceAcquisition,cDerniereActivite,cSituationPro,cSpecialisation")
        if not res["list"]:
            break
        recs = pd.DataFrame(res["list"]).set_index("id")
        X = pd.DataFrame({
            "visits": recs.cVisites.fillna(0), "time_on_site_min": recs.cTempsSite.fillna(0),
            "pages_per_visit": recs.cPagesParVisite.fillna(0),
            "do_not_email": recs.cRefusEmail.fillna(False).astype(int),
            "free_copy_requested": recs.cGuideTelecharge.fillna(False).astype(int), "country_known": 1,
            "lead_origin": recs.cOrigineLead, "lead_source": recs.cSourceAcquisition,
            "last_activity": recs.cDerniereActivite, "occupation": recs.cSituationPro,
            "specialization": recs.cSpecialisation}, index=recs.index)
        for c in CATEGORICAL:
            X[c] = X[c].fillna("Non renseigné").map(lambda v: FR_TO_RAW.get(v, v)).astype(str)
        scored = scorer.score_frame(X)
        for lead_id, s in scored.iterrows():
            crm.update_lead(lead_id, {
                "cScoreIa": int(s.score), "cSegmentIa": s.band, "cActionRecommandee": s.next_best_action,
                "cRaisonsScore": "\n".join(f"{'↑' if r['direction'] == '+' else '↓'} {r['text']}" for r in s.reasons),
                "cDateScore": utc_now()})
            updated += 1
        offset += len(res["list"])
    print(f"{updated} leads re-scorés dans EspoCRM.")


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("import"); p.add_argument("--limit", type=int, default=300)
    p.add_argument("--max-tasks", type=int, default=15)
    sub.add_parser("rescore")
    a = ap.parse_args()
    crm, scorer = EspoCRM(), LeadScorer()
    print("Connecté en tant que", crm.me()["userName"])
    if a.cmd == "import":
        cmd_import(crm, scorer, a.limit, a.max_tasks)
    else:
        cmd_rescore(crm, scorer)


if __name__ == "__main__":
    main()
