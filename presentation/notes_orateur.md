# Lead scoring IA connecté à EspoCRM — notes de l'orateur
Durée : 20 min. Hiba ≈ 10 min (diapos 1 à 16 : contexte, données, modèle, résultats) ; Nourhane ≈ 10 min (diapos 17 à 29 : intégration, démo, limites, conclusion). Le nom et la durée de chaque diapo sont entre crochets.

## Ouverture — Hiba

### 1. Appeler d’abord ceux qui vont s’inscrire

[Hiba · 15 s] Ouverture. « Bonjour, nous sommes Hiba El Ouazi et Nourhane Elhouari. Notre question est simple : quand une école reçoit des centaines de demandes d’information, qui faut-il rappeler en premier ? Nous avons construit un modèle d’IA qui donne un score de 0 à 100 à chaque prospect, et qui l’écrit directement dans le CRM EspoCRM. »

### 2. Un problème, une solution, des preuves

[Hiba · 10 s] Plan. « Nous allons suivre un fil simple : le problème, notre solution, la démonstration en direct, puis les résultats chiffrés et nos recommandations. »

## 1. Contexte — Hiba (≈ 2 min 30)

### 3. Le parcours d’un prospect, de l’annonce à l’inscription

[Hiba · 40 s] Le contexte. Voici le parcours client vu en cours. Une école attire des visiteurs par la publicité Google, le référencement naturel, les réseaux sociaux ou les recommandations. Le visiteur consulte le site, puis remplit un formulaire : il devient un lead, c’est-à-dire un prospect. Un conseiller l’appelle pour le qualifier, et s’il est convaincu, il s’inscrit. Toutes ces informations sont gérées dans un CRM. Notre projet intervient à l’étape 4, la qualification : c’est là que l’école perd le plus de temps et d’inscriptions.

### 4. Les commerciaux rappellent les leads dans l’ordre d’arrivée

[Hiba · 35 s] Le problème. Le parcours client classique : une annonce ou une recherche Google, une visite sur le site, un formulaire, puis un appel d’un conseiller. C’est l’étape qualification du parcours client vue en cours. Dans nos données réelles, seuls 38,5 % des leads s’inscrivent. Si on les appelle dans l’ordre d’arrivée, on passe la majorité du temps sur des gens qui ne s’inscriront pas, et les meilleurs prospects attendent. Le sujet est actuel : toutes les écoles privées et les entreprises qui font de la publicité en ligne au Maroc ont ce problème, et l’IA permet maintenant de le traiter avec des outils gratuits.

### 5. Le lead scoring : noter chaque prospect selon ses chances de s’inscrire

[Hiba · 40 s] Le lead scoring. Le lead scoring consiste à donner à chaque prospect une note qui reflète sa probabilité de devenir client. Il existe deux approches. La classique, par règles : on ajoute des points à la main, par exemple plus 10 si la personne est en poste. C’est subjectif et figé. La prédictive, que nous avons choisie : un modèle d’IA apprend sur l’historique réel des inscriptions et donne une probabilité, transformée en score de 0 à 100, avec ses raisons. Les grands CRM comme HubSpot ou Salesforce le proposent surtout dans leurs offres payantes ; nous le rendons gratuit avec un CRM open source.

### 6. Objectif : un score de 0 à 100 sur chaque lead, dans le CRM

[Hiba · 30 s] Objectifs mesurables. Voici nos trois objectifs chiffrés. Un : bien classer les leads, mesuré par l’AUC, qui vaut 0,5 pour le hasard et 1 pour un classement parfait ; cible 0,85, nous obtenons 0,861, sans aucune colonne remplie après l’appel. Deux : doubler le taux de conversion des leads appelés en premier ; nous obtenons 2,1 fois. Trois : que le score arrive là où travaillent les commerciaux, dans EspoCRM, en temps réel. Le lien avec le cours : c’est l’étape qualification du parcours client, dans le pipeline du CRM, et la source SEO ou SEA fait partie du score.

