# Lead scoring IA connecté à EspoCRM — notes de l'orateur
Durée cible : 12 min (2 sujet · 3 méthode · 4 démo · 2 résultats · 1 limites), puis 5 min de questions.

## Ouverture

### 1. Appeler d’abord ceux qui vont s’inscrire

Ouverture (15 s). « Bonjour, nous sommes Hiba El Ouazi et Nourhane Elhouari. Notre question est simple : quand une école reçoit des centaines de demandes d’information, qui faut-il rappeler en premier ? Nous avons construit un modèle d’IA qui donne un score de 0 à 100 à chaque prospect, et qui l’écrit directement dans le CRM EspoCRM. »

### 2. Un problème, une solution, des preuves

Plan (10 s). « Nous allons suivre un fil simple : le problème, notre solution, la démonstration en direct, puis les résultats chiffrés et nos recommandations. »

## Présentation du sujet : le problème et les objectifs mesurables (2 min)

### 3. Les commerciaux rappellent les leads dans l’ordre d’arrivée

Le problème (1 min). Le parcours client classique : une annonce ou une recherche Google, une visite sur le site, un formulaire, puis un appel d’un conseiller. C’est l’étape qualification du parcours client vue en cours. Dans nos données réelles, seuls 38,5 % des leads s’inscrivent. Si on les appelle dans l’ordre d’arrivée, on passe la majorité du temps sur des gens qui ne s’inscriront pas, et les meilleurs prospects attendent. Le sujet est actuel : toutes les écoles privées et les entreprises qui font de la publicité en ligne au Maroc ont ce problème, et l’IA permet maintenant de le traiter avec des outils gratuits.

### 4. Objectif : un score de 0 à 100 sur chaque lead, dans le CRM

Objectifs mesurables (1 min). Voici nos trois objectifs chiffrés. Un : bien classer les leads, mesuré par l’AUC, qui vaut 0,5 pour le hasard et 1 pour un classement parfait ; cible 0,85, nous obtenons 0,861, sans aucune colonne remplie après l’appel. Deux : doubler le taux de conversion des leads appelés en premier ; nous obtenons 2,1 fois. Trois : que le score arrive là où travaillent les commerciaux, dans EspoCRM, en temps réel. Le lien avec le cours : c’est l’étape qualification du parcours client, dans le pipeline du CRM, et la source SEO ou SEA fait partie du score.

## Méthode et outils : données, fuite, architecture, EspoCRM, rôles (3 min)

### 5. Des données réelles : 9 240 leads d’une école de formation

Les données (40 s). Nous avons utilisé un jeu de données public et réel : 9 240 leads d’une école de formation en ligne, X Education, publié sur Kaggle. Pour chaque lead on connaît son comportement sur le site, son profil et sa source d’acquisition, et surtout s’il s’est inscrit ou non. Nous gardons un quart des leads de côté pour le test final : le modèle ne les voit jamais pendant l’entraînement. Détail important : beaucoup de champs du formulaire restent sur « Select ». Nous les traitons comme « non renseigné », car un prospect qui ne dit pas sa situation est en fait beaucoup moins susceptible de s’inscrire.

### 6. Deux fuites de données, deux AUC trop belles

La fuite de données (45 s), c’est notre point de lecture critique le plus important, et nous en avons trouvé deux. La première est flagrante : les colonnes Tags et Lead Quality sont remplies par le commercial après l’appel, avec des valeurs comme « Closed by Horizzon ». Avec elles, le modèle obtient 0,976 d’AUC, mais c’est de la triche. La seconde est plus subtile : la colonne Last Activity n’est pas la première action du prospect, c’est sa dernière activité au moment de l’export, donc souvent une action du commercial, comme un SMS envoyé (63 % de conversion), un appel passé ou « injoignable ». Avec elle, on obtient 0,888. Nous l’avons aussi exclue. Notre modèle n’utilise que l’information disponible avant l’appel : 0,861. C’est moins spectaculaire, mais c’est le chiffre qu’on obtiendrait vraiment en production, et il dépasse notre objectif de 0,85.

### 7. Architecture : du formulaire à la fiche EspoCRM

