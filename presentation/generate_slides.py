# -*- coding: utf-8 -*-
"""Génère les nouvelles diapositives riches en contenu (presentation/slides/*.html)."""
import json
import pathlib
import sys

ROOT = pathlib.Path(sys.argv[1])
SL = ROOT / "presentation" / "slides"
M = json.loads((ROOT / "models" / "metrics.json").read_text())
PM, CS = M["production_model"], M["capacity_scenario"]
COMP = {c["model"]: c for c in M["model_comparison"]}


def fr(x, d=1):
    return f"{x:.{d}f}".replace(".", ",")


NB = "&#160;"
H = "font-family:'Space Grotesk', Arial, sans-serif"
EYE = "font-size:24px;letter-spacing:3px;text-transform:uppercase;color:#B8441A;font-weight:600"
H2 = f"{H};font-size:64px;font-weight:600;line-height:1.1;letter-spacing:-1px;color:#14213D"


def section(sid, eyebrow, title, body, note, footer_left="Lead scoring IA connecté à EspoCRM", dark=False, gap=36):
    bg, fg = ("#14213D", "#F6F4EF") if dark else ("#F6F4EF", "#14213D")
    h2 = H2.replace("color:#14213D", f"color:{fg}")
    eye = EYE.replace("#B8441A", "#F2A07B") if dark else EYE
    foot = "#8E9BB5" if dark else "#6B7280"
    return (f'<section id="{sid}" data-transition="fade" style="background:{bg};color:{fg};font-family:\'IBM Plex Sans\', Arial, sans-serif;'
            f'padding:112px 128px 150px;display:flex;flex-direction:column;gap:{gap}px">\n'
            f'<div style="display:flex;flex-direction:column;gap:14px">\n<p style="{eye}">{eyebrow}</p>\n'
            f'<h2 style="{h2}">{title}</h2>\n</div>\n{body}\n'
            f'<div style="position:absolute;left:128px;bottom:56px;width:1664px;display:flex;flex-direction:row;justify-content:space-between">'
            f'<p style="font-size:22px;color:{foot}">{footer_left}</p><p style="font-size:22px;color:{foot}">0 / 0</p></div>\n'
            f'<aside>{note}</aside>\n</section>\n')


def card(title, text, color="#1F5FAE", tsize=33, psize=27):
    return (f'<div style="display:flex;flex-direction:column;gap:6px;border-left:4px solid {color};padding:2px 0 2px 22px">'
            f'<h3 style="font-size:{tsize}px;font-weight:600">{title}</h3>'
            f'<p style="font-size:{psize}px;line-height:1.38;color:#4A5568">{text}</p></div>')


def box(inner, bg="#FFFFFF", border="#DDD8CC", pad="28px 30px", extra=""):
    return (f'<div style="display:flex;flex-direction:column;gap:12px;background:{bg};border:1px solid {border};'
            f'border-radius:18px;padding:{pad};{extra}">{inner}</div>')


def write(sid, html):
    (SL / f"{sid}.html").write_text(html)


# ------------------------------------------------------------------ 1. Parcours client
steps = [("1", "Acquisition", "Google Ads, SEO, réseaux sociaux, recommandation, salon"),
         ("2", "Visite du site", "pages vues, temps passé, campagne d’origine (UTM)"),
         ("3", "Formulaire", "le visiteur laisse ses coordonnées : il devient un <b>lead</b>"),
         ("4", "Qualification", "le conseiller appelle pour évaluer l’intérêt du lead"),
         ("5", "Conversion", "le lead s’inscrit : il devient client")]
cells = []
for n, t, d in steps:
    hot = n == "4"
    bg, bd, col = ("#14213D", "#14213D", "#F6F4EF") if hot else ("#FFFFFF", "#DDD8CC", "#14213D")
    sub = "#B8C2D6" if hot else "#4A5568"
    cells.append(f'<div style="flex:1;display:flex;flex-direction:column;gap:10px;background:{bg};border:2px solid {bd};border-radius:18px;padding:26px 24px">'
                 f'<p style="{H};font-size:40px;font-weight:600;color:{"#F2A07B" if hot else "#B8441A"}">{n}</p>'
                 f'<p style="font-size:32px;font-weight:600;color:{col}">{t}</p>'
                 f'<p style="font-size:25px;line-height:1.35;color:{sub}">{d}</p></div>')
