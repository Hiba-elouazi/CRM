# Lead scoring prédictif connecté à EspoCRM

**Équipe 12 — Hiba El Ouazi · Nourhane** · Module Webmarketing et CRM · ENSAH, TDIA3, S5, 2026/2027 · Pr. Sara Ouald Chaib

> Chaque nouveau lead reçoit, en moins d'une seconde, un **score IA de 0 à 100**, un **segment** (Chaud / Tiède / Froid),
> les **3 raisons** de ce score en langage commercial et l'**action recommandée** — directement dans sa fiche EspoCRM.
> Les leads chauds déclenchent automatiquement une tâche « Appeler dans l'heure ».

![Fiche lead dans EspoCRM](docs/screenshots/espocrm_lead_detail.png)

## Supports de présentation

| Support | Fichier | Comment l'ouvrir |
|---|---|---|
| **Diapositives (16)** | [`presentation/Equipe12_Lead_scoring_IA.pdf`](presentation/Equipe12_Lead_scoring_IA.pdf) | GitHub l'affiche directement |
| Diapositives (HTML) | [`presentation/presentation.html`](presentation/presentation.html) | télécharger le dossier `presentation/`, ouvrir dans un navigateur |
| **Notes de l'orateur** | [`presentation/notes_orateur.md`](presentation/notes_orateur.md) | ce qu'il faut dire sur chaque diapositive, avec le minutage |
| **Tableau de bord interactif** | [`dashboard/tableau_de_bord.html`](dashboard/tableau_de_bord.html) | un seul fichier, fonctionne hors ligne : télécharger puis ouvrir |
| Données du tableau de bord | [`dashboard/data/`](dashboard/data) | 9 fichiers JSON générés depuis `models/metrics.json` |

<p><img src="docs/screenshots/slides_cover.png" width="49%" alt="Couverture des diapositives"> <img src="docs/screenshots/dashboard.png" width="49%" alt="Tableau de bord : indicateurs, courbe de gains, conversion par segment"></p>

Le tableau de bord contient les indicateurs clés, la courbe de gains, la conversion par segment, la comparaison des
modèles (dont le piège de la fuite), les courbes ROC, l'importance des variables, un **simulateur** de score et un
échantillon de leads scorés. Régénération : `python dashboard/build_dashboard.py` et
`python presentation/build_presentation.py --pdf` (après `python src/train.py`).

## Le problème

Une école de formation reçoit des centaines de leads (Google Ads, SEO, chat, recommandations, formulaires).
Les commerciaux les appellent **dans l'ordre d'arrivée** : seuls **38,5 %** s'inscrivent, et les meilleurs prospects
attendent pendant qu'on appelle des curieux. Objectif : **appeler d'abord ceux qui vont s'inscrire**.

## Résultats (jeu de test : 2 310 leads jamais vus par le modèle)

| Indicateur | Sans scoring | Avec scoring IA |
|---|---|---|
| AUC (capacité à classer les leads) | 0,500 | **0,889** |
| Taux de conversion des 30 % de leads appelés en premier | 38,5 % | **81,5 %** (×2,1) |
| Part des inscriptions captées en appelant 30 % des leads | 30 % | **63,5 %** |
| Inscriptions/jour avec 2 commerciaux (50 appels pour 100 leads) | 19,2 | **33,9** (+76 %) |

| Segment | Part des leads | Conversion réelle | Action |
|---|---|---|---|
| 🔴 Chaud (score ≥ 70) | 28 % | **81,6 %** | Appeler dans l'heure (tâche créée automatiquement) |
| 🟠 Tiède (40-69) | 14 % | 57,4 % | Relance e-mail + appel sous 48 h |
| 🔵 Froid (< 40) | 57 % | 12,3 % | Nurturing automatique, re-scoring à la prochaine visite |

![Courbe de gains](reports/figures/gains_curve.png)

### Comparaison des méthodes

| Méthode | AUC validation croisée (5 plis) | AUC test |
|---|---|---|
| Ordre d'arrivée (aucun scoring) | — | 0,500 |
| Règle simple : trier par temps passé sur le site | — | 0,649 |
| Régression logistique | 0,895 | 0,874 |
| Random Forest | 0,906 | 0,886 |
| **LightGBM (retenu)** | **0,906** | **0,889** |
| ⚠️ LightGBM *avec fuite de données* (Tags, Lead Quality) | — | 0,976 |

### ⚠️ Le piège de la fuite de données

Les colonnes `Tags`, `Lead Quality`, `Lead Profile`, `Asymmetrique*` et `Last Notable Activity` sont remplies par les
commerciaux **après** l'appel (ex. « Closed by Horizzon » → 99 % de conversion). Un modèle qui les utilise affiche
0,976 d'AUC et 93 % d'exactitude… mais il est **inutilisable** : quand il faut décider qui appeler, ces colonnes
sont vides. Nous les excluons. Notre 0,889 est un chiffre honnête, mesuré sur des données disponibles au bon moment.

## Architecture

```mermaid
flowchart LR
  A[Landing page<br/>formulaire] -->|POST /api/leads| B[API de scoring<br/>FastAPI]
  T[Tracking web<br/>visites, temps, pages] --> B
  B --> M[Modèle LightGBM<br/>+ TreeSHAP]
  M --> B
  B -->|REST API + clé API| E[(EspoCRM)]
  E -->|webhook Lead.create| B
  C[Commercial saisit<br/>un lead à la main] --> E
  E --> K[Liste triée par score<br/>tâche « appeler &lt; 1 h »<br/>note explicative]
```

* **Temps réel** : le formulaire envoie le lead à l'API → score + explication → création dans EspoCRM
  (champs personnalisés, note dans le flux, tâche urgente si Chaud).
