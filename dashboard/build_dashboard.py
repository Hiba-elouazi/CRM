"""Construit le tableau de bord hors ligne (un seul fichier HTML, sans connexion internet).

  python src/train.py                  # produit docs/dashboard_data.json
  python dashboard/build_dashboard.py  # -> dashboard/data/*.json + dashboard/tableau_de_bord.html

page.html est la page du tableau de bord publié sur claude.ai ; elle utilise une petite API `dash`
(données, dessins, couleurs) et des variables CSS du thème. Ce script fournit une version locale de
cette API, embarque les données, d3 et la police, et assemble le tout.
"""
from __future__ import annotations

import base64
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
FONTS = ROOT / "presentation" / "assets" / "fonts"


def build_datasets() -> dict[str, list[dict]]:
    m = json.loads((ROOT / "docs" / "dashboard_data.json").read_text())
    pm, cs, ds = m["production_model"], m["capacity_scenario"], m["dataset"]
    kpis = [{"n_leads": ds["n_leads"], "n_test": ds["n_test"], "base_conv_rate": ds["base_conversion_rate"],
             "test_auc": pm["test_auc"], "hot_conv_rate": pm["hot_conv_rate"], "hot_lift": pm["hot_lift"],
             "top30_conv_rate": pm["top30_conv_rate"], "top30_share_conversions": pm["top30_share_conversions"],
             "daily_leads": cs["daily_leads"], "daily_calls": cs["daily_calls"],
             "per_day_fifo": cs["conversions_per_day_fifo"], "per_day_model": cs["conversions_per_day_model"],
             "gain_pct": cs["gain_pct"], "leak_auc": m["leakage"]["auc_with_leakage"],
             "leak_accuracy": m["leakage"]["accuracy_with_leakage"],
             "la_auc": m["leakage_last_activity"]["auc_with_last_activity"], "lr_auc": m["simulator"]["test_auc"]}]
    short = {"Sans scoring (ordre d'arrivée)": "Ordre d'arrivée", "Règle simple (temps sur le site)": "Règle simple",
             "Régression logistique": "Logistique", "Random Forest": "Random Forest", "LightGBM": "LightGBM"}
    models = [{"model": short[c["model"]],
               "kind": "baseline" if c["cv_auc_mean"] is None else ("retenu" if c["model"] == "LightGBM" else "modèle"),
               "cv_auc": c["cv_auc_mean"], "test_auc": c["test_auc"]} for c in m["model_comparison"]]
    models.append({"model": "Avec dernière activité", "kind": "fuite", "cv_auc": None,
                   "test_auc": m["leakage_last_activity"]["auc_with_last_activity"]})
    models.append({"model": "Avec fuite (Tags)", "kind": "fuite", "cv_auc": None,
                   "test_auc": m["leakage"]["auc_with_leakage"]})
    gains = [{"pct_leads": 0, "pct_conversions": 0.0, "conv_rate_contacted": None, "decile_conv_rate": None}] + m["gains"]
    bands = [{k: b[k] for k in ["band", "sla", "n", "share_leads", "conv_rate", "share_conversions"]} for b in m["bands"]]
    importance = [{"feature": i["feature"], "label": i["label"], "importance": i["importance"]}
                  for i in m["global_importance"]]
    roc = [{"model": k, "fpr": a, "tpr": b} for k, pts in m["roc"].items() for a, b in pts]
    hist = [{"bucket": f"{b}-{b + 4 if b < 95 else 100}", "from": b, "total": t, "converted": c, "not_converted": t - c}
            for b, t, c in zip(range(0, 100, 5), m["score_hist"]["all"], m["score_hist"]["converted"])]
    s = m["simulator"]
    sim = [{"feature": "intercept", "kind": "intercept", "level": "", "label": "", "coef": s["intercept"],
            "mean": None, "scale": None}]
    sim += [{"feature": f, "kind": "numeric", "level": "", "label": s["labels"][f], "coef": v["coef"],
             "mean": v["mean"], "scale": v["scale"]} for f, v in s["numeric"].items()]
    sim += [{"feature": f, "kind": "binary", "level": "", "label": s["labels"][f], "coef": c, "mean": None,
             "scale": None} for f, c in s["binary"].items()]
    sim += [{"feature": f, "kind": "categorical", "level": lv, "label": s["labels"][f], "coef": c, "mean": None,
             "scale": None} for f, levels in s["categorical"].items() for lv, c in levels.items()]
    leads = [{"lead": str(r["lead_number"]), "score": r["score"], "band": r["band"],
              "converted": "Oui" if r["converted"] else "Non", "occupation": r["occupation"], "source": r["source"],
              "origin": r["origin"], "time_min": r["time_min"], "last_activity": r["last_activity"],
              "reasons": r["reasons"], "action": r["nba"]} for r in m["leads"]]
    return {"kpis": kpis, "models": models, "gains": gains, "bands": bands, "importance": importance, "roc": roc,
            "score_hist": hist, "simulator": sim, "leads": leads}


