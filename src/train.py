"""Entraînement et évaluation du modèle de lead scoring.

Usage :  python src/train.py
Produit :
  models/lead_scoring_model.joblib   modèle de production (LightGBM + prétraitement)
  models/metrics.json                tous les indicateurs (repris dans les slides et le dashboard)
  data/processed/test_scored.csv     leads du jeu de test avec score, segment, raisons
  docs/dashboard_data.json           données du tableau de bord de démo
  reports/figures/*.png              figures du rapport
"""
from __future__ import annotations

import json
import sys
import warnings
from pathlib import Path

import joblib
import lightgbm as lgb
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.calibration import calibration_curve
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (accuracy_score, brier_score_loss, f1_score, precision_score,
                             recall_score, roc_auc_score, roc_curve)
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import FunctionTransformer, OneHotEncoder, StandardScaler

sys.path.insert(0, str(Path(__file__).resolve().parent))
from features import (BINARY, CATEGORICAL, FEATURES, FR_LABELS, ID_COL, NUMERIC,  # noqa: E402
                      fr, load_dataset)
from scoring import BANDS, LeadScorer, band_for  # noqa: E402

warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parents[1]
SEED = 42
FIG = ROOT / "reports" / "figures"
for d in [FIG, ROOT / "models", ROOT / "data" / "processed", ROOT / "docs"]:
    d.mkdir(parents=True, exist_ok=True)

# Palette (validée daltonisme, cf. README)
BLUE, ORANGE, AQUA, YELLOW, GREY = "#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#8a8984"
BAND_COLORS = {"Chaud": ORANGE, "Tiède": YELLOW, "Froid": BLUE}
plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 10, "axes.spines.top": False,
    "axes.spines.right": False, "axes.edgecolor": "#b9b8b3", "axes.labelcolor": "#52514e",
    "xtick.color": "#52514e", "ytick.color": "#52514e", "axes.grid": True,
    "grid.color": "#ecebe8", "grid.linewidth": 0.8, "figure.dpi": 140,
    "axes.axisbelow": True, "axes.titleweight": "bold", "axes.titlesize": 12, "axes.titlelocation": "left",
})


def preprocessor(cat_cols=CATEGORICAL) -> ColumnTransformer:
    return ColumnTransformer([
        ("num", Pipeline([("log", FunctionTransformer(np.log1p, feature_names_out="one-to-one")),
                          ("sc", StandardScaler())]), NUMERIC),
        ("bin", "passthrough", BINARY),
        ("cat", OneHotEncoder(handle_unknown="ignore", min_frequency=10), cat_cols),
    ])


def make_models(n_cols: int | None = None) -> dict:
    # Contrainte monotone : plus de temps passé sur le site ne peut jamais faire baisser le score
    mono = None
    if n_cols:
        mono = [0] * n_cols
        mono[NUMERIC.index("time_on_site_min")] = 1
    return {
        "Régression logistique": LogisticRegression(max_iter=3000, C=1.0),
        "Random Forest": RandomForestClassifier(n_estimators=400, min_samples_leaf=5,
                                                n_jobs=-1, random_state=SEED),
        "LightGBM": lgb.LGBMClassifier(n_estimators=350, learning_rate=0.03, num_leaves=31,
                                       min_child_samples=30, subsample=0.8, subsample_freq=1,
                                       colsample_bytree=0.8, reg_lambda=1.0, verbose=-1,
                                       random_state=SEED, monotone_constraints=mono,
                                       monotone_constraints_method="advanced"),
    }


def feature_groups(pre: ColumnTransformer) -> list[str]:
    """Pour chaque colonne transformée, la variable d'origine (pour agréger les contributions)."""
    groups = []
    for name in pre.get_feature_names_out():
        block, col = name.split("__", 1)
        if block == "cat":
            col = next(c for c in CATEGORICAL if col.startswith(c + "_"))
        groups.append(col)
    return groups


def gains_table(y: np.ndarray, p: np.ndarray, n_bins: int = 10) -> pd.DataFrame:
    order = np.argsort(-p)
    y_sorted = y[order]
    rows = []
    for k in range(1, n_bins + 1):
        n = int(round(len(y) * k / n_bins))
        rows.append({"pct_leads": k * 100 // n_bins,
                     "pct_conversions": round(100 * y_sorted[:n].sum() / y.sum(), 1),
                     "conv_rate_contacted": round(100 * y_sorted[:n].mean(), 1),
                     "decile_conv_rate": round(100 * y_sorted[int(round(len(y) * (k - 1) / n_bins)):n].mean(), 1)})
    return pd.DataFrame(rows)