* **Webhook** : un lead créé à la main dans EspoCRM (salon, téléphone) est scoré automatiquement.
* **Lot** : `push_leads.py rescore` relit tous les leads du CRM et met leurs scores à jour.

## Données

**X Education Lead Scoring** (jeu public diffusé sur Kaggle ; copie utilisée : [`Leads.csv`](https://github.com/saptarshim7/Lead_Scoring_Case_Study)) :
9 240 leads réels anonymisés d'une école de formation en ligne, 37 colonnes, cible `Converted`.
11 variables retenues : comportement web (visites, temps, pages/visite), engagement (dernière activité),
profil (situation professionnelle, spécialisation), acquisition (origine, source), consentements.
Les noms affichés dans le CRM sont des **pseudonymes générés** (le jeu de données est anonyme) et les e-mails
utilisent le domaine réservé `example.com`.

## Structure du dépôt

```
api/app.py                 API FastAPI (scoring temps réel, création dans EspoCRM, webhook)
api/static/index.html      landing page de démo (marque fictive « Horizon Digital Academy »)
src/features.py            préparation des données, exclusion des colonnes qui fuient
src/train.py               entraînement, comparaison, indicateurs, figures
src/scoring.py             score 0-100, segments, explications TreeSHAP, action recommandée
src/espocrm_client.py      client REST EspoCRM (clé API)
src/setup_espocrm.py       crée champs, mises en page, utilisateur API, webhook
src/push_leads.py          import / re-scoring en lot
notebooks/01_lead_scoring.ipynb   analyse complète, exécutée
models/                    modèle entraîné + metrics.json
reports/figures/           graphiques
docs/screenshots/          captures d'EspoCRM et de la démo
docker-compose.yml         EspoCRM + MariaDB + démon + API
presentation/              diapositives (PDF, HTML, sources), notes de l'orateur, script d'export
dashboard/                 tableau de bord hors ligne, ses données et son script de construction
```

## Lancer le projet

### Option A — Docker (EspoCRM + API en une commande)

```bash
cp .env.example .env                       # puis choisir les mots de passe dans .env
docker compose up -d                       # EspoCRM sur http://localhost:8080
pip install -r requirements.txt
python src/setup_espocrm.py --url http://localhost:8080 \
       --webhook-url http://scoring-api:8000/webhooks/espocrm/lead
docker compose restart scoring-api         # recharge la clé API écrite dans .env
python src/push_leads.py import --limit 300
```
Puis ouvrir la démo sur http://localhost:8000 et EspoCRM sur http://localhost:8080 → Prospects.

### Option B — sans Docker (EspoCRM déjà installé ailleurs)

```bash
pip install -r requirements.txt
python src/train.py                                   # ré-entraîne (≈ 1 min) — facultatif, le modèle est fourni
python src/setup_espocrm.py --url <URL EspoCRM> \
       --webhook-url http://<machine>:8000/webhooks/espocrm/lead   # mot de passe admin : .env ou demandé au clavier
python src/push_leads.py import --limit 300
uvicorn api.app:app --port 8000
```

> **Sécurité** : aucun mot de passe ni clé API n'est dans le dépôt. Ils vivent dans `.env` (ignoré par git) ;
> la clé API de l'utilisateur `lead-scoring-bot` est créée par `setup_espocrm.py` et n'a que les droits nécessaires
> (prospects, tâches, notes, sans suppression).

Le notebook se régénère avec `pip install -r requirements-notebook.txt && python notebooks/build_notebook.py`.

> Testé de bout en bout avec **EspoCRM 9.2.4** (installation native PHP 8.3 + PostgreSQL 16) : création des champs,
> import de 300 leads, 15 tâches, formulaire temps réel, webhook. Le `docker-compose.yml` reprend la configuration
> officielle d'EspoCRM ; il n'a pas pu être lancé dans notre environnement de test (accès Docker Hub bloqué).

## Pourquoi EspoCRM

Proposé par le module pour l'équipe 12 et adapté au sujet : open source et gratuit (aucune limite d'utilisateurs,
auto-hébergé), **API REST simple** avec utilisateurs de type API et clé dédiée, champs personnalisés et mises en page
modifiables par API, webhooks natifs, interface en français. Limite : pas de rapports avancés dans la version gratuite
(module payant « Advanced Pack ») — d'où notre tableau de bord séparé.

## Limites

* **Données** : école indienne en ligne ; les comportements d'un public marocain peuvent différer → ré-entraîner sur les
  données de l'entreprise (quelques milliers de leads suffisent).
* **Biais** : le modèle apprend des décisions passées ; un profil peu appelé hier reste mal scoré. Garder 10 % d'appels
  aléatoires pour mesurer et corriger.
* **Droit** : loi 09-08 et CNDP — informer du profilage (case de consentement dans le formulaire), déclarer le
  traitement, ne pas utiliser de données sensibles, pas de décision automatique sans humain (le commercial décide).
* **Dérive** : les sources d'acquisition changent ; suivre AUC et conversion par segment chaque mois, ré-entraîner
  chaque trimestre.

## 3 recommandations pour une entreprise marocaine

1. **Commencer par la donnée** : brancher le tracking (GA4 ou Matomo) sur le CRM pour collecter temps passé, pages vues
   et source de chaque lead dès le premier jour — c'est ce qui pèse le plus dans le score.
2. **Fixer une règle de rappel par segment** (Chaud < 1 h, Tiède < 48 h, Froid = nurturing) et la mesurer dans le CRM ;
   le gain vient autant de la rapidité de rappel que du modèle.
3. **Ajouter WhatsApp Business** comme canal pour les leads chauds qui refusent les e-mails, très utilisé au Maroc,
   et suivre la conformité CNDP dès la conception.
