# Lead scoring prédictif connecté à EspoCRM

**Équipe 12 — Hiba El Ouazi · Nourhane Elhouari** · Module Webmarketing et CRM · ENSAH, TDIA3, S5, 2026/2027 · Pr. Sara Ouald Chaib

[![Tests](https://github.com/Hiba-elouazi/CRM/actions/workflows/tests.yml/badge.svg)](https://github.com/Hiba-elouazi/CRM/actions/workflows/tests.yml)

> Un prospect remplit le formulaire du site d'une école. En moins d'une seconde, il reçoit un **score IA de 0 à 100**,
> un **segment** (Chaud / Tiède / Froid), les **3 raisons** de ce score en langage commercial et l'**action recommandée**,
> directement dans sa fiche EspoCRM. Les leads chauds déclenchent une tâche « Appeler dans l'heure ».

![Fiche lead dans EspoCRM](docs/screenshots/espocrm_lead_detail.png)

## Supports à envoyer

| Support | Fichier |
|---|---|
| **Fiche d'une page** (objectif, outils, résultats, liens) | [`docs/fiche_une_page.pdf`](docs/fiche_une_page.pdf) |
| **Diapositives (16)** | [`presentation/Equipe12_Lead_scoring_IA.pdf`](presentation/Equipe12_Lead_scoring_IA.pdf) |
| Notes de l'orateur (quoi dire, minutage) | [`presentation/notes_orateur.md`](presentation/notes_orateur.md) |
| **Notebook exécuté** | [`notebooks/01_lead_scoring.ipynb`](notebooks/01_lead_scoring.ipynb) |
| **Tableau de bord interactif** (hors ligne, un seul fichier) | [`dashboard/tableau_de_bord.html`](dashboard/tableau_de_bord.html) |
| Guide de démo pas à pas (jour J) | [`docs/GUIDE_DEMO.md`](docs/GUIDE_DEMO.md) |
| Données | [`data/raw/Leads.csv`](data/raw/Leads.csv) (public), [`data/processed/test_scored.csv`](data/processed/test_scored.csv) |

## Le problème

Une école de formation reçoit des centaines de leads (Google Ads, SEO, réseaux sociaux, recommandations, chat).
Les commerciaux les appellent **dans l'ordre d'arrivée** : seuls **38,5 %** s'inscrivent, et les meilleurs prospects
attendent pendant qu'on appelle des curieux. Objectif : **appeler d'abord ceux qui vont s'inscrire**.

## Résultats (jeu de test : 2 310 leads jamais vus par le modèle)

| Indicateur | Sans scoring | Avec scoring IA |
|---|---|---|
| AUC (capacité à classer les leads) | 0,500 | **0,861** |
| Taux de conversion des 30 % de leads appelés en premier | 38,5 % | **79,8 %** (×2,1) |
| Part des inscriptions captées en appelant 30 % des leads | 30 % | **62,1 %** |
| Inscriptions/jour avec 2 commerciaux (50 appels pour 100 leads) | 19,2 | **32,7** (+70 %) |

| Segment | Part des leads | Conversion réelle | Action |
|---|---|---|---|
| 🔴 Chaud (score ≥ 70) | 27 % | **80,4 %** | Appeler dans l'heure (tâche créée automatiquement) |
| 🟠 Tiède (40-69) | 13 % | 56,3 % | Relance e-mail + appel sous 48 h |
| 🔵 Froid (< 40) | 60 % | 16,1 % | Nurturing automatique, re-scoring à la prochaine visite |

![Courbe de gains](reports/figures/gains_curve.png)

### Comparaison des méthodes

| Méthode | AUC validation croisée (5 plis) | AUC test |
|---|---|---|
| Ordre d'arrivée (aucun scoring) | — | 0,500 |
| Règle simple : trier par temps passé sur le site | — | 0,649 |
| Régression logistique | 0,863 | 0,846 |
| Random Forest | 0,879 | 0,861 |
| **LightGBM (retenu)** | **0,880** | **0,861** |
| ⚠️ LightGBM *avec la dernière activité* (fuite subtile) | — | 0,888 |
| ⚠️ LightGBM *avec Tags et Lead Quality* (fuite flagrante) | — | 0,976 |

LightGBM est retenu pour son meilleur AUC en validation croisée (et le plus faible écart-type), sa rapidité, ses
explications exactes par lead (TreeSHAP) et sa **contrainte monotone** (plus de temps passé ne peut jamais faire
baisser le score). Il est à égalité avec la Random Forest en test.

### ⚠️ Deux fuites de données évitées

1. **Fuite flagrante** — `Tags`, `Lead Quality`, `Lead Profile`, `Asymmetrique*`, `Last Notable Activity` sont remplies par
   les commerciaux **après** l'appel (ex. « Closed by Horizzon » → 99 % de conversion). Avec elles : AUC 0,976, mais
   inutilisable.
2. **Fuite subtile** — `Last Activity` n'est pas la première action du prospect, c'est sa **dernière activité à la date
   d'export**, souvent une action du commercial : « SMS Sent » (63 % de conversion), « Had a Phone Conversation »,
   « Unreachable ». Avec elle : AUC 0,888. Nous l'avons aussi exclue du modèle (elle reste affichée dans le CRM, sans
   entrer dans le score).

Notre **0,861** est mesuré uniquement avec ce que l'on sait **avant** de décider qui appeler. Il dépasse notre objectif de 0,85.

## Architecture

```mermaid
flowchart LR
  A[Site vitrine + formulaire<br/>tracking visites, temps, pages, UTM] -->|POST /api/leads| B[API de scoring<br/>FastAPI]
  B --> M[Modèle LightGBM<br/>+ TreeSHAP]
  M --> B
  B -->|REST API + clé API| E[(EspoCRM 9.2.7)]
  B -. EspoCRM en panne .-> Q[File d'attente locale<br/>renvoi automatique]
  Q -.-> E
  E -->|webhook Lead.create<br/>jeton + signature HMAC| B
  C[Commercial saisit<br/>un lead à la main] --> E
  E --> K[Liste triée par score<br/>tâche « appeler &lt; 1 h »<br/>note explicative]
```

* **Temps réel** : le formulaire envoie le lead à l'API, qui calcule le score et l'explication puis crée le lead dans
  EspoCRM (champs personnalisés, UTM, date de consentement, note dans le flux, tâche urgente si Chaud).
* **Webhook** : un lead créé à la main dans EspoCRM (salon, téléphone) est scoré, attribué et reçoit sa tâche
  automatiquement (≈ 30 s, le temps que le démon d'EspoCRM envoie le webhook).
* **Lot** : `push_leads.py rescore` relit tous les leads du CRM et met leurs scores à jour.

### Le site vitrine (front-end)

`http://localhost:8000` sert le site d'une école fictive, **Horizon Digital Academy** : page d'accueil et page programme,
optimisées pour le SEO (balises, données structurées schema.org `EducationalOrganization`, `Course`, `FAQPage`), responsive.

* **Tracking réel et respectueux** (`api/static/tracking.js`) : nombre de visites, temps passé (onglet visible
  seulement), pages vues par visite et source d'acquisition (UTM ou site référent), stockés uniquement dans le
  navigateur et envoyés avec le formulaire.
* **Le visiteur ne voit jamais son score** : il reçoit un simple message de remerciement.
* **Vue commerciale de démo** : `http://localhost:8000/?demo=1` ouvre un panneau qui montre le score, les raisons,
  l'action recommandée et le lien vers la fiche EspoCRM, avec des profils types pour la démo.

![Site vitrine et vue commerciale](docs/screenshots/demo_form_result.png)

### Sécurité et robustesse

| Risque | Protection |
|---|---|
| Consentement non valable | Case **non cochée** par défaut, obligatoire côté serveur (loi 09-08), date stockée dans le CRM |
| Robots et spam | Champ piège invisible, limite de débit par adresse IP (10 demandes/min), validation stricte des champs |
| Écrasement d'une fiche existante | Un formulaire public ne modifie jamais le nom ou le téléphone d'un lead déjà connu : seul le score est mis à jour, et une note trace la nouvelle demande |
| Doublons | Pas de nouvelle tâche « appeler » si une tâche ouverte existe déjà |
| Webhook falsifié | Jeton secret dans l'URL **et** vérification de la signature HMAC-SHA256 calculée par EspoCRM (en-tête `X-Signature`) ; jeton masqué dans les journaux |
| EspoCRM en panne | Le lead est mis en **file d'attente locale** et renvoyé automatiquement : aucun prospect perdu |
| Fuite d'informations | Erreurs internes journalisées côté serveur, jamais renvoyées au visiteur ; score renvoyé seulement en mode démo |
| Secrets | Aucun mot de passe ni clé dans le dépôt (`.env` ignoré) ; utilisateur API à droits limités (pas de suppression) |

Tout cela est vérifié par **18 tests automatiques** (`tests/test_api.py`, avec un faux EspoCRM en mémoire), lancés à
chaque push par GitHub Actions.

## Données

**X Education Lead Scoring** (jeu public diffusé sur Kaggle ; copie utilisée : [`Leads.csv`](https://github.com/saptarshim7/Lead_Scoring_Case_Study)) :
9 240 leads réels anonymisés d'une école de formation en ligne, 37 colonnes, cible `Converted`.
10 variables retenues : comportement web (visites, temps, pages/visite), profil (situation professionnelle,
spécialisation), acquisition (origine, source), consentements (refus des e-mails, guide téléchargé, pays renseigné).
Les noms affichés dans le CRM sont des **pseudonymes générés** (le jeu de données est anonyme) et les e-mails
utilisent le domaine réservé `example.com`.

## Structure du dépôt

```
api/app.py                 API FastAPI (scoring, création dans EspoCRM, webhook signé, file d'attente)
api/static/                site vitrine (index.html, programme.html), tracking.js, app.js, site.css
src/features.py            préparation des données, exclusion des colonnes qui fuient
src/train.py               entraînement, comparaison, deux niveaux de fuite, indicateurs, figures
src/scoring.py             score 0-100, segments, explications TreeSHAP, action recommandée
src/espocrm_client.py      client REST EspoCRM (clé API)
src/crm_mapping.py         correspondance lead scoré -> champs EspoCRM
src/setup_espocrm.py       crée champs, mises en page, utilisateur API, webhook signé
src/push_leads.py          import / re-scoring en lot
tests/test_api.py          18 tests de l'API (faux EspoCRM)
notebooks/01_lead_scoring.ipynb   analyse complète, exécutée
models/                    modèle entraîné + metrics.json
reports/figures/           graphiques
docs/                      fiche d'une page, guide de démo, captures d'écran
docker-compose.yml         EspoCRM 9.2.7 + MariaDB + démon + API
presentation/              diapositives (PDF, HTML, sources), notes de l'orateur
dashboard/                 tableau de bord hors ligne, ses données et son script de construction
```

## Lancer le projet

Prérequis : Docker Desktop et Python 3.11 ou plus récent. Le pas à pas détaillé pour le jour J est dans
[`docs/GUIDE_DEMO.md`](docs/GUIDE_DEMO.md).

### Option A — Docker (EspoCRM + API)

```bash
cp .env.example .env                       # puis choisir les mots de passe dans .env
docker compose up -d                       # EspoCRM sur http://localhost:8080 (≈ 1 min au premier lancement)
pip install -r requirements.txt
python src/setup_espocrm.py --url http://localhost:8080      # champs IA, mises en page, utilisateur API
python src/push_leads.py import --limit 300                  # 300 leads de démo AVANT le webhook
python src/setup_espocrm.py --url http://localhost:8080 \
       --webhook-url http://scoring-api:8000/webhooks/espocrm/lead
docker compose restart scoring-api         # recharge la clé API et les secrets écrits dans .env
```
Puis ouvrir le site sur http://localhost:8000/?demo=1 et EspoCRM sur http://localhost:8080 → Prospects.

### Option B — API sur la machine (EspoCRM sous Docker ou installé ailleurs)

```bash
pip install -r requirements.txt
docker compose up -d espocrm-db espocrm espocrm-daemon        # ou un EspoCRM existant
python src/setup_espocrm.py --url http://localhost:8080
python src/push_leads.py import --limit 300
python src/setup_espocrm.py --url http://localhost:8080 \
       --webhook-url http://host.docker.internal:8000/webhooks/espocrm/lead
uvicorn api.app:app --host 0.0.0.0 --port 8000
```

> L'import se fait **avant** la création du webhook : sinon EspoCRM doit d'abord envoyer 300 événements.

> **Testé de bout en bout le 3 novembre 2026** avec Docker et EspoCRM 9.2.7 : installation, création des 19 champs,
> utilisateur API, webhook signé, import de 300 leads, formulaire en temps réel, lead saisi à la main scoré par le
> webhook en 36 à 41 s, panne d'EspoCRM puis reprise de la file d'attente. Ces tests ont fait apparaître deux problèmes,
> corrigés : la devise MAD sans taux de change faisait planter l'installation d'EspoCRM, et la file des webhooks
> (20 événements toutes les 2 min par défaut) retardait la démo de près de 30 min après un import.

### Tests et régénération

```bash
pip install -r requirements-dev.txt && pytest -q        # 18 tests
python src/train.py                                     # ré-entraîne (≈ 20 s), régénère métriques et figures
python dashboard/build_dashboard.py                     # régénère le tableau de bord
python presentation/build_presentation.py --pdf         # régénère les diapositives
pip install -r requirements-notebook.txt && python notebooks/build_notebook.py   # régénère le notebook
```

## Pourquoi EspoCRM

Proposé par le module pour l'équipe 12 et adapté au sujet : open source et gratuit (aucune limite d'utilisateurs,
auto-hébergé), **API REST simple** avec utilisateurs de type API et clé dédiée, champs personnalisés et mises en page
modifiables par API, webhooks natifs et signés, interface en français. Limite : pas de rapports avancés dans la version
gratuite (module payant « Advanced Pack »), d'où notre tableau de bord séparé.

## Limites

* **Données** : école indienne en ligne ; les comportements d'un public marocain peuvent différer → ré-entraîner sur les
  données de l'entreprise (quelques milliers de leads suffisent).
* **Biais** : le modèle apprend des décisions passées ; un profil peu appelé hier reste mal scoré. Garder 10 % d'appels
  aléatoires pour mesurer et corriger.
* **Droit** : loi 09-08 et CNDP — informer du profilage (case de consentement), déclarer le traitement, ne pas utiliser
  de données sensibles, pas de décision automatique sans humain (le commercial décide).
* **Tracking** : le comportement web est mesuré dans le navigateur ; en production, il faudrait le mesurer côté serveur
  (GA4 ou Matomo relié au CRM) pour qu'un visiteur ne puisse pas gonfler son score.
* **Dérive** : les sources d'acquisition changent ; suivre AUC et conversion par segment chaque mois, ré-entraîner
  chaque trimestre.

## 3 recommandations pour une entreprise marocaine

1. **Commencer par la donnée** : brancher le tracking (GA4 ou Matomo) sur le CRM pour collecter temps passé, pages vues
   et source de chaque lead dès le premier jour — c'est ce qui pèse le plus dans le score.
2. **Fixer une règle de rappel par segment** (Chaud < 1 h, Tiède < 48 h, Froid = nurturing) et la mesurer dans le CRM ;
   le gain vient autant de la rapidité de rappel que du modèle.
3. **Ajouter WhatsApp Business** comme canal pour les leads chauds qui refusent les e-mails, très utilisé au Maroc,
   et suivre la conformité CNDP dès la conception.