## 2. Données et modèle — Hiba (≈ 4 min 20)

### 7. Des données réelles : 9 240 leads d’une école de formation

[Hiba · 35 s] Les données. Nous avons utilisé un jeu de données public et réel : 9 240 leads d’une école de formation en ligne, X Education, publié sur Kaggle. Pour chaque lead on connaît son comportement sur le site, son profil et sa source d’acquisition, et surtout s’il s’est inscrit ou non. Nous gardons un quart des leads de côté pour le test final : le modèle ne les voit jamais pendant l’entraînement. Détail important : beaucoup de champs du formulaire restent sur « Select ». Nous les traitons comme « non renseigné », car un prospect qui ne dit pas sa situation est en fait beaucoup moins susceptible de s’inscrire.

### 8. Ce que disent les données avant tout modèle

[Hiba · 40 s] L’exploration. Avant de construire un modèle, nous avons exploré les données. Trois enseignements. Le profil compte : les professionnels en poste s’inscrivent à 92 %, contre 38,5 % en moyenne. La source compte : une recommandation convertit à 92 %, le chat du site seulement à 26 %. Et ne pas répondre est un signal : quand la situation n’est pas renseignée, seuls 14 % s’inscrivent ; c’est pourquoi nous traitons la valeur « Select » comme « non renseigné ».

### 9. Notre pipeline de machine learning, étape par étape

[Hiba · 45 s] Le pipeline. Voici notre méthode, de la donnée brute au score. On charge les 9 240 leads, on nettoie les valeurs « Select », on retire les colonnes qui fuient, on construit 10 variables, on les prépare (logarithme, standardisation, encodage). On découpe en 75 % pour l’entraînement et 25 % pour le test final, jamais vu par le modèle. On compare deux références et trois modèles en validation croisée à 5 plis, on explique chaque score avec TreeSHAP, et le modèle retenu est servi en temps réel par l’API. Chaque étape correspond à une fonction de notre code.

### 10. Deux fuites de données, deux AUC trop belles

[Hiba · 50 s] La fuite de données (45 s), c’est notre point de lecture critique le plus important, et nous en avons trouvé deux. La première est flagrante : les colonnes Tags et Lead Quality sont remplies par le commercial après l’appel, avec des valeurs comme « Closed by Horizzon ». Avec elles, le modèle obtient 0,976 d’AUC, mais c’est de la triche. La seconde est plus subtile : la colonne Last Activity n’est pas la première action du prospect, c’est sa dernière activité au moment de l’export, donc souvent une action du commercial, comme un SMS envoyé (63 % de conversion), un appel passé ou « injoignable ». Avec elle, on obtient 0,888. Nous l’avons aussi exclue. Notre modèle n’utilise que l’information disponible avant l’appel : 0,861. C’est moins spectaculaire, mais c’est le chiffre qu’on obtiendrait vraiment en production, et il dépasse notre objectif de 0,85.

### 11. Trois algorithmes comparés, un retenu

[Hiba · 50 s] Les algorithmes. Nous avons comparé trois modèles. La régression logistique additionne l’effet de chaque variable et le transforme en probabilité : simple et lisible. La Random Forest fait voter 400 arbres de décision. LightGBM, un gradient boosting, construit 350 arbres l’un après l’autre, chacun corrigeant les erreurs des précédents. Nous retenons LightGBM : à égalité en test, mais le meilleur et le plus stable en validation croisée, rapide, et explicable exactement. Nous lui avons imposé une contrainte monotone : plus de temps passé sur le site ne peut jamais faire baisser le score.

### 12. Expliquer chaque score : pourquoi ce lead est chaud

[Hiba · 40 s] L’explicabilité. Un score seul ne suffit pas : un commercial n’appliquera pas une note qu’il ne comprend pas. Avec TreeSHAP, chaque score est décomposé en contributions des variables. Pour Omar, score 99 : il est en poste, il a passé 27 minutes sur le site et il vise le marketing. Le système en déduit l’action : l’appeler dans l’heure et lui proposer le format soir et week-end. À droite, ce qui pèse le plus en moyenne : le temps passé sur le site, puis la situation professionnelle, puis l’origine du lead.