Architecture (40 s). Un prospect remplit le formulaire de la landing page ; le tracking web fournit son comportement. L’API de scoring, écrite en Python avec FastAPI, appelle le modèle LightGBM, qui renvoie une probabilité et les contributions de chaque variable. L’API crée alors le prospect dans EspoCRM par son API REST, avec une clé API dédiée : score, segment, trois raisons, action recommandée, une note dans le flux et, si le lead est chaud, une tâche « appeler dans l’heure ». Deuxième chemin : si un commercial saisit un lead à la main, EspoCRM envoie un webhook Lead.create et l’API le score automatiquement. Le webhook est protégé par un jeton et par la signature HMAC qu’EspoCRM calcule à chaque envoi. Si EspoCRM est en panne, le lead est mis en file d’attente et renvoyé automatiquement. Tout cela a été testé de bout en bout sous Docker avec EspoCRM 9.2.7.

### 8. Le site vitrine : capter et mesurer chaque prospect

Le site (20 s). Le point d’entrée est le site d’une école fictive. Il est optimisé pour le référencement naturel, il mesure le comportement du visiteur (visites, temps passé, pages vues) et retient la campagne d’où il vient grâce aux paramètres UTM. La case de consentement n’est pas cochée par défaut, conformément à la loi 09-08. Et le visiteur ne voit jamais son score : il reçoit simplement un message de remerciement.

### 9. Les outils, et pourquoi EspoCRM

Les outils (25 s). Le module recommande EspoCRM pour notre sujet, et il est bien adapté : il est gratuit et open source en auto-hébergement, sans limite d’utilisateurs. Nous avons vérifié l’offre actuelle sur le site officiel le 2 novembre : le cloud commence à 15 dollars par utilisateur et par mois avec 3 utilisateurs minimum, et les rapports avancés sont dans une extension payante, l’Advanced Pack, d’où notre tableau de bord séparé. Ce qui compte pour nous, c’est son API REST : un utilisateur de type API avec sa clé, des champs personnalisés créés par l’API et des webhooks natifs. Tout le reste est open source : Python, scikit-learn, LightGBM, FastAPI, Docker.

## Démonstration en direct (4 min)

### 10. Du formulaire au CRM en une seconde

Démo (3 min, puis 30 s de robustesse). Avant de passer : EspoCRM ouvert sur la liste des prospects, le site ouvert sur localhost:8000/?demo=1 (avec un lien UTM, par exemple utm_source=instagram), la vidéo de secours prête. Étape 1 : cliquer « Cadre très engagé », envoyer. Montrer le score 99, le segment Chaud et les trois raisons : professionnel en poste, 27 minutes sur le site, spécialisation marketing. Préciser qu’un vrai visiteur ne voit qu’un message de remerciement : le score n’apparaît que dans la vue commerciale. Étape 2 : cliquer « Ouvrir la fiche dans EspoCRM » : le panneau Scoring IA, l’action recommandée et la tâche « Appeler … » à droite. Étape 3 : revenir au formulaire, « Curieux de passage » : score proche de 0, nurturing, pas de tâche. Étape 4 : dans EspoCRM, créer un prospect à la main avec un temps de 20 minutes et « Professionnel en poste », enregistrer, puis rafraîchir : le score apparaît grâce au webhook. Bonus si le temps le permet : le simulateur du tableau de bord, en déplaçant le curseur du temps passé.

### 11. Dans EspoCRM : prospects triés par score

Ce que voient les commerciaux. À gauche, la liste des prospects triée par score IA : ils commencent simplement par le haut. À droite, la fiche : le panneau Scoring IA en premier, avec le score, le segment, l’action recommandée et les trois raisons en français, et la tâche urgente dans la colonne de droite. Les noms sont fictifs, car le jeu de données est anonyme, et les e-mails utilisent le domaine réservé example.com.

### 12. Un prototype robuste, sécurisé et testé

Robustesse (30 s). Un prototype doit tenir en conditions réelles. Si EspoCRM tombe en panne, le lead est mis en file d’attente et envoyé automatiquement au retour : aucun prospect n’est perdu. Le webhook est protégé par un jeton et par la signature HMAC qu’EspoCRM calcule à chaque envoi. Le formulaire est protégé contre les robots, et une fiche existante n’est jamais écrasée. Tout cela est vérifié par 18 tests automatiques, et nous avons testé la chaîne complète avec Docker, y compris une panne d’EspoCRM.

## Résultats chiffrés et lecture critique (2 min)

### 13. LightGBM classe les leads bien mieux qu’une règle simple

