"""site/lieux3d.js : endroits et biefs qui ont leur carte 3D.
Usage : python3 outils/lieux3d.py nom=ADRESSE=DOSSIER …   (DOSSIER = site fabriqué par scene_bief.py, avec lieu/<id>/meta.js)
Les parts d'un bief sont de même longueur le long de la voie : la carte choisit la part d'après la position."""
import glob, json, os, re, sys
ICI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIXES = """window.LIEUX3D = [
  { id: "namur-confluence", nom: { fr: "Confluence Sambre–Meuse, à Namur", en: "Sambre–Meuse confluence, Namur" }, lat: 50.4612, lon: 4.8710, rayon_m: 300, lien: "https://claude.ai/artifact/RsBfkHDnHRJpjii7AioagA" },
  { id: "blaton-ath", nom: { fr: "Canal Blaton-Ath, à Blaton", en: "Blaton–Ath canal, Blaton" }, lat: 50.49187, lon: 3.65859, rayon_m: 300, lien: "https://claude.ai/artifact/JANovS4nXkvSutvXvvr3b4" }
];
"""
pages, biefs = {}, {}
for a in sys.argv[1:]:
    nom, lien, dossier = a.split("=", 2); pages[nom] = lien; P = {}
    for f in glob.glob(dossier + "/lieu/*/meta.js"):
        m = json.loads(re.search(r"window\.LIEU\s*=\s*(\{.*\})", open(f, encoding="utf-8").read(), re.S).group(1))["meta"]; P.setdefault(m["bief"], []).append(((m.get("partie") or [0])[0], m["nom"], m.get("partie")))
    for b, q in sorted(P.items()):
        q.sort(key=lambda x: x[0])
        if q[0][2]:
            if len(q) != q[0][2][1]: print("parts manquantes, bief laissé de côté :", b); continue
            biefs[b] = [nom, [x[1] for x in q]]
        else: biefs[b] = [nom]
t = "/* Endroits qui ont leur carte 3D. Une ligne par endroit ; rayon_m = distance au centre de l'écran en dessous de laquelle « Carte 3D » s'affiche. Fait par outils/lieux3d.py. */\n" + FIXES
t += "/* Biefs entiers en 3D : page, puis noms des parts quand le bief est coupé en parts égales. */\nwindow.BIEFS3D = " + json.dumps(dict(pages=pages, biefs=biefs), ensure_ascii=False, separators=(",", ":")) + ";\n"
open(ICI + "/site/lieux3d.js", "w", encoding="utf-8").write(t); print(len(biefs), "biefs en 3D")