arrow = '<p style="font-size:40px;color:#B9B3A6;align-self:center">→</p>'
funnel = '<div style="display:flex;flex-direction:row;gap:14px;align-items:stretch">' + arrow.join(cells) + '</div>'
below = ('<div style="display:flex;flex-direction:row;gap:40px">'
         + card("Lead (prospect)", "Personne qui a montré un intérêt et laissé ses coordonnées, mais qui n’a pas encore acheté.")
         + card("CRM", "<i>Customer Relationship Management</i> : logiciel qui centralise les leads, leur historique, les tâches et le pipeline commercial.")
         + card("Notre projet intervient à l’étape 4", "Aujourd’hui, la qualification se fait dans l’ordre d’arrivée. Nous la rendons intelligente avec un score d’IA.", "#D9541E")
         + '</div>')
write("parcours", section("parcours", "1 · Contexte", "Le parcours d’un prospect, de l’annonce à l’inscription",
                          funnel + below,
                          "Le contexte (40 s). Voici le parcours client vu en cours. Une école attire des visiteurs par la publicité Google, le référencement naturel, les réseaux sociaux ou les recommandations. Le visiteur consulte le site, puis remplit un formulaire : il devient un lead, c’est-à-dire un prospect. Un conseiller l’appelle pour le qualifier, et s’il est convaincu, il s’inscrit. Toutes ces informations sont gérées dans un CRM. Notre projet intervient à l’étape 4, la qualification : c’est là que l’école perd le plus de temps et d’inscriptions."))

# ------------------------------------------------------------------ 2. Lead scoring
left = box('<p style="font-size:22px;letter-spacing:2px;text-transform:uppercase;color:#6B7280;font-weight:600">Scoring classique, par règles</p>'
           '<p style="font-size:29px;line-height:1.45;color:#14213D">Des points fixés à la main :<br>+10 si le prospect est en poste<br>+5 s’il a visité la page des tarifs<br>−5 s’il n’a pas donné son téléphone</p>'
           '<p style="font-size:27px;line-height:1.4;color:#4A5568"><b>Limites</b> : subjectif, figé, ne mesure pas la vraie probabilité d’inscription.</p>')
right = box('<p style="font-size:22px;letter-spacing:2px;text-transform:uppercase;color:#F2A07B;font-weight:600">Scoring prédictif par IA (notre choix)</p>'
            '<p style="font-size:29px;line-height:1.45;color:#F6F4EF">Un modèle apprend sur <b>l’historique réel</b> : quels profils se sont inscrits, lesquels non.</p>'
            '<p style="font-size:29px;line-height:1.45;color:#F6F4EF">Il donne une <b>probabilité d’inscription</b>, transformée en score de 0 à 100, avec les raisons du score.</p>'
            '<p style="font-size:27px;line-height:1.4;color:#B8C2D6"><b style="color:#F6F4EF">Avantages</b> : objectif, mesurable (AUC), réentraînable, explicable.</p>',
            bg="#14213D", border="#14213D")
body = ('<div style="display:flex;flex-direction:row;gap:40px">' + left.replace("display:flex;flex-direction:column;gap:12px;", "flex:1;display:flex;flex-direction:column;gap:12px;", 1)
        + right.replace("display:flex;flex-direction:column;gap:12px;", "flex:1;display:flex;flex-direction:column;gap:12px;", 1) + '</div>'
        + '<div style="display:flex;flex-direction:row;gap:40px">'
        + card("Définition", "Le <b>lead scoring</b> attribue à chaque lead une note qui reflète sa probabilité de devenir client, pour traiter les meilleurs en premier.")
        + card("Sur le marché", "Intégré à HubSpot, Salesforce Einstein ou Zoho Zia, mais surtout dans les offres <b>payantes</b>.")
        + card("Notre apport", "Le même service, <b>gratuit</b>, avec un CRM open source (EspoCRM) et des outils libres.", "#D9541E")
        + '</div>')
write("leadscoring", section("leadscoring", "1 · Contexte", "Le lead scoring : noter chaque prospect selon ses chances de s’inscrire", body,
                             "Le lead scoring (40 s). Le lead scoring consiste à donner à chaque prospect une note qui reflète sa probabilité de devenir client. Il existe deux approches. La classique, par règles : on ajoute des points à la main, par exemple plus 10 si la personne est en poste. C’est subjectif et figé. La prédictive, que nous avons choisie : un modèle d’IA apprend sur l’historique réel des inscriptions et donne une probabilité, transformée en score de 0 à 100, avec ses raisons. Les grands CRM comme HubSpot ou Salesforce le proposent surtout dans leurs offres payantes ; nous le rendons gratuit avec un CRM open source."))