def main() -> None:
    X, y, raw = load_dataset(ROOT / "data" / "raw" / "Leads.csv")
    ids = raw[ID_COL]
    X_tr, X_te, y_tr, y_te, id_tr, id_te = train_test_split(
        X, y, ids, test_size=0.25, stratify=y, random_state=SEED)
    cv = StratifiedKFold(5, shuffle=True, random_state=SEED)
    metrics: dict = {"dataset": {
        "source": "X Education Lead Scoring (Kaggle, public) - 9 240 leads réels anonymisés",
        "n_leads": int(len(X)), "n_train": int(len(X_tr)), "n_test": int(len(X_te)),
        "base_conversion_rate": round(float(y.mean()) * 100, 1),
        "n_features": len(FEATURES)}}

    # ---- 1. Comparaison des modèles (validation croisée sur le train) ----------
    comparison = []
    fitted = {}
    n_cols = len(preprocessor().fit(X_tr).get_feature_names_out())
    for name, model in make_models(n_cols).items():
        pipe = Pipeline([("pre", preprocessor()), ("model", model)])
        cv_auc = cross_val_score(pipe, X_tr, y_tr, cv=cv, scoring="roc_auc")
        pipe.fit(X_tr, y_tr)
        p = pipe.predict_proba(X_te)[:, 1]
        pred = (p >= 0.5).astype(int)
        fitted[name] = (pipe, p)
        comparison.append({
            "model": name, "cv_auc_mean": round(cv_auc.mean(), 4), "cv_auc_std": round(cv_auc.std(), 4),
            "test_auc": round(roc_auc_score(y_te, p), 4), "accuracy": round(accuracy_score(y_te, pred), 4),
            "precision": round(precision_score(y_te, pred), 4), "recall": round(recall_score(y_te, pred), 4),
            "f1": round(f1_score(y_te, pred), 4), "brier": round(brier_score_loss(y_te, p), 4)})
        print(f"{name:24s} CV AUC {cv_auc.mean():.4f} ± {cv_auc.std():.4f} | test AUC {comparison[-1]['test_auc']}")

    # Baselines : ordre d'arrivée (aléatoire) et règle métier "temps passé sur le site"
    rule = X_te["time_on_site_min"].values
    comparison.insert(0, {"model": "Règle simple (temps sur le site)", "cv_auc_mean": None, "cv_auc_std": None,
                          "test_auc": round(roc_auc_score(y_te, rule), 4)})
    comparison.insert(0, {"model": "Sans scoring (ordre d'arrivée)", "cv_auc_mean": None,
                          "cv_auc_std": None, "test_auc": 0.5})
    metrics["model_comparison"] = comparison

    # ---- 2. Piège de la fuite de données (deux niveaux) ----------------------
    # Niveau 1 (flagrant) : Tags et Lead Quality, saisies par le commercial après l'appel.
    # Niveau 2 (subtil)   : Last Activity = dernière activité à la date d'export, souvent une action
    #                       du commercial (SMS envoyé, appel, injoignable). Exclue du modèle de production.
    leaky_cols = ["Tags", "Lead Quality"]
    Xl = X.copy()
    for c in leaky_cols:
        Xl[c] = raw[c].fillna("Unknown").astype(str)
    Xl_tr, Xl_te = Xl.loc[X_tr.index], Xl.loc[X_te.index]
    leaky = Pipeline([("pre", preprocessor(CATEGORICAL + ["last_activity"] + leaky_cols)),
                      ("model", make_models()["LightGBM"])]).fit(Xl_tr, y_tr)  # sans contrainte (colonnes différentes)
    pl = leaky.predict_proba(Xl_te)[:, 1]
    metrics["leakage"] = {
        "columns": leaky_cols,
        "auc_with_leakage": round(roc_auc_score(y_te, pl), 4),
        "accuracy_with_leakage": round(accuracy_score(y_te, (pl >= .5).astype(int)), 4),
        "explanation": "Tags et Lead Quality sont saisis par les commerciaux APRÈS l'appel "
                       "(ex. 'Closed by Horizzon' = 99 % de conversion). Inutilisables pour décider qui appeler."}
    print("Avec fuite :", metrics["leakage"]["auc_with_leakage"])

    la = Pipeline([("pre", preprocessor(CATEGORICAL + ["last_activity"])),
                   ("model", make_models()["LightGBM"])]).fit(X_tr, y_tr)
    p_la = la.predict_proba(X_te)[:, 1]
    conv_by_act = (pd.DataFrame({"a": X["last_activity"], "y": y}).groupby("a")["y"]
                   .agg(["mean", "size"]).sort_values("mean", ascending=False))
    metrics["leakage_last_activity"] = {
        "column": "Last Activity",
        "auc_with_last_activity": round(roc_auc_score(y_te, p_la), 4),
        "conversion_by_activity": [{"activity": fr(a), "conv_rate": round(100 * r["mean"], 1), "n": int(r["size"])}
                                   for a, r in conv_by_act.iterrows()],
        "explanation": "Last Activity est la dernière activité connue à la date d'export : souvent une action "
                       "du commercial (« SMS envoyé » = 63 % de conversion, appel passé, injoignable). "
                       "Elle gonfle l'AUC mais n'est pas connue au moment de décider qui appeler."}
    print("Avec dernière activité :", metrics["leakage_last_activity"]["auc_with_last_activity"])

    # ---- 3. Modèle de production ----------------------------------------------
    best_name = "LightGBM"
    pipe, p = fitted[best_name]
    joblib.dump({"pipeline": pipe, "feature_groups": feature_groups(pipe.named_steps["pre"]),
                 "meta": {"model": best_name, "test_auc": roc_auc_score(y_te, p),
                          "features": FEATURES, "bands": BANDS}},
                ROOT / "models" / "lead_scoring_model.joblib")
    scorer = LeadScorer()
    y_arr = y_te.values

    # Indicateurs métier
    gains = gains_table(y_arr, p)
    top30 = gains.loc[gains.pct_leads == 30].iloc[0]
    scores = np.rint(p * 100).astype(int)
    bands = pd.Series([band_for(s)[0] for s in scores], index=X_te.index)
    band_stats = []
    for _, name, sla in BANDS:
        m = (bands == name).values
        band_stats.append({"band": name, "sla": sla, "n": int(m.sum()),
                           "share_leads": round(100 * m.mean(), 1),
                           "conv_rate": round(100 * y_arr[m].mean(), 1),
                           "share_conversions": round(100 * y_arr[m].sum() / y_arr.sum(), 1)})
    hot = next(b for b in band_stats if b["band"] == "Chaud")
    base = metrics["dataset"]["base_conversion_rate"]
    metrics["production_model"] = {
        "name": best_name, "test_auc": round(roc_auc_score(y_te, p), 4),
        "brier": round(brier_score_loss(y_te, p), 4),
        "top30_conv_rate": float(top30.conv_rate_contacted),
        "top30_share_conversions": float(top30.pct_conversions),
        "lift_top30": round(float(top30.conv_rate_contacted) / base, 2),
        "hot_conv_rate": hot["conv_rate"], "hot_lift": round(hot["conv_rate"] / base, 2)}
    metrics["bands"] = band_stats
    metrics["gains"] = gains.to_dict(orient="records")

    # Scénario capacité : 2 commerciaux x 25 appels/jour, 100 nouveaux leads/jour
    capacity, daily_leads = 50, 100
    share = capacity / daily_leads
    n = int(round(len(y_arr) * share))
    order = np.argsort(-p)
    conv_model = y_arr[order][:n].mean()
    metrics["capacity_scenario"] = {
        "daily_leads": daily_leads, "daily_calls": capacity,
        "conversions_per_day_fifo": round(capacity * base / 100, 1),
        "conversions_per_day_model": round(capacity * conv_model, 1),
        "gain_pct": round(100 * (conv_model / (base / 100) - 1), 1)}

    # Importance globale (moyenne |contribution TreeSHAP|)
    contrib = scorer.contributions(X_te)
    imp = contrib.abs().mean().sort_values(ascending=False)
    metrics["global_importance"] = [{"feature": f, "label": FR_LABELS[f], "importance": round(float(v), 4)}
                                    for f, v in imp.items()]

    # Calibration
    frac_pos, mean_pred = calibration_curve(y_te, p, n_bins=10, strategy="quantile")
    metrics["calibration"] = [{"predicted": round(float(a), 3), "observed": round(float(b), 3)}
                              for a, b in zip(mean_pred, frac_pos)]

    # ---- 4. Export des leads scorés ------------------------------------------
    scored = scorer.score_frame(X_te)
    out = X_te.copy()
    out.insert(0, "lead_number", id_te.values)
    out["converted"] = y_arr
    out["score"] = scored["score"]
    out["band"] = scored["band"]
    out["reasons"] = scored["reasons"].apply(lambda r: " | ".join(
        f"{'↑' if x['direction'] == '+' else '↓'} {x['text']}" for x in r))
    out["next_best_action"] = scored["next_best_action"]
    out.sort_values("score", ascending=False).to_csv(ROOT / "data" / "processed" / "test_scored.csv", index=False)

    # ---- 5. Modèle léger pour le simulateur du dashboard (logistique) --------
    lr_pipe = fitted["Régression logistique"][0]
    pre_lr = lr_pipe.named_steps["pre"]
    lr = lr_pipe.named_steps["model"]
    sc = pre_lr.named_transformers_["num"].named_steps["sc"]
    ohe = pre_lr.named_transformers_["cat"]
    names = pre_lr.get_feature_names_out()
    coefs = dict(zip(names, lr.coef_[0]))
    simulator = {
        "intercept": float(lr.intercept_[0]),
        "numeric": {f: {"mean": float(sc.mean_[i]), "scale": float(sc.scale_[i]),
                        "coef": float(coefs[f"num__{f}"])} for i, f in enumerate(NUMERIC)},
        "binary": {f: float(coefs[f"bin__{f}"]) for f in BINARY},
        "categorical": {f: {fr(cat): float(coefs.get(f"cat__{f}_{cat}", 0.0))
                            for cat in ohe.categories_[i]}
                        for i, f in enumerate(CATEGORICAL)},
        "infrequent": {f: float(coefs.get(f"cat__{f}_infrequent_sklearn", 0.0)) for f in CATEGORICAL},
        "labels": FR_LABELS, "test_auc": round(roc_auc_score(y_te, fitted["Régression logistique"][1]), 4)}

    # ROC des modèles (sous-échantillonné)
    roc = {}
    for name, (_, pp) in fitted.items():
        fpr, tpr, _ = roc_curve(y_te, pp)
        idx = np.linspace(0, len(fpr) - 1, 60).astype(int)
        roc[name] = [[round(float(fpr[i]), 3), round(float(tpr[i]), 3)] for i in idx]
    fpr, tpr, _ = roc_curve(y_te, pl)
    idx = np.linspace(0, len(fpr) - 1, 60).astype(int)
    roc["Avec fuite (Tags)"] = [[round(float(fpr[i]), 3), round(float(tpr[i]), 3)] for i in idx]

    top_leads = out.sort_values("score", ascending=False)
    sample = pd.concat([top_leads.head(12), top_leads.iloc[len(top_leads) // 2 - 4: len(top_leads) // 2 + 4],
                        top_leads.tail(6)])
    lead_rows = [{"lead_number": int(r.lead_number), "score": int(r.score), "band": r.band,
                  "converted": int(r.converted), "origin": fr(r.lead_origin), "source": fr(r.lead_source),
                  "occupation": fr(r.occupation), "time_min": float(r.time_on_site_min),
                  "visits": float(r.visits), "last_activity": fr(r.last_activity),
                  "reasons": r.reasons, "nba": r.next_best_action} for r in sample.itertuples()]
    hist = np.histogram(scores, bins=20, range=(0, 100))[0].tolist()
    hist_conv = [int(y_arr[(scores >= b) & (scores < b + 5 if b < 95 else scores <= 100)].sum())
                 for b in range(0, 100, 5)]
    dashboard = {**metrics, "roc": roc, "simulator": simulator, "leads": lead_rows,
                 "score_hist": {"all": hist, "converted": hist_conv}}
    (ROOT / "models" / "metrics.json").write_text(json.dumps(metrics, ensure_ascii=False, indent=2))
    (ROOT / "docs" / "dashboard_data.json").write_text(json.dumps(dashboard, ensure_ascii=False))

    make_figures(metrics, roc, y_arr, p, scores, imp)
    print(json.dumps(metrics["production_model"], indent=2, ensure_ascii=False))
    print(json.dumps(metrics["bands"], indent=2, ensure_ascii=False))
    print(json.dumps(metrics["capacity_scenario"], indent=2, ensure_ascii=False))


def make_figures(metrics, roc, y, p, scores, imp) -> None:
    # ROC
    fig, ax = plt.subplots(figsize=(6, 4.6))
    styles = {"Régression logistique": (AQUA, "-"), "Random Forest": (YELLOW, "-"),
              "LightGBM": (BLUE, "-"), "Avec fuite (Tags)": (GREY, "--")}
    for name, pts in roc.items():
        c, ls = styles[name]
        auc = next((m["test_auc"] for m in metrics["model_comparison"] if m["model"] == name),
                   metrics["leakage"]["auc_with_leakage"])
        a = np.array(pts)
        ax.plot(a[:, 0], a[:, 1], color=c, ls=ls, lw=2, label=f"{name} (AUC {auc:.3f})")
    ax.plot([0, 1], [0, 1], color="#c9c8c3", lw=1, ls=":", label="Hasard (AUC 0,500)")
    ax.set(xlabel="Taux de faux positifs", ylabel="Taux de vrais positifs",
           title="Courbes ROC sur le jeu de test (2 310 leads)")
    ax.legend(frameon=False, fontsize=8, loc="lower right")
    fig.tight_layout(); fig.savefig(FIG / "roc_curves.png"); plt.close(fig)

    # Gains cumulés
    g = pd.DataFrame(metrics["gains"])
    fig, ax = plt.subplots(figsize=(6, 4.4))
    ax.plot([0] + g.pct_leads.tolist(), [0] + g.pct_conversions.tolist(), color=BLUE, lw=2,
            marker="o", ms=5, label="Avec scoring IA")
    ax.plot([0, 100], [0, 100], color=GREY, lw=1.5, ls="--", label="Sans scoring (ordre d'arrivée)")
    t = g[g.pct_leads == 30].iloc[0]
    ax.annotate(f"{t.pct_conversions:.0f} % des conversions\nen appelant 30 % des leads",
                xy=(30, t.pct_conversions), xytext=(46, 22), fontsize=9,
                arrowprops=dict(arrowstyle="-", color="#52514e", lw=0.8))
    ax.set(xlabel="% des leads contactés (par score décroissant)", ylabel="% des conversions captées",
           title="Courbe de gains cumulés", xlim=(0, 100), ylim=(0, 102))
    ax.legend(frameon=False, loc="upper left")
    fig.tight_layout(); fig.savefig(FIG / "gains_curve.png"); plt.close(fig)

    # Segments
    b = pd.DataFrame(metrics["bands"])
    fig, ax = plt.subplots(figsize=(6, 3.6))
    bars = ax.bar(b.band, b.conv_rate, color=[BAND_COLORS[x] for x in b.band], width=0.55)
    ax.axhline(metrics["dataset"]["base_conversion_rate"], color=GREY, ls="--", lw=1.2)
    ax.text(2.33, metrics["dataset"]["base_conversion_rate"] + 2, "moyenne", color="#52514e", fontsize=8,
            ha="right")
    for r, bar in zip(b.itertuples(), bars):
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 2,
                f"{r.conv_rate:.0f} %\n({r.share_leads:.0f} % des leads)", ha="center", fontsize=9)
    ax.set(ylabel="Taux de conversion réel (%)", ylim=(0, 115), title="Conversion réelle par segment de score")
    ax.grid(axis="x", visible=False)
    fig.tight_layout(); fig.savefig(FIG / "bands_conversion.png"); plt.close(fig)

    # Importance
    fig, ax = plt.subplots(figsize=(6, 4))
    lab = [FR_LABELS[f] for f in imp.index][::-1]
    ax.barh(lab, imp.values[::-1], color=BLUE, height=0.6)
    ax.set(xlabel="Contribution moyenne |SHAP| (log-odds)", title="Ce qui fait le score (TreeSHAP)")
    ax.grid(axis="y", visible=False)
    fig.tight_layout(); fig.savefig(FIG / "feature_importance.png"); plt.close(fig)

    # Fuite
    comp = {m["model"]: m["test_auc"] for m in metrics["model_comparison"]}
    labels = ["Sans scoring", "Règle simple", "Logistique", "LightGBM", "Fuite niv. 2\n(dern. activité)",
              "Fuite niv. 1\n(Tags)"]
    vals = [0.5, comp["Règle simple (temps sur le site)"], comp["Régression logistique"], comp["LightGBM"],
            metrics["leakage_last_activity"]["auc_with_last_activity"], metrics["leakage"]["auc_with_leakage"]]
    fig, ax = plt.subplots(figsize=(7.2, 3.8))
    bars = ax.bar(labels, vals, color=[GREY, GREY, AQUA, BLUE, "#d9d8d3", "#d9d8d3"], width=0.55,
                  edgecolor=["none"] * 4 + [GREY, GREY], hatch=[None] * 4 + ["//", "//"])
    for v, bar in zip(vals, bars):
        ax.text(bar.get_x() + bar.get_width() / 2, v + 0.01, f"{v:.3f}", ha="center", fontsize=9)
    ax.set(ylim=(0.4, 1.05), ylabel="AUC (test)", title="Performance : baselines, modèles et piège de la fuite")
    ax.grid(axis="x", visible=False)
    fig.tight_layout(); fig.savefig(FIG / "model_comparison.png"); plt.close(fig)


if __name__ == "__main__":
    main()
