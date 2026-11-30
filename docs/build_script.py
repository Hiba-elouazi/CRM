# -*- coding: utf-8 -*-
"""Génère docs/Script_presentation.pdf : le texte exact à dire, diapo par diapo (Hiba 10 min, Nourhane 10 min).

  python docs/build_script.py
"""
from __future__ import annotations

from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.fonts import addMapping
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (BaseDocTemplate, Frame, KeepTogether, PageBreak, PageTemplate, Paragraph,
                                Spacer, Table, TableStyle)

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "Script_presentation.pdf"

BASE, BOLD, ITAL = "Helvetica", "Helvetica-Bold", "Helvetica-Oblique"
lib = Path("/usr/share/fonts/truetype/liberation/")
if (lib / "LiberationSans-Regular.ttf").exists():
    for n, f in [("LS", "Regular"), ("LS-B", "Bold"), ("LS-I", "Italic"), ("LS-BI", "BoldItalic")]:
        pdfmetrics.registerFont(TTFont(n, str(lib / f"LiberationSans-{f}.ttf")))
    addMapping("LS", 0, 0, "LS"); addMapping("LS", 1, 0, "LS-B"); addMapping("LS", 0, 1, "LS-I"); addMapping("LS", 1, 1, "LS-BI")
    BASE, BOLD, ITAL = "LS", "LS-B", "LS-I"

NAVY, ACCENT, TEAL = colors.HexColor("#14213D"), colors.HexColor("#C8552F"), colors.HexColor("#0F7B6C")
GREY, LINE = colors.HexColor("#5B6475"), colors.HexColor("#D5DAE1")
HIBA_C, NOUR_C = colors.HexColor("#1F5FAE"), colors.HexColor("#C8552F")

st = {
    "say": ParagraphStyle("say", fontName=BASE, fontSize=12.6, leading=19, textColor=colors.HexColor("#1B1B1A"), spaceAfter=7),
    "act": ParagraphStyle("act", fontName=BOLD, fontSize=11, leading=15, textColor=colors.HexColor("#7A3A12")),
    "small": ParagraphStyle("small", fontName=BASE, fontSize=9.6, leading=13, textColor=GREY),
    "h1": ParagraphStyle("h1", fontName=BOLD, fontSize=20, leading=25, textColor=NAVY, spaceAfter=6),
    "body": ParagraphStyle("body", fontName=BASE, fontSize=11, leading=16, textColor=colors.HexColor("#1B1B1A"), spaceAfter=5),
    "q": ParagraphStyle("q", fontName=BOLD, fontSize=11, leading=15, textColor=NAVY, spaceBefore=5),
    "a": ParagraphStyle("a", fontName=BASE, fontSize=10.6, leading=15, textColor=colors.HexColor("#1B1B1A"), spaceAfter=3),
}


def head(num, title, dur, who_color):
    t = Table([[Paragraph(f"<font color='white'><b>Diapo {num}</b></font>", ParagraphStyle("x", fontName=BOLD, fontSize=11, leading=14)),
                Paragraph(f"<b>{title}</b>", ParagraphStyle("y", fontName=BOLD, fontSize=12, leading=15, textColor=NAVY)),
                Paragraph(f"<font color='#5B6475'>{dur}</font>", ParagraphStyle("z", fontName=BASE, fontSize=10.5, leading=14, alignment=2))]],
              colWidths=[2.1 * cm, 12.2 * cm, 2.7 * cm])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (0, 0), who_color), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                           ("LINEBELOW", (0, 0), (-1, 0), 1, LINE), ("TOPPADDING", (0, 0), (-1, -1), 5),
                           ("BOTTOMPADDING", (0, 0), (-1, -1), 5), ("LEFTPADDING", (0, 0), (0, 0), 7)]))
    return t


def action(text):
    t = Table([[Paragraph("► " + text, st["act"])]], colWidths=[17 * cm])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#FDF1E8")),
                           ("LINEBEFORE", (0, 0), (0, -1), 3, ACCENT), ("LEFTPADDING", (0, 0), (-1, -1), 9),
                           ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5)]))
    return t


def slide(num, title, dur, color, parts):
    flow = [head(num, title, dur, color), Spacer(1, 6)]
    for p in parts:
        if p.startswith("!"):
            flow += [action(p[1:]), Spacer(1, 5)]
        else:
            flow.append(Paragraph(p, st["say"]))
    return KeepTogether(flow + [Spacer(1, 10)])


