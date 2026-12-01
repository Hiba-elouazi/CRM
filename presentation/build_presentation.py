"""Assemble les 16 diapositives en une page HTML hors ligne, un PDF et les notes de l'orateur.

  python presentation/build_presentation.py            # HTML + notes
  python presentation/build_presentation.py --pdf      # + PDF (nécessite playwright et Chrome/Chromium)

Entrées : presentation/deck.json (ordre des diapositives) et presentation/slides/<id>.html
(une <section> 1920×1080 par fichier, styles en ligne, notes de l'orateur dans <aside>).
Sorties : presentation/presentation.html, presentation/notes_orateur.md,
          presentation/Lead_scoring_IA_EspoCRM.pdf
"""
from __future__ import annotations

import argparse
import html
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
PDF_NAME = "Lead_scoring_IA_EspoCRM.pdf"

# Les captures d'écran référencées /_blob/<id> dans les sources sont remplacées par les fichiers locaux.
IMAGES = {
    "/_blob/9ab88f5128cfb506ebe506f8a95c1671": "assets/images/demo_form_result.png",
    "/_blob/5e58ee4a0085d4cc2e147572b639a589": "assets/images/espocrm_lead_list.png",
    "/_blob/ec2e375c9d34e23f0a52f4ff3dad9cd9": "assets/images/espocrm_lead_detail.png",
}

FONTS = """
@font-face { font-family: 'Space Grotesk'; font-weight: 300 700; font-display: block;
  src: url(assets/fonts/space-grotesk-latin-wght-normal.woff2) format('woff2'); unicode-range: U+0000-00FF, U+0131, U+0152-0153, U+02BB-02BC, U+02C6, U+02DA, U+02DC, U+0304, U+0308, U+0329, U+2000-206F, U+20AC, U+2122, U+2191, U+2193, U+2212, U+2215, U+FEFF, U+FFFD; }
@font-face { font-family: 'Space Grotesk'; font-weight: 300 700; font-display: block;
  src: url(assets/fonts/space-grotesk-latin-ext-wght-normal.woff2) format('woff2'); unicode-range: U+0100-02BA, U+02BD-02C5, U+02C7-02CC, U+02CE-02D7, U+02DD-02FF, U+0304, U+0308, U+0329, U+1D00-1DBF, U+1E00-1E9F, U+1EF2-1EFF, U+2020, U+20A0-20AB, U+20AD-20C0, U+2113, U+2C60-2C7F, U+A720-A7FF; }
""" + "".join(f"""
@font-face {{ font-family: 'IBM Plex Sans'; font-weight: {w}; font-display: block;
  src: url(assets/fonts/ibm-plex-sans-latin-{w}-normal.woff2) format('woff2'); unicode-range: U+0000-00FF, U+0131, U+0152-0153, U+02BB-02BC, U+02C6, U+02DA, U+02DC, U+0304, U+0308, U+0329, U+2000-206F, U+20AC, U+2122, U+2191, U+2193, U+2212, U+2215, U+FEFF, U+FFFD; }}
@font-face {{ font-family: 'IBM Plex Sans'; font-weight: {w}; font-display: block;
  src: url(assets/fonts/ibm-plex-sans-latin-ext-{w}-normal.woff2) format('woff2'); unicode-range: U+0100-02BA, U+02BD-02C5, U+02C7-02CC, U+02CE-02D7, U+02DD-02FF, U+1E00-1E9F, U+2020, U+20A0-20AB, U+20AD-20C0, U+2113, U+2C60-2C7F, U+A720-A7FF; }}""" for w in (400, 500, 600))

# Reproduit les règles du format de diapositive (canevas 1920×1080, styles par défaut des balises)
BASE_CSS = """
* { box-sizing: border-box; margin: 0; }
html, body { background: #2b2b2b; }
body { font-family: 'IBM Plex Sans', Arial, sans-serif; }
.frame { position: relative; width: min(100vw - 32px, 1600px); aspect-ratio: 16 / 9; margin: 16px auto; overflow: hidden;
         box-shadow: 0 6px 24px rgba(0,0,0,.35); border-radius: 6px; }
section { position: absolute; left: 0; top: 0; width: 1920px; height: 1080px; overflow: hidden;
          transform-origin: 0 0; transform: scale(var(--s, .5)); }
section div:not([style*="display"]) { display: flex; flex-direction: column; }
section h1 { font-size: 96px; font-weight: 600; line-height: 1.1; }
section h2 { font-size: 64px; font-weight: 600; line-height: 1.15; }
section h3 { font-size: 44px; font-weight: 600; line-height: 1.2; }
section p, section li { font-size: 32px; line-height: 1.4; }
section ul { padding-left: 1.2em; }
section b { font-weight: 600; }
section table { border-collapse: collapse; width: 100%; }
section th, section td { padding: .35em .6em; border-bottom: 1px solid rgba(20,33,61,.18); vertical-align: top; text-align: left; }
section th { font-weight: 600; }
section aside { display: none; }
section img { display: block; }
.title { color: #ddd; font: 14px/1.4 system-ui, sans-serif; text-align: center; margin-top: 16px; }
@media print {
  @page { size: 1920px 1080px; margin: 0; }
  html, body { background: none; }
  .title { display: none; }
  .frame { width: 1920px; height: 1080px; margin: 0; box-shadow: none; border-radius: 0; break-after: page; }
  section { transform: none; }
}
"""

SCALE_JS = """
const fit = () => document.querySelectorAll('.frame').forEach(f => f.style.setProperty('--s', f.clientWidth / 1920));
addEventListener('resize', fit); fit();
"""


