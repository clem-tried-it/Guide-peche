"""Lignes de courant d'une page « carte + 3D » (17/12/2026) : grille de débits -> lignes.png + META.layers.lignes, débits du jour -> today.js.

Usage : python3 -I lignes_page.py GRILLE.npz HISTORIQUE.csv RELEVES.csv META.json SITE [--gabarit gabarit.html --titre "…"]
- lignes.png : pour chaque couple (Sambre, Meuse), deux panneaux W2 x H2 rangés en grille (5 colonnes) :
  A = direction (R, G : 128 + 127 x composante), vitesse à mi-hauteur (B : 1 + 254 x v / vmax du couple ; 0 = terre) ;
  B = vitesse verticale au fond (R : 128 + 127 x wb / wbmax du couple), durée de vie des tourbillons (G : 1 + 254 x tl / 60 s),
      intensité du cisaillement rapportée au centile 99 du couple (B : 255 x s).
- META.layers.lignes : débits de la grille, échelles par couple, débits habituels (médianes), quantiles mesurés (jauge),
  seuils des situations par rivière (étiage, crue, grosse crue : situations.py) pour le mot écrit sous la jauge,
  débits calculés de chaque situation (posés sur les curseurs quand on touche la situation).
- today.js : écrit par today.py (médiane des 24 h du dernier relevé, Sambre à Salzinnes, Meuse à Profondeville).
Avec --gabarit, réécrit aussi index.html (gabarit + META), comme ecrire_page de scene_spot.py.
"""
import csv, json, os, sys
import numpy as np
from PIL import Image

COL = 5

def paquet(grille):
    z = np.load(grille); S = [float(v) for v in z["sambre"]]; M = [float(v) for v in z["meuse"]]; eau = z["eau"]
    H2, W2 = eau.shape; cas = [(s, m) for s in S for m in M]; R = -(-len(cas)//COL)
    img = np.zeros((R*2*H2, COL*W2, 3), np.uint8); info = []
    for k, (s, m) in enumerate(cas):
        p = f"s{int(s)}_m{int(m)}"; dx, dz, v, wb, tl, sh = (z[p + "_" + c] for c in ("dx", "dz", "v", "wb", "tl", "s"))
        n = np.hypot(dx, dz); n[n == 0] = 1; dx, dz = dx/n, dz/n
        vmax = float(max(np.percentile(v[eau], 99.9), 1e-4)); wbmax = float(max(np.percentile(np.abs(wb[eau]), 99.5), 1e-5))
        sref = float(np.percentile(sh[sh > 0], 99)) if (sh > 0).any() else 1.0
        A = np.zeros((H2, W2, 3), np.uint8); B = np.zeros((H2, W2, 3), np.uint8)
        A[..., 0] = np.where(eau, np.rint(128 + 127*dx), 128); A[..., 1] = np.where(eau, np.rint(128 + 127*dz), 128)
        A[..., 2] = np.where(eau, 1 + np.rint(254*np.clip(v/vmax, 0, 1)), 0)
        B[..., 0] = np.where(eau, np.rint(128 + 127*np.clip(wb/wbmax, -1, 1)), 128)
        B[..., 1] = np.where(eau, 1 + np.rint(254*np.clip(tl/60.0, 0, 1)), 0)
        B[..., 2] = np.where(eau, np.rint(255*np.clip(sh/sref, 0, 1)), 0)
        cx, cy = (k % COL)*W2, (k//COL)*2*H2
        img[cy:cy + H2, cx:cx + W2] = A; img[cy + H2:cy + 2*H2, cx:cx + W2] = B
        info.append({"sambre": s, "meuse": m, "vmax": round(vmax, 5), "wbmax": round(wbmax, 6)})
    return img, {"png": "lignes.png", "colonnes": COL, "sambre": S, "meuse": M, "cas": info, "particules": 360, "kolks": 4}

def mesures(historique, releves):
    col = {"sambre": "Salzinnes", "meuse": "Profondeville"}; hist = {k: [] for k in col}
    with open(historique, encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            for k, c in col.items():
                try: hist[k].append(float(r[c]))
                except (ValueError, KeyError): pass
    q = {k: [round(float(np.percentile(v, p)), 2) for p in range(0, 101, 5)] for k, v in hist.items()}
    hab = {k: round(float(np.median(v)), 1) for k, v in hist.items()}
    dernier = {}
    return q, hab, dernier

def quand(d, langue):
    from datetime import datetime
    t = datetime.strptime(d, "%Y-%m-%d %H:%M")
    return t.strftime("%d/%m/%Y, %H h") if langue == "fr" else t.strftime("%d/%m/%Y, %H:00")

def main():
    a = sys.argv[1:]; grille, historique, releves, meta_f, site = a[:5]
    img, L = paquet(grille); q, hab, _ = mesures(historique, releves)
    L["quantiles"] = q; L["habituel"] = hab
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "couches"))
    import situations as sit                       # seuils des situations (étiage, crue, grosse crue) : les mêmes que le tableau du mode d'emploi
    tab = sit.situations(historique)
    L["seuils"] = {k: [tab["rivieres"][k]["centiles"]["10"], tab["rivieres"][k]["centiles"]["90"], tab["rivieres"][k]["grosse_crue_m3s"]] for k in ("sambre", "meuse")}
    L["situations"] = sit.debits_des_situations(tab)    # toucher une situation place ses débits sur les curseurs (18/12/2026)
    os.makedirs(site, exist_ok=True)
    Image.fromarray(img, "RGB").save(os.path.join(site, "lignes.png"))
    import subprocess
    subprocess.run([sys.executable, "-I", os.path.join(os.path.dirname(os.path.abspath(__file__)), "today.py"), releves, os.path.join(site, "today.js")], check=True, capture_output=True)
    T = json.loads(open(os.path.join(site, "today.js"), encoding="utf-8").read().split("=", 1)[1].strip().rstrip(";"))
    meta = json.load(open(meta_f, encoding="utf-8")); meta["layers"]["lignes"] = L
    json.dump(meta, open(meta_f, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    if "--gabarit" in a:
        g = open(a[a.index("--gabarit") + 1], encoding="utf-8").read(); titre = a[a.index("--titre") + 1] if "--titre" in a else meta["title"]
        page = g.replace("/*META*/", json.dumps(meta, ensure_ascii=False, separators=(",", ":"))).replace("%%TITLE%%", titre)
        open(os.path.join(site, "index.html"), "w", encoding="utf-8").write(page)
    print("lignes.png", img.shape, "; couples", len(L["cas"]), "; aujourd'hui", T)

if __name__ == "__main__":
    main()