def on_page(c, doc):
    c.saveState()
    w, h = A4
    c.setFont(BASE, 8.5); c.setFillColor(GREY)
    c.drawString(2 * cm, h - 1.2 * cm, "Script de présentation · Lead scoring IA connecté à EspoCRM")
    c.drawRightString(w - 2 * cm, h - 1.2 * cm, "Hiba El Ouazi · Nourhane Elhouari")
    c.drawRightString(w - 2 * cm, 1.0 * cm, f"Page {doc.page}")
    c.restoreState()


H, N = HIBA_C, NOUR_C
HIBA = [
    (1, "Couverture", "15 s", ["Bonjour Madame, bonjour à tous. Je suis Hiba El Ouazi, et voici Nourhane Elhouari. "
     "Notre projet s’intitule « Appeler d’abord ceux qui vont s’inscrire ». C’est un système de <b>lead scoring prédictif par "
     "intelligence artificielle</b>, connecté au CRM open source <b>EspoCRM</b>."]),
    (2, "Plan", "10 s", ["Notre présentation suit cinq parties. Je vous présente d’abord le contexte, puis les données et le modèle "
     "d’intelligence artificielle, et enfin les résultats chiffrés. Ensuite, Nourhane vous présentera l’intégration avec EspoCRM, "
     "une démonstration en direct, puis les limites et les perspectives."]),
    (3, "Le parcours d’un prospect", "40 s", [
        "Commençons par le contexte : une école de formation privée au Maroc. Le parcours de ses futurs étudiants se fait en cinq étapes.",
        "<b>Un</b>, l’acquisition : publicité Google, référencement naturel, réseaux sociaux ou recommandation. "
        "<b>Deux</b>, elle visite le site. <b>Trois</b>, elle remplit un formulaire : à ce moment-là, elle devient un <b>lead</b>, c’est-à-dire un prospect "
        "qui a laissé ses coordonnées. <b>Quatre</b>, un conseiller l’appelle pour évaluer son intérêt : c’est la <b>qualification</b>. "
        "<b>Cinq</b>, si elle est convaincue, elle s’inscrit.",
        "Toutes ces informations sont gérées dans un <b>CRM</b>, un logiciel de gestion de la relation client. Notre projet intervient à l’étape quatre, la qualification."]),
    (4, "Le problème : l’ordre d’arrivée", "35 s", [
        "Le problème est le suivant. Aujourd’hui, les conseillers rappellent les leads <b>dans l’ordre d’arrivée</b>. Or, dans nos données, "
        "seulement <b>38,5 %</b> des leads finissent par s’inscrire. Plus de six appels sur dix sont donc passés à des personnes qui ne s’inscriront pas.",
        "Pendant ce temps, les prospects motivés attendent, et un lead chaud rappelé trop tard part chez un concurrent. "
        "D’où notre question : <b>avec la même équipe, qui faut-il appeler en premier ?</b>"]),
    (5, "Le lead scoring", "40 s", [
        "La réponse s’appelle le <b>lead scoring</b> : attribuer à chaque prospect une note qui reflète sa probabilité de devenir client.",
        "Il existe deux approches. L’approche <b>classique, par règles</b> : des points donnés à la main, par exemple plus dix si la personne est en poste ; "
        "c’est subjectif et figé. L’approche <b>prédictive</b>, que nous avons choisie : un modèle d’intelligence artificielle apprend sur "
        "l’historique réel des inscriptions et donne une probabilité, que nous transformons en <b>score de 0 à 100</b>, avec les raisons du score.",
        "Les grands CRM comme HubSpot ou Salesforce proposent ce service, mais surtout dans leurs offres payantes. Notre apport : le même service, <b>gratuit</b>, avec un CRM open source."]),
    (6, "Les objectifs mesurables", "30 s", [
        "Nous nous sommes fixé trois objectifs mesurables. <b>Classer</b> correctement les leads, avec une AUC supérieure à 0,85 : nous obtenons <b>0,861</b>. "
        "<b>Prioriser</b> : doubler le taux de conversion des leads appelés en premier : nous obtenons <b>fois 2,1</b>. "
        "Et <b>agir</b> : faire arriver le score là où travaillent les commerciaux, dans EspoCRM, en temps réel : c’est fait.",
        "Le projet relie trois notions du cours : le parcours client, le CRM, et le SEO et le SEA."]),
    (7, "Les données", "35 s", [
        "Nos données : un jeu <b>public et réel</b>, publié sur Kaggle : <b>9 240 leads</b> anonymisés d’une école de "
        "formation en ligne, X Education, avec 37 colonnes. À prédire : le lead s’est-il inscrit, oui ou non ?",
        "Nous avons gardé <b>75 %</b> des leads pour l’entraînement et mis de côté <b>25 %</b>, soit 2 310 leads, pour le test final : le modèle ne les "
        "voit jamais pendant l’apprentissage. Au final, nous retenons <b>10 variables</b> : comportement web, profil, acquisition et consentements."]),
    (8, "Ce que disent les données", "40 s", [
        "L’exploration des données donne trois enseignements.",
        "Premièrement, <b>le profil compte</b> : les professionnels en poste s’inscrivent à <b>91,6 %</b>, contre 38,5 % en moyenne. "
        "Deuxièmement, <b>la source compte</b> : une recommandation d’un ancien convertit à près de <b>92 %</b>, alors que le chat du site ne convertit qu’à "
        "<b>25,5 %</b>. Utile pour répartir le budget marketing.",
        "Troisièmement, <b>ne pas répondre est un signal</b> : quand la situation professionnelle n’est pas renseignée, seulement <b>13,8 %</b> des leads "
        "s’inscrivent. C’est pourquoi la valeur par défaut « Select » est traitée comme « non renseigné »."]),
    (9, "Le pipeline étape par étape", "45 s", [
        "Notre méthode tient en dix étapes, chacune étant une fonction de notre code.",
        "On <b>charge</b> les données, on les <b>nettoie</b>, on <b>retire neuf colonnes qui fuient</b>, j’y reviens juste après, on construit nos "
        "<b>dix variables</b> et on les <b>prépare</b> : logarithme et standardisation pour les nombres, encodage one-hot pour les catégories.",
        "On <b>découpe</b> en entraînement et test. On <b>compare</b> deux références sans IA et trois modèles, en validation croisée à cinq plis. "
        "On <b>explique</b> chaque score avec TreeSHAP, on calcule le score, le segment et l’action, et enfin le modèle est <b>servi en temps réel</b> par notre API."]),
    (10, "Les deux fuites de données", "50 s", [
        "C’est le point le plus important de notre lecture critique : la <b>fuite de données</b>. Une fuite, c’est une variable qui contient une "
        "information qu’on ne connaît qu’<b>après</b> l’événement à prédire. Nous en avons trouvé deux.",
        "La première est <b>flagrante</b> : les colonnes Tags et Lead Quality sont remplies par le commercial <b>après l’appel</b>, avec des valeurs comme "
        "« Closed by Horizzon », qui veut dire « inscrit ». Avec elles, le modèle atteint une AUC de <b>0,976</b> : c’est spectaculaire, mais c’est de la triche.",
        "La seconde est <b>subtile</b> : la colonne Last Activity est la dernière activité à la date d’export, souvent une action du commercial, "
        "comme un SMS envoyé. Avec elle, on obtient <b>0,888</b>.",
        "Nous avons exclu les deux. Notre modèle n’utilise que ce qu’on sait avant d’appeler : <b>0,861</b>. C’est "
        "le chiffre honnête, celui qu’on obtiendrait vraiment en entreprise."]),
    (11, "Trois algorithmes comparés", "50 s", [
        "Nous avons comparé trois algorithmes. La <b>régression logistique</b> additionne l’effet de chaque variable et le transforme en probabilité : "
        "simple et lisible, elle obtient <b>0,846</b>. La <b>Random Forest</b>, ou forêt aléatoire, fait voter 400 arbres de décision : <b>0,861</b>. "
        "Et <b>LightGBM</b>, un algorithme de gradient boosting, construit 350 arbres l’un après l’autre, chaque arbre corrigeant les erreurs des "
        "précédents : <b>0,861</b> également.",
        "Nous retenons <b>LightGBM</b>, parce qu’il est le meilleur et le plus stable en validation croisée, avec <b>0,880</b>. La <b>validation "
        "croisée</b> : on apprend sur quatre cinquièmes des données et on teste sur le dernier, cinq fois de suite ; c’est plus fiable qu’un seul test.",
        "Enfin, nous avons imposé une <b>contrainte monotone</b> : plus de temps passé sur le site ne peut jamais faire baisser le score."]),
    (12, "Expliquer chaque score (TreeSHAP)", "40 s", [
        "Un commercial n’appliquera pas une note qu’il ne comprend pas. Nous utilisons donc <b>TreeSHAP</b>, qui décompose chaque score en "
        "<b>contributions des variables</b>.",
        "Par exemple, Omar obtient <b>99 sur 100</b> parce qu’il est en poste, qu’il a passé 27 minutes sur le site et qu’il vise le marketing. "
        "Action recommandée : l’appeler dans l’heure et lui proposer le format soir et week-end.",
        "À droite, ce qui pèse le plus en moyenne : le <b>temps passé sur le site</b>, puis la <b>situation professionnelle</b>, puis l’<b>origine du lead</b>."]),
    (13, "Résultats des modèles", "35 s", [
        "Voici les résultats sur les 2 310 leads de test. Sans scoring, l’AUC vaut <b>0,5</b> : c’est le hasard. La règle simple, trier par temps "
        "passé sur le site, donne <b>0,649</b>. Nos trois modèles font beaucoup mieux, autour de <b>0,85 à 0,86</b>.",
        "Les lignes grisées sont les modèles qui trichent avec les fuites : nous les écartons."]),
    (14, "Les segments Chaud, Tiède, Froid", "35 s", [
        "Le score est découpé en trois segments, chacun avec une règle d’action.",
        "Les leads <b>Chaud</b>, avec un score de 70 ou plus, représentent 27 % des leads et s’inscrivent à <b>80,4 %</b> : c’est 2,1 fois la "
        "moyenne, et ils apportent 55 % de toutes les inscriptions. On les appelle dans l’heure. Les <b>Tiède</b> s’inscrivent à 56 % : relance sous "
        "48 heures. Les <b>Froid</b>, 60 % des leads, ne s’inscrivent qu’à 16 % : on ne les appelle pas tout de suite, on leur envoie une séquence "
        "d’e-mails, ce qu’on appelle le <b>nurturing</b>."]),
    (15, "La courbe de gains", "35 s", [
        "La courbe de gains : on trie les leads du meilleur score au plus faible.",
        "En appelant seulement les <b>30 %</b> les mieux notés, on trouve <b>62,1 %</b> de tous les futurs inscrits, alors qu’au hasard on n’en "
        "trouverait que 30 %. En appelant la moitié, on en trouve <b>85 %</b>. C’est ce qu’on appelle le <b>lift</b> : ici, il vaut environ deux."]),
    (16, "L’impact métier", "30 s", [
        "Traduisons cela en inscriptions. Prenons 100 nouveaux leads par jour, et deux commerciaux qui passent 25 appels chacun. Dans l’ordre "
        "d’arrivée, ils obtiennent <b>19,2</b> inscriptions par jour. En appelant les 50 meilleurs scores, ils en obtiennent <b>32,7</b> : soit "
        "<b>70 % d’inscriptions en plus</b>, avec exactement le même effort. C’est une simulation, à confirmer en entreprise par un test A/B.",
        "Je laisse maintenant la parole à Nourhane, qui va vous montrer comment tout cela fonctionne dans le CRM."]),
]

