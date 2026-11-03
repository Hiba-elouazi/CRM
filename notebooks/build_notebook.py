"""Génère et exécute notebooks/01_lead_scoring.ipynb (python notebooks/build_notebook.py)."""
from pathlib import Path

import nbformat as nbf
from nbconvert.preprocessors import ExecutePreprocessor

HERE = Path(__file__).resolve().parent
nb = nbf.v4.new_notebook()
C = []
md = lambda s: C.append(nbf.v4.new_markdown_cell(s))  # noqa: E731
code = lambda s: C.append(nbf.v4.new_code_cell(s))  # noqa: E731

md("""# Lead scoring prédictif connecté à EspoCRM
**Équipe 12 — Module Webmarketing et CRM — ENSAH, TDIA3, 2026/2027**

**Problème.** Une école de formation reçoit des centaines de leads par semaine (formulaires, Google Ads, chat,
recommandations). Les commerciaux les appellent dans l'ordre d'arrivée : seuls **38,5 %** se convertissent,
et les meilleurs prospects attendent pendant qu'on appelle des curieux.

**Objectif mesurable.** Attribuer à chaque lead un **score de 0 à 100** dès son arrivée dans le CRM, expliqué
en langage commercial, pour que l'équipe appelle d'abord les leads les plus susceptibles de s'inscrire.

**Données.** *X Education Lead Scoring* (Kaggle, public) : 9 240 leads réels anonymisés d'une école de formation
en ligne, avec leur comportement web et le résultat final (`Converted`).

Plan : 1. Exploration · 2. Le piège de la fuite de données · 3. Modèles et comparaison · 4. Indicateurs métier
· 5. Explicabilité · 6. Envoi dans EspoCRM.""")

code("""import sys, json, warnings
sys.path.insert(0, '../src')
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd, matplotlib.pyplot as plt
from IPython.display import Image, display
from features import load_dataset, build_features, LEAKY_COLS, FEATURES, FR_LABELS, fr
pd.set_option('display.max_colwidth', 120)
X, y, raw = load_dataset('../data/raw/Leads.csv')
print(f"{len(raw)} leads, {raw.shape[1]} colonnes brutes, taux de conversion = {y.mean():.1%}")""")

md("## 1. Exploration\nValeurs manquantes : beaucoup de champs du formulaire sont laissés sur « Select » "
   "(valeur par défaut). On les traite comme « Non renseigné », ce qui est en soi un signal.")
code("""miss = raw.replace('Select', np.nan).isna().mean().sort_values(ascending=False).head(12)
(miss * 100).round(1).to_frame('% manquant')""")

code("""def conv(col, n=8):
    t = raw.replace('Select', np.nan).groupby(col, dropna=False)['Converted'].agg(['count', 'mean'])
    t['mean'] = (t['mean'] * 100).round(1)
    return t.rename(columns={'count': 'leads', 'mean': '% conversion'}).sort_values('leads', ascending=False).head(n)
display(conv('Lead Origin')); display(conv('Lead Source')); display(conv('What is your current occupation'))""")

code("""fig, ax = plt.subplots(1, 2, figsize=(11, 3.6))
t = raw['Total Time Spent on Website'] / 60
ax[0].hist([t[y == 0], t[y == 1]], bins=30, label=['Non converti', 'Converti'], color=['#8a8984', '#2a78d6'])
ax[0].set(title='Temps passé sur le site (min)', xlabel='minutes', ylabel='leads'); ax[0].legend(frameon=False)
q = pd.qcut(t.rank(method='first'), 5, labels=['Q1', 'Q2', 'Q3', 'Q4', 'Q5'])
(y.groupby(q).mean() * 100).plot.bar(ax=ax[1], color='#2a78d6', rot=0)
ax[1].set(title='Conversion par quintile de temps passé', ylabel='% conversion', xlabel='')
for a in ax: a.spines[['top', 'right']].set_visible(False)
plt.tight_layout()""")

md("""**Lecture.** Le temps passé sur le site, la situation professionnelle (les professionnels en poste convertissent
à 92 %) et l'origine (formulaires publicitaires, recommandations) sont très discriminants.""")

md("""## 2. Le piège de la fuite de données (data leakage)
Certaines colonnes sont remplies par les commerciaux **après** l'appel. Exemple : la colonne `Tags`.""")
code("conv('Tags', 10)")
md("""« Closed by Horizzon » = 99 % de conversion, « Ringing » = 3 % : ces valeurs décrivent le résultat de l'appel,
pas le prospect. Un modèle qui les utilise obtient un score spectaculaire (AUC 0,976, exactitude 93 % dans notre
test) **mais il est inutilisable** : au moment où il faut décider qui appeler, ces colonnes sont vides.

**Notre choix :** exclure toutes les colonnes post-contact.

### Deuxième piège, plus subtil : `Last Activity`
Cette colonne n'est pas la première action du prospect mais sa **dernière activité connue à la date d'export**,
donc souvent une action de l'équipe commerciale : SMS envoyé, appel passé, prospect injoignable.""")
code("conv('Last Activity', 12)")
md("""« SMS Sent » (63 % de conversion) est un SMS envoyé par le commercial, en général à un prospect déjà intéressé ;
« Had a Phone Conversation » ou « Unreachable » décrivent l'appel lui-même. Garder cette colonne ferait gagner
près de 3 points d'AUC… grâce à de l'information que l'on n'a pas au moment de décider qui appeler.
Nous l'excluons aussi : notre chiffre est plus bas, mais il est honnête. (Elle reste affichée dans le CRM,
à titre d'information, sans entrer dans le score.)""")
code("print('Colonnes exclues :', LEAKY_COLS)\nprint('Variables retenues :', [FR_LABELS[f] for f in FEATURES])\nX.head()")