def arrow_svg(conns: list[dict]) -> str:
    """Remplace les <x-connector> par des lignes SVG avec pointes de flèche."""
    defs, lines = [], []
    for i, c in enumerate(conns):
        col = c["color"]
        mid = f"m{i}"
        defs.append(f'<marker id="{mid}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="5" markerHeight="5" '
                    f'orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="{col}"/></marker>')
        dash = ' stroke-dasharray="12 9"' if c["dashed"] else ""
        start = f' marker-start="url(#{mid})"' if c["head"] == "both" else ""
        end = f' marker-end="url(#{mid})"' if c["head"] in ("end", "both") else ""
        lines.append(f'<line x1="{c["x1"]}" y1="{c["y1"]}" x2="{c["x2"]}" y2="{c["y2"]}" stroke="{col}" '
                     f'stroke-width="{c["w"]}"{dash}{start}{end}/>')
    return ('<svg style="position:absolute;left:0;top:0;width:1920px;height:1080px;pointer-events:none" '
            'viewBox="0 0 1920 1080" aria-hidden="true"><defs>' + "".join(defs) + "</defs>" + "".join(lines) + "</svg>")


def convert(section: str) -> str:
    for blob, path in IMAGES.items():
        section = section.replace(blob, path)
    conns = []
    for m in re.finditer(r"<x-connector([^>]*)></x-connector>", section):
        a = dict(re.findall(r'([\w-]+)="([^"]*)"', m.group(1)))
        style = a.get("style", "")
        conns.append({"x1": a["x1"], "y1": a["y1"], "x2": a["x2"], "y2": a["y2"], "head": a.get("head", "end"),
                      "color": re.search(r"color:([^;]+)", style).group(1),
                      "w": re.search(r"border-width:(\d+)", style).group(1) if "border-width" in style else "2",
                      "dashed": "dashed" in style})
    section = re.sub(r"<x-connector[^>]*></x-connector>\n?", "", section)
    if conns:  # lignes sous les étiquettes, au-dessus des boîtes
        section = section.replace("<p style=\"position:absolute", arrow_svg(conns) + "<p style=\"position:absolute", 1)
    # <x-shape kind="arrow-right"> -> flèche SVG pleine
    section = re.sub(
        r'<x-shape kind="arrow-right" style="background:([^;]+);width:(\d+)px;height:(\d+)px"></x-shape>',
        lambda m: (f'<svg width="{m.group(2)}" height="{m.group(3)}" viewBox="0 0 100 50" aria-hidden="true" '
                   f'style="flex:none"><path d="M0,15 H60 V0 L100,25 L60,50 V35 H0 z" fill="{m.group(1)}"/></svg>'),
        section)
    return section


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pdf", action="store_true")
    a = ap.parse_args()
    deck = json.loads((HERE / "deck.json").read_text())
    slides, notes = [], [f"# {deck['title']} — notes de l'orateur\n",
                         "Durée : 20 min. Hiba ≈ 10 min (diapos 1 à 16 : contexte, données, modèle, résultats) ; Nourhane ≈ 10 min (diapos 17 à 29 : intégration, démo, limites, conclusion). Le nom et la durée de chaque diapo sont entre crochets.\n"]
    starts = {v["start"]: v["description"] for v in deck["sections"].values()}
    for n, sid in enumerate(deck["order"], 1):
        src = (HERE / "slides" / f"{sid}.html").read_text()
        if sid in starts:
            notes.append(f"\n## {starts[sid]}\n")
        title = re.search(r"<h[12][^>]*>(.*?)</h[12]>", src, re.S)
        title = re.sub(r"<[^>]+>", "", html.unescape(title.group(1))) if title else sid
        aside = re.search(r"<aside>(.*?)</aside>", src, re.S)
        notes.append(f"\n### {n}. {title}\n\n{html.unescape(aside.group(1)).strip() if aside else '—'}\n")
        slides.append(f'<div class="frame" id="s{n}">{convert(src)}</div><p class="title">{n} / {len(deck["order"])}</p>')
    page = (f'<!doctype html><html lang="fr"><head><meta charset="utf-8"><meta name="viewport" '
            f'content="width=device-width, initial-scale=1"><title>{html.escape(deck["title"])}</title>'
            f"<style>{FONTS}{BASE_CSS}</style></head><body>{''.join(slides)}<script>{SCALE_JS}</script></body></html>")
    (HERE / "presentation.html").write_text(page)
    (HERE / "notes_orateur.md").write_text("".join(notes))
    print(f"presentation.html ({len(slides)} diapositives), notes_orateur.md")

    if a.pdf:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            exe = next((x for x in ["/usr/bin/google-chrome", "/usr/bin/chromium", "/usr/bin/chromium-browser"]
                        if Path(x).exists()), None)
            browser = p.chromium.launch(executable_path=exe, args=["--no-sandbox"]) if exe else p.chromium.launch()
            page_ = browser.new_page(viewport={"width": 1920, "height": 1080})
            page_.goto((HERE / "presentation.html").as_uri())
            page_.evaluate("document.fonts.ready")
            page_.wait_for_timeout(800)
            page_.emulate_media(media="print")
            page_.pdf(path=str(HERE / PDF_NAME), width="1920px", height="1080px", print_background=True,
                      margin={"top": "0", "right": "0", "bottom": "0", "left": "0"})
            browser.close()
        print(PDF_NAME)


if __name__ == "__main__":
    main()