NOUR = [
    (17, "L’architecture", "50 s", [
        "Merci Hiba. Voici comment notre modèle est intégré dans un vrai système.",
        "Tout part du <b>site web</b> : le prospect remplit le formulaire, et le site envoie aussi son comportement : nombre de visites, temps passé, "
        "pages vues. Ces données arrivent à notre <b>API de scoring</b>, écrite en Python avec FastAPI. L’API appelle le <b>modèle LightGBM</b>, qui "
        "renvoie la probabilité et les raisons.",
        "Puis l’API crée le prospect dans <b>EspoCRM</b> grâce à son API REST, avec une clé API dédiée. La fiche contient le score, le segment, les "
        "raisons, l’action recommandée, une note, et une tâche « Appeler dans l’heure » si le lead est chaud.",
        "Deuxième chemin : si un commercial saisit un lead à la main, par exemple après un salon, EspoCRM prévient notre API par un <b>webhook</b>, "
        "et le lead est scoré automatiquement."]),
    (18, "Pourquoi EspoCRM ? Comparaison de trois CRM", "45 s", [
        "Pourquoi EspoCRM ? Le module le recommande, et nous l’avons comparé à deux alternatives.",
        "<b>EspoCRM</b> est un CRM open source léger, gratuit, sans limite d’utilisateurs. Il s’installe chez nous avec Docker, ce qui garde les "
        "données en interne : c’est important pour la loi 09-08. Surtout, son API REST est très simple : une clé suffit, et on peut créer les champs "
        "et les webhooks directement par l’API.",
        "<b>Odoo Community</b> est plus complet, c’est un ERP, mais plus lourd à déployer pour un besoin de scoring. <b>HubSpot</b> est hébergé chez "
        "eux, et son scoring prédictif est réservé aux offres payantes.",
        "Offre vérifiée le 2 novembre : gratuit en auto-hébergement, 15 dollars par utilisateur et par mois en cloud."]),
    (19, "Comment le score arrive dans EspoCRM", "50 s", [
        "Concrètement, trois mécanismes relient notre IA à EspoCRM.",
        "<b>Un, la configuration automatique.</b> Un script crée dans EspoCRM <b>19 champs personnalisés</b> : le score, le segment, les raisons, "
        "l’action, les paramètres UTM et la date du consentement. Il ajoute un panneau « Scoring IA », trie la liste par score "
        "et crée un utilisateur API sans droit de suppression.",
        "<b>Deux, l’API REST.</b> Quand un prospect remplit le formulaire, notre API crée sa fiche avec une requête POST, en moins d’une seconde.",
        "<b>Trois, le webhook.</b> Un webhook, c’est un message qu’EspoCRM envoie automatiquement à notre API quand un événement se produit, ici la "
        "création d’un lead. Ce message est signé avec une <b>signature HMAC</b>, qui prouve qu’il vient bien d’EspoCRM. Le lead saisi à la main "
        "est alors scoré en une quarantaine de secondes."]),
    (20, "Le site vitrine", "35 s", [
        "Le point d’entrée, c’est le site d’une école fictive que nous avons créée : <b>Horizon Digital Academy</b>. Il est optimisé pour le "
        "référencement naturel : balises, données structurées, version mobile.",
        "Il mesure le comportement du visiteur et retient la campagne d’où il vient grâce aux <b>paramètres UTM</b>, ces paramètres ajoutés à un lien "
        "publicitaire. La case de consentement n’est pas cochée par défaut, conformément à la loi 09-08. Et le visiteur ne voit jamais son score : "
        "il reçoit seulement un message de remerciement.",
        "Passons maintenant à la démonstration."]),
    (21, "Démonstration en direct", "3 min", [
        "!Quitter le diaporama (Échap). Onglet du site ouvert sur localhost:8000/?demo=1&amp;utm_source=instagram&amp;utm_medium=paid&amp;utm_campaign=rentree2027, panneau de droite fermé.",
        "Voici le site. Une prospecte arrive depuis une publicité Instagram. Vous voyez le formulaire, et la case de consentement, qui n’est pas cochée.",
        "!Ouvrir « Vue commerciale (démo) » → cliquer « Cadre très engagé » → cliquer « Recevoir la brochure ».",
        "Ce panneau à droite n’existe que pour la démo : il montre ce que voit le commercial. Je choisis un profil de cadre très engagé et j’envoie. "
        "Le visiteur voit seulement un message de remerciement. Côté commercial : <b>99 sur 100, segment Chaud</b>, avec les trois raisons et "
        "l’action recommandée : appeler dans l’heure.",
        "!Cliquer « Ouvrir la fiche dans EspoCRM ».",
        "La fiche a été créée automatiquement dans EspoCRM : le panneau Scoring IA, les paramètres UTM, la date du consentement, et à droite, la "
        "tâche « Appeler dans l’heure », assignée au conseiller.",
        "!Revenir au site → « Envoyer une autre demande » → « Curieux de passage » → « Recevoir la brochure ».",
        "Maintenant, un curieux de passage : une seule visite, une minute sur le site. Score proche de zéro, segment Froid : pas d’appel, une "
        "séquence d’e-mails. Aucune tâche n’est créée : aucun temps perdu pour le commercial.",
        "!Dans EspoCRM : Prospects → « Créer un prospect » → un prénom et un nom, Temps sur le site (min) = 20, Situation professionnelle = Professionnel en poste → Enregistrer.",
        "Dernier cas : un lead reçu au téléphone ou sur un salon. Le commercial le saisit à la main dans EspoCRM. EspoCRM prévient notre API par le "
        "webhook signé.",
        "!Pendant l’attente (jusqu’à une minute) : cliquer « Prospects » pour montrer la liste.",
        "Pendant ce temps, voici la liste des prospects : elle est triée par score. Les commerciaux n’ont plus qu’à commencer par le haut.",
        "!Rouvrir la fiche du prospect créé et rafraîchir (F5).",
        "Et voilà : le lead a reçu son score tout seul, avec sa tâche, sans aucune saisie supplémentaire.",
        "!Si quelque chose ne marche pas : « Je vous montre la vidéo que nous avons enregistrée » et lancer la vidéo de secours. Puis revenir au diaporama (diapo 22)."]),
    (22, "Dans EspoCRM : prospects triés par score", "30 s", [
        "En résumé : la liste triée par score, et la fiche avec le panneau Scoring IA, les raisons et la tâche urgente. Les noms sont fictifs, "
        "car le jeu de données est anonyme."]),
    (23, "Un prototype robuste, sécurisé et testé", "45 s", [
        "Un prototype doit tenir en conditions réelles. Si EspoCRM tombe en panne, le lead est mis dans une <b>file d’attente</b> et envoyé "
        "automatiquement au retour : aucun prospect n’est perdu.",
        "Le webhook est protégé par un jeton secret et par la <b>signature HMAC</b> qu’EspoCRM calcule à chaque envoi. Le formulaire est protégé "
        "contre les robots et limité en nombre d’envois, et une fiche existante n’est jamais écrasée. ",
        "Tout cela est vérifié par <b>18 tests automatiques</b>, et nous avons testé la chaîne complète avec Docker, y compris une panne d’EspoCRM."]),
    (24, "Le tableau de bord", "30 s", [
        "Pour le directeur commercial, tout est réuni dans un <b>tableau de bord</b> : indicateurs clés, courbe de gains, segments, comparaison des "
        "modèles, et un <b>simulateur</b> qui montre comment le score change avec le profil. Un seul fichier, sans Internet."]),
    (25, "Les limites", "40 s", [
        "Quatre limites. Les <b>données</b> viennent d’une école indienne : au Maroc, il faut réentraîner le modèle sur l’historique de l’école.",
        "Le <b>biais</b> : le modèle apprend des décisions passées ; un profil peu rappelé hier risque d’être mal noté demain. On peut garder 10 % "
        "d’appels au hasard pour le mesurer.",
        "Le <b>droit</b> : au Maroc, la loi 09-08 et la CNDP imposent d’informer la personne, de déclarer le traitement et de garder un humain dans "
        "la décision. C’est notre cas : le score aide, mais c’est le commercial qui décide.",
        "Enfin, le <b>coût et la dérive</b> : héberger le service et réentraîner le modèle régulièrement."]),
    (26, "Trois recommandations pour une entreprise marocaine", "40 s", [
        "Nous faisons trois recommandations à une entreprise marocaine.",
        "<b>Un</b> : brancher le tracking web sur le CRM dès le premier jour, avec Google Analytics ou Matomo, parce que le temps passé et la source "
        "sont ce qui pèse le plus dans le score.",
        "<b>Deux</b> : fixer une règle de rappel par segment, Chaud en moins d’une heure, Tiède sous 48 heures, Froid en nurturing, et la mesurer dans "
        "le CRM : le gain vient autant de la vitesse que du modèle.",
        "<b>Trois</b> : utiliser WhatsApp Business pour les leads chauds, un canal très utilisé au Maroc, en respectant la CNDP."]),
    (27, "Conclusion et perspectives", "30 s", [
        "En conclusion : avec des outils gratuits et un modèle honnête, une école peut appeler d’abord les bons prospects : <b>80 % d’inscription</b> "
        "chez les leads chauds et <b>70 % d’inscriptions en plus</b> avec la même équipe.",
        "Perspectives : réentraîner sur des données marocaines, automatiser l’envoi de la brochure et des e-mails, et prévenir le conseiller en temps réel."]),
    (28, "À retenir", "15 s", [
        "Cette diapositive résume les chiffres et les notions clés de notre projet : vous pourrez la retrouver dans le support que nous vous avons envoyé."]),
    (29, "Merci", "10 s", [
        "Merci pour votre attention. Le code, le notebook et les données sont disponibles sur GitHub. Nous sommes prêtes pour vos questions."]),
]