## 3. Résultats — Hiba (≈ 2 min 15)

### 13. LightGBM classe les leads bien mieux qu’une règle simple

[Hiba · 35 s] Résultats des modèles. Nous comparons deux références sans IA et trois modèles. Sans score, l’AUC est de 0,5, le hasard. La règle métier la plus simple, trier par temps passé sur le site, donne 0,649. Les trois modèles font beaucoup mieux, autour de 0,85 à 0,86. Nous retenons LightGBM : meilleur AUC en validation croisée avec l’écart-type le plus faible, et à égalité avec la Random Forest en test ; le choix tient donc aussi à la vitesse et aux explications par lead. Les deux lignes grisées sont les modèles qui trichent avec des colonnes remplies après l’appel. Nous avons ajouté une contrainte monotone sur le temps passé : sans elle, le score faisait des sauts incohérents quand on augmentait le temps. Si on nous demande : au seuil de 50 %, exactitude 79,4 %, précision 74,3 %, rappel 71,0 %.

### 14. Les leads « Chaud » s’inscrivent à 80,4 %

[Hiba · 35 s] Les segments. Nous découpons le score en trois segments avec une règle d’action pour chacun. Les leads Chaud, score de 70 ou plus, sont 27 % des leads et s’inscrivent à 80,4 % : c’est 2,1 fois la moyenne, et 55 % de toutes les inscriptions. Les Tiède, 56 %. Les Froid, plus de la moitié des leads, ne s’inscrivent qu’à 16 % : on ne les appelle pas tout de suite, on les met dans une séquence de nurturing par e-mail. Ces chiffres sont des conversions réelles sur des leads que le modèle n’a jamais vus.

### 15. La courbe de gains : trouver les inscrits en moins d’appels

[Hiba · 35 s] La courbe de gains. C’est le graphique le plus parlant pour un directeur commercial. On trie les leads du meilleur score au plus faible. En appelant seulement les 30 % les mieux notés, on trouve 62,1 % de tous les futurs inscrits, alors qu’au hasard on en trouverait 30 %. En appelant la moitié des leads, on en trouve 84,9 %. C’est ce qu’on appelle le lift : ici, il vaut environ 2.

### 16. Même équipe, même effort : +70 % d’inscriptions

[Hiba · 30 s] L’impact métier. Pour parler en inscriptions plutôt qu’en AUC : imaginons 100 nouveaux leads par jour et deux commerciaux qui passent 25 appels chacun. Dans l’ordre d’arrivée, ils obtiennent environ 19 inscriptions par jour. En appelant les 50 meilleurs scores, ils en obtiennent environ 33 : +70 % avec exactement le même effort. Lecture critique : c’est une simulation sur notre jeu de test. Dans la vraie vie, la vitesse de rappel compte aussi, et il faudrait le confirmer par un test A/B, par exemple la moitié des commerciaux avec le score, l’autre moitié sans.

## 4. Intégration et démonstration — Nourhane (≈ 7 min 30)

### 17. Architecture : du formulaire à la fiche EspoCRM

[Nourhane · 50 s] Architecture. Un prospect remplit le formulaire de la landing page ; le tracking web fournit son comportement. L’API de scoring, écrite en Python avec FastAPI, appelle le modèle LightGBM, qui renvoie une probabilité et les contributions de chaque variable. L’API crée alors le prospect dans EspoCRM par son API REST, avec une clé API dédiée : score, segment, trois raisons, action recommandée, une note dans le flux et, si le lead est chaud, une tâche « appeler dans l’heure ». Deuxième chemin : si un commercial saisit un lead à la main, EspoCRM envoie un webhook Lead.create et l’API le score automatiquement. Le webhook est protégé par un jeton et par la signature HMAC qu’EspoCRM calcule à chaque envoi. Si EspoCRM est en panne, le lead est mis en file d’attente et renvoyé automatiquement. Tout cela a été testé de bout en bout sous Docker avec EspoCRM 9.2.7.