# ------------------------------------------------------------------ 3. Exploration
bars = [("Formulaire publicitaire (Lead Add Form)", 92.5, "#1F5FAE"), ("Recommandation d’un ancien", 91.8, "#1F5FAE"),
        ("Professionnel en poste", 91.6, "#1F5FAE"), ("Sans emploi", 43.6, "#8A93A6"), ("Publicité Google", 40.0, "#8A93A6"),
        ("Moyenne de tous les leads", 38.5, "#D9541E"), ("Chat du site (Olark)", 25.5, "#8A93A6"),
        ("Situation non renseignée", 13.8, "#8A93A6")]
rows = []
for lab, v, c in bars:
    w = int(v / 100 * 560)
    rows.append(f'<div style="display:flex;flex-direction:row;align-items:center;gap:18px">'
                f'<p style="width:430px;font-size:25px;text-align:right;color:#14213D">{lab}</p>'
                f'<div style="display:flex;width:{w}px;height:40px;background:{c};border-radius:6px"></div>'
                f'<p style="font-size:24px;font-weight:600;color:#14213D">{fr(v)}{NB}%</p></div>')
chart = ('<div style="flex:1;display:flex;flex-direction:column;gap:14px">'
         '<p style="font-size:22px;color:#6B7280">Taux d’inscription réel selon le profil (9 240 leads)</p>' + "".join(rows) + '</div>')
side = ('<div style="width:560px;display:flex;flex-direction:column;gap:24px">'
        + card("Le profil compte", "Les professionnels en poste s’inscrivent 2,4 fois plus que la moyenne.")
        + card("La source compte", "Une recommandation convertit à 92 %, le chat du site à 26 % : utile pour répartir le budget marketing.")
        + card("Ne pas répondre est un signal", "Les champs laissés sur « Select » sont traités comme « non renseigné » : seulement 13,8 % d’inscription.", "#D9541E")
        + '</div>')
write("exploration", section("exploration", "2 · Données et méthode", "Ce que disent les données avant tout modèle",
                             '<div style="display:flex;flex-direction:row;gap:56px">' + chart + side + '</div>',
                             "L’exploration (40 s). Avant de construire un modèle, nous avons exploré les données. Trois enseignements. Le profil compte : les professionnels en poste s’inscrivent à 92 %, contre 38,5 % en moyenne. La source compte : une recommandation convertit à 92 %, le chat du site seulement à 26 %. Et ne pas répondre est un signal : quand la situation n’est pas renseignée, seuls 14 % s’inscrivent ; c’est pourquoi nous traitons la valeur « Select » comme « non renseigné »."))

# ------------------------------------------------------------------ 4. Pipeline
steps = [("1", "Chargement", "load_dataset()", "Lecture de Leads.csv : 9 240 leads × 37 colonnes"),
         ("2", "Nettoyage", "build_features()", "« Select » → non renseigné, valeurs extrêmes plafonnées"),
         ("3", "Exclusion des fuites", "LEAKY_COLS", "9 colonnes remplies après l’appel retirées"),
         ("4", "10 variables", "FEATURES", "comportement web, profil, acquisition, consentements"),
         ("5", "Prétraitement", "preprocessor()", "log + standardisation, encodage one-hot"),
         ("6", "Découpage", "train_test_split()", "75 % entraînement, 25 % test (2 310 leads jamais vus)"),
         ("7", "Comparaison", "make_models()", "2 références + 3 modèles, validation croisée à 5 plis"),
         ("8", "Explication", "contributions()", "TreeSHAP : les 3 raisons de chaque score"),
         ("9", "Score et action", "score_frame()", "score 0-100, segment, action recommandée"),
         ("10", "Mise en production", "joblib · API", "modèle exporté, servi par l’API FastAPI")]