QA = [
    ("Hiba", "Qu’est-ce que l’AUC ?", "C’est la probabilité que le modèle donne un meilleur score à un lead qui s’inscrit qu’à un lead qui ne "
     "s’inscrit pas. 0,5, c’est le hasard ; 1, c’est un classement parfait. Notre 0,861 veut dire qu’il classe correctement 86 paires sur 100."),
    ("Hiba", "Pourquoi LightGBM plutôt que Random Forest ?", "Ils sont à égalité en test, mais LightGBM est meilleur et plus stable en "
     "validation croisée, plus rapide, explicable exactement avec TreeSHAP, et il accepte la contrainte monotone sur le temps passé."),
    ("Hiba", "Pourquoi avoir exclu Last Activity ?", "Parce que c’est la dernière activité au moment de l’export, souvent une action du "
     "commercial, comme un SMS envoyé. Au moment de décider qui appeler, on ne la connaît pas encore."),
    ("Hiba", "Le modèle marchera-t-il au Maroc ?", "Les variables sont comportementales, donc transférables, mais il faut le réentraîner sur "
     "l’historique de l’école : notre code le fait en une commande."),
    ("Hiba", "Comment avez-vous choisi les seuils 70 et 40 ?", "À partir de la conversion observée par tranche de score et de la capacité "
     "d’appel : les Chaud convertissent à 80 %, les Froid à 16 %."),
    ("Nourhane", "Que se passe-t-il si EspoCRM est en panne ?", "Le lead est mis en file d’attente sur notre serveur et renvoyé "
     "automatiquement quand EspoCRM revient : aucun prospect n’est perdu. Nous l’avons testé."),
    ("Nourhane", "Le webhook est-il sécurisé ?", "Oui : un jeton secret dans l’adresse et une signature HMAC-SHA256 calculée par EspoCRM avec "
     "une clé secrète. Sans les deux, notre API refuse le message."),
    ("Nourhane", "Le visiteur reçoit-il la brochure par e-mail ?", "Pas dans le prototype : c’est le conseiller qui l’envoie, guidé par "
     "l’action recommandée. L’envoi automatique avec Brevo est notre prochaine étape."),
    ("Nourhane", "Et la loi 09-08 ?", "Consentement explicite non pré-coché, date du consentement stockée, données hébergées chez nous, "
     "utilisateur API sans droit de suppression, et un humain garde la décision. Il faudrait déclarer le traitement à la CNDP avant une mise en production."),
    ("Nourhane", "Pourquoi des noms marocains ?", "Le jeu de données est anonyme : nous générons des noms fictifs pour que la démo soit "
     "lisible, avec des e-mails en example.com."),
    ("Les deux", "Qui a fait quoi ?", "Hiba s’est occupée des données et du modèle ; Nourhane de l’intégration avec EspoCRM, du site et de la "
     "démonstration. Nous avons fait ensemble la lecture critique et les recommandations, et chacune peut répondre sur tout le projet."),
]

