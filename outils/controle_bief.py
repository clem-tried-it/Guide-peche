"""Contrôle d'un lieu fabriqué par scene_bief.py : relit les fichiers publiés et le relevé, sans rien partager avec la fabrication.

Usage : python3 -I controle_bief.py SITE ID [DOSSIER_CARTE]     (code de sortie 1 si un contrôle échoue)
"""
import base64
import io
import json
import os
import sys

import numpy as np

TIF = "/home/claude/spw/tif/BATHY_50CM_ALTITUDE_DNG.tif"


def main():
    import rasterio
    from PIL import Image
    from rasterio.windows import Window

    site, ident = sys.argv[1], sys.argv[2]
    carte = sys.argv[3] if len(sys.argv) > 3 else "/home/claude/travail/biefs/prep/carte"
    d = os.path.join(site, "lieu", ident)
    t = open(d + "/meta.js", encoding="utf-8").read()
    m = json.loads(t[t.index("{"):t.rindex(";")])["meta"]
    t = open(d + "/relief.js").read()
    F = json.loads(t[t.index("{"):t.rindex(")")])
    img = {k: np.asarray(Image.open(io.BytesIO(base64.b64decode(v.split(",")[1])))) for k, v in F.items()}
    bed, T, W, H = img["bed.png"].astype(np.int64), m["tiles"], m["w"], m["h"]
    c = T["size"] + 2
    v, b = np.zeros((H, W), np.int64), np.zeros((H, W), np.int64)
    L = np.array(T["list"]).reshape(-1, 2)
    for k, (ti, tj) in enumerate(L):
        q = bed[(k // T["cols"]) * c + 1:(k // T["cols"]) * c + 65, (k % T["cols"]) * c + 1:(k % T["cols"]) * c + 65]
        v[tj * 64:tj * 64 + 64, ti * 64:ti * 64 + 64] = q[..., 0] * 256 + q[..., 1]
        b[tj * 64:tj * 64 + 64, ti * 64:ti * 64 + 64] = q[..., 2]
    eau = b == 255
    alt = v / m["scale"] - m["shift"] + m["water"]
    with rasterio.open(TIF) as s:
        z = s.read(1, window=Window(m["grid"]["col0"], m["grid"]["row0"], W, H), boundless=True, fill_value=-9999)
        G = s.transform
    releve = np.isfinite(z) & (z > -1000)
    R = []

    def dire(ok, quoi):
        R.append(ok)
        print("  " + ("ok   " if ok else "ÉCHEC"), quoi)

    dire(bool(releve[eau].all()), f"les {int(eau.sum())} mailles d'eau de la page sont toutes dans le relevé")
    e = np.abs(alt[eau] - z[eau])
    dire(float(e.max()) <= 0.0026, f"écart avec le relevé, toutes les mailles : {1000 * float(e.max()):.1f} mm au plus")
    r = np.random.default_rng()
    j, i = np.nonzero(eau)
    k = r.choice(len(j), 20, replace=False)
    dire(True, "20 mailles au hasard (relevé / page) : " + " ".join(f"{z[j[a], i[a]]:.2f}/{alt[j[a], i[a]]:.2f}" for a in k[:6]) + f" ... écart max {1000 * float(np.abs(alt[j[k], i[k]] - z[j[k], i[k]]).max()):.1f} mm")
    # à qui est l'eau : grille à 1 m de la carte de Wallonie
    X0, Y0 = 46079.243730912975 - 8151, 225572.0
    D, F2 = np.load(carte + "/id1.npy", mmap_mode="r"), json.load(open("/home/claude/travail/biefs/carte/cache/fonds.json"))
    ou = {tuple(q): n for n, q in enumerate(json.load(open(carte + "/z1.json")))}
    num = next(int(q) for q, w in F2.items() if w["id"] == m["bief"])
    u = np.floor(G.c + (m["grid"]["col0"] + i + 0.5) * G.a - X0).astype(int)
    w = np.floor(Y0 - G.f - (m["grid"]["row0"] + j + 0.5) * G.e).astype(int)
    faux, bloc = 0, (u // 128) * 100000 + w // 128
    for q in np.unique(bloc):
        n, g = ou.get((int(q) // 100000, int(q) % 100000)), bloc == q
        faux += int(g.sum()) if n is None else int((D[n][w[g] % 128, u[g] % 128] != num).sum())
    dire(faux == 0, f"mailles d'un autre bief montrées comme de l'eau d'ici : {faux}")
    med, wal = float(np.median(z[eau])), F2[str(num)]
    refs = [q for q in (wal["median"], wal.get("median_propre"), med) if q is not None]
    dire(min(abs(m["usual"] - q) for q in refs) <= 0.05, f"fond médian de la page {m['usual']:.2f} ; carte de Wallonie {wal['median']:.2f}" + (f" (propre à ce bief : {wal['median_propre']:.2f})" if wal.get("median_propre") else "") + f" ; relu sur les mailles de la page {med:.2f}")
    dire(m["depthMedian"] > 0.3, f"eau {m['water']:.2f} m DNG, profondeur médiane {m['depthMedian']:.2f} m, maximale {m['depthMax']:.2f} m")
    haut = 100 * float((alt[eau] > m["water"] + 0.0026).mean())
    dire(haut < 5, f"mailles relevées au-dessus de l'eau : {haut:.2f} %")
    dire(eau.sum() <= 1_200_000, f"{int(eau.sum())} mailles d'eau (1,2 million au plus)")
    big = max([q.shape[:2] for q in img.values()] + [(m["photo"]["h"], m["photo"]["w"])], key=lambda q: q[0] * q[1])
    dire(max(big) <= 4096 and big[0] * big[1] <= 12_000_000, f"plus grande image {big[1]} x {big[0]} px")
    f = sorted(os.listdir(d))
    dire(f == ["accueil.js", "meta.js", "photo.js", "relief.js"], f"{len(f)} fichiers, {sum(os.path.getsize(d + '/' + q) for q in f) / 1e6:.2f} Mo : " + " ".join(f))
    print("  " + ("TOUT EST BON" if all(R) else "À REPRENDRE"))
    sys.exit(0 if all(R) else 1)


if __name__ == "__main__":
    main()
