# Guide de démo — Équipe 12 (jour J)

Objectif : faire tourner la démo complète sur un PC (Windows, macOS ou Linux) et la présenter en 4 minutes.
Toutes ces étapes ont été testées de bout en bout le 3 novembre 2026 (Docker, EspoCRM 9.2.7).

## 1. Installation (une seule fois, la veille au plus tard)

1. Installer **Docker Desktop** et **Python 3.11+** (cocher « Add Python to PATH » sous Windows).
2. Récupérer le projet : `git clone https://github.com/Hiba-elouazi/CRM.git` puis `cd CRM`.
3. Créer le fichier de configuration et choisir des mots de passe :

   ```bash
   cp .env.example .env
   ```
   Ouvrir `.env` et remplir `ESPOCRM_ADMIN_PASSWORD`, `DB_PASSWORD`, `DB_ROOT_PASSWORD`.

4. Lancer EspoCRM (premier lancement ≈ 1 à 2 minutes, le temps de l'installation) :

   ```bash
   docker compose up -d espocrm-db espocrm espocrm-daemon
   ```
   Vérifier que http://localhost:8080 affiche la page de connexion d'EspoCRM.

5. Installer les dépendances Python :

   ```bash
   pip install -r requirements.txt
   ```

6. Configurer EspoCRM (champs IA, mise en page, utilisateur API) **sans** le webhook pour l'instant :

   ```bash
   python src/setup_espocrm.py --url http://localhost:8080
   ```

7. Importer 300 leads de démonstration (jeu de test, jamais vus par le modèle) :

   ```bash
   python src/push_leads.py import --limit 300
   ```

8. **Ensuite seulement**, créer le webhook (sinon EspoCRM doit d'abord envoyer 300 événements) :

   ```bash
   python src/setup_espocrm.py --url http://localhost:8080 --webhook-url http://host.docker.internal:8000/webhooks/espocrm/lead
   ```

9. Lancer l'API et le site :

   ```bash
   uvicorn api.app:app --host 0.0.0.0 --port 8000
   ```
   Vérifier http://localhost:8000/health : `"espocrm": "lead-scoring-bot"` et `"demo_mode": true`.

> Variante tout-Docker : `docker compose up -d` (lance aussi l'API dans un conteneur), puis aux étapes 6 et 8
> utiliser `--webhook-url http://scoring-api:8000/webhooks/espocrm/lead` et faire `docker compose restart scoring-api`.

## 2. Avant de passer (5 minutes avant)

- [ ] `docker compose up -d espocrm-db espocrm espocrm-daemon` puis `uvicorn api.app:app --host 0.0.0.0 --port 8000`
- [ ] Onglet 1 : http://localhost:8000/?demo=1&utm_source=instagram&utm_medium=paid&utm_campaign=rentree2027
- [ ] Onglet 2 : EspoCRM connecté en admin, sur **Prospects** (liste triée par Score IA)
- [ ] Onglet 3 : `dashboard/tableau_de_bord.html` (simulateur)
- [ ] La vidéo de secours sur le bureau et sur clé USB
- [ ] Zoom du navigateur à 110-125 % pour que la salle lise

## 3. Le scénario (4 minutes)

| Temps | Action | Ce qu'on dit |
|---|---|---|
| 0:00 | Onglet 1, sans le panneau (bouton « Fermer ») : montrer le site, le formulaire, la case de consentement **non cochée** | « Une prospecte arrive depuis une publicité Instagram. Le site mesure ses visites et son temps passé, et retient la campagne (UTM). » |
| 0:40 | Ouvrir « Vue commerciale (démo) », cliquer **Cadre très engagé**, puis **Recevoir la brochure** | « Le visiteur ne voit qu'un message de remerciement. Côté commercial, le modèle a calculé 99/100, Chaud, avec ses trois raisons et l'action à mener. » |
| 1:30 | Cliquer **Ouvrir la fiche dans EspoCRM** | « La fiche est créée par l'API REST : panneau Scoring IA, UTM, date du consentement, et une tâche "Appeler dans l'heure" assignée au conseiller. » |
| 2:15 | Revenir au site : **Envoyer une autre demande**, **Curieux de passage**, envoyer | « Score proche de 0 : pas d'appel, une séquence e-mail. Pas de tâche, pas de temps perdu. » |
| 2:45 | Dans EspoCRM : **Créer un prospect** à la main (Temps sur le site 20, Situation « Professionnel en poste »), enregistrer | « Un lead reçu au téléphone ou sur un salon. EspoCRM prévient notre API par un webhook signé. » |
| 3:30 | Rafraîchir la fiche (attendre jusqu'à une minute) : le score et la tâche apparaissent | « Le score arrive tout seul, sans aucune saisie. » |
| 3:50 | (Si le temps le permet) Liste des prospects triée par score | « Les commerciaux commencent simplement par le haut. » |

Pendant que le webhook travaille (étape 2:45), on peut montrer la liste triée ou le tableau de bord pour ne pas attendre en silence.

## 4. Si quelque chose ne marche pas

| Problème | Solution |
|---|---|
| Le panneau affiche « EspoCRM indisponible : lead en file d'attente » | EspoCRM est arrêté ou redémarre : `docker compose up -d`. Le lead sera envoyé automatiquement dans la minute. C'est aussi une bonne occasion de montrer la robustesse. |
| `/health` affiche `"espocrm": "indisponible"` | Vérifier `docker compose ps` ; vérifier que `.env` contient `ESPO_API_KEY` (sinon relancer l'étape 6). |
| Le lead saisi à la main n'est pas scoré après 2 minutes | Vérifier que l'API tourne avec `--host 0.0.0.0` et que l'étape 8 a été faite. Montrer la vidéo de secours pour cette étape. |
| « Trop de demandes » | Limite de 10 envois par minute : attendre une minute, ou mettre `RATE_LIMIT_LEADS=50` dans `.env` puis relancer l'API. |
| Plus rien ne marche | Passer à la vidéo de secours, sans s'excuser longtemps. |

## 5. Enregistrer la vidéo de secours

Avec OBS Studio (gratuit) ou l'enregistreur d'écran de Windows (Win + Alt + R) : suivre exactement le scénario
ci-dessus, 3 min 30 maximum, en 1080p, sans son (on commente en direct).