S = []
S.append(Paragraph("Script de présentation", st["h1"]))
S.append(Paragraph("Lead scoring prédictif par IA, connecté à EspoCRM · 20 minutes", ParagraphStyle("s", fontName=BASE, fontSize=13, leading=18, textColor=GREY)))
S.append(Spacer(1, 12))
_c = ParagraphStyle("c", fontName=BASE, fontSize=10.5, leading=13)
_b = ParagraphStyle("b", fontName=BOLD, fontSize=10.5, leading=13)
S.append(Table([["", Paragraph("Qui", _b), Paragraph("Diapos", _b), Paragraph("Parties", _b), Paragraph("Durée", _b)],
                ["", Paragraph("Hiba El Ouazi", _c), Paragraph("1 à 16", _c), Paragraph("Contexte, données, modèle d’IA, résultats", _c), Paragraph("≈ 10 min", _c)],
                ["", Paragraph("Nourhane Elhouari", _c), Paragraph("17 à 29", _c), Paragraph("Intégration EspoCRM, démonstration, robustesse, limites, conclusion", _c), Paragraph("≈ 10 min", _c)]],
               colWidths=[0.5 * cm, 3.6 * cm, 1.9 * cm, 8.8 * cm, 2.2 * cm],
               style=TableStyle([("FONTNAME", (0, 0), (-1, 0), BOLD), ("FONTNAME", (0, 1), (-1, -1), BASE), ("FONTSIZE", (0, 0), (-1, -1), 10.5),
                                 ("BACKGROUND", (0, 1), (0, 1), H), ("BACKGROUND", (0, 2), (0, 2), N),
                                 ("LINEBELOW", (0, 0), (-1, -1), 0.5, LINE), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                                 ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6)])))