THEME = """
:root {
  color-scheme: light;
  --font-anthropic-sans: 'IBM Plex Sans', system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif;
  --font-anthropic-serif: Georgia, 'Times New Roman', serif;
  --color-fg: #1f1e1c; --color-fg-muted: #6b6a66; --color-bg: #faf9f7; --color-panel: #ffffff;
  --color-border-line: #e6e4df; --color-ok: #1a7f4e; --color-bad: #c2412d; --color-warn: #a86b00;
  --cds-gap-xs: 4px; --cds-gap-sm: 8px; --cds-gap-md: 16px; --cds-gap-lg: 24px; --cds-gap-xl: 40px;
  --cds-pad-xs: 4px; --cds-pad-sm: 8px; --cds-pad-md: 12px; --cds-pad-lg: 20px;
  --cds-font-size-caption: 12px; --cds-font-size-body: 14px; --cds-font-size-heading: 16px; --cds-font-size-title: 22px;
  --cds-font-weight-medium: 600; --cds-radius: 10px;
  --cds-chart-grid: #ecebe8; --cds-chart-axis: #b9b8b3; --cds-chart-reference: #8a8984; --cds-chart-muted: #c9c8c3;
  --cds-chart-status-critical: #d6532a; --cds-surface-popover: #ffffff; --cds-border: #e0ded9;
  --cds-shadow-popover: 0 6px 20px rgba(0,0,0,.12); --cds-text-secondary: #6b6a66; --cds-dur-slow: .3s; --cds-ease-out: ease-out;
}
@media (prefers-color-scheme: dark) { :root {
  color-scheme: dark;
  --color-fg: #f0efec; --color-fg-muted: #a8a7a1; --color-bg: #1a1a19; --color-panel: #232321;
  --color-border-line: #3a3a37; --color-ok: #4cc38a; --color-bad: #ef7a63; --color-warn: #e0a83a;
  --cds-chart-grid: #333331; --cds-chart-axis: #57564f; --cds-chart-reference: #8f8e88; --cds-chart-muted: #5c5b55;
  --cds-chart-status-critical: #ef7a50; --cds-surface-popover: #2b2b29; --cds-border: #44443f; --cds-text-secondary: #a8a7a1;
} }
html, body { margin: 0; background: var(--color-bg); color: var(--color-fg); font-family: var(--font-anthropic-sans); }
#dash-root { padding: 32px var(--dash-gutter, 24px) 48px; }
.dash-banner { font: 12px/1.4 var(--font-anthropic-sans); color: var(--color-fg-muted); text-align: center; padding: 10px 16px;
  border-bottom: 1px solid var(--color-border-line); }
"""

SHIM = """
(() => {
  const DATA = window.__DASH_DATA__;
  const dark = matchMedia('(prefers-color-scheme: dark)').matches;
  const colors = dark ? ['#3987e5','#d95926','#199e70','#c98500','#d55181','#008300','#9085e9','#e66767']
                      : ['#2a78d6','#eb6834','#1baf7a','#eda100','#e87ba4','#008300','#6250d6','#e34948'];
  const draws = {}, onDataFns = [];
  const run = (name) => document.querySelectorAll(`[data-draw="${name}"]`).forEach((el) => {
    try { draws[name](el); } catch (e) { console.error('draw', name, e); }
  });
  window.dash = {
    colors,
    data: (id) => DATA[id] ? { status: 'ok', data: DATA[id], columns: Object.keys(DATA[id][0] || {}), meta: [], refreshing: false }
                           : { status: 'missing', data: [], columns: [], meta: [] },
    draw: (name, fn) => { if (typeof fn === 'function') draws[name] = fn; else if (draws[name]) run(name); },
    onData: (fn) => { onDataFns.push(fn); },
    params: () => ({}), setParams: () => {}, resetParams: () => {}, setLink: () => {}, refresh: () => {},
    calc: () => {}, loader: () => {},
  };
  window.__dashStart = () => {
    onDataFns.forEach((fn) => fn());
    Object.keys(draws).forEach(run);
    let w = innerWidth;
    addEventListener('resize', () => { if (Math.abs(innerWidth - w) > 4) { w = innerWidth; Object.keys(draws).forEach(run); } });
  };
})();
"""


def font_faces() -> str:
    out = []
    for w in (400, 500, 600):
        f = FONTS / f"ibm-plex-sans-latin-{w}-normal.woff2"
        if f.exists():
            b64 = base64.b64encode(f.read_bytes()).decode()
            out.append(f"@font-face{{font-family:'IBM Plex Sans';font-weight:{w};font-display:swap;"
                       f"src:url(data:font/woff2;base64,{b64}) format('woff2');}}")
    return "\n".join(out)


def main() -> None:
    data = build_datasets()
    (HERE / "data").mkdir(exist_ok=True)
    for name, rows in data.items():
        (HERE / "data" / f"{name}.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1))
    page = (HERE / "page.html").read_text().replace('<meta name="dash-one-writer">', "")
    d3 = (HERE / "vendor" / "d3.min.js").read_text()
    html = f"""<!doctype html>
<html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Lead scoring IA — Équipe 12 · Tableau de bord</title>
<style>{font_faces()}{THEME}</style>
<script>{d3}</script>
<script>window.__DASH_DATA__ = {json.dumps(data, ensure_ascii=False)};</script>
<script>{SHIM}</script>
</head><body>
<div class="dash-banner">Version hors ligne du tableau de bord · données produites par src/train.py · ENSAH TDIA3, équipe 12</div>
<div id="dash-root">
{page}
</div>
<script>window.__dashStart();</script>
</body></html>
"""
    (HERE / "tableau_de_bord.html").write_text(html)
    print(f"dashboard/tableau_de_bord.html ({len(html) // 1024} Ko), {len(data)} jeux de données dans dashboard/data/")


if __name__ == "__main__":
    main()