Résultats des modèles (35 s). Nous comparons deux références sans IA et trois modèles. Sans score, l’AUC est de 0,5, le hasard. La règle métier la plus simple, trier par temps passé sur le site, donne 0,649. Les trois modèles font beaucoup mieux, autour de 0,85 à 0,86. Nous retenons LightGBM : meilleur AUC en validation croisée avec l’écart-type le plus faible, et à égalité avec la Random Forest en test ; le choix tient donc aussi à la vitesse et aux explications par lead. Les deux lignes grisées sont les modèles qui trichent avec des colonnes remplies après l’appel. Nous avons ajouté une contrainte monotone sur le temps passé : sans elle, le score faisait des sauts incohérents quand on augmentait le temps. Si on nous demande : au seuil de 50 %, exactitude 79,4 %, précision 74,3 %, rappel 71,0 %.

### 14. Les leads « Chaud » s’inscrivent à 80,4 %

Les segments (35 s). Nous découpons le score en trois segments avec une règle d’action pour chacun. Les leads Chaud, score de 70 ou plus, sont 27 % des leads et s’inscrivent à 80,4 % : c’est 2,1 fois la moyenne, et 55 % de toutes les inscriptions. Les Tiède, 56 %. Les Froid, plus de la moitié des leads, ne s’inscrivent qu’à 16 % : on ne les appelle pas tout de suite, on les met dans une séquence de nurturing par e-mail. Ces chiffres sont des conversions réelles sur des leads que le modèle n’a jamais vus.

### 15. Même équipe, même effort : +70 % d’inscriptions

L’impact métier (30 s). Pour parler en inscriptions plutôt qu’en AUC : imaginons 100 nouveaux leads par jour et deux commerciaux qui passent 25 appels chacun. Dans l’ordre d’arrivée, ils obtiennent environ 19 inscriptions par jour. En appelant les 50 meilleurs scores, ils en obtiennent environ 33 : +70 % avec exactement le même effort. Lecture critique : c’est une simulation sur notre jeu de test. Dans la vraie vie, la vitesse de rappel compte aussi, et il faudrait le confirmer par un test A/B, par exemple la moitié des commerciaux avec le score, l’autre moitié sans.

### 16. Le tableau de bord du directeur commercial

Le tableau de bord (20 s). Pour le directeur commercial, tous ces résultats sont réunis dans un tableau de bord : les indicateurs clés, la courbe de gains, la conversion par segment, la comparaison des modèles avec les deux fuites évitées, et un simulateur qui montre comment le score change quand on modifie le profil d’un prospect. C’est un seul fichier qui fonctionne sans Internet.

## Limites et recommandations (1 min)

### 17. Limites

Limites (30 s). Données : le jeu vient d’une école indienne en ligne ; avant de l’utiliser au Maroc, il faut ré-entraîner le modèle sur les leads de l’entreprise, quelques milliers suffisent. Biais : le modèle apprend des décisions passées des commerciaux. Droit : au Maroc, la loi 09-08 et la CNDP imposent d’informer la personne, c’est pourquoi notre formulaire a une case de consentement, et le commercial garde la décision finale. Coût et dérive : il faut héberger le service et surveiller la performance dans le temps.

### 18. 3 recommandations pour une entreprise marocaine

Recommandations (30 s). Un : brancher le tracking web sur le CRM dès le départ, parce que le temps passé et la source sont les variables qui pèsent le plus. Deux : fixer une règle de rappel par segment et la mesurer dans le CRM ; le gain vient autant de la vitesse que du modèle. Trois : utiliser WhatsApp Business pour les leads chauds, très utilisé au Maroc, en respectant la CNDP. Pour aller plus loin : ré-entraîner sur des données marocaines, garder une petite part d’appels au hasard pour surveiller les biais, et générer automatiquement le message de relance.

### 19. Merci. Vos questions ?

Conclusion (15 s). « En résumé : avec des outils gratuits et un modèle honnête, une école peut appeler d’abord les bons prospects et obtenir environ 70 % d’inscriptions en plus avec la même équipe. Tout est sur GitHub. Merci, nous sommes prêtes pour vos questions. » Questions probables : pourquoi exclure Tags ? (fuite de données, diapo 6) ; pourquoi LightGBM et pas Random Forest ? (écart faible, explications et contrainte monotone) ; d’où viennent les noms dans le CRM ? (pseudonymes, le jeu est anonyme) ; comment ça marche si EspoCRM est coupé ? (le lead est mis en file d’attente et renvoyé automatiquement, aucun prospect perdu) ; pourquoi exclure la dernière activité ? (c’est souvent une action du commercial, diapo 6) ; le webhook est-il sécurisé ? (jeton + signature HMAC-SHA256 vérifiée) ; et au Maroc ? (ré-entraîner, CNDP).