S.append(Spacer(1, 12))
S.append(Paragraph("<b>Comment l’utiliser.</b> Le texte normal est à lire à voix haute, tel quel. Les encadrés orange marqués ► sont des "
                   "<b>actions</b> à faire, pas à lire. Le bandeau de chaque diapo indique son numéro et sa durée. Passez à la diapo suivante "
                   "quand le texte de la diapo est terminé. Lisez calmement : environ 130 mots par minute, avec une petite pause entre les diapos.", st["body"]))
S.append(Paragraph("<b>Les mots en gras</b> sont ceux à appuyer à l’oral : ce sont aussi les chiffres et les notions que la professeure "
                   "risque de reprendre dans le quiz.", st["body"]))
S.append(Spacer(1, 6))
S.append(Paragraph("<b>Avant de commencer</b> : EspoCRM et l’API lancés, onglet du site ouvert avec ?demo=1 et le lien UTM, EspoCRM connecté sur "
                   "« Prospects », vidéo de secours prête, diaporama en plein écran.", st["body"]))
S.append(PageBreak())

S.append(Paragraph("<font color='#1F5FAE'>Partie 1 · Hiba El Ouazi</font> (≈ 10 min, diapositives 1 à 16)", st["h1"]))
for n, t, d, parts in [(a, b, c, e) for a, b, c, e in HIBA]:
    S.append(slide(n, t, d, H, parts))