def stepbox(n, t, f, d):
    return (f'<div style="flex:1;display:flex;flex-direction:column;gap:10px;background:#FFFFFF;border:1px solid #DDD8CC;border-radius:16px;padding:20px 20px">'
            f'<p style="{H};width:46px;height:46px;border-radius:10px;background:#EEF1F6;font-size:24px;font-weight:600;line-height:46px;text-align:center;color:#14213D">{n}</p>'
            f'<p style="font-size:25px;font-weight:600">{t}</p>'
            f'<p style="font-family:\'Courier New\', monospace;font-size:20px;background:#F2F4F7;border-radius:8px;padding:6px 10px;color:#14213D">{f}</p>'
            f'<p style="font-size:20px;line-height:1.35;color:#4A5568">{d}</p></div>')


r1 = '<div style="display:flex;flex-direction:row;gap:18px">' + "".join(stepbox(*s) for s in steps[:5]) + '</div>'
r2 = '<div style="display:flex;flex-direction:row;gap:18px">' + "".join(stepbox(*s) for s in steps[5:]) + '</div>'
write("pipeline", section("pipeline", "2 · Données et méthode", "Notre pipeline de machine learning, étape par étape", r1 + r2,
                          "Le pipeline (40 s). Voici notre méthode, de la donnée brute au score. On charge les 9 240 leads, on nettoie les valeurs « Select », on retire les colonnes qui fuient, on construit 10 variables, on les prépare (logarithme, standardisation, encodage). On découpe en 75 % pour l’entraînement et 25 % pour le test final, jamais vu par le modèle. On compare deux références et trois modèles en validation croisée à 5 plis, on explique chaque score avec TreeSHAP, et le modèle retenu est servi en temps réel par l’API. Chaque étape correspond à une fonction de notre code.",
                          footer_left="Code : src/features.py · src/train.py · src/scoring.py", gap=28))

# ------------------------------------------------------------------ 5. Algorithmes
def algo(name, kind, defi, pro, auc, cv, retained=False):
    bg, bd = ("#14213D", "#14213D") if retained else ("#FFFFFF", "#DDD8CC")
    t, s = ("#F6F4EF", "#B8C2D6") if retained else ("#14213D", "#4A5568")
    tag = ('<p style="font-size:20px;font-weight:600;color:#14213D;background:#F2A07B;border-radius:999px;padding:4px 14px;align-self:flex-start">Retenu</p>'
           if retained else "")
    return (f'<div style="flex:1;display:flex;flex-direction:column;gap:9px;background:{bg};border:1px solid {bd};border-radius:18px;padding:22px 28px">'
            f'{tag}<p style="{H};font-size:34px;font-weight:600;color:{t}">{name}</p>'
            f'<p style="font-size:21px;letter-spacing:1px;text-transform:uppercase;color:{"#F2A07B" if retained else "#B8441A"};font-weight:600">{kind}</p>'
            f'<p style="font-size:27px;line-height:1.4;color:{t}">{defi}</p>'
            f'<p style="font-size:25px;line-height:1.4;color:{s}">{pro}</p>'
            f'<p style="font-size:26px;color:{t}">AUC test <b>{auc}</b> · validation croisée <b>{cv}</b></p></div>')


lg, rf, lb = COMP["Régression logistique"], COMP["Random Forest"], COMP["LightGBM"]
cards3 = ('<div style="display:flex;flex-direction:row;gap:28px">'
          + algo("Régression logistique", "Modèle linéaire", "Additionne l’effet de chaque variable puis le transforme en probabilité entre 0 et 1.",
                 "Simple et lisible ; sert aussi au simulateur du tableau de bord.", fr(lg["test_auc"], 3), fr(lg["cv_auc_mean"], 3))
          + algo("Random Forest", "Forêt aléatoire", "400 arbres de décision, chacun entraîné sur une partie des données ; ils votent.",
                 "Robuste, capte les effets non linéaires.", fr(rf["test_auc"], 3), fr(rf["cv_auc_mean"], 3))
          + algo("LightGBM", "Gradient boosting", "350 arbres construits l’un après l’autre : chaque arbre corrige les erreurs des précédents.",
                 "Le plus stable en validation croisée, rapide, explicable exactement (TreeSHAP).", fr(lb["test_auc"], 3), fr(lb["cv_auc_mean"], 3), True)
          + '</div>')
defs = ('<div style="display:flex;flex-direction:row;gap:40px">'
        + card("Validation croisée à 5 plis", "On coupe l’entraînement en 5 parts : on apprend sur 4, on teste sur la 5ᵉ, cinq fois. Le score est plus fiable qu’un seul test.", psize=23)
        + card("Contrainte monotone", "Imposée à LightGBM : plus de temps passé sur le site ne peut jamais faire baisser le score.", psize=23)
        + card("Références sans IA", "Ordre d’arrivée (AUC 0,500) et règle « trier par temps passé » (AUC 0,649).", "#D9541E", psize=23)
        + '</div>')
