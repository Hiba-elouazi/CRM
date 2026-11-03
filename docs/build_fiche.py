"""Génère docs/fiche_une_page.pdf (objectif, outils, résultats, liens) à partir de models/metrics.json.

  python docs/build_fiche.py
"""
from __future__ import annotations

import json
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

ROOT = Path(__file__).resolve().parents[1]
m = json.loads((ROOT / "models" / "metrics.json").read_text())
pm, cs = m["production_model"], m["capacity_scenario"]
bands = {b["band"]: b for b in m["bands"]}
comp = {c["model"]: c for c in m["model_comparison"]}

NAVY, ACCENT, GREY, LIGHT = colors.HexColor("#14213D"), colors.HexColor("#C8552F"), colors.HexColor("#4E4D49"), colors.HexColor("#F6F4EF")
FONT, BOLD = "Helvetica", "Helvetica-Bold"
_DIRS = ["/usr/share/fonts/truetype/dejavu/", "/Library/Fonts/", "C:/Windows/Fonts/"]
_reg = next((d for d in _DIRS if Path(d, "DejaVuSans.ttf").exists() and Path(d, "DejaVuSans-Bold.ttf").exists()), None)
if _reg:  # police avec tous les accents ; sinon Helvetica (suffisant pour le français)
    from reportlab.lib.fonts import addMapping
    pdfmetrics.registerFont(TTFont("DejaVu", str(Path(_reg, "DejaVuSans.ttf"))))
    pdfmetrics.registerFont(TTFont("DejaVu-Bold", str(Path(_reg, "DejaVuSans-Bold.ttf"))))
    for b, i in [(0, 0), (0, 1)]:
        addMapping("DejaVu", b, i, "DejaVu")
    for b, i in [(1, 0), (1, 1)]:
        addMapping("DejaVu", b, i, "DejaVu-Bold")
    FONT, BOLD = "DejaVu", "DejaVu-Bold"


def fr(x, d=1):
    if d == 0:
        return str(int(x + 0.5))  # arrondi commercial (26,5 -> 27)
    return f"{x:.{d}f}".replace(".", ",")


S = {
    "title": ParagraphStyle("t", fontName=BOLD, fontSize=17, leading=20, textColor=NAVY),
    "sub": ParagraphStyle("s", fontName=FONT, fontSize=8.6, leading=11, textColor=GREY),
    "h": ParagraphStyle("h", fontName=BOLD, fontSize=9.6, leading=12, textColor=ACCENT, spaceBefore=5, spaceAfter=2),
    "p": ParagraphStyle("p", fontName=FONT, fontSize=8.4, leading=11, textColor=colors.black),
    "cell": ParagraphStyle("c", fontName=FONT, fontSize=8, leading=10),
    "kpi": ParagraphStyle("k", fontName=BOLD, fontSize=18, leading=20, textColor=NAVY, alignment=1),
    "kpil": ParagraphStyle("kl", fontName=FONT, fontSize=7.4, leading=9, textColor=GREY, alignment=1),
}
P = lambda t, s="p": Paragraph(t, S[s])  # noqa: E731

story = [
    P("Lead scoring prédictif par IA, connecté à EspoCRM", "title"),
    P("Équipe 12 · Hiba El Ouazi · Nourhane Elhouari · Module Webmarketing et CRM · ENSAH TDIA3 2026/2027 · "
      "Pr. Sara Ouald Chaib", "sub"),
    Spacer(1, 6),
    P("Objectif", "h"),
    P("Une école de formation reçoit des centaines de demandes et les rappelle dans l'ordre d'arrivée : seuls "
      f"<b>{fr(m['dataset']['base_conversion_rate'])} %</b> s'inscrivent. Nous donnons à chaque prospect, dès son arrivée, "
      "un <b>score de 0 à 100</b>, ses <b>3 raisons</b> et l'<b>action recommandée</b>, directement dans sa fiche EspoCRM, "
      "pour que les conseillers appellent d'abord ceux qui vont s'inscrire."),
]

kpis = [(f"{fr(pm['test_auc'], 3)}", "AUC sur 2 310 leads jamais vus<br/>(objectif 0,85)"),
        (f"{fr(pm['hot_conv_rate'])} %", "d'inscription chez les leads « Chaud »<br/>(× " + fr(pm['hot_lift']) + " la moyenne)"),
        (f"+{fr(cs['gain_pct'], 0)} %", "d'inscriptions avec le même<br/>nombre d'appels"),
        (f"{fr(pm['top30_share_conversions'])} %", "des inscrits captés en appelant<br/>30 % des leads")]
t = Table([[P(a, "kpi") for a, _ in kpis], [P(b, "kpil") for _, b in kpis]], colWidths=[4.4 * cm] * 4)
t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), LIGHT), ("TOPPADDING", (0, 0), (-1, 0), 7),
                       ("BOTTOMPADDING", (0, -1), (-1, -1), 7), ("LINEAFTER", (0, 0), (-2, -1), 0.5, colors.white)]))
