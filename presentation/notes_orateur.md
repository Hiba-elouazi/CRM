# Lead scoring IA — Équipe 12 — notes de l'orateur
Durée cible : 12 min (2 sujet · 3 méthode · 4 démo · 2 résultats · 1 limites), puis 5 min de questions.

## Ouverture

### 1. Appeler d’abord ceux qui vont s’inscrire

Ouverture (15 s). « Bonjour, nous sommes l’équipe 12. Notre question est simple : quand une école reçoit des centaines de demandes d’information, qui faut-il rappeler en premier ? Nous avons construit un modèle d’IA qui donne un score de 0 à 100 à chaque prospect, et qui l’écrit directement dans le CRM EspoCRM. »

## Présentation du sujet : le problème et les objectifs mesurables (2 min)

### 2. Les commerciaux rappellent les leads dans l’ordre d’arrivée

Le problème (1 min). Le parcours client classique : une annonce ou une recherche Google, une visite sur le site, un formulaire, puis un appel d’un conseiller. C’est l’étape qualification du parcours client vue en cours. Dans nos données réelles, seuls 38,5 % des leads s’inscrivent. Si on les appelle dans l’ordre d’arrivée, on passe la majorité du temps sur des gens qui ne s’inscriront pas, et les meilleurs prospects attendent. Le sujet est actuel : toutes les écoles privées et les entreprises qui font de la publicité en ligne au Maroc ont ce problème, et l’IA permet maintenant de le traiter avec des outils gratuits.

### 3. Objectif : un score de 0 à 100 sur chaque lead, dans le CRM

Objectifs mesurables (1 min). Voici nos trois objectifs chiffrés. Un : bien classer les leads, mesuré par l’AUC, qui vaut 0,5 pour le hasard et 1 pour un classement parfait ; cible 0,85, nous obtenons 0,889. Deux : doubler le taux de conversion des leads appelés en premier ; nous obtenons 2,1 fois. Trois : que le score arrive là où travaillent les commerciaux, dans EspoCRM, en temps réel. Le lien avec le cours : c’est l’étape qualification du parcours client, dans le pipeline du CRM, et la source SEO ou SEA fait partie du score.

## Méthode et outils : données, fuite, architecture, EspoCRM, rôles (3 min)

### 4. Des données réelles : 9 240 leads d’une école de formation

Les données (45 s). Nous avons utilisé un jeu de données public et réel : 9 240 leads d’une école de formation en ligne, X Education, publié sur Kaggle. Pour chaque lead on connaît son comportement sur le site, sa dernière interaction, son profil et sa source d’acquisition, et surtout s’il s’est inscrit ou non. Nous gardons un quart des leads de côté pour le test final : le modèle ne les voit jamais pendant l’entraînement. Détail important : beaucoup de champs du formulaire restent sur « Select ». Nous les traitons comme « non renseigné », car un prospect qui ne dit pas sa situation est en fait beaucoup moins susceptible de s’inscrire.

### 5. Un AUC de 0,976… et pourtant inutilisable

La fuite de données (45 s), c’est notre point de lecture critique le plus important. Dans ce jeu de données, certaines colonnes sont remplies par le commercial après l’appel, par exemple la colonne Tags avec des valeurs comme « Closed by Horizzon » ou « Ringing ». Si on les donne au modèle, il obtient 0,976 d’AUC et 93 % d’exactitude, ce qui semble excellent. Mais c’est de la triche : au moment où il faut décider qui appeler, ces colonnes sont vides. Nous les avons exclues, et notre modèle n’utilise que l’information disponible avant l’appel. Son 0,889 est moins spectaculaire, mais c’est celui qu’on obtiendrait vraiment en production.

### 6. Architecture : du formulaire à la fiche EspoCRM

Architecture (45 s). Un prospect remplit le formulaire de la landing page ; le tracking web fournit son comportement. L’API de scoring, écrite en Python avec FastAPI, appelle le modèle LightGBM, qui renvoie une probabilité et les contributions de chaque variable. L’API crée alors le prospect dans EspoCRM par son API REST, avec une clé API dédiée : score, segment, trois raisons, action recommandée, une note dans le flux et, si le lead est chaud, une tâche « appeler dans l’heure ». Deuxième chemin : si un commercial saisit un lead à la main, EspoCRM envoie un webhook Lead.create et l’API le score automatiquement. Tout cela a été testé sur une vraie instance d’EspoCRM 9.2.4.

### 7. Les outils, et pourquoi EspoCRM

Les outils (30 s). Le module recommande EspoCRM pour notre équipe, et il est bien adapté : il est gratuit et open source en auto-hébergement, sans limite d’utilisateurs. Nous avons vérifié l’offre actuelle sur le site officiel le 2 novembre : le cloud commence à 15 dollars par utilisateur et par mois avec 3 utilisateurs minimum, et les rapports avancés sont dans une extension payante, l’Advanced Pack, d’où notre tableau de bord séparé. Ce qui compte pour nous, c’est son API REST : un utilisateur de type API avec sa clé, des champs personnalisés créés par l’API et des webhooks natifs. Tout le reste est open source : Python, scikit-learn, LightGBM, FastAPI, Docker.

### 8. Répartition des rôles

Rôles (15 s). [Ajustez cette répartition à ce que vous avez réellement fait.] Hiba s’est occupée des données et du modèle ; Nourhane de l’intégration avec EspoCRM et de la démo. Nous avons fait ensemble la lecture critique et les recommandations, et chacune de nous peut répondre aux questions sur toute la réalisation.

## Démonstration en direct (4 min)