write("algorithmes", section("algorithmes", "2 · Données et méthode", "Trois algorithmes comparés, un retenu", cards3 + defs,
                             "Les algorithmes (40 s). Nous avons comparé trois modèles. La régression logistique additionne l’effet de chaque variable et le transforme en probabilité : simple et lisible. La Random Forest fait voter 400 arbres de décision. LightGBM, un gradient boosting, construit 350 arbres l’un après l’autre, chacun corrigeant les erreurs des précédents. Nous retenons LightGBM : à égalité en test, mais le meilleur et le plus stable en validation croisée, rapide, et explicable exactement. Nous lui avons imposé une contrainte monotone : plus de temps passé sur le site ne peut jamais faire baisser le score.", gap=30))

# ------------------------------------------------------------------ 6. SHAP
imp = M["global_importance"][:6]
mx = imp[0]["importance"]
ib = "".join(
    f'<div style="display:flex;flex-direction:row;align-items:center;gap:16px"><p style="width:330px;font-size:25px;text-align:right">{i["label"]}</p>'
    f'<div style="display:flex;width:{int(i["importance"] / mx * 330)}px;height:36px;background:#1F5FAE;border-radius:6px"></div>'
    f'<p style="font-size:22px;color:#4A5568">{fr(i["importance"], 2)}</p></div>' for i in imp)
ex = box('<p style="font-size:22px;letter-spacing:2px;text-transform:uppercase;color:#B8441A;font-weight:600">Exemple : Omar Alaoui, score 99/100</p>'
         '<p style="font-size:28px;line-height:1.7;color:#14213D"><span style="color:#1A8A5A;font-weight:600">↑</span> Situation professionnelle : en poste<br>'
         '<span style="color:#1A8A5A;font-weight:600">↑</span> Temps passé sur le site : 27 min<br>'
         '<span style="color:#1A8A5A;font-weight:600">↑</span> Spécialisation visée : marketing et digital</p>'
         '<p style="font-size:26px;line-height:1.4;color:#4A5568"><b style="color:#14213D">Action recommandée</b> : appeler dans l’heure ; proposer le format soir et week-end et une prise en charge employeur.</p>')
body = ('<div style="display:flex;flex-direction:row;gap:56px">'
        '<div style="width:760px;display:flex;flex-direction:column;gap:22px">'
        + card("TreeSHAP", "Méthode qui décompose chaque score en <b>contributions des variables</b> : de combien chacune fait monter (↑) ou baisser (↓) la probabilité. Nous affichons les 3 plus fortes, en français.")
        + ex.replace("display:flex;flex-direction:column;gap:12px;", "display:flex;flex-direction:column;gap:12px;", 1)
        + '</div><div style="flex:1;display:flex;flex-direction:column;gap:14px"><p style="font-size:22px;color:#6B7280">Ce qui pèse le plus en moyenne (contribution |SHAP|)</p>'
        + ib + '<p style="font-size:25px;line-height:1.4;color:#4A5568;margin-top:8px">Pourquoi c’est important : un commercial n’appliquera pas un score qu’il ne comprend pas, et les raisons l’aident à personnaliser l’appel.</p></div></div>')
write("shap", section("shap", "2 · Données et méthode", "Expliquer chaque score : pourquoi ce lead est chaud", body,
                      "L’explicabilité (35 s). Un score seul ne suffit pas : un commercial n’appliquera pas une note qu’il ne comprend pas. Avec TreeSHAP, chaque score est décomposé en contributions des variables. Pour Omar, score 99 : il est en poste, il a passé 27 minutes sur le site et il vise le marketing. Le système en déduit l’action : l’appeler dans l’heure et lui proposer le format soir et week-end. À droite, ce qui pèse le plus en moyenne : le temps passé sur le site, puis la situation professionnelle, puis l’origine du lead."))