### 18. Pourquoi EspoCRM ? Comparaison de trois CRM

[Nourhane · 45 s] Les outils. Le module recommande EspoCRM pour notre sujet, et nous l’avons comparé à Odoo et à HubSpot. EspoCRM est open source et gratuit sans limite d’utilisateurs ; il s’héberge chez nous avec Docker, ce qui aide pour la loi 09-08 ; et son API REST est très simple : une clé API suffit, et on peut créer les champs et les webhooks par l’API. Odoo est plus complet mais plus lourd à déployer ; HubSpot est hébergé chez eux et son scoring prédictif est payant. Nous avons vérifié l’offre d’EspoCRM sur son site le 2 novembre 2026.

### 19. Comment le score arrive dans EspoCRM

[Nourhane · 50 s] L’intégration. Trois mécanismes relient notre IA à EspoCRM. Un : un script configure EspoCRM automatiquement, avec 19 champs IA, un panneau Scoring IA sur la fiche, le tri par score et un utilisateur API qui ne peut rien supprimer. Deux : quand un prospect remplit le formulaire, notre API crée la fiche par l’API REST d’EspoCRM, avec le score, une note qui l’explique et une tâche urgente si le lead est chaud. Trois : quand un commercial saisit un lead à la main, EspoCRM prévient notre API par un webhook signé, et le lead est scoré automatiquement.

### 20. Le site vitrine : capter et mesurer chaque prospect

[Nourhane · 35 s] Le site. Le point d’entrée est le site d’une école fictive. Il est optimisé pour le référencement naturel, il mesure le comportement du visiteur (visites, temps passé, pages vues) et retient la campagne d’où il vient grâce aux paramètres UTM. La case de consentement n’est pas cochée par défaut, conformément à la loi 09-08. Et le visiteur ne voit jamais son score : il reçoit simplement un message de remerciement.

### 21. Du formulaire au CRM en une seconde

[Nourhane · 3 min (démo en direct)] Démo. Avant de passer : EspoCRM ouvert sur la liste des prospects, le site ouvert sur localhost:8000/?demo=1 (avec un lien UTM, par exemple utm_source=instagram), la vidéo de secours prête. Étape 1 : cliquer « Cadre très engagé », envoyer. Montrer le score 99, le segment Chaud et les trois raisons : professionnel en poste, 27 minutes sur le site, spécialisation marketing. Préciser qu’un vrai visiteur ne voit qu’un message de remerciement : le score n’apparaît que dans la vue commerciale. Étape 2 : cliquer « Ouvrir la fiche dans EspoCRM » : le panneau Scoring IA, l’action recommandée et la tâche « Appeler … » à droite. Étape 3 : revenir au formulaire, « Curieux de passage » : score proche de 0, nurturing, pas de tâche. Étape 4 : dans EspoCRM, créer un prospect à la main avec un temps de 20 minutes et « Professionnel en poste », enregistrer, puis rafraîchir : le score apparaît grâce au webhook. Bonus si le temps le permet : le simulateur du tableau de bord, en déplaçant le curseur du temps passé.

### 22. Dans EspoCRM : prospects triés par score

[Nourhane · 30 s] Ce que voient les commerciaux. À gauche, la liste des prospects triée par score IA : ils commencent simplement par le haut. À droite, la fiche : le panneau Scoring IA en premier, avec le score, le segment, l’action recommandée et les trois raisons en français, et la tâche urgente dans la colonne de droite. Les noms sont fictifs, car le jeu de données est anonyme, et les e-mails utilisent le domaine réservé example.com.

### 23. Un prototype robuste, sécurisé et testé

