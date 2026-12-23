"""Courant pour la page. Le niveau d'eau étant fixe et la Meuse seule, les champs à 80 et 200 m3/s sont proportionnels : un seul suffit (contrôlé ici)."""
import numpy as np, json, csv, re
from collections import defaultdict
from PIL import Image
A, B = np.load("courant/q80.npz"), np.load("courant/q200.npz"); D = json.load(open("courant/dom.json")); m = B["m"]; e = np.hypot(B["ux"] / 200 - A["ux"] / 80, B["uz"] / 200 - A["uz"] / 80)[m]; r = np.hypot(B["ux"], B["uz"])[m] / 200
print("écart entre les deux débits, rapporté à la vitesse médiane :", float(np.percentile(e, 99) / np.median(r)))
k = D["marge"] // D["bloc"]; u, v, m = B["ux"][k:k + 512, k:k + 512], -B["uz"][k:k + 512, k:k + 512], m[k:k + 512, k:k + 512]; vm = float(np.abs(np.dstack([u, v]))[m].max())
a = np.dstack([np.where(m, np.rint(u / vm * 127) + 128, 128), np.where(m, np.rint(v / vm * 127) + 128, 128), m * 255]).astype(np.uint8); Image.fromarray(a).save("page/courant.webp", lossless=True, quality=80, method=6, exact=True)
j = defaultdict(list)
for l in csv.DictReader(open("/home/claude/repo/data/historique.csv")):
    c = next((x for x in l if "rofondeville" in x), None); t = l.get("heure") or l.get("date") or list(l.values())[0]
    try: j[t[:10]].append(float(l[c]))
    except (TypeError, ValueError): pass
q = sorted(np.mean(x) for x in j.values() ); print("jours", len(q), min(j), max(j), np.percentile(q, [5, 25, 50, 75, 95, 100]).round(1))
t = json.loads(re.search(r"\{.*\}", open("courant/today.js").read()).group()); M = json.load(open("meta_page.json"))
open("page/donnees.js", "w").write("window.META=" + json.dumps(M) + ";\nwindow.DONNEES=" + json.dumps(dict(q=200, n=512, pas=2, vmax=vm, jour=dict(q=t["meuse"], date=t["date"], station=t["stations"]["meuse"]), rangs=[round(float(x), 1) for x in np.percentile(q, range(0, 101))], depuis=min(j)[:4], jours=len(q)), ensure_ascii=False) + ";\n"); print(open("page/donnees.js").read()[:900])
