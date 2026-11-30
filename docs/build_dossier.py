# -*- coding: utf-8 -*-
"""Génère docs/Dossier_complet_Equipe12.pdf : tout le projet de A à Z, l'état actuel et les tâches restantes.

  python docs/build_dossier.py

Les chiffres sont lus dans models/metrics.json : relancer ce script après un ré-entraînement.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

from reportlab.graphics.shapes import Drawing, Line, Polygon, Rect, String
from reportlab.lib import colors
from reportlab.lib.enums import TA_JUSTIFY
from reportlab.lib.fonts import addMapping
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (BaseDocTemplate, CondPageBreak, Frame, Image, KeepTogether, PageBreak,
                                PageTemplate, Paragraph, Spacer, Table, TableStyle)

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "Dossier_complet_Equipe12.pdf"
M = json.loads((ROOT / "models" / "metrics.json").read_text())
PM, CS, DS = M["production_model"], M["capacity_scenario"], M["dataset"]
BANDS = {b["band"]: b for b in M["bands"]}
COMP = {c["model"]: c for c in M["model_comparison"]}
LEAK1, LEAK2 = M["leakage"], M["leakage_last_activity"]

# ------------------------------------------------------------------ polices
FONT_DIRS = ["/usr/share/fonts/truetype/liberation/", "/usr/share/fonts/truetype/dejavu/"]
BASE = "Helvetica"
lib = Path(FONT_DIRS[0])
if (lib / "LiberationSans-Regular.ttf").exists():
    for name, f in [("LS", "Regular"), ("LS-B", "Bold"), ("LS-I", "Italic"), ("LS-BI", "BoldItalic")]:
        pdfmetrics.registerFont(TTFont(name, str(lib / f"LiberationSans-{f}.ttf")))
    addMapping("LS", 0, 0, "LS"); addMapping("LS", 1, 0, "LS-B")
    addMapping("LS", 0, 1, "LS-I"); addMapping("LS", 1, 1, "LS-BI")
    BASE = "LS"
MONO = "Courier"
if Path(FONT_DIRS[1], "DejaVuSansMono.ttf").exists():
    pdfmetrics.registerFont(TTFont("Mono", str(Path(FONT_DIRS[1], "DejaVuSansMono.ttf"))))
    MONO = "Mono"
BOLD = "LS-B" if BASE == "LS" else "Helvetica-Bold"
ITAL = "LS-I" if BASE == "LS" else "Helvetica-Oblique"

NAVY, NAVY2 = colors.HexColor("#14213D"), colors.HexColor("#1D2E52")
ACCENT, ACCENT_L = colors.HexColor("#C8552F"), colors.HexColor("#FBEAE2")
TEAL, TEAL_L = colors.HexColor("#0F7B6C"), colors.HexColor("#E3F2EF")
AMBER_L, ROSE_L = colors.HexColor("#FFF4DB"), colors.HexColor("#F8E6EA")
GREY, GREY_L, LINE = colors.HexColor("#5B6475"), colors.HexColor("#F2F4F7"), colors.HexColor("#D5DAE1")
INK = colors.HexColor("#1F2430")

st = {
    "body": ParagraphStyle("body", fontName=BASE, fontSize=9.6, leading=13.6, alignment=TA_JUSTIFY, textColor=INK, spaceAfter=4.5),
    "small": ParagraphStyle("small", fontName=BASE, fontSize=8.4, leading=11.2, textColor=GREY),
    "cell": ParagraphStyle("cell", fontName=BASE, fontSize=8.3, leading=10.8, textColor=INK),
    "cellh": ParagraphStyle("cellh", fontName=BOLD, fontSize=8.3, leading=10.8, textColor=colors.white),
    "h1": ParagraphStyle("h1", fontName=BOLD, fontSize=17, leading=21, textColor=NAVY, spaceBefore=2, spaceAfter=8),
    "h2": ParagraphStyle("h2", fontName=BOLD, fontSize=12.2, leading=15.5, textColor=TEAL, spaceBefore=8, spaceAfter=3),
    "h3": ParagraphStyle("h3", fontName=BOLD, fontSize=10.2, leading=13, textColor=NAVY, spaceBefore=5, spaceAfter=2),
    "bul": ParagraphStyle("bul", fontName=BASE, fontSize=9.6, leading=13.2, textColor=INK, leftIndent=13, bulletIndent=3, spaceAfter=2),
    "code": ParagraphStyle("code", fontName=MONO, fontSize=7.7, leading=10.2, textColor=INK, backColor=GREY_L,
                           borderPadding=6, leftIndent=6, rightIndent=6, spaceBefore=4, spaceAfter=8),
    "toc": ParagraphStyle("toc", fontName=BASE, fontSize=10, leading=15, textColor=INK),
}


def fr(x, d=1):
    if d == 0:
        return str(int(x + 0.5))
    return f"{x:.{d}f}".replace(".", ",")


def P(t, s="body"):
    return Paragraph(t, st[s])


def B(items):
    return [Paragraph(i, st["bul"], bulletText="•") for i in items]


def H1(t):
    return KeepTogether([CondPageBreak(6 * cm), P(t, "h1")])


def H2(t):
    return KeepTogether([CondPageBreak(3 * cm), P(t, "h2")])


def H3(t):
    return P(t, "h3")


def code(t):
    t = t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace(" ", "&nbsp;").replace("\n", "<br/>")
    return Paragraph(t, st["code"])


def box(paras, bg=TEAL_L, border=TEAL):
    t = Table([[paras]], colWidths=[17 * cm])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), bg), ("LINEBEFORE", (0, 0), (0, -1), 3, border),
                           ("LEFTPADDING", (0, 0), (-1, -1), 10), ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                           ("TOPPADDING", (0, 0), (-1, -1), 7), ("BOTTOMPADDING", (0, 0), (-1, -1), 7)]))
    return t


def table(rows, widths, extra=None, head=NAVY):
    data = [[c if not isinstance(c, str) else P(c, "cellh" if r == 0 else "cell") for c in row]
            for r, row in enumerate(rows)]
    t = Table(data, colWidths=[w * cm for w in widths], repeatRows=1)
    s = [("BACKGROUND", (0, 0), (-1, 0), head), ("VALIGN", (0, 0), (-1, -1), "TOP"),
         ("GRID", (0, 0), (-1, -1), 0.5, LINE), ("LEFTPADDING", (0, 0), (-1, -1), 4.5),
         ("RIGHTPADDING", (0, 0), (-1, -1), 4.5), ("TOPPADDING", (0, 0), (-1, -1), 3.2),
         ("BOTTOMPADDING", (0, 0), (-1, -1), 3.2)]
    s += [("BACKGROUND", (0, i), (-1, i), GREY_L) for i in range(2, len(rows), 2)]
    t.setStyle(TableStyle(s + (extra or [])))
    return t


def img(path, width_cm, max_h_cm=None, caption=None):
    p = ROOT / path
    if not p.exists():
        return Spacer(1, 0)
    from reportlab.lib.utils import ImageReader
    w, h = ImageReader(str(p)).getSize()
    W = width_cm * cm
    H = W * h / w
    if max_h_cm and H > max_h_cm * cm:
        H = max_h_cm * cm
        W = H * w / h
    out = [Image(str(p), width=W, height=H)]
    if caption:
        out.append(P(caption, "small"))
    return KeepTogether(out + [Spacer(1, 4)])


def on_page(c, doc):
    c.saveState()
    w, h = A4
    if doc.page == 1:
        c.setFillColor(NAVY); c.rect(0, h - 11 * cm, w, 11 * cm, fill=1, stroke=0)
        c.setFillColor(ACCENT); c.rect(0, h - 11.2 * cm, w, 0.2 * cm, fill=1, stroke=0)
    else:
        c.setStrokeColor(LINE); c.setLineWidth(0.6)
        c.line(2 * cm, h - 1.45 * cm, w - 2 * cm, h - 1.45 * cm)
        c.setFont(BASE, 7.8); c.setFillColor(GREY)
        c.drawString(2 * cm, h - 1.25 * cm, "Équipe 12 · Lead scoring IA connecté à EspoCRM · Dossier complet")
        c.drawRightString(w - 2 * cm, h - 1.25 * cm, "Webmarketing et CRM · TDIA3 · 2026/2027")
        c.line(2 * cm, 1.5 * cm, w - 2 * cm, 1.5 * cm)
        c.drawString(2 * cm, 1.05 * cm, "Hiba El Ouazi · Nourhane Elhouari")
        c.drawRightString(w - 2 * cm, 1.05 * cm, f"Page {doc.page}")
    c.restoreState()


def arch_drawing():
    d = Drawing(17 * cm, 8.6 * cm)

    def node(x, y, w, h, title, sub, fill, stroke):
        d.add(Rect(x, y, w, h, rx=6, ry=6, fillColor=fill, strokeColor=stroke, strokeWidth=1.2))
        d.add(String(x + w / 2, y + h - 14, title, fontName=BOLD, fontSize=8.6, fillColor=NAVY, textAnchor="middle"))
        for i, s in enumerate(sub):
            d.add(String(x + w / 2, y + h - 26 - i * 10, s, fontName=BASE, fontSize=7.1, fillColor=GREY, textAnchor="middle"))

    def arrow(x1, y1, x2, y2, label=None, dy=4, dash=None):
        d.add(Line(x1, y1, x2, y2, strokeColor=TEAL, strokeWidth=1.3, strokeDashArray=dash))
        a = math.atan2(y2 - y1, x2 - x1)
        p1 = (x2 - 6 * math.cos(a - 0.4), y2 - 6 * math.sin(a - 0.4))
        p2 = (x2 - 6 * math.cos(a + 0.4), y2 - 6 * math.sin(a + 0.4))
        d.add(Polygon([x2, y2, p1[0], p1[1], p2[0], p2[1]], fillColor=TEAL, strokeColor=TEAL))
        if label:
            d.add(String((x1 + x2) / 2, (y1 + y2) / 2 + dy, label, fontName=ITAL, fontSize=6.8,
                         fillColor=ACCENT, textAnchor="middle"))

    bw, g = 92, 38
    X = [0, bw + g, 2 * (bw + g), 3 * (bw + g)]
    node(X[0], 160, bw, 74, "1. Site vitrine", ["formulaire + consentement", "tracking : visites,", "temps, pages, UTM"], GREY_L, LINE)
    node(X[1], 160, bw, 74, "2. API FastAPI", ["validation, anti-robots", "limite de débit", "file d'attente"], TEAL_L, TEAL)
    node(X[2], 160, bw, 74, "3. Modèle LightGBM", ["score 0-100", "TreeSHAP : 3 raisons", "action recommandée"], ROSE_L, ACCENT)
    node(X[3], 160, bw, 74, "Notebook / train.py", ["données Kaggle", "3 modèles + 2 réf.", "export du modèle"], colors.white, LINE)
    node(X[0], 20, bw, 84, "6. Conseiller", ["commence par le", "haut de la liste,", "appelle, met à jour", "le statut"], GREY_L, LINE)
    node(X[1], 20, bw, 84, "5. Tableau de bord", ["KPI, courbe de gains", "segments, ROC", "simulateur de score", "(hors ligne)"], GREY_L, LINE)
    node(X[2], 20, bw, 84, "4. EspoCRM 9.2.7", ["Docker + MariaDB", "19 champs IA", "tâche « < 1 h »", "webhook signé"], AMBER_L, colors.HexColor("#C98A00"))
    node(X[3], 20, bw, 84, "Saisie manuelle", ["salon, téléphone :", "le commercial crée", "le lead dans le CRM"], colors.white, LINE)
    arrow(X[0] + bw, 197, X[1], 197, "POST /api/leads")
    arrow(X[1] + bw, 205, X[2], 205, "variables")
    arrow(X[2], 189, X[1] + bw, 189, "score", dy=-10)
    arrow(X[3], 197, X[2] + bw, 197, "modèle")
    arrow(X[1] + bw / 2, 160, X[2] + 18, 104, "REST + clé API", dy=6)
    arrow(X[2] + bw - 18, 104, X[1] + bw - 8, 160, "webhook HMAC", dy=-14, dash=[3, 2])
    arrow(X[3], 62, X[2] + bw, 62)
    arrow(X[2], 62, X[1] + bw, 62)
    arrow(X[1], 62, X[0] + bw, 62)
    return d


S = []

# ======================================================================== COUVERTURE
cov_k = ParagraphStyle("ck", fontName=BOLD, fontSize=9.5, leading=12, textColor=colors.HexColor("#F2A07B"))
cov_t = ParagraphStyle("ct", fontName=BOLD, fontSize=29, leading=34, textColor=colors.white)
cov_s = ParagraphStyle("cs", fontName=BASE, fontSize=12.5, leading=17, textColor=colors.HexColor("#C4CCDD"))
S += [Spacer(1, 0.2 * cm), Paragraph("MODULE WEBMARKETING ET CRM · TDIA3 · SEMESTRE 5 · 2026/2027 · ÉQUIPE 12", cov_k),
      Spacer(1, 0.5 * cm), Paragraph("Lead scoring prédictif par IA, connecté à EspoCRM", cov_t), Spacer(1, 0.35 * cm),
      Paragraph("Dossier complet du projet, de A à Z : contexte, consignes, données, modèle, CRM, API, site, "
                "tests, présentation, répartition du travail, état actuel et tâches restantes", cov_s),
      Spacer(1, 3.0 * cm)]
S.append(table([
    ["", ""],
    ["Binôme", "Hiba El Ouazi · Nourhane Elhouari"],
    ["Encadrante", "Pr Sara Ouald Chaib"],
    ["Dépôt GitHub", "github.com/Hiba-elouazi/CRM"],
    ["Branche principale", "main : contient tout le travail (améliorations du 3 novembre fusionnées le 18 novembre 2026)"],
    ["État au 18 novembre 2026", "Prototype complet et testé de bout en bout. Restent : test sur le PC de présentation, vidéo de secours, répétitions, envoi des supports (section 23)."],
], [4.2, 12.8], extra=[("BACKGROUND", (0, 0), (-1, 0), colors.white), ("LINEBELOW", (0, 0), (-1, 0), 0, colors.white)]))
S.append(Spacer(1, 0.5 * cm))
S.append(P("Ce document est généré automatiquement à partir du dépôt (script <font face='%s'>docs/build_dossier.py</font>) : "
           "tous les chiffres viennent de <font face='%s'>models/metrics.json</font>, produit par l'entraînement du modèle." % (MONO, MONO), "small"))
S.append(PageBreak())

# ======================================================================== SOMMAIRE + RÉSUMÉ
S.append(H1("Sommaire"))
toc = ["1. Résumé en une page", "2. Le contexte et les consignes de la professeure", "3. Chronologie du projet",
       "4. Le sujet : problème, objectifs, lien avec le cours", "5. Les données", "6. Le piège de la fuite de données",
       "7. Le modèle de scoring", "8. Les résultats chiffrés", "9. L'architecture technique", "10. EspoCRM : installation et configuration",
       "11. L'API de scoring (FastAPI)", "12. Le site vitrine et la vue commerciale", "13. Le tableau de bord et le notebook",
       "14. Tests et qualité", "15. Problèmes rencontrés et corrigés", "16. La présentation (16 diapositives, 12 minutes)",
       "17. Le scénario de démonstration", "18. Lancer le projet et dépannage", "19. Structure du dépôt, fichier par fichier",
       "20. Qui a fait quoi, et ce que chacune doit maîtriser", "21. Questions probables du jury et réponses",
       "22. Limites et recommandations", "23. Tâches restantes (checklist)", "24. Glossaire"]
half = (len(toc) + 1) // 2
S.append(Table([[P("<br/>".join(toc[:half]), "toc"), P("<br/>".join(toc[half:]), "toc")]], colWidths=[8.5 * cm, 8.5 * cm]))

S.append(H1("1. Résumé en une page"))
S.append(box([P(
    "<b>Le problème.</b> Une école de formation privée reçoit des centaines de demandes (Google Ads, SEO, réseaux sociaux, "
    "recommandations, chat). Ses conseillers les rappellent dans l'ordre d'arrivée : seuls "
    f"<b>{fr(DS['base_conversion_rate'])} %</b> des prospects s'inscrivent, et les plus motivés attendent pendant qu'on appelle des curieux."),
    P("<b>Notre solution.</b> Dès qu'un prospect remplit le formulaire du site, une API calcule avec un modèle d'IA (LightGBM) "
      "un <b>score de 0 à 100</b>, un <b>segment</b> (Chaud, Tiède, Froid), les <b>3 raisons</b> du score (TreeSHAP) et "
      "l'<b>action recommandée</b>, puis crée la fiche dans <b>EspoCRM</b> par son API REST, avec une tâche « Appeler dans l'heure » "
      "pour les leads chauds. Un lead saisi à la main dans le CRM est scoré automatiquement par un webhook signé."),
    P(f"<b>Les résultats</b> (2 310 leads jamais vus par le modèle) : AUC <b>{fr(PM['test_auc'], 3)}</b> (objectif 0,85) ; "
      f"les leads « Chaud » s'inscrivent à <b>{fr(PM['hot_conv_rate'])} %</b> (× {fr(PM['hot_lift'])} la moyenne) ; "
      f"<b>+{fr(CS['gain_pct'], 0)} %</b> d'inscriptions avec le même nombre d'appels ; en appelant 30 % des leads, on capte "
      f"<b>{fr(PM['top30_share_conversions'])} %</b> des inscrits."),
    P(f"<b>Le point fort.</b> Nous avons détecté et évité <b>deux fuites de données</b> : Tags et Lead Quality (AUC trompeuse de "
      f"{fr(LEAK1['auc_with_leakage'], 3)}) et Last Activity (AUC trompeuse de {fr(LEAK2['auc_with_last_activity'], 3)}). "
      "Notre chiffre est honnête : il n'utilise que ce que l'on sait avant d'appeler."),
    P("<b>La qualité.</b> Site vitrine avec tracking et consentement (loi 09-08), API sécurisée (anti-robots, limite de débit, "
      "pas d'écrasement de fiche, file d'attente si le CRM est en panne), 18 tests automatiques, démo testée de bout en bout avec Docker."),
]))
S.append(Spacer(1, 6))
S.append(table([
    ["Élément", "État au 18/11/2026"],
    ["Modèle, notebook, résultats", "Terminé, régénéré sans fuite"],
    ["EspoCRM + API + webhook + site", "Terminé, testé de bout en bout (Docker, EspoCRM 9.2.7)"],
    ["Tests automatiques", "18 tests, tous verts en local ; GitHub Actions ne démarre pas (réglage du compte)"],
    ["Diapositives, notes, fiche d'une page, guide de démo", "Terminés, à jour"],
    ["Fusion dans main", "Faite le 18/11/2026 : main contient tout le travail"],
    ["Test sur le PC, vidéo de secours, répétitions, envoi", "<b>À faire</b> (voir section 23)"],
], [6.5, 10.5]))

# ======================================================================== 2. CONTEXTE
S.append(H1("2. Le contexte et les consignes de la professeure"))
S.append(P("Le module Webmarketing et CRM (TDIA3, semestre 5, Pr Sara Ouald Chaib) demande à chaque équipe un <b>projet pratique</b> : "
           "un prototype fonctionnel, sur des données réelles ou publiques, avec une démonstration en direct, sur un cas d'usage du "
           "web marketing et du CRM qui mobilise l'IA et la transformation digitale."))
S.append(table([
    ["Consigne", "Ce que nous avons fait"],
    ["Prototype fonctionnel", "Chaîne complète qui tourne : site, API, modèle, EspoCRM, webhook, tableau de bord"],
    ["Données réelles ou publiques", "Jeu public X Education (Kaggle), 9 240 leads réels anonymisés"],
    ["Démonstration en direct", "Scénario de 4 minutes + vidéo de secours (docs/GUIDE_DEMO.md)"],
    ["IA et transformation digitale", "Modèle LightGBM, explications TreeSHAP ; passage d'un suivi au hasard à un processus outillé et mesuré"],
    ["CRM gratuit, limites vérifiées", "EspoCRM, l'outil recommandé pour l'équipe 12 (« API REST simple, test rapide avec Docker »). Offre vérifiée le 2/11/2026 : auto-hébergé gratuit et illimité, cloud dès 15 $/utilisateur/mois"],
    ["Comparer deux CRM (bonus)", "Comparaison argumentée EspoCRM / Odoo dans la diapo 7 ; une comparaison pratique reste une piste (section 23)"],
    ["Fil unique : problème, solution, preuves", "Diapositives construites ainsi, avec des KPI chiffrés et une lecture critique"],
], [5, 12]))
S.append(H2("Format de passage et supports"))
S.extend(B([
    "<b>20 minutes par équipe</b> : 12 minutes de présentation et démonstration, puis 5 minutes de questions.",
    "Déroulé imposé : 1. sujet (2 min) · 2. méthode et outils (3 min) · 3. démonstration (4 min) · 4. résultats (2 min) · "
    "5. limites et 3 recommandations pour une entreprise marocaine (1 min).",
    "<b>Supports à envoyer avant la séance</b> : diapositives, code ou notebook (lien GitHub), fichiers de données ou export, "
    "et une fiche d'une page (objectif, outils, résultats, liens).",
    "<b>Chaque membre doit pouvoir répondre aux questions sur toute la réalisation.</b>",
    "Une évaluation a lieu après chaque séance sur le contenu des quatre équipes du jour : il faut assister aux séances.",
    "Quatre équipes passent chaque jeudi, du 29 octobre au 19 novembre 2026. Si l'ordre suit les numéros, l'équipe 12 passe "
    "le 12 novembre ; sinon, la dernière séance est le <b>jeudi 19 novembre</b>. Si votre passage n'a pas encore eu lieu, "
    "les supports doivent partir aujourd'hui.",
]))

# ======================================================================== 3. CHRONOLOGIE
S.append(H1("3. Chronologie du projet"))
S.append(table([
    ["Date", "Étape", "Qui"],
    ["2 nov., soir", "Lecture des consignes et de la liste des équipes ; dossier de cadrage PDF (sujet, architecture, répartition, planning) envoyé à Hiba", "Nourhane (avec Claude)"],
    ["2 nov., 21:56", "Premier commit : lead scoring IA connecté à EspoCRM (modèle, API, scripts EspoCRM, notebook, landing de démo)", "Hiba (avec Claude)"],
    ["2 nov., 23:12-23:19", "Notebook précisé sur la fuite ; plus aucun mot de passe dans le dépôt ; 16 diapositives, notes de l'orateur, tableau de bord hors ligne", "Hiba (avec Claude)"],
    ["2 nov., nuit", "Revue complète du dépôt : réentraînement (chiffres reproduits à l'identique), test de l'API, liste des failles et améliorations", "Nourhane (avec Claude)"],
    ["3 nov., 00:03", "Exclusion de la fuite « Last Activity », réentraînement, notebook et tableau de bord régénérés", "Nourhane (avec Claude)"],
    ["3 nov., 00:40", "API sécurisée, site vitrine, webhook signé, 18 tests, démo Docker testée, 2 bugs Docker corrigés", "Nourhane (avec Claude)"],
    ["3 nov., 00:56", "Diapositives, README, fiche d'une page, guide de démo mis à jour ; file des webhooks accélérée", "Nourhane (avec Claude)"],
    ["18 nov.", "Ce dossier complet ; fusion des améliorations dans main par une pull request", "Nourhane (avec Claude)"],
], [2.6, 10.6, 3.8]))
S.append(P("Les deux membres ont travaillé avec un assistant IA (Claude). C'est un outil légitime, mais il rend encore plus "
           "important de comprendre chaque ligne : la professeure peut interroger n'importe qui sur n'importe quelle partie.", "small"))

# ======================================================================== 4. SUJET
S.append(H1("4. Le sujet : problème, objectifs, lien avec le cours"))
S.append(H2("4.1 Le problème marketing et CRM"))
S.append(P("Le parcours classique d'un prospect : une annonce ou une recherche Google, une visite sur le site, un formulaire, "
           "puis l'appel d'un conseiller. Les conseillers ont une capacité d'appel limitée et rappellent les demandes dans l'ordre "
           "d'arrivée. Résultat : beaucoup de temps passé sur des curieux, et des prospects motivés rappelés trop tard, qui partent "
           "chez un concurrent. Les écoles privées et centres de formation marocains, qui financent leur acquisition sur Google Ads "
           "et Meta Ads, vivent exactement cette situation."))
S.append(P("<b>Question centrale :</b> avec la même équipe commerciale, qui faut-il rappeler en premier pour obtenir le plus "
           "d'inscriptions, et quels canaux d'acquisition rapportent vraiment ?"))
S.append(H2("4.2 Pourquoi c'est actuel"))
S.extend(B([
    "Le coût d'un lead publicitaire augmente : la qualification devient le principal levier de rentabilité.",
    "Le scoring prédictif est intégré aux grands CRM (HubSpot, Salesforce Einstein, Zoho Zia), souvent dans les offres payantes : "
    "nous montrons qu'une PME peut l'obtenir gratuitement avec un CRM open source.",
    "La stratégie « Maroc Digital 2030 » pousse la transformation digitale des entreprises.",
]))
S.append(H2("4.3 Objectifs mesurables et résultats"))
S.append(table([
    ["Objectif", "Indicateur", "Cible", "Obtenu"],
    ["Classer les leads", "AUC sur des leads jamais vus, sans fuite", "≥ 0,85", f"<b>{fr(PM['test_auc'], 3)}</b>"],
    ["Prioriser l'effort", "Conversion des 30 % de leads appelés en premier", "× 2 par rapport à 38,5 %",
     f"<b>{fr(PM['top30_conv_rate'])} %</b> (× {fr(PM['lift_top30'])})"],
    ["Agir dans le CRM", "Score, segment, raisons, action et tâche dans EspoCRM", "temps réel",
     "<b>moins d'1 s</b> (formulaire), ≈ 40 s (webhook)"],
    ["Gain métier", "Inscriptions par jour à capacité égale", "—",
     f"<b>{fr(CS['conversions_per_day_fifo'])} → {fr(CS['conversions_per_day_model'])}</b> (+{fr(CS['gain_pct'], 0)} %)"],
], [3.2, 6.4, 3.2, 4.2]))
S.append(H2("4.4 Lien avec le cours"))
S.append(table([
    ["Notion du cours", "Où elle apparaît"],
    ["Parcours client (tunnel)", "Acquisition (annonce, UTM) → visite (tracking) → formulaire → qualification (score) → conversion (inscription)"],
    ["SEO et SEA", "Site optimisé (balises, schema.org, mobile) ; la source d'acquisition (Google Ads, recherche naturelle...) est une variable du score"],
    ["CRM", "Pipeline des prospects dans EspoCRM : champs, tri, filtres, tâches, notes, webhooks, utilisateur API"],
    ["IA et data", "Modèle de classification, validation croisée, explicabilité, calibration, lecture critique"],
    ["Droit et éthique", "Loi 09-08, CNDP, consentement explicite, humain dans la décision"],
], [4.2, 12.8]))

# ======================================================================== 5. DONNÉES
S.append(H1("5. Les données"))
S.append(table([
    ["Élément", "Détail"],
    ["Jeu de données", "X Education Lead Scoring, diffusé sur Kaggle (copie : dépôt saptarshim7/Lead_Scoring_Case_Study)"],
    ["Fichier", "data/raw/Leads.csv (2,3 Mo), dans le dépôt"],
    ["Contenu", "9 240 leads réels anonymisés d'une école de formation en ligne, 37 colonnes"],
    ["Cible", f"Converted (1 = inscrit), {fr(DS['base_conversion_rate'])} % de positifs"],
    ["Découpage", f"Stratifié, 75 % entraînement ({DS['n_train']} leads) / 25 % test ({DS['n_test']} leads), graine 42 ; validation croisée à 5 plis sur l'entraînement"],
    ["Noms dans le CRM", "Pseudonymes marocains générés de façon déterministe (le jeu est anonyme), e-mails en @example.com (domaine réservé)"],
], [3.6, 13.4]))
S.append(H2("5.1 Exploration : ce que disent les données"))
S.append(table([
    ["Variable", "Valeur", "Leads", "Conversion"],
    ["Origine", "Landing Page Submission", "4 886", "36,2 %"], ["Origine", "API", "3 580", "31,1 %"],
    ["Origine", "Lead Add Form (formulaire publicitaire)", "718", "92,5 %"],
    ["Source", "Google", "2 868", "40,0 %"], ["Source", "Direct Traffic", "2 543", "32,2 %"],
    ["Source", "Olark Chat", "1 755", "25,5 %"], ["Source", "Reference (recommandation)", "534", "91,8 %"],
    ["Situation", "Unemployed", "5 600", "43,6 %"], ["Situation", "Non renseignée", "2 690", "13,8 %"],
    ["Situation", "Working Professional", "706", "91,6 %"],
], [2.8, 8.2, 2.6, 3.4]))
S.extend(B([
    "Beaucoup de champs restent sur « Select », la valeur par défaut du formulaire : nous les traitons comme « Non renseigné ». "
    "Ne pas répondre est un signal (13,8 % de conversion quand la situation n'est pas renseignée).",
    "Colonnes très incomplètes : « How did you hear about X Education » (78,5 % manquant), Lead Profile (74,2 %), Lead Quality (51,6 %).",
    "Le temps passé sur le site, la situation professionnelle et l'origine du lead sont les signaux les plus forts.",
]))
S.append(H2("5.2 Les 10 variables retenues"))
S.append(table([
    ["Famille", "Variable du modèle", "Construction"],
    ["Comportement web", "visits, time_on_site_min, pages_per_visit", "TotalVisits (plafonné à 30), temps total / 60, pages par visite (plafonné à 15)"],
    ["Consentements", "do_not_email, free_copy_requested, country_known", "Indicateurs 0/1"],
    ["Acquisition", "lead_origin, lead_source", "Catégories regroupées (Facebook et YouTube → Social Media ; rares → Other)"],
    ["Profil", "occupation, specialization", "Situation ; 18 spécialisations regroupées en Finance, Management, Marketing & Digital, Tech & Ops"],
], [3, 5.6, 8.4]))
S.append(P("Prétraitement (src/train.py) : log(1+x) puis standardisation pour les nombres, passage direct pour les 0/1, "
           "encodage one-hot pour les catégories (catégories de moins de 10 leads regroupées, catégorie inconnue ignorée sans erreur)."))

# ======================================================================== 6. FUITE
S.append(H1("6. Le piège de la fuite de données"))
S.append(P("Une <b>fuite de données</b> (data leakage), c'est quand le modèle apprend avec une information qui n'existe pas encore "
           "au moment où on veut l'utiliser. Le score paraît excellent en test, mais il s'effondre en production. "
           "La question à poser pour chaque colonne : <b>la connaît-on au moment de décider qui appeler ?</b>"))
S.append(table([
    ["Niveau", "Colonnes", "Pourquoi c'est une fuite", "AUC si on les garde"],
    ["1. Flagrante", "Tags, Lead Quality (et Lead Profile, Asymmetrique*, Last Notable Activity)",
     "Remplies par le commercial après l'appel. Exemple : « Closed by Horizzon » = 99 % de conversion, « Ringing » = 3 %.",
     f"<b>{fr(LEAK1['auc_with_leakage'], 3)}</b> (exactitude {fr(100 * LEAK1['accuracy_with_leakage'])} %)"],
    ["2. Subtile", "Last Activity",
     "C'est la dernière activité à la date d'export, souvent une action du commercial : « SMS Sent » (62,9 % de conversion, "
     "2 745 leads), « Had a Phone Conversation » (73,3 %), « Unreachable ».",
     f"<b>{fr(LEAK2['auc_with_last_activity'], 3)}</b>"],
    ["Notre modèle", "Les 10 variables connues avant l'appel", "Aucune information postérieure à la demande", f"<b>{fr(PM['test_auc'], 3)}</b>"],
], [2.4, 4.2, 7, 3.4]))
S.append(Spacer(1, 4))
S.append(box([P("<b>Comment la deuxième fuite a été trouvée.</b> Hiba avait déjà exclu « Last Notable Activity », mais pas "
                "« Last Activity », qui est du même type. Pendant la revue, le lead de démonstration à 99/100 avait parmi ses trois "
                "raisons « Dernière activité : SMS reçu », c'est-à-dire un SMS envoyé par l'école. En mesurant, nous avons vu que "
                "cette variable gonflait l'AUC de 0,861 à 0,888. Nous l'avons exclue : elle reste affichée dans le CRM à titre "
                "d'information, mais n'entre plus dans le score. Un test automatique vérifie qu'elle ne revient pas.")],
           bg=AMBER_L, border=colors.HexColor("#C98A00")))
S.append(img("reports/figures/model_comparison.png", 13, 7.5, "Figure : AUC des références, des modèles et des deux modèles qui trichent (hachurés)."))

# ======================================================================== 7. MODÈLE
S.append(H1("7. Le modèle de scoring"))
S.append(H2("7.1 Méthodes comparées"))
S.append(table([
    ["Méthode", "Rôle", "Réglages"],
    ["Ordre d'arrivée", "Référence : ce que fait l'école aujourd'hui (équivaut au hasard)", "AUC 0,5 par définition"],
    ["Règle simple", "Référence métier : trier par temps passé sur le site", "Aucun apprentissage"],
    ["Régression logistique", "Modèle simple et interprétable ; sert aussi au simulateur du tableau de bord", "max_iter 3000, C = 1"],
    ["Random Forest", "Modèle non linéaire robuste", "400 arbres, min 5 leads par feuille"],
    ["LightGBM (retenu)", "Boosting de gradient, rapide, explicable par TreeSHAP",
     "350 arbres, taux 0,03, 31 feuilles, min 30 leads, sous-échantillonnage 0,8, contrainte monotone sur le temps passé"],
], [3.4, 7.4, 6.2]))
S.append(H2("7.2 Pourquoi LightGBM"))
S.extend(B([
    f"Meilleure AUC en validation croisée ({fr(COMP['LightGBM']['cv_auc_mean'], 3)} ± {fr(COMP['LightGBM']['cv_auc_std'], 3)}, le plus faible écart-type) "
    f"et égalité avec la Random Forest en test ({fr(COMP['LightGBM']['test_auc'], 3)} contre {fr(COMP['Random Forest']['test_auc'], 3)}).",
    "<b>Contrainte monotone</b> : plus de temps passé sur le site ne peut jamais faire baisser le score. Sans elle, le score "
    "faisait des sauts incohérents quand on augmentait le temps, ce qu'un commercial ne comprendrait pas.",
    "<b>TreeSHAP</b> : LightGBM calcule les contributions exactes de chaque variable (pred_contrib) ; nous les regroupons par "
    "variable d'origine et affichons les 3 plus fortes, traduites en phrases (« Temps passé sur le site : 27 min »).",
    "Rapide : le scoring d'un lead prend quelques millisecondes.",
]))
S.append(H2("7.3 Du score à l'action"))
S.append(table([
    ["Segment", "Score", "Part des leads", "Conversion réelle", "Part des inscriptions", "Action (SLA)"],
] + [[b, s, f"{fr(BANDS[b]['share_leads'])} %", f"<b>{fr(BANDS[b]['conv_rate'])} %</b>", f"{fr(BANDS[b]['share_conversions'])} %", BANDS[b]["sla"]]
     for b, s in [("Chaud", "≥ 70"), ("Tiède", "40 à 69"), ("Froid", "< 40")]],
    [1.8, 1.6, 2.3, 2.6, 2.7, 6]))
S.append(P("L'action recommandée est personnalisée par des règles métier (src/scoring.py) : un lead chaud en poste se voit proposer "
           "le format soir et week-end et une prise en charge employeur ; un lead qui refuse les e-mails est contacté par téléphone ou "
           "WhatsApp ; un lead tiède peu engagé reçoit un témoignage et une invitation à un webinaire ; un lead froid entre dans une "
           "séquence de nurturing et sera re-scoré à sa prochaine visite."))
S.append(H2("7.4 Ce qui fait le score (importance globale TreeSHAP)"))
S.append(table([["Rang", "Variable", "Contribution moyenne |SHAP|"]] +
               [[str(i + 1), g["label"], fr(g["importance"], 3)] for i, g in enumerate(M["global_importance"])],
               [1.4, 9, 6.6]))

# ======================================================================== 8. RÉSULTATS
S.append(H1("8. Les résultats chiffrés"))
S.append(H2("8.1 Comparaison complète (2 310 leads de test)"))
rows = [["Méthode", "AUC CV", "AUC test", "Exactitude", "Précision", "Rappel", "F1", "Brier"]]
for c in M["model_comparison"]:
    if c["cv_auc_mean"] is None:
        rows.append([c["model"], "—", fr(c["test_auc"], 3), "—", "—", "—", "—", "—"])
    else:
        rows.append([("<b>%s</b>" % c["model"]) if c["model"] == "LightGBM" else c["model"], fr(c["cv_auc_mean"], 3),
                     fr(c["test_auc"], 3), fr(100 * c["accuracy"]) + " %", fr(100 * c["precision"]) + " %",
                     fr(100 * c["recall"]) + " %", fr(c["f1"], 3), fr(c["brier"], 3)])
rows.append(["Avec Last Activity (fuite 2)", "—", fr(LEAK2["auc_with_last_activity"], 3), "—", "—", "—", "—", "—"])
rows.append(["Avec Tags + Lead Quality (fuite 1)", "—", fr(LEAK1["auc_with_leakage"], 3), fr(100 * LEAK1["accuracy_with_leakage"]) + " %", "—", "—", "—", "—"])
S.append(table(rows, [4.9, 1.5, 1.6, 1.9, 1.9, 1.7, 1.5, 2]))
S.append(P("Exactitude, précision, rappel et F1 sont mesurés au seuil de 50 %. Le score de Brier mesure la qualité des "
           "probabilités (plus il est bas, mieux c'est).", "small"))
S.append(H2("8.2 Courbe de gains : appeler les bons leads d'abord"))
S.append(table([["% des leads appelés (par score)", "% des inscrits captés", "Conversion des leads appelés"]] +
               [[f"{g['pct_leads']} %", f"{fr(g['pct_conversions'])} %", f"{fr(g['conv_rate_contacted'])} %"] for g in M["gains"]],
               [6, 5.5, 5.5]))
S.append(img("reports/figures/gains_curve.png", 11, 7, "Figure : courbe de gains cumulés (en bleu) contre l'ordre d'arrivée (pointillés)."))
S.append(H2("8.3 Scénario métier"))
S.append(P(f"Hypothèse : {CS['daily_leads']} nouveaux leads par jour, 2 commerciaux × 25 appels = {CS['daily_calls']} appels par jour. "
           f"Dans l'ordre d'arrivée : <b>{fr(CS['conversions_per_day_fifo'])}</b> inscriptions par jour. En appelant les 50 meilleurs "
           f"scores : <b>{fr(CS['conversions_per_day_model'])}</b>, soit <b>+{fr(CS['gain_pct'], 0)} %</b> avec exactement le même effort. "
           "Lecture critique : c'est une simulation sur le jeu de test ; le gain réel dépend aussi de la rapidité de rappel et doit "
           "être confirmé par un test A/B (la moitié des commerciaux avec le score, l'autre sans)."))
S.append(img("reports/figures/bands_conversion.png", 11, 6.5, "Figure : conversion réelle par segment."))

# ======================================================================== 9. ARCHITECTURE
S.append(H1("9. L'architecture technique"))
S.append(arch_drawing())
S.append(P("Figure : les composants et les flux. Tout est gratuit, open source et tourne en local.", "small"))
S.append(H2("Les trois chemins d'un lead"))
S.extend(B([
    "<b>Temps réel (formulaire)</b> : le site envoie la demande à POST /api/leads ; l'API valide, calcule le score et les raisons, "
    "crée (ou met à jour) le lead dans EspoCRM avec ses champs IA, ses UTM et la date du consentement, ajoute une note dans le flux, "
    "et crée une tâche « Appeler dans l'heure » si le lead est chaud. Moins d'une seconde.",
    "<b>Webhook (saisie manuelle)</b> : quand un commercial crée un lead à la main (salon, téléphone), EspoCRM envoie un webhook "
    "Lead.create signé ; l'API vérifie le jeton et la signature, lit la fiche, la score, l'attribue au conseiller et crée la tâche. "
    "Environ 40 secondes (le démon d'EspoCRM traite la file chaque minute).",
    "<b>Lot</b> : python src/push_leads.py import crée des leads du jeu de test ; rescore relit tous les leads du CRM et met leurs "
    "scores à jour (utile après un réentraînement).",
]))
S.append(table([
    ["Brique", "Technologie", "Rôle"],
    ["CRM", "EspoCRM 9.2.7 (Docker) + MariaDB 11.4 + démon", "Fiches prospects, champs IA, tâches, notes, webhooks"],
    ["API", "Python, FastAPI, Uvicorn, Pydantic", "Scoring temps réel, écriture dans le CRM, webhook, file d'attente"],
    ["Modèle", "pandas, scikit-learn, LightGBM, joblib", "Préparation, entraînement, explications"],
    ["Site", "HTML, CSS, JavaScript sans framework", "Vitrine, formulaire, tracking, vue commerciale"],
    ["Tableau de bord", "HTML + d3 embarqué (un seul fichier)", "KPI, courbes, simulateur, hors ligne"],
    ["Qualité", "pytest, GitHub Actions", "18 tests, vérification du docker-compose"],
], [3, 6.4, 7.6]))

# ======================================================================== 10. ESPOCRM
S.append(H1("10. EspoCRM : installation et configuration"))
S.append(H2("10.1 Pourquoi EspoCRM"))
S.append(P("C'est l'outil recommandé par le module pour l'équipe 12. Il est gratuit et open source (AGPLv3) en auto-hébergement, "
           "sans limite d'utilisateurs ; son API REST est simple (un utilisateur de type « API » avec une clé dans l'en-tête X-Api-Key) ; "
           "les champs personnalisés et les mises en page se modifient par l'API ; les webhooks sont natifs et signés ; l'interface "
           "existe en français. Limites : les rapports avancés sont dans l'extension payante « Advanced Pack » (d'où notre tableau de "
           "bord séparé), et l'offre cloud commence à 15 $ par utilisateur et par mois (3 utilisateurs minimum). Odoo est plus complet "
           "(ERP), mais plus lourd pour brancher un modèle externe."))
S.append(H2("10.2 Les services Docker (docker-compose.yml)"))
S.append(table([
    ["Service", "Image", "Rôle"],
    ["espocrm-db", "mariadb:11.4", "Base de données, avec contrôle de santé"],
    ["espocrm", "espocrm/espocrm:9.2.7-apache", "Application sur http://localhost:8080 ; langue française, fuseau Africa/Casablanca"],
    ["espocrm-daemon", "espocrm/espocrm:9.2.7-apache", "Tâches planifiées, dont l'envoi des webhooks"],
    ["scoring-api", "construite par le Dockerfile (python:3.13-slim)", "API et site sur http://localhost:8000"],
], [3, 5.4, 8.6]))
S.append(P("Aucun mot de passe n'est écrit dans le fichier : ils sont lus dans .env, qui n'est jamais commité (.env.example sert de modèle). "
           "La version d'EspoCRM est fixée : « latest » passerait à la version 10, non testée."))
S.append(H2("10.3 Ce que fait src/setup_espocrm.py (idempotent)"))
S.extend(B([
    "Crée <b>19 champs personnalisés</b> sur le Lead (voir tableau).",
    "Ajoute un panneau « Scoring IA » en tête de la fiche, met le score dans la vue liste et dans les filtres, trie la liste par score décroissant.",
    "Crée un rôle « Lead scoring API » (lecture et écriture des prospects, tâches et notes, <b>sans suppression</b>) et l'utilisateur "
    "API « lead-scoring-bot », puis écrit sa clé dans .env.",
    "Avec --webhook-url : crée le webhook Lead.create (URL avec jeton secret), récupère sa clé de signature (WEBHOOK_SECRET), "
    "supprime les anciens webhooks vers la même route et fait traiter la file des webhooks chaque minute.",
]))
S.append(table([
    ["Champ EspoCRM", "Type", "Contenu"],
    ["cScoreIa, cSegmentIa", "entier, liste", "Score 0-100 ; Chaud, Tiède ou Froid (couleurs)"],
    ["cRaisonsScore, cActionRecommandee", "texte", "Les 3 raisons (↑ / ↓) ; l'action personnalisée"],
    ["cDateScore", "date et heure", "Date du dernier scoring"],
    ["cTempsSite, cVisites, cPagesParVisite", "nombres", "Comportement web mesuré"],
    ["cOrigineLead, cSourceAcquisition", "texte", "Origine et source, en français"],
    ["cDerniereActivite", "texte", "Affichée pour information, ignorée par le modèle"],
    ["cSituationPro, cSpecialisation", "texte", "Profil"],
    ["cRefusEmail, cGuideTelecharge", "booléens", "Consentements"],
    ["cUtmSource, cUtmMedium, cUtmCampaign", "texte", "Campagne d'acquisition (attribution)"],
    ["cConsentementDate", "date et heure", "Preuve du consentement (loi 09-08)"],
], [5.8, 2.8, 8.4]))
S.append(img("docs/screenshots/espocrm_lead_detail.png", 15.5, 9.5, "Capture : fiche d'un lead créé depuis le site, avec le panneau Scoring IA, les UTM, la date du consentement et la tâche."))
S.append(img("docs/screenshots/espocrm_lead_list.png", 15.5, 9.5, "Capture : liste des prospects triée par score IA décroissant."))

# ======================================================================== 11. API
S.append(H1("11. L'API de scoring (FastAPI, api/app.py)"))
S.append(table([
    ["Route", "Rôle"],
    ["GET /", "Site vitrine (page d'accueil et formulaire)"],
    ["GET /programme", "Page programme (sert aussi au comptage des pages vues)"],
    ["POST /api/score", "Score seul, sans écrire dans le CRM (60 demandes/min par adresse IP)"],
    ["POST /api/leads", "Score + création ou mise à jour dans EspoCRM + tâche si Chaud (10 demandes/min par IP)"],
    ["POST /webhooks/espocrm/lead", "Webhook EspoCRM : jeton + signature HMAC-SHA256 obligatoires"],
    ["GET /health", "État : modèle, AUC, mode démo, leads en attente, connexion EspoCRM"],
    ["GET /api/queue/flush?token=…", "Relance manuelle de la file d'attente (protégée par le jeton)"],
    ["GET /docs", "Documentation Swagger générée automatiquement"],
], [5.2, 11.8]))
S.append(H2("11.1 Sécurité et robustesse"))
S.append(table([
    ["Risque", "Protection mise en place"],
    ["Consentement non valable", "Case non cochée par défaut, refus (422) côté serveur sans consentement, date stockée dans le CRM"],
    ["Robots, spam", "Champ piège invisible (website) : rempli = robot, on répond « ok » sans rien enregistrer ; limite de débit par IP"],
    ["Données invalides", "Validation Pydantic : e-mail, téléphone (8 à 20 caractères), noms sans balises ni liens, sources et origines dans une liste fermée"],
    ["Écrasement d'une fiche", "Si l'e-mail existe déjà, seuls le score et le comportement sont mis à jour ; une note trace la nouvelle demande"],
    ["Doublons", "Pas de nouvelle tâche « appeler » si une tâche ouverte existe déjà pour ce lead"],
    ["Webhook falsifié", "Jeton secret (comparaison à temps constant) + signature X-Signature : base64(id du webhook + « : » + HMAC-SHA256(corps, clé)) ; jeton masqué dans les journaux"],
    ["EspoCRM en panne", "Le lead est écrit dans data/queue/pending_leads.jsonl et renvoyé automatiquement toutes les 60 s"],
    ["Fuite d'informations", "Erreurs détaillées journalisées côté serveur, jamais renvoyées au visiteur"],
    ["Visiteur qui voit son score", "Score renvoyé seulement si DEMO_MODE=1 (démo) ; mettre 0 en production"],
    ["Secrets", "Clés et mots de passe uniquement dans .env (ignoré par git) ; utilisateur API sans droit de suppression"],
], [3.6, 13.4]))
S.append(H2("11.2 Exemple de réponse (mode démo)"))
S.append(code('''POST /api/leads   (Omar Alaoui, en poste, 27 min sur le site, recommandation)
{"status": "ok", "crm_action": "créé", "task_created": true,
 "crm_url": "http://localhost:8080/#Lead/view/…", "score": 99, "band": "Chaud",
 "sla": "Appeler dans l'heure",
 "reasons": [{"text": "Situation professionnelle : Professionnel en poste", "direction": "+"},
             {"text": "Temps passé sur le site : 27 min", "direction": "+"},
             {"text": "Spécialisation visée : Marketing & digital", "direction": "+"}],
 "next_best_action": "Appeler dans l'heure par téléphone puis e-mail récapitulatif : proposer
                      le format week-end/soir et une prise en charge employeur."}'''))

# ======================================================================== 12. SITE
S.append(H1("12. Le site vitrine et la vue commerciale"))
S.append(P("Le site présente une école fictive, <b>Horizon Digital Academy</b> (Executive Master Data et Marketing digital, "
           "soir et week-end, Casablanca et Tanger). La marque, les témoignages et les chiffres sont présentés comme fictifs sur le site."))
S.extend(B([
    "<b>Deux pages</b> : accueil (formulaire au-dessus de la ligne de flottaison, programme, avantages, témoignages, FAQ, appel à "
    "l'action) et page programme (12 modules).",
    "<b>SEO</b> : titre et description, balises Open Graph, données structurées schema.org (EducationalOrganization, Course, FAQPage), "
    "structure de titres, site responsive (testé à 390 px de large, sans défilement horizontal), polices locales.",
    "<b>Tracking</b> (api/static/tracking.js) : visites (nouvelle visite après 30 min d'inactivité), temps passé (seulement quand "
    "l'onglet est visible), pages vues par visite, paramètres UTM et site référent. Stocké uniquement dans le navigateur, envoyé "
    "avec le formulaire. La source d'acquisition est pré-remplie à partir de l'UTM (instagram → Réseaux sociaux).",
    "<b>Consentement</b> : case non cochée, texte clair sur le score d'intérêt, section « Que faites-vous de mes données ? » (loi 09-08).",
    "<b>Vue commerciale (?demo=1)</b> : un panneau latéral montre le comportement mesuré (modifiable par curseurs), trois profils "
    "types (Cadre très engagé, Indécise, Curieux de passage), puis le score, les raisons, l'action, l'état dans EspoCRM et le lien vers la fiche.",
]))
S.append(img("docs/screenshots/demo_form_result.png", 16, 10.5, "Capture : le visiteur voit « Merci Omar ! » ; la vue commerciale montre 99/100, Chaud, les raisons, l'action, le lead et la tâche créés dans EspoCRM."))

# ======================================================================== 13. DASHBOARD + NOTEBOOK
S.append(H1("13. Le tableau de bord et le notebook"))
S.append(H2("13.1 Tableau de bord (dashboard/tableau_de_bord.html)"))
S.append(P("Un seul fichier HTML de 450 Ko qui fonctionne sans Internet (d3 et polices embarqués). Il contient : les indicateurs clés "
           "(gain d'inscriptions, conversion des leads chauds, inscrits captés, AUC), la courbe de gains, la conversion par segment, "
           "un encadré « Peut-on croire ces chiffres ? » sur les deux fuites, la comparaison des modèles, les courbes ROC, l'importance "
           "des variables, la distribution des scores, un <b>simulateur</b> (régression logistique calculée dans le navigateur) et un "
           "échantillon de leads scorés. Il se régénère avec python dashboard/build_dashboard.py."))
S.append(img("docs/screenshots/dashboard.png", 15, 9))
S.append(H2("13.2 Notebook (notebooks/01_lead_scoring.ipynb)"))
S.append(P("Exécuté et versionné, il se régénère avec python notebooks/build_notebook.py. Plan : 1. exploration (valeurs manquantes, "
           "conversion par origine, source et situation, temps passé) ; 2. le piège de la fuite (Tags, puis Last Activity) ; "
           "3. modèles et comparaison ; 4. indicateurs métier (gains, segments, scénario) ; 5. explicabilité (importance, 5 leads "
           "expliqués) ; 6. envoi dans EspoCRM ; 7. limites et recommandations."))

# ======================================================================== 14. TESTS
S.append(H1("14. Tests et qualité"))
S.append(P("Les 18 tests (tests/test_api.py) utilisent un faux EspoCRM en mémoire : ils tournent en 3 secondes sans serveur. "
           "Commande : pip install -r requirements-dev.txt puis pytest -q."))
S.append(H2("14.1 Comment lancer les tests (pas à pas)"))
S.append(P("Les tests automatiques n'ont besoin ni de Docker ni d'EspoCRM : ils remplacent EspoCRM par un faux CRM en mémoire. "
           "Il faut seulement Python 3.11 ou plus récent."))
S.append(code('''# 1. Se placer dans le projet (à jour)
cd CRM
git pull

# 2. (Conseillé) créer un environnement Python isolé
python -m venv .venv
.venv\\Scripts\\activate          # Windows
source .venv/bin/activate        # macOS / Linux

# 3. Installer les dépendances de test (API + pytest + httpx)
pip install -r requirements-dev.txt

# 4. Lancer tous les tests
pytest -q
#    résultat attendu :  18 passed

# Variantes utiles
pytest -v                                            # le nom de chaque test et son résultat
pytest -q -k webhook                                 # seulement les tests dont le nom contient « webhook »
pytest -q tests/test_api.py::test_consentement_obligatoire   # un seul test'''))
S.extend(B([
    "<b>Si un test échoue</b>, pytest affiche le nom du test, la ligne et la valeur obtenue. Le plus souvent : une dépendance "
    "manquante (refaire l'étape 3) ou une modification du code qui casse une règle (par exemple réintroduire Last Activity dans "
    "les variables fait échouer test_le_modele_n_utilise_aucune_colonne_qui_fuit).",
    "Les tests ne lisent pas les vrais secrets : ils fixent eux-mêmes le jeton du webhook, le mode démo et l'emplacement de la file d'attente.",
    "<b>Vérifier le modèle</b> : python src/train.py réentraîne en ≈ 20 s et doit réafficher AUC 0,8611 (les chiffres sont reproductibles, graine 42).",
    "<b>Vérifier le docker-compose</b> sans rien lancer : docker compose config -q (aucun message = fichier valide).",
    "<b>Test de bout en bout</b> (avec EspoCRM) : suivre la section 18 puis le scénario de la section 17 ; "
    "contrôler http://localhost:8000/health (« espocrm »: « lead-scoring-bot »).",
]))
S.append(H2("14.2 Les 18 tests"))
S.append(table([
    ["Test", "Ce qu'il vérifie"],
    ["le_modele_n_utilise_aucune_colonne_qui_fuit", "Last Activity n'est pas dans les variables du modèle"],
    ["score_chaud_et_froid", "Un cadre engagé est Chaud (≥ 70), un curieux est Froid (< 40), 3 raisons"],
    ["creation_dans_le_crm_avec_tache_pour_un_lead_chaud", "Lead créé avec segment, date de consentement, tâche et note"],
    ["pas_de_tache_pour_un_lead_froid", "Aucune tâche pour un lead froid"],
    ["un_lead_existant_n_est_pas_ecrase…", "Nom et téléphone d'un lead existant inchangés ; pas de tâche en double"],
    ["consentement_obligatoire", "Refus sans consentement"],
    ["validation_des_champs (×4)", "Téléphone, nom avec balise, source inconnue, e-mail invalide refusés"],
    ["robot_ignore_par_le_champ_piege", "Champ piège rempli : rien n'est créé"],
    ["crm_indisponible_puis_file_d_attente_renvoyee", "Panne : mise en file sans détail interne ; reprise : lead créé"],
    ["un_vrai_visiteur_ne_voit_pas_son_score", "DEMO_MODE=0 : la réponse ne contient que « ok »"],
    ["limite_de_debit", "La 11e demande en une minute est refusée (429)"],
    ["webhook_refuse_sans_jeton", "Sans jeton ou jeton faux : 403"],
    ["webhook_signature_hmac", "Mauvaise signature ou absente : 403 ; bonne signature : 200"],
    ["webhook_score_un_lead_saisi_a_la_main", "Lead manuel scoré, tâche assignée ; second appel sans effet"],
    ["pages_du_site", "Les pages / et /programme répondent"],
], [6.6, 10.4]))
S.append(P("<b>Intégration continue</b> : .github/workflows/tests.yml lance les tests et vérifie le docker-compose à chaque push. "
           "Sur ce dépôt, les exécutions échouent en 3 secondes sans démarrer aucune étape : GitHub Actions semble désactivé ou bloqué "
           "sur le compte d'Hiba (Settings → Actions, ou facturation). Ce n'est pas le code."))
S.append(H2("Test de bout en bout réalisé le 3 novembre"))
S.extend(B([
    "Installation d'EspoCRM 9.2.7 sous Docker, création des 19 champs, de l'utilisateur API et du webhook signé.",
    "Import de 300 leads (164 Froid, 82 Chaud, 54 Tiède) et de 15 tâches.",
    "Site en navigateur réel : UTM Instagram détectée, refus sans consentement, message de remerciement, vue commerciale (99/100), "
    "lead froid (1/100), lien vers la fiche ; affichage mobile vérifié.",
    "Lead saisi à la main dans EspoCRM : scoré 93/100 par le webhook en 36 à 41 secondes, attribué, tâche créée.",
    "Signature HMAC d'EspoCRM vérifiée sur de vrais envois.",
    "EspoCRM arrêté : le lead part en file d'attente ; EspoCRM relancé : lead créé (93, Chaud).",
    "Non testé ici : la construction de l'image Docker de l'API (le réseau de l'environnement bloquait les dépôts Debian). "
    "L'API a été lancée directement sur la machine, avec le même code. À tester sur le PC.",
]))

# ======================================================================== 15. PROBLÈMES
S.append(H1("15. Problèmes rencontrés et corrigés"))
S.append(table([
    ["Problème", "Effet", "Correction"],
    ["Fuite « Last Activity »", "AUC gonflée (0,888) et raison « SMS reçu » visible en démo", "Variable exclue du modèle, test de non-régression, chiffres et supports régénérés"],
    ["Devise MAD dans docker-compose", "L'installation d'EspoCRM plantait (division par zéro dans les taux de change) : la démo aurait échoué", "Ligne supprimée"],
    ["Image espocrm:latest", "Passage silencieux à la version 10, jamais testée", "Version fixée à 9.2.7"],
    ["File des webhooks lente", "20 événements toutes les 2 min : après l'import de 300 leads, un lead manuel attendait ≈ 30 min", "Portions de 500, traitement chaque minute, import avant la création du webhook"],
    ["Tâche sans responsable", "Le webhook plantait sur un lead saisi sans conseiller (EspoCRM exige un responsable)", "Attribution automatique au conseiller par défaut"],
    ["Ancien webhook conservé", "Envois refusés (ancienne clé)", "Suppression des anciens webhooks vers la même route"],
    ["Case de consentement pré-cochée", "Consentement non valable (loi 09-08)", "Case décochée, refus côté serveur"],
    ["Écrasement de fiche, tâches en double, erreurs affichées", "Failles de sécurité et de qualité", "Voir section 11.1"],
    ["Jeton dans les journaux", "Secret visible dans les logs", "Filtre qui masque le jeton"],
], [3.8, 6.2, 7]))

# ======================================================================== 16. PRÉSENTATION
S.append(H1("16. La présentation (19 diapositives, 12 minutes)"))
S.append(P("Fichier : presentation/Equipe12_Lead_scoring_IA.pdf (et presentation.html). Les notes de l'orateur, avec le texte à "
           "dire et le minutage, sont dans presentation/notes_orateur.md. Régénération : python presentation/build_presentation.py --pdf. "
           "La couverture porte les logos de l'ENSAH et de l'Université Abdelmalek Essaâdi, « Présenté par » et « Encadré par », "
           "comme les présentations des autres groupes. La répartition des tâches n'apparaît pas sur les diapositives : si la "
           "professeure la demande, y répondre à l'oral (section 20)."))
S.append(table([
    ["#", "Diapositive", "Partie (durée)", "Message clé"],
    ["1", "Appeler d'abord ceux qui vont s'inscrire", "Ouverture (15 s)", "La question : qui rappeler en premier ?"],
    ["2", "Plan", "Ouverture (10 s)", "Problème, solution, démo, résultats, recommandations"],
    ["3", "Les commerciaux rappellent dans l'ordre d'arrivée", "Sujet (1 min)", "38,5 % de conversion, capacité limitée"],
    ["4", "Objectif : un score de 0 à 100", "Sujet (1 min)", "3 objectifs chiffrés atteints, lien avec le cours"],
    ["5", "Des données réelles : 9 240 leads", "Méthode (40 s)", "Source, cible, découpage, 10 variables"],
    ["6", "Deux fuites de données", "Méthode (45 s)", "0,976 et 0,888 trompeurs ; 0,861 honnête"],
    ["7", "Architecture", "Méthode (40 s)", "Formulaire → API → modèle → EspoCRM ; webhook signé"],
    ["8", "Le site vitrine (capture)", "Méthode (20 s)", "SEO, tracking, consentement, score caché"],
    ["9", "Les outils, pourquoi EspoCRM", "Méthode (25 s)", "Gratuit, API REST, webhooks ; limites vérifiées"],
    ["10", "Du formulaire au CRM en une seconde (capture)", "Démo (3 min)", "Démonstration en direct"],
    ["11", "Dans EspoCRM : triés par score (captures)", "Démo", "Ce que voient les commerciaux"],
    ["12", "Un prototype robuste, sécurisé et testé", "Démo (30 s)", "File d'attente, webhook signé, 18 tests"],
    ["13", "LightGBM classe bien mieux qu'une règle", "Résultats (35 s)", "Comparaison des méthodes"],
    ["14", "Les leads Chaud s'inscrivent à 80,4 %", "Résultats (35 s)", "Segments et actions"],
    ["15", "Même équipe, même effort : +70 %", "Résultats (30 s)", "Impact métier, lecture critique"],
    ["16", "Le tableau de bord (capture)", "Résultats (20 s)", "KPI, lecture critique, simulateur"],
    ["17", "Limites", "Limites (30 s)", "Données, biais, droit, coût"],
    ["18", "3 recommandations", "Recommandations (30 s)", "Tracking, règle de rappel, WhatsApp"],
    ["19", "Merci, vos questions", "Conclusion (15 s)", "Résumé et liens"],
], [0.8, 6.6, 3.4, 6.2]))

# ======================================================================== 17. DÉMO
S.append(H1("17. Le scénario de démonstration (4 minutes)"))
S.append(P("Le pas à pas complet, avec la checklist d'avant passage et le dépannage, est dans docs/GUIDE_DEMO.md."))
S.append(table([
    ["Temps", "Action", "Ce qu'on dit"],
    ["0:00", "Site ouvert avec ?demo=1 et un lien UTM Instagram, panneau fermé : montrer le site, le formulaire, la case non cochée",
     "« Une prospecte arrive depuis Instagram. Le site mesure ses visites, son temps et retient la campagne. »"],
    ["0:40", "Ouvrir la vue commerciale, profil « Cadre très engagé », envoyer",
     "« Le visiteur ne voit qu'un merci. Côté commercial : 99/100, Chaud, trois raisons, l'action. »"],
    ["1:30", "Cliquer « Ouvrir la fiche dans EspoCRM »",
     "« Créée par l'API REST : panneau Scoring IA, UTM, consentement, tâche "
     "“Appeler dans l'heure”. »"],
    ["2:15", "Nouvelle demande, profil « Curieux de passage »", "« Score proche de 0 : pas d'appel, une séquence e-mail. »"],
    ["2:45", "Dans EspoCRM, créer un prospect à la main (20 min sur le site, en poste)",
     "« Un lead reçu sur un salon. EspoCRM prévient l'API par un webhook signé. »"],
    ["3:30", "Rafraîchir la fiche (jusqu'à 1 min) ; en attendant, montrer la liste ou le tableau de bord", "« Le score arrive tout seul. »"],
], [1.2, 7.6, 8.2]))
S.append(box([P("<b>Plan B obligatoire</b> : une vidéo de 3 min 30 de tout le scénario (OBS Studio ou Win + Alt + R), sur le bureau "
                "et sur une clé USB. Si EspoCRM est coupé pendant la démo, le panneau affiche « lead en file d'attente » : c'est "
                "l'occasion de montrer la robustesse, puis de relancer EspoCRM.")], bg=ROSE_L, border=ACCENT))

# ======================================================================== 18. LANCER
S.append(H1("18. Lancer le projet et dépannage"))
S.append(P("Prérequis : Docker Desktop, Python 3.11 ou plus récent, Git. L'ordre compte : importer les leads <b>avant</b> de créer le webhook."))
S.append(code('''git clone https://github.com/Hiba-elouazi/CRM.git && cd CRM        # branche main
cp .env.example .env                             # puis choisir les 3 mots de passe dans .env
docker compose up -d espocrm-db espocrm espocrm-daemon     # EspoCRM sur http://localhost:8080
pip install -r requirements.txt
python src/setup_espocrm.py --url http://localhost:8080    # champs, mises en page, utilisateur API
python src/push_leads.py import --limit 300                # 300 leads de démo
python src/setup_espocrm.py --url http://localhost:8080 \\
       --webhook-url http://host.docker.internal:8000/webhooks/espocrm/lead
uvicorn api.app:app --host 0.0.0.0 --port 8000             # site : http://localhost:8000/?demo=1'''))
S.append(P("Variante tout-Docker : docker compose up -d (lance aussi l'API), webhook vers http://scoring-api:8000/webhooks/espocrm/lead, "
           "puis docker compose restart scoring-api. Régénération : python src/train.py (≈ 20 s), dashboard/build_dashboard.py, "
           "presentation/build_presentation.py --pdf, docs/build_fiche.py, docs/build_dossier.py, notebooks/build_notebook.py."))
S.append(table([
    ["Problème", "Solution"],
    ["« EspoCRM indisponible : lead en file d'attente »", "docker compose up -d ; le lead part tout seul dans la minute"],
    ["/health : espocrm indisponible", "docker compose ps ; vérifier ESPO_API_KEY dans .env (sinon relancer setup_espocrm.py)"],
    ["Lead manuel non scoré après 2 min", "API lancée avec --host 0.0.0.0 ? Webhook créé (étape --webhook-url) ? Sinon vidéo de secours"],
    ["« Trop de demandes »", "Attendre une minute, ou RATE_LIMIT_LEADS=50 dans .env puis relancer l'API"],
    ["Port 8080 ou 8000 déjà pris", "Fermer l'autre programme, ou changer le port dans docker-compose.yml / la commande uvicorn"],
], [6, 11]))

# ======================================================================== 19. STRUCTURE
S.append(H1("19. Structure du dépôt, fichier par fichier"))
S.append(table([
    ["Fichier ou dossier", "Rôle"],
    ["api/app.py", "API FastAPI : schémas, sécurité, écriture dans EspoCRM, webhook signé, file d'attente, mode démo"],
    ["api/static/index.html, programme.html", "Site vitrine (accueil + programme), SEO, formulaire, consentement"],
    ["api/static/tracking.js, app.js, site.css, fonts/", "Tracking, formulaire et vue commerciale, styles, polices locales"],
    ["src/features.py", "Construction des 10 variables, liste des colonnes qui fuient, libellés français"],
    ["src/train.py", "Entraînement, comparaison, deux niveaux de fuite, indicateurs métier, figures, export"],
    ["src/scoring.py", "Score 0-100, segments, explications TreeSHAP, action recommandée"],
    ["src/espocrm_client.py", "Client REST EspoCRM (clé API ou identifiants)"],
    ["src/crm_mapping.py", "Champs personnalisés, correspondance lead → EspoCRM, tâche urgente, pseudonymes"],
    ["src/setup_espocrm.py", "Configuration automatique d'EspoCRM (champs, mises en page, rôle, utilisateur, webhook)"],
    ["src/push_leads.py", "Import et re-scoring en lot"],
    ["tests/test_api.py", "18 tests avec un faux EspoCRM"],
    ["models/", "lead_scoring_model.joblib (modèle + prétraitement) et metrics.json (tous les chiffres)"],
    ["data/raw/Leads.csv, data/processed/test_scored.csv", "Données publiques ; leads de test scorés"],
    ["notebooks/", "Notebook exécuté et son script de génération"],
    ["reports/figures/", "ROC, gains, segments, importance, comparaison des modèles"],
    ["dashboard/", "Tableau de bord hors ligne, ses données JSON et son script"],
    ["presentation/", "Diapositives (sources HTML, PDF), notes de l'orateur, script d'export"],
    ["docs/", "Fiche d'une page, guide de démo, ce dossier, captures d'écran"],
    ["docker-compose.yml, Dockerfile, .dockerignore", "EspoCRM, MariaDB, démon, API"],
    [".env.example", "Modèle de configuration (le vrai .env n'est jamais commité)"],
    [".github/workflows/tests.yml", "Intégration continue (tests + vérification du docker-compose)"],
    ["requirements*.txt", "Dépendances : API, notebook, tests (versions exactes)"],
], [6.2, 10.8]))

# ======================================================================== 20. QUI A FAIT QUOI
S.append(H1("20. Qui a fait quoi, et ce que chacune doit maîtriser"))
S.append(table([
    ["", "Hiba El Ouazi", "Nourhane Elhouari"],
    ["Réalisé", "Données et modèle : exploration, détection de la première fuite (Tags, Lead Quality), comparaison des modèles, "
                "TreeSHAP, indicateurs métier ; première version de l'API, des scripts EspoCRM et du formulaire ; diapositives, "
                "notes de l'orateur, tableau de bord",
     "Cadrage initial du projet ; revue complète ; deuxième fuite (Last Activity) ; EspoCRM sous Docker et ses deux bugs ; "
     "webhook signé ; site vitrine, tracking et consentement ; sécurité de l'API et file d'attente ; 18 tests ; mise à jour "
     "des supports, fiche d'une page, guide de démo"],
    ["Présente (proposition)", "Sujet, données, fuite, résultats (diapos 1 à 6, 13 à 16)", "Architecture, site, outils, démo, robustesse, limites, recommandations (diapos 7 à 12, 17, 18)"],
    ["Doit aussi maîtriser", "Le webhook et sa signature, la file d'attente, le site et le tracking, la démo complète",
     "L'AUC, la validation croisée, la contrainte monotone, TreeSHAP, les deux fuites, la courbe de gains"],
], [3, 7, 7]))
S.append(P("Cette répartition n'est pas sur les diapositives, à votre demande ; préparez une réponse orale de 20 secondes. Avant le passage, faites une séance de questions croisées : "
           "chacune interroge l'autre sur sa partie, avec les questions de la section suivante."))

# ======================================================================== 21. QUESTIONS
S.append(H1("21. Questions probables du jury et réponses"))
qa = [
    ("Pourquoi EspoCRM et pas Odoo ?", "C'est l'outil recommandé pour notre équipe. Son API REST est très simple (utilisateur API + clé), il "
     "crée des champs et des webhooks par l'API, il est gratuit sans limite d'utilisateurs en auto-hébergé et s'installe en une "
     "commande Docker. Odoo est plus complet (ERP) mais plus lourd pour brancher un modèle externe."),
    ("Qu'est-ce que l'AUC ?", "La probabilité que le modèle donne un meilleur score à un lead qui s'inscrit qu'à un lead qui ne "
     "s'inscrit pas. 0,5 = hasard, 1 = classement parfait. 0,861 signifie qu'il classe correctement 86 paires sur 100."),
    ("Votre AUC n'est-elle pas trop belle ?", "Au contraire, nous l'avons fait baisser volontairement : avec les colonnes remplies après "
     "l'appel, on obtenait 0,976 ou 0,888. Nous ne gardons que ce qui est connu avant d'appeler."),
    ("Pourquoi avoir exclu Last Activity ?", "C'est la dernière activité à la date d'export, souvent une action du commercial : un SMS "
     "envoyé (63 % de conversion), un appel passé, « injoignable ». Au moment de décider qui appeler, on ne la connaît pas."),
    ("Pourquoi LightGBM plutôt que Random Forest ?", "Égalité en test, mais LightGBM est meilleur et plus stable en validation croisée, plus "
     "rapide, explicable exactement par TreeSHAP, et accepte une contrainte monotone sur le temps passé."),
    ("Qu'est-ce que la contrainte monotone ?", "Une règle imposée au modèle : plus de temps passé sur le site ne peut jamais faire baisser "
     "le score. Sans elle, le score faisait des sauts incohérents."),
    ("Qu'est-ce que SHAP ?", "Une méthode qui décompose un score en contributions de chaque variable. Le commercial voit pourquoi le lead "
     "est chaud, ce qui l'aide à personnaliser son appel et à faire confiance au score."),
    ("Comment avez-vous choisi les seuils 70 et 40 ?", "À partir de la conversion observée par tranche de score et de la capacité d'appel : "
     "les Chaud (27 % des leads) convertissent à 80 %, les Froid (60 %) à 16 %."),
    ("Le modèle marchera-t-il au Maroc ?", "Les variables sont comportementales, donc transférables, mais il faut le réentraîner sur "
     "l'historique de l'entreprise : notre pipeline le permet en une commande (python src/train.py)."),
    ("Que se passe-t-il si EspoCRM est en panne ?", "Le lead est mis en file d'attente locale et renvoyé automatiquement : aucun prospect "
     "n'est perdu. Nous l'avons testé en arrêtant EspoCRM."),
    ("Le webhook est-il sécurisé ?", "Oui : un jeton secret dans l'URL et la signature HMAC-SHA256 qu'EspoCRM calcule avec une clé "
     "secrète sur chaque envoi. Sans les deux, l'API refuse (403)."),
    ("Et la loi 09-08 ?", "Consentement explicite non pré-coché, date de consentement stockée, information sur le score dans le formulaire, "
     "données hébergées chez nous, utilisateur API sans droit de suppression, pas de décision automatique : le commercial décide. "
     "Le traitement devrait être déclaré à la CNDP avant une mise en production."),
    ("Le visiteur voit-il son score ?", "Non : il voit un message de remerciement. Le score n'apparaît que dans le CRM et, pour la démo, "
     "dans la vue commerciale (mode démo)."),
    ("Un visiteur peut-il tricher pour avoir un bon score ?", "Aujourd'hui le comportement est mesuré dans le navigateur, donc oui en "
     "théorie : c'est une limite annoncée. En production, il faudrait le mesurer côté serveur (GA4 ou Matomo relié au CRM)."),
    ("Comment mesurer le gain réel ?", "Par un test A/B pendant un mois : la moitié des commerciaux suit le score, l'autre l'ordre "
     "d'arrivée ; on compare le taux d'inscription et le délai de rappel."),
    ("Pourquoi des noms marocains si les données sont indiennes ?", "Le jeu est anonyme : nous générons des pseudonymes pour que la démo "
     "soit lisible, avec des e-mails en @example.com. Nous le disons clairement."),
    ("D'où viennent les leads « Chaud » avec 0 minute sur le site ?", "Ce sont souvent des leads venus d'un formulaire publicitaire ou "
     "d'une recommandation : dans les données, ces origines convertissent à plus de 90 %."),
    ("Combien ça coûte ?", "Rien en licences : EspoCRM, Python et les bibliothèques sont open source. Il faut un petit serveur (VPS, "
     "quelques dizaines à une centaine de dirhams par mois) et du temps de maintenance."),
    ("Qu'avez-vous fait chacune ?", "Répondre avec la section 20, puis montrer qu'on connaît aussi la partie de l'autre."),
    ("Avez-vous utilisé l'IA pour coder ?", "Répondre honnêtement : oui, comme assistant, mais chaque choix (exclusion des fuites, "
     "sécurité, architecture) a été compris, vérifié et testé ; nous pouvons expliquer chaque partie."),
]
for q, a in qa:
    S.append(KeepTogether([P(f"<b>Q : {q}</b>"), P("R : " + a, "small"), Spacer(1, 2)]))

# ======================================================================== 22. LIMITES
S.append(H1("22. Limites et recommandations"))
S.append(table([
    ["Limite", "Détail", "Piste"],
    ["Données", "École indienne en ligne, pas de leads marocains", "Réentraîner sur l'historique de l'entreprise (quelques milliers de leads suffisent)"],
    ["Biais", "Le modèle apprend des décisions passées ; un profil peu rappelé hier reste mal scoré", "Garder 10 % d'appels au hasard pour mesurer et corriger"],
    ["Droit", "Profilage de données personnelles", "Loi 09-08 : consentement, déclaration CNDP, humain dans la décision"],
    ["Tracking", "Mesuré dans le navigateur, donc modifiable", "Mesure côté serveur (GA4 ou Matomo relié au CRM)"],
    ["Dérive", "Les sources d'acquisition changent", "Suivre AUC et conversion par segment chaque mois, réentraîner chaque trimestre"],
    ["Coût", "Hébergement et maintenance", "Petit VPS, pas de licence"],
], [2.4, 6.6, 8]))
S.append(H2("Les 3 recommandations pour une entreprise marocaine"))
S.extend(B([
    "<b>Brancher le tracking web sur le CRM dès le premier jour</b> (GA4 ou Matomo) : temps passé, pages vues et source pèsent le plus dans le score.",
    "<b>Fixer une règle de rappel par segment</b> (Chaud en moins d'une heure, Tiède sous 48 h, Froid en nurturing) et la mesurer "
    "dans le CRM : le gain vient autant de la vitesse que du modèle.",
    "<b>Utiliser WhatsApp Business pour les leads chauds</b>, canal très utilisé au Maroc, en respectant la CNDP dès la conception.",
]))

# ======================================================================== 23. TÂCHES RESTANTES
S.append(H1("23. Tâches restantes (checklist)"))
S.append(box([P("<b>Urgence.</b> Si votre passage n'a pas encore eu lieu, la dernière séance est le jeudi 19 novembre 2026 : "
                "les tâches 2 à 10 sont à faire aujourd'hui. Si vous êtes déjà passées, seules la tâche 2 et les bonus restent utiles "
                "(dépôt propre pour la note et pour votre portfolio PFE).")], bg=AMBER_L, border=colors.HexColor("#C98A00")))
S.append(Spacer(1, 5))
S.append(table([
    ["#", "Tâche", "Qui", "Comment / fini quand…", "Priorité"],
    ["1", "<strike>Fusionner nos améliorations dans main</strike>", "Fait", "Fusionné le 18/11/2026 par pull request. Hiba doit faire « git pull » sur son PC avant de retravailler", "Fait"],
    ["2", "Débloquer GitHub Actions", "Hiba", "Settings → Actions → autoriser ; vérifier la facturation du compte. Fini quand le workflow « Tests » est vert", "Moyenne"],
    ["3", "Confirmer la date et l'heure du passage", "Les deux", "Avec la professeure ou le planning officiel", "Haute"],
    ["4", "Tester la démo sur le PC de présentation", "Nourhane", "Suivre docs/GUIDE_DEMO.md, y compris la variante tout-Docker (image de l'API jamais construite). Fini quand le scénario complet marche 2 fois de suite", "Haute"],
    ["5", "Enregistrer la vidéo de secours", "Nourhane", "3 min 30, 1080p, sur le bureau et une clé USB", "Haute"],
    ["6", "Envoyer les supports à la professeure", "Les deux", "Diapositives PDF, fiche d'une page, lien GitHub (branche main), notebook", "Haute"],
    ["7", "Répéter 3 fois, chronométré", "Les deux", "12 min maximum ; questions croisées avec la section 21", "Haute"],
    ["8", "Assister aux séances des autres équipes", "Les deux", "L'évaluation de fin de séance porte sur les 4 équipes du jour", "Haute"],
    ["9", "Relire les chiffres à dire par cœur", "Les deux", "0,861 · 80,4 % · +70 % · 62,1 % · 0,976 / 0,888 · 38,5 %", "Moyenne"],
    ["10", "Lancer les tests sur le PC", "Les deux", "pytest -q : 18 passed (section 14.1). Une fois chacune, pour savoir le faire devant le jury", "Moyenne"],
    ["11", "Supprimer la branche claude/bold-thompson-hx5oac", "Hiba", "Facultatif, maintenant qu'elle est fusionnée", "Basse"],
], [0.8, 4, 2.3, 7.9, 2]))
S.append(H2("Bonus pour aller plus loin (si le temps le permet ou pour le portfolio)"))
S.extend(B([
    "<b>Comparer deux CRM sur le même cas</b> (valorisé par la consigne) : refaire l'intégration avec Odoo Community ou HubSpot gratuit "
    "et produire un tableau comparatif (installation, API, champs personnalisés, webhooks, coût).",
    "<b>Séquence de nurturing réelle</b> pour les leads tièdes et froids (Brevo gratuit ou e-mails d'EspoCRM), avec un message personnalisé.",
    "<b>Notification au conseiller</b> quand un lead chaud arrive (n8n auto-hébergé vers Telegram ou e-mail).",
    "<b>Tracking côté serveur</b> (Matomo) pour supprimer la limite « comportement modifiable ».",
    "<b>Assistant conversationnel de qualification</b> (chatbot) sur le site, en français et en darija, à la place d'une partie du formulaire.",
]))

# ======================================================================== 24. GLOSSAIRE
S.append(H1("24. Glossaire"))
S.append(table([
    ["Terme", "Définition"],
    ["Lead / prospect", "Personne qui a montré un intérêt (demande de brochure) mais n'est pas encore cliente"],
    ["Lead scoring", "Note attribuée à chaque lead selon sa probabilité de devenir client"],
    ["CRM", "Logiciel de gestion de la relation client : fiches, pipeline, tâches, historique"],
    ["AUC (ROC)", "Capacité à bien classer : 0,5 = hasard, 1 = parfait"],
    ["Validation croisée", "Le jeu d'entraînement est coupé en 5 ; on entraîne sur 4 et on teste sur le 5e, 5 fois"],
    ["Fuite de données", "Variable qui contient une information future, qui gonfle artificiellement les résultats"],
    ["Courbe de gains / lift", "Part des inscrits captés en appelant les x % de leads les mieux notés ; le lift est le facteur de gain par rapport au hasard"],
    ["TreeSHAP", "Calcul exact de la contribution de chaque variable à un score, pour les modèles à arbres"],
    ["Contrainte monotone", "Règle qui oblige le score à varier toujours dans le même sens avec une variable"],
    ["Score de Brier", "Erreur moyenne des probabilités prédites (plus bas = mieux)"],
    ["API REST", "Interface qui permet à un programme de lire et d'écrire des données par des requêtes web"],
    ["Webhook", "Message envoyé automatiquement par une application à une autre quand un événement se produit"],
    ["HMAC-SHA256", "Signature calculée avec une clé secrète, qui prouve qu'un message vient bien de l'expéditeur et n'a pas été modifié"],
    ["UTM", "Paramètres ajoutés à un lien (source, medium, campagne) pour savoir d'où vient un visiteur"],
    ["Nurturing", "Séquence de messages pour faire mûrir un prospect pas encore prêt"],
    ["SLA", "Délai de traitement promis (ici, le délai de rappel par segment)"],
    ["Docker", "Outil qui lance des applications dans des conteneurs isolés, avec une seule commande"],
    ["Loi 09-08 / CNDP", "Loi marocaine sur la protection des données personnelles / commission qui la contrôle"],
], [4, 13]))

doc = BaseDocTemplate(str(OUT), pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=2 * cm, bottomMargin=2 * cm,
                      title="Dossier complet — Équipe 12 — Lead scoring IA et EspoCRM",
                      author="Hiba El Ouazi, Nourhane Elhouari")
doc.addPageTemplates([PageTemplate(id="p", frames=[Frame(2 * cm, 2 * cm, 17 * cm, A4[1] - 4 * cm, id="f")], onPage=on_page)])
doc.build(S)
print(OUT.relative_to(ROOT))