### 9. Du formulaire au CRM en une seconde

Démo (4 min). Avant de passer : EspoCRM ouvert sur la liste des prospects, le formulaire ouvert sur localhost:8000, la vidéo de secours prête. Étape 1 : cliquer « Cadre très engagé », envoyer. Montrer le score 99, le segment Chaud et les trois raisons : professionnel en poste, 27 minutes sur le site, a reçu un SMS. Étape 2 : cliquer « Ouvrir la fiche dans EspoCRM » : le panneau Scoring IA, l’action recommandée et la tâche « Appeler … » à droite. Étape 3 : revenir au formulaire, « Curieux de passage » : score proche de 0, nurturing, pas de tâche. Étape 4 : dans EspoCRM, créer un prospect à la main avec un temps de 20 minutes et « Professionnel en poste », enregistrer, puis rafraîchir : le score apparaît grâce au webhook. Bonus si le temps le permet : le simulateur du tableau de bord, en déplaçant le curseur du temps passé.

### 10. Dans EspoCRM : prospects triés par score

Ce que voient les commerciaux. À gauche, la liste des prospects triée par score IA : ils commencent simplement par le haut. À droite, la fiche : le panneau Scoring IA en premier, avec le score, le segment, l’action recommandée et les trois raisons en français, et la tâche urgente dans la colonne de droite. Les noms sont fictifs, car le jeu de données est anonyme, et les e-mails utilisent le domaine réservé example.com.

## Résultats chiffrés et lecture critique (2 min)

### 11. LightGBM classe les leads bien mieux qu’une règle simple

Résultats des modèles (40 s). Nous comparons deux références sans IA et trois modèles. Sans score, l’AUC est de 0,5, le hasard. La règle métier la plus simple, trier par temps passé sur le site, donne 0,649. Les trois modèles font beaucoup mieux, autour de 0,87 à 0,89. Nous retenons LightGBM : meilleur AUC en test et en validation croisée, mais l’écart avec la Random Forest est faible, donc le choix tient aussi à la vitesse et aux explications par lead. Nous avons ajouté une contrainte monotone sur le temps passé : sans elle, le score faisait des sauts incohérents quand on augmentait le temps. Si on nous demande : au seuil de 50 %, exactitude 82,4 %, précision 76,6 %, rappel 78,1 %.

### 12. Les leads « Chaud » s’inscrivent à 81,6 %

Les segments (40 s). Nous découpons le score en trois segments avec une règle d’action pour chacun. Les leads Chaud, score de 70 ou plus, sont 28 % des leads et s’inscrivent à 81,6 % : c’est 2,1 fois la moyenne, et 60 % de toutes les inscriptions. Les Tiède, 57 %. Les Froid, plus de la moitié des leads, ne s’inscrivent qu’à 12 % : on ne les appelle pas tout de suite, on les met dans une séquence de nurturing par e-mail. Ces chiffres sont des conversions réelles sur des leads que le modèle n’a jamais vus.

### 13. Même équipe, même effort : +76 % d’inscriptions

L’impact métier (40 s). Pour parler en inscriptions plutôt qu’en AUC : imaginons 100 nouveaux leads par jour et deux commerciaux qui passent 25 appels chacun. Dans l’ordre d’arrivée, ils obtiennent environ 19 inscriptions par jour. En appelant les 50 meilleurs scores, ils en obtiennent environ 34 : +76 % avec exactement le même effort. Lecture critique : c’est une simulation sur notre jeu de test. Dans la vraie vie, la vitesse de rappel compte aussi, et il faudrait le confirmer par un test A/B, par exemple la moitié des commerciaux avec le score, l’autre moitié sans.

## Limites et recommandations (1 min)

### 14. Limites

Limites (30 s). Données : le jeu vient d’une école indienne en ligne ; avant de l’utiliser au Maroc, il faut ré-entraîner le modèle sur les leads de l’entreprise, quelques milliers suffisent. Biais : le modèle apprend des décisions passées des commerciaux. Droit : au Maroc, la loi 09-08 et la CNDP imposent d’informer la personne, c’est pourquoi notre formulaire a une case de consentement, et le commercial garde la décision finale. Coût et dérive : il faut héberger le service et surveiller la performance dans le temps.

### 15. 3 recommandations pour une entreprise marocaine

Recommandations (30 s). Un : brancher le tracking web sur le CRM dès le départ, parce que le temps passé et la source sont les variables qui pèsent le plus. Deux : fixer une règle de rappel par segment et la mesurer dans le CRM ; le gain vient autant de la vitesse que du modèle. Trois : utiliser WhatsApp Business pour les leads chauds, très utilisé au Maroc, en respectant la CNDP. Pour aller plus loin : ré-entraîner sur des données marocaines, garder une petite part d’appels au hasard pour surveiller les biais, et générer automatiquement le message de relance.

### 16. Merci. Vos questions ?

Conclusion (15 s). « En résumé : avec des outils gratuits et un modèle honnête, une école peut appeler d’abord les bons prospects et gagner environ trois quarts d’inscriptions en plus avec la même équipe. Tout est sur GitHub. Merci, nous sommes prêtes pour vos questions. » Questions probables : pourquoi exclure Tags ? (fuite de données, slide 5) ; pourquoi LightGBM et pas Random Forest ? (écart faible, explications et contrainte monotone) ; d’où viennent les noms dans le CRM ? (pseudonymes, le jeu est anonyme) ; comment ça marche si EspoCRM est coupé ? (l’API renvoie quand même le score et signale l’erreur) ; et au Maroc ? (ré-entraîner, CNDP).