# ------------------------------------------------------------------ 7. Intégration EspoCRM
st3 = [("1", "Configuration automatique", "setup_espocrm.py crée <b>19 champs IA</b> (score, segment, raisons, action, UTM, date du consentement), le panneau « Scoring IA », le tri par score et un <b>utilisateur API</b> sans droit de suppression."),
       ("2", "API REST : formulaire → fiche", "Notre API envoie <span style=\"font-family:'Courier New', monospace\">POST /api/v1/Lead</span> avec la clé API : la fiche est créée avec son score, une note explicative et, si le lead est chaud, une tâche « Appeler dans l’heure »."),
       ("3", "Webhook : saisie manuelle → score", "Quand un commercial crée un lead à la main, EspoCRM prévient notre API par un <b>webhook</b> signé (HMAC-SHA256). Le lead est scoré en ≈ 40 s.")]
lst = "".join(
    f'<div style="display:flex;flex-direction:row;gap:20px;align-items:flex-start"><p style="{H};width:52px;height:52px;flex:none;border-radius:50%;background:#14213D;color:#F6F4EF;font-size:26px;font-weight:600;line-height:52px;text-align:center">{n}</p>'
    f'<div style="display:flex;flex-direction:column;gap:6px"><p style="font-size:31px;font-weight:600">{t}</p><p style="font-size:25px;line-height:1.4;color:#4A5568">{d}</p></div></div>'
    for n, t, d in st3)
body = ('<div style="display:flex;flex-direction:row;gap:48px"><div style="flex:1;display:flex;flex-direction:column;gap:26px">' + lst + '</div>'
        '<img src="assets/images/espocrm_lead_detail.png" alt="Fiche d’un prospect dans EspoCRM avec le panneau Scoring IA, les UTM, la date du consentement et la tâche Appeler dans l’heure" '
        'style="width:860px;height:620px;object-fit:contain;border-radius:12px;border:1px solid #DDD8CC;background:#FFFFFF"></div>')
write("integration", section("integration", "2 · Données et méthode", "Comment le score arrive dans EspoCRM", body,
                             "L’intégration (40 s). Trois mécanismes relient notre IA à EspoCRM. Un : un script configure EspoCRM automatiquement, avec 19 champs IA, un panneau Scoring IA sur la fiche, le tri par score et un utilisateur API qui ne peut rien supprimer. Deux : quand un prospect remplit le formulaire, notre API crée la fiche par l’API REST d’EspoCRM, avec le score, une note qui l’explique et une tâche urgente si le lead est chaud. Trois : quand un commercial saisit un lead à la main, EspoCRM prévient notre API par un webhook signé, et le lead est scoré automatiquement.",
                             footer_left="Testé avec EspoCRM 9.2.7 sous Docker"))

# ------------------------------------------------------------------ 8. Comparaison CRM (remplace outils)
rows = [["", "EspoCRM <span style=\"color:#B8441A\">(retenu)</span>", "Odoo Community", "HubSpot CRM gratuit"],
        ["Type", "CRM open source léger", "ERP modulaire avec un module CRM", "CRM en ligne"],
        ["Coût", "Gratuit (AGPLv3), utilisateurs illimités ; cloud dès 15 $/utilisateur/mois", "Gratuit (open source), auto-hébergé", "Gratuit avec limites ; fonctions avancées payantes"],
        ["Hébergement", "Chez nous (Docker) : données maîtrisées, loi 09-08", "Chez nous", "Chez HubSpot (cloud)"],
        ["API", "REST + clé API, champs et webhooks créés par l’API", "XML-RPC / JSON-RPC", "REST via une application privée"],
        ["Pour notre cas", "Simple à brancher sur un modèle externe, installé en une commande", "Plus complet, mais plus lourd à déployer", "Scoring prédictif réservé aux offres payantes"]]
tr = []
for i, r in enumerate(rows):
    tds = []
    for j, c in enumerate(r):
        w = "width:250px;" if j == 0 else ""
        bg = "background:#FBEDE5;" if j == 1 and i > 0 else ""
        fw = "font-weight:600;" if (i == 0 or j == 0) else ""
        tds.append(f'<{"th" if i == 0 else "td"} style="{w}{bg}{fw}font-size:23px;line-height:1.35;padding:12px 16px;border-bottom:1px solid #DDD8CC;text-align:left;vertical-align:top">{c}</{"th" if i == 0 else "td"}>')
    tr.append("<tr>" + "".join(tds) + "</tr>")
