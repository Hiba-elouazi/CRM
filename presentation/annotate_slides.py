import json,re,pathlib,sys
S=pathlib.Path(sys.argv[1])/'presentation/slides'
order=json.load(open(pathlib.Path(sys.argv[1])/'presentation/deck.json'))['order']
plan={"cover":("Hiba","15 s",None),"plan":("Hiba","10 s",None),
 "parcours":("Hiba","40 s","1 · Contexte"),"probleme":("Hiba","35 s","1 · Contexte"),"leadscoring":("Hiba","40 s","1 · Contexte"),"objectifs":("Hiba","30 s","1 · Contexte"),
 "donnees":("Hiba","35 s","2 · Données et modèle"),"exploration":("Hiba","40 s","2 · Données et modèle"),"pipeline":("Hiba","45 s","2 · Données et modèle"),
 "fuite":("Hiba","50 s","2 · Données et modèle"),"algorithmes":("Hiba","50 s","2 · Données et modèle"),"shap":("Hiba","40 s","2 · Données et modèle"),
 "modeles":("Hiba","35 s","3 · Résultats"),"segments":("Hiba","35 s","3 · Résultats"),"gains":("Hiba","35 s","3 · Résultats"),"impact":("Hiba","30 s","3 · Résultats"),
 "architecture":("Nourhane","50 s","4 · Intégration et démonstration"),"outils":("Nourhane","45 s","4 · Intégration et démonstration"),
 "integration":("Nourhane","50 s","4 · Intégration et démonstration"),"site":("Nourhane","35 s","4 · Intégration et démonstration"),
 "demo":("Nourhane","3 min (démo en direct)","4 · Intégration et démonstration"),"demo-crm":("Nourhane","30 s","4 · Intégration et démonstration"),
 "robustesse":("Nourhane","45 s","4 · Intégration et démonstration"),"dashboard":("Nourhane","30 s","4 · Intégration et démonstration"),
 "limites":("Nourhane","40 s","5 · Limites et perspectives"),"recommandations":("Nourhane","40 s","5 · Limites et perspectives"),
 "conclusion":("Nourhane","30 s","5 · Limites et perspectives"),"retenir":("Nourhane","15 s",None),"merci":("Nourhane","10 s",None)}
EYE=re.compile(r'(<p style="font-size:24px;letter-spacing:3px;text-transform:uppercase;color:#(?:B8441A|F2A07B);font-weight:600">)([^<]*)(</p>)')
for i,sid in enumerate(order,1):
    f=S/f"{sid}.html"; t=f.read_text(); who,dur,eye=plan[sid]
    if eye: t=EYE.sub(lambda m: m.group(1)+eye+m.group(3), t, count=1)
    t=re.sub(r'(\d+) / (\d+)</p>', f'{i} / {len(order)}</p>', t)
    m=re.search(r'<aside>(.*?)</aside>', t, re.S); txt=m.group(1)
    txt=re.sub(r'^\s*\[[^\]]*\]\s*','',txt)
    txt=re.sub(r'^([^(.«\[]{1,60}?)\s*\([^)]*\)\.', r'\1.', txt, count=1)
    t=t[:m.start(1)]+f"[{who} · {dur}] "+txt+t[m.end(1):]
    f.write_text(t)
print("post ok")