S.append(PageBreak())
S.append(Paragraph("<font color='#C8552F'>Partie 2 · Nourhane Elhouari</font> (≈ 10 min, diapositives 17 à 29)", st["h1"]))
for n, t, d, parts in NOUR:
    if n == 21:
        S.append(head(n, t, d, N)); S.append(Spacer(1, 6))
        for p in parts:
            S.append(action(p[1:]) if p.startswith("!") else Paragraph(p, st["say"]))
            S.append(Spacer(1, 4))
        S.append(Spacer(1, 10))
    else:
        S.append(slide(n, t, d, N, parts))
S.append(PageBreak())
S.append(Paragraph("Questions probables et réponses", st["h1"]))
S.append(Paragraph("Après la présentation, environ 5 minutes de questions. Chaque question indique qui répond en priorité.", st["body"]))
for who, q, a in QA:
    S.append(KeepTogether([Paragraph(f"{q} <font color='#5B6475'>({who})</font>", st["q"]), Paragraph(a, st["a"])]))

doc = BaseDocTemplate(str(OUT), pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=1.8 * cm, bottomMargin=1.6 * cm,
                      title="Script de présentation — Lead scoring IA connecté à EspoCRM", author="Hiba El Ouazi, Nourhane Elhouari")
doc.addPageTemplates([PageTemplate(id="p", frames=[Frame(2 * cm, 1.6 * cm, 17 * cm, A4[1] - 3.4 * cm, id="f")], onPage=on_page)])
doc.build(S)


def words(parts):
    import re
    return sum(len(re.sub(r"<[^>]+>", "", p).split()) for p in parts if not p.startswith("!"))


wh = sum(words(p) for *_, p in HIBA)
wn = sum(words(p) for *_, p in NOUR)
print(f"{OUT.relative_to(ROOT)} · Hiba {wh} mots (≈ {wh / 130:.1f} min) · Nourhane {wn} mots (≈ {wn / 130:.1f} min + manipulations de la démo)")