story += [Spacer(1, 6), t]

story += [P("Données et méthode", "h"),
          P("<b>X Education Lead Scoring</b> (Kaggle, public) : 9 240 leads réels anonymisés, cible « inscrit ». "
            "10 variables connues <i>avant</i> l'appel (comportement web, profil, source, consentements). "
            "75 % entraînement / 25 % test, validation croisée à 5 plis, 3 modèles comparés à 2 références sans IA. "
            "<b>Deux fuites de données évitées</b> : Tags et Lead Quality (remplies après l'appel, AUC "
            f"{fr(m['leakage']['auc_with_leakage'], 3)}) et Last Activity (dernière action à la date d'export, souvent celle du "
            f"commercial, AUC {fr(m['leakage_last_activity']['auc_with_last_activity'], 3)}). Notre "
            f"{fr(pm['test_auc'], 3)} est le chiffre honnête.")]

rows = [["Méthode", "AUC"], ["Ordre d'arrivée", "0,500"],
        ["Règle : temps passé sur le site", fr(comp["Règle simple (temps sur le site)"]["test_auc"], 3)],
        ["Régression logistique", fr(comp["Régression logistique"]["test_auc"], 3)],
        ["Random Forest", fr(comp["Random Forest"]["test_auc"], 3)],
        ["LightGBM + TreeSHAP (retenu)", fr(comp["LightGBM"]["test_auc"], 3)]]
seg = [["Segment", "Leads", "Inscrits", "Action"]] + [
    [b, f"{fr(bands[b]['share_leads'], 0)} %", f"{fr(bands[b]['conv_rate'])} %", bands[b]["sla"]] for b in ["Chaud", "Tiède", "Froid"]]


def small_table(data, widths):
    tt = Table([[P(str(c), "cell") for c in r] for r in data], colWidths=widths)
    tt.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), NAVY), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                            ("LINEBELOW", (0, 1), (-1, -1), 0.3, colors.HexColor("#DDD8CC")),
                            ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2)]))
    for r in range(len(data[0])):
        tt._cellvalues[0][r] = Paragraph(f"<font color='white'><b>{data[0][r]}</b></font>", S["cell"])
    return tt


side = Table([[small_table(rows, [4.7 * cm, 1.5 * cm]),
               small_table(seg, [2.0 * cm, 1.5 * cm, 1.8 * cm, 4.9 * cm])]], colWidths=[6.6 * cm, 10.6 * cm])
side.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0)]))
story += [P("Résultats", "h"), side]

story += [P("Outils (tous gratuits)", "h"),
          P("<b>EspoCRM 9.2.7</b> (open source, auto-hébergé sous Docker : utilisateurs illimités ; cloud dès 15 $/utilisateur/mois, "
            "vérifié le 2/11/2026) : 19 champs IA créés par l'API REST, tâche « appeler dans l'heure », webhook signé HMAC "
            "pour scorer les leads saisis à la main. <b>Python</b> (pandas, scikit-learn, LightGBM, TreeSHAP), "
            "<b>FastAPI</b> (scoring temps réel, file d'attente si le CRM est en panne), <b>site vitrine</b> avec tracking "
            "(visites, temps, pages, UTM) et consentement loi 09-08, <b>tableau de bord</b> hors ligne, 18 tests automatiques "
            "et intégration continue GitHub Actions.")]


img = ROOT / "docs" / "screenshots" / "espocrm_lead_detail.png"
if img.exists():
    story += [Spacer(1, 6), Image(str(img), width=17.2 * cm, height=4.4 * cm, kind="proportional")]
story += [P("Limites et recommandations", "h"),
          P("<b>Limites</b> : données d'une école indienne (à ré-entraîner sur des leads marocains), biais des décisions "
            "passées, tracking mesuré dans le navigateur, loi 09-08 et CNDP (consentement, déclaration, humain dans la "
            "décision). <b>Recommandations</b> : 1. brancher le tracking web sur le CRM dès le premier jour ; 2. une règle de "
            "rappel par segment (Chaud &lt; 1 h, Tiède &lt; 48 h, Froid en nurturing) mesurée dans le CRM ; 3. WhatsApp "
            "Business pour les leads chauds."),
          P("Liens", "h"),
          P("Code, notebook, données, diapositives, tableau de bord : <b>github.com/Hiba-elouazi/CRM</b> · "
            "Démo : <font face='Courier'>docker compose up</font>, site sur localhost:8000/?demo=1, EspoCRM sur localhost:8080")]

doc = SimpleDocTemplate(str(ROOT / "docs" / "fiche_une_page.pdf"), pagesize=A4, leftMargin=1.9 * cm,
                        rightMargin=1.9 * cm, topMargin=1.4 * cm, bottomMargin=1.2 * cm,
                        title="Fiche projet — Équipe 12 — Lead scoring IA et EspoCRM",
                        author="Hiba El Ouazi, Nourhane Elhouari")
doc.build(story)
print("docs/fiche_une_page.pdf")