md("""## 3. Modèles et comparaison
Découpage stratifié 75 % entraînement / 25 % test, validation croisée à 5 plis sur l'entraînement.
Deux références (« baselines ») : l'ordre d'arrivée (aléatoire) et une règle métier simple (trier par temps passé).
Le script `src/train.py` fait tout le travail ; on l'exécute et on lit ses résultats.""")
code("""import subprocess
print(subprocess.run([sys.executable, '../src/train.py'], capture_output=True, text=True).stdout[:400])
m = json.load(open('../models/metrics.json'))
pd.DataFrame(m['model_comparison']).set_index('model')""")
code("display(Image('../reports/figures/model_comparison.png', width=620))\ndisplay(Image('../reports/figures/roc_curves.png', width=560))")
md("""**Lecture critique.** LightGBM et Random Forest sont au coude-à-coude (écart < 0,01 AUC, dans la marge de la
validation croisée). On retient **LightGBM** : meilleur AUC (de peu) en test et en validation croisée, rapide,
compatible avec les explications TreeSHAP par lead, et il accepte une **contrainte monotone** : plus de temps passé
sur le site ne peut jamais faire baisser le score (sans contrainte, le score faisait des sauts incohérents). La régression logistique, à peine moins bonne,
sert de version légère dans le simulateur du tableau de bord. Les modèles « avec fuite » sont au-dessus :
c'est exactement l'écart qu'il ne faut pas croire.""")
code("""print('AUC modèle de production (sans fuite) :', m['production_model']['test_auc'])
print('AUC avec Last Activity (fuite niveau 2) :', m['leakage_last_activity']['auc_with_last_activity'])
print('AUC avec Tags + Lead Quality (fuite niveau 1) :', m['leakage']['auc_with_leakage'])""")

md("## 4. Indicateurs métier\nUn AUC ne parle pas à un directeur commercial. Traduisons en appels et en inscriptions.")
code("""display(Image('../reports/figures/gains_curve.png', width=560))
pd.DataFrame(m['gains']).rename(columns={'pct_leads': '% leads appelés', 'pct_conversions': '% conversions captées',
    'conv_rate_contacted': '% conversion des appelés', 'decile_conv_rate': '% conversion du décile'})""")
code("""display(Image('../reports/figures/bands_conversion.png', width=560))
pd.DataFrame(m['bands'])""")
code("""s = m['capacity_scenario']
print(f"Scénario : {s['daily_leads']} nouveaux leads/jour, capacité {s['daily_calls']} appels/jour")
print(f"  Ordre d'arrivée : {s['conversions_per_day_fifo']} inscriptions/jour")
print(f"  Scoring IA      : {s['conversions_per_day_model']} inscriptions/jour  (+{s['gain_pct']} %)")""")

md("""## 5. Explicabilité : pourquoi ce score ?
Un commercial n'appliquera pas un score qu'il ne comprend pas. On décompose chaque prédiction avec TreeSHAP
(contributions exactes de LightGBM), regroupées par variable d'origine, puis traduites en phrases.""")
code("display(Image('../reports/figures/feature_importance.png', width=560))")
code("""from scoring import LeadScorer
scorer = LeadScorer()
from sklearn.model_selection import train_test_split
_, X_test = train_test_split(X, test_size=0.25, stratify=y, random_state=42)  # même découpage que train.py
X_te = X_test.sample(5, random_state=7)  # 5 leads jamais vus par le modèle
res = scorer.score_frame(X_te)
for idx, r in res.iterrows():
    print(f"Lead {raw.loc[idx, 'Lead Number']} -> score {r.score}/100 ({r.band}) | réel : {'converti' if y[idx] else 'non converti'}")
    for x in r.reasons: print(f"    {'↑' if x['direction']=='+' else '↓'} {x['text']}")
    print(f"    Action : {r.next_best_action}\\n")""")

md("""## 6. Envoi dans EspoCRM
Le score n'a de valeur que s'il arrive là où travaillent les commerciaux. Deux modes :

* **Temps réel** — `api/app.py` (FastAPI) : un formulaire web crée le lead dans EspoCRM via l'API REST
  (`POST /api/v1/Lead`) avec son score, son segment, ses 3 raisons et l'action recommandée ; un lead « Chaud »
  déclenche automatiquement une tâche « Appeler dans l'heure ».
* **Lot** — `src/push_leads.py` : re-score et synchronise les leads existants.

```bash
python src/setup_espocrm.py      # crée les champs personnalisés et la vue liste
python src/push_leads.py import --limit 300
uvicorn api.app:app --port 8000  # formulaire de démo sur http://localhost:8000
```""")

md("""## 7. Limites et recommandations
* **Données** : école indienne (X Education) ; il faut ré-entraîner sur les données d'une entreprise marocaine.
* **Biais** : le modèle reproduit les priorités passées des commerciaux ; surveiller qu'aucun profil ne soit
  durablement ignoré (re-scorer, garder un échantillon aléatoire d'appels).
* **Droit** : loi 09-08 (CNDP) — informer les prospects du profilage, déclarer le traitement, ne pas utiliser
  de données sensibles.
* **Dérive** : re-entraîner chaque trimestre, suivre l'AUC et la conversion par segment dans le CRM.""")

nb["cells"] = C
nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
ExecutePreprocessor(timeout=900, kernel_name="python3").preprocess(nb, {"metadata": {"path": str(HERE)}})
nbf.write(nb, HERE / "01_lead_scoring.ipynb")
print("ok")
