# LeadSense Maroc · Équipe 12

**Module Webmarketing et CRM · TDIA3 · S5 · 2026/2027** (Pr Sara Ouald Chaib)
Binôme : Hiba El Ouazi · Nourhane Elhouari

Capter, qualifier et prioriser les prospects d'une école de formation marocaine grâce à l'IA,
avec un CRM open source (**EspoCRM**) alimenté automatiquement via son API REST.

> Le document de cadrage complet (sujet, architecture, répartition des tâches, planning, soutenance,
> questions du jury) est ici : [`docs/LeadSense_Equipe12_Cadrage.pdf`](docs/LeadSense_Equipe12_Cadrage.pdf)

## Flux

Annonce (UTM) → landing page + chatbot IA → API FastAPI → modèle de scoring ML (score 0-100 + SHAP)
→ fiche Lead dans EspoCRM (score, segment, tâche de rappel) → tableau de bord Streamlit.

## Données

[Lead Scoring Dataset (X Education)](https://www.kaggle.com/datasets/amritachatterjee09/lead-scoring-dataset),
9 240 prospects, cible `Converted`. Fichier à placer dans `data/raw/Leads.csv`.

## Démarrer EspoCRM

```bash
cp .env.example .env   # puis modifier les mots de passe
docker compose up -d   # EspoCRM sur http://localhost:8080
```

## Structure

| Dossier | Contenu |
|---|---|
| `data/` | `raw/` dataset Kaggle, `demo/` leads de démonstration |
| `notebooks/` | EDA, modèles, lift, SHAP |
| `api/` | FastAPI : scoring + client EspoCRM |
| `landing/` | page d'atterrissage + chatbot |
| `dashboard/` | tableau de bord Streamlit |
| `models/` | modèle exporté |
| `docs/` | cadrage, slides, fiche d'une page, captures |
