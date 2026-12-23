"""Courant de la Meuse à Profondeville : même calcul que la confluence (hydro.niveau_b_ke), une seule entrée, cinq débits."""
import sys, os, json, time, numpy as np, multiprocessing
sys.path.insert(0, "/home/claude/repo/outils/couches"); import hydro, courant
from rasterio.warp import transform
ICI = os.path.dirname(os.path.abspath(__file__)); CX, CY = 185676, 118980; WL = 82.50; Q = [25, 80, 200, 450, 900]
a, b = transform("EPSG:31370", "EPSG:4326", [CX], [CY])
def dom():
    d = courant.lire_domaine("/home/claude/spw/tif", a[0], b[0], 512, 512, 260., WL, bloc=4); courant.affecter_bouts(d, {"meuse": 134.}, 47.); courant.niveau_a(d); return d
def un(q):
    f = f"{ICI}/q{q}.npz"
    if os.path.exists(f): return
    r = hydro.niveau_b_ke(D, {"meuse": q}, traversees=3.); m = D["relie"]
    np.savez_compressed(f, ux=r["ux"].astype(np.float32), uz=r["uz"].astype(np.float32), k=r["k"].astype(np.float32), m=m); print(q, r["secondes"], "s stable", r["stable"], "établi", r["etabli"], "résidu", r["residu"], {k: round(v, 4) for k, v in courant.controle(D, r).items()}, "vmax", float(np.hypot(r["ux"], r["uz"])[m].max()), flush=True)
if __name__ == "__main__":
    t = time.time(); D = dom(); m = D["relie"]; print({k: (v.shape if hasattr(v, "shape") else type(v).__name__) for k, v in D.items()}, D["calage"], D["marge_releve"], m.sum(), round(time.time() - t), "s", flush=True)
    json.dump({"calage": D["calage"], "marge": D["marge_releve"], "bloc": D["bloc"], "forme": m.shape, "pas": D["pas"]}, open(f"{ICI}/dom.json", "w"))
    from PIL import Image; I = np.zeros(m.shape + (3,), np.uint8); I[m] = (60, 120, 200); I[D["sortie"] & m] = (255, 0, 0); I[(D["sources"]["meuse"] > 0) & m] = (0, 255, 0); Image.fromarray(I).save(f"{ICI}/dom.png")
    if "--dom" in sys.argv: sys.exit()
    with multiprocessing.get_context("fork").Pool(2) as p: p.map(un, [200, 80, 450, 25, 900], chunksize=1)