tbl = '<table style="width:100%;border-collapse:collapse;color:#14213D">' + "".join(tr) + '</table>'
tools = ('<div style="display:flex;flex-direction:row;gap:36px">'
         + card("Python", "pandas, scikit-learn, LightGBM, SHAP", psize=22) + card("FastAPI", "API temps réel et webhook", psize=22)
         + card("Docker", "EspoCRM + MariaDB en une commande", psize=22) + card("GitHub", "code, notebook, données, tests", psize=22) + '</div>')
write("outils", section("outils", "2 · Données et méthode", "Pourquoi EspoCRM ? Comparaison de trois CRM", tbl + tools,
                        "Les outils (30 s). Le module recommande EspoCRM pour notre sujet, et nous l’avons comparé à Odoo et à HubSpot. EspoCRM est open source et gratuit sans limite d’utilisateurs ; il s’héberge chez nous avec Docker, ce qui aide pour la loi 09-08 ; et son API REST est très simple : une clé API suffit, et on peut créer les champs et les webhooks par l’API. Odoo est plus complet mais plus lourd à déployer ; HubSpot est hébergé chez eux et son scoring prédictif est payant. Nous avons vérifié l’offre d’EspoCRM sur son site le 2 novembre 2026.",
                        footer_left="Offre EspoCRM vérifiée le 2/11/2026 sur espocrm.com", gap=30))

# ------------------------------------------------------------------ 9. Gains
g = {x["pct_leads"]: x for x in M["gains"]}
tbl = '<table style="border-collapse:collapse;color:#14213D;width:100%">' + \
      '<tr>' + "".join(f'<th style="font-size:22px;padding:10px 12px;border-bottom:2px solid #14213D;text-align:left">{h}</th>' for h in ["Leads appelés", "Inscrits captés", "Au hasard"]) + '</tr>' + \
      "".join(f'<tr><td style="font-size:25px;padding:10px 12px;border-bottom:1px solid #DDD8CC">{p} %</td><td style="font-size:25px;padding:10px 12px;border-bottom:1px solid #DDD8CC;font-weight:600">{fr(g[p]["pct_conversions"])} %</td><td style="font-size:25px;padding:10px 12px;border-bottom:1px solid #DDD8CC;color:#6B7280">{p} %</td></tr>'
              for p in [10, 20, 30, 50]) + '</table>'
body = ('<div style="display:flex;flex-direction:row;gap:56px">'
        '<img src="assets/images/gains_curve.png" alt="Courbe de gains cumulés : en appelant 30 % des leads par score, on capte 62 % des inscrits" style="width:820px;height:601px;object-fit:contain;border-radius:12px;background:#FFFFFF;border:1px solid #DDD8CC">'
        '<div style="flex:1;display:flex;flex-direction:column;gap:26px">'
        + card("Comment la lire", "On trie les leads du meilleur score au plus faible et on mesure la part des futurs inscrits trouvés en appelant les premiers.")
        + tbl
        + card("Lift", f"En appelant 30 % des leads, on capte {fr(g[30]['pct_conversions'])} % des inscrits au lieu de 30 % : × {fr(PM['lift_top30'])}.", "#D9541E")
        + '</div></div>')
write("gains", section("gains", "4 · Résultats", "La courbe de gains : trouver les inscrits en moins d’appels", body,
                       f"La courbe de gains (30 s). C’est le graphique le plus parlant pour un directeur commercial. On trie les leads du meilleur score au plus faible. En appelant seulement les 30 % les mieux notés, on trouve {fr(g[30]['pct_conversions'])} % de tous les futurs inscrits, alors qu’au hasard on en trouverait 30 %. En appelant la moitié des leads, on en trouve {fr(g[50]['pct_conversions'])} %. C’est ce qu’on appelle le lift : ici, il vaut environ 2."))