[Nourhane · 45 s] Robustesse. Un prototype doit tenir en conditions réelles. Si EspoCRM tombe en panne, le lead est mis en file d’attente et envoyé automatiquement au retour : aucun prospect n’est perdu. Le webhook est protégé par un jeton et par la signature HMAC qu’EspoCRM calcule à chaque envoi. Le formulaire est protégé contre les robots, et une fiche existante n’est jamais écrasée. Tout cela est vérifié par 18 tests automatiques, et nous avons testé la chaîne complète avec Docker, y compris une panne d’EspoCRM.

### 24. Le tableau de bord du directeur commercial

[Nourhane · 30 s] Le tableau de bord. Pour le directeur commercial, tous ces résultats sont réunis dans un tableau de bord : les indicateurs clés, la courbe de gains, la conversion par segment, la comparaison des modèles avec les deux fuites évitées, et un simulateur qui montre comment le score change quand on modifie le profil d’un prospect. C’est un seul fichier qui fonctionne sans Internet.

## 5. Limites et perspectives — Nourhane (≈ 2 min 15)

### 25. Limites

[Nourhane · 40 s] Limites. Données : le jeu vient d’une école indienne en ligne ; avant de l’utiliser au Maroc, il faut ré-entraîner le modèle sur les leads de l’entreprise, quelques milliers suffisent. Biais : le modèle apprend des décisions passées des commerciaux. Droit : au Maroc, la loi 09-08 et la CNDP imposent d’informer la personne, c’est pourquoi notre formulaire a une case de consentement, et le commercial garde la décision finale. Coût et dérive : il faut héberger le service et surveiller la performance dans le temps.

### 26. 3 recommandations pour une entreprise marocaine

[Nourhane · 40 s] Recommandations. Un : brancher le tracking web sur le CRM dès le départ, parce que le temps passé et la source sont les variables qui pèsent le plus. Deux : fixer une règle de rappel par segment et la mesurer dans le CRM ; le gain vient autant de la vitesse que du modèle. Trois : utiliser WhatsApp Business pour les leads chauds, très utilisé au Maroc, en respectant la CNDP. Pour aller plus loin : ré-entraîner sur des données marocaines, garder une petite part d’appels au hasard pour surveiller les biais, et générer automatiquement le message de relance.

### 27. Conclusion et perspectives

[Nourhane · 30 s] Conclusion. En résumé, avec des outils gratuits et un modèle honnête, une école peut appeler d’abord les bons prospects : 80 % d’inscription chez les leads chauds et 70 % d’inscriptions en plus avec la même équipe. Pour aller plus loin : réentraîner sur des données marocaines, automatiser l’envoi de la brochure et le nurturing, prévenir le conseiller en temps réel, et comparer en pratique avec Odoo et HubSpot.

### 28. L’essentiel en une page

[Nourhane · 15 s] À retenir. Cette diapositive résume les chiffres et les notions clés du projet, pour que chacun puisse les retrouver.

### 29. Merci. Vos questions ?

[Nourhane · 10 s] Conclusion. « En résumé : avec des outils gratuits et un modèle honnête, une école peut appeler d’abord les bons prospects et obtenir environ 70 % d’inscriptions en plus avec la même équipe. Tout est sur GitHub. Merci, nous sommes prêtes pour vos questions. » Questions probables : pourquoi exclure Tags ? (fuite de données, diapo 6) ; pourquoi LightGBM et pas Random Forest ? (écart faible, explications et contrainte monotone) ; d’où viennent les noms dans le CRM ? (pseudonymes, le jeu est anonyme) ; comment ça marche si EspoCRM est coupé ? (le lead est mis en file d’attente et renvoyé automatiquement, aucun prospect perdu) ; pourquoi exclure la dernière activité ? (c’est souvent une action du commercial, diapo 6) ; le webhook est-il sécurisé ? (jeton + signature HMAC-SHA256 vérifiée) ; et au Maroc ? (ré-entraîner, CNDP).