# ------------------------------------------------------------------ 10. Conclusion
body = ('<div style="display:flex;flex-direction:row;gap:56px">'
        '<div style="width:820px;display:flex;flex-direction:column;gap:24px">'
        '<p style="font-size:34px;line-height:1.45;color:#14213D">Avec des outils <b>gratuits</b> et un modèle <b>honnête</b>, une école peut appeler d’abord les bons prospects : '
        f'<b>{fr(PM["hot_conv_rate"])} %</b> d’inscription chez les leads « Chaud » et <b>+{fr(CS["gain_pct"], 0)} %</b> d’inscriptions avec la même équipe.</p>'
        '<p style="font-size:29px;line-height:1.45;color:#4A5568">Le prototype est complet : site vitrine, modèle explicable, CRM alimenté en temps réel, webhook signé, file d’attente en cas de panne et 18 tests automatiques.</p>'
        '</div><div style="flex:1;display:flex;flex-direction:column;gap:20px;background:#FFFFFF;border:1px solid #DDD8CC;border-radius:18px;padding:30px 34px">'
        '<p style="font-size:22px;letter-spacing:2px;text-transform:uppercase;color:#B8441A;font-weight:600">Perspectives</p>'
        '<p style="font-size:28px;line-height:1.6;color:#14213D">• Réentraîner sur des leads marocains réels<br>• Envoyer la brochure et une séquence de nurturing automatiquement (Brevo)<br>'
        '• Prévenir le conseiller d’un lead chaud (n8n, Telegram)<br>• Mesurer le tracking côté serveur (Matomo)<br>• Comparer en pratique avec Odoo et HubSpot<br>• Chatbot de qualification en français et en darija</p>'
        '</div></div>')
write("conclusion", section("conclusion", "5 · Conclusion", "Conclusion et perspectives", body,
                            "Conclusion (20 s). En résumé, avec des outils gratuits et un modèle honnête, une école peut appeler d’abord les bons prospects : 80 % d’inscription chez les leads chauds et 70 % d’inscriptions en plus avec la même équipe. Pour aller plus loin : réentraîner sur des données marocaines, automatiser l’envoi de la brochure et le nurturing, prévenir le conseiller en temps réel, et comparer en pratique avec Odoo et HubSpot."))

# ------------------------------------------------------------------ 11. À retenir
nums = [("9 240", "leads réels (X Education, Kaggle)"), ("38,5 %", "taux d’inscription moyen"), (fr(PM["test_auc"], 3), "AUC du modèle, sans fuite (objectif 0,85)"),
        ("0,976 · 0,888", "AUC trompeuses avec les colonnes qui fuient"), (f"{fr(PM['hot_conv_rate'])} %", "d’inscription chez les leads « Chaud » (score ≥ 70)"),
        (f"+{fr(CS['gain_pct'], 0)} %", "d’inscriptions à nombre d’appels égal"), (f"{fr(PM['top30_share_conversions'])} %", "des inscrits captés en appelant 30 % des leads"),
        ("19 · 18", "champs IA dans EspoCRM · tests automatiques")]
nl = "".join(f'<div style="display:flex;flex-direction:row;gap:18px;align-items:baseline"><p style="{H};width:250px;font-size:34px;font-weight:600;color:#F2A07B">{a}</p>'
             f'<p style="font-size:25px;line-height:1.3;color:#DCE2EE">{b}</p></div>' for a, b in nums)
terms = [("Lead scoring", "note de 0 à 100 = probabilité qu’un prospect s’inscrive"), ("AUC", "qualité du classement : 0,5 = hasard, 1 = parfait"),
         ("Fuite de données", "variable connue seulement après l’événement à prédire"), ("TreeSHAP", "contribution de chaque variable à un score"),
         ("Webhook", "message envoyé automatiquement par EspoCRM à notre API"), ("HMAC", "signature qui prouve qu’un webhook vient bien d’EspoCRM"),
         ("UTM", "paramètres d’un lien qui indiquent la campagne d’origine"), ("Nurturing", "séquence de messages pour faire mûrir un lead froid")]
tl = "".join(f'<p style="font-size:25px;line-height:1.4;color:#DCE2EE"><b style="color:#F6F4EF">{a}</b> : {b}</p>' for a, b in terms)
body = ('<div style="display:flex;flex-direction:row;gap:64px">'
        '<div style="flex:1;display:flex;flex-direction:column;gap:14px"><p style="font-size:22px;letter-spacing:2px;text-transform:uppercase;color:#F2A07B;font-weight:600">Les chiffres</p>' + nl + '</div>'
        '<div style="flex:1;display:flex;flex-direction:column;gap:14px"><p style="font-size:22px;letter-spacing:2px;text-transform:uppercase;color:#F2A07B;font-weight:600">Les notions</p>' + tl + '</div></div>')
write("retenir", section("retenir", "À retenir", "L’essentiel en une page", body,
                         "À retenir (15 s). Cette diapositive résume les chiffres et les notions clés du projet, pour que chacun puisse les retrouver.",
                         dark=True, gap=30))
print("ok")
