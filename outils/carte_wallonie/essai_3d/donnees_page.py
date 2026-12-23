"""Données de la page d'essai : hauteurs, photos, zones CC, courant. Sorties dans page/."""
import numpy as np, json, io, os, cv2, fond, scene as S
from PIL import Image
OR = 60.; N = 2048; P = "page"
H = np.fromfile("h0.bin", np.float32).reshape(N, N); M = np.fromfile("h1.bin", np.float32).reshape(N, N); s = np.fromfile("s.bin", np.uint8).reshape(N, N); m = json.load(open("meta.json"))
z, sd, c = fond.fenetre(185676, 118980, N); ok = np.isfinite(z) & (sd > .76); e = np.abs(H - z)[ok]; print("fond mesuré gardé : écart max", round(float(e.max()) * 100, 2), "cm sur", int(ok.sum()), "mailles ; laissées de côté près du bord", int((np.isfinite(z) & ~ok).sum()))
eau = s > 127; q0 = np.where(eau, np.rint((H - OR) * 100), np.rint((H - OR) * 20) * 5).astype(np.int64); q1 = np.rint((M - OR) * 4).astype(np.int64)
def loss(f, *b): a = np.dstack(b).astype(np.uint8); Image.fromarray(a).save(f"{P}/{f}", lossless=True, quality=70, method=4, exact=True); assert (np.asarray(Image.open(f"{P}/{f}").convert("RGB")) == a).all(); print(f, os.path.getsize(f"{P}/{f}") // 1000, "ko"); return int(a.astype(np.int64).sum())
so = [loss("fond.webp", q0 >> 8, q0 & 255, s), loss("loin.webp", q1 >> 8, q1 & 255, q1 * 0)]
for a, b, q in (("ph025.jpg", "photo.webp", 84), ("ph2.jpg", "photo-loin.webp", 84)): Image.open(a).convert("RGB").save(f"{P}/{b}", quality=q, method=4); print(b, os.path.getsize(f"{P}/{b}") // 1000, "ko")
# zones CC du bief (page « zones d'intérêt CC » du 23/12/2026)
t = open("cc/z-11.js").read(); d = json.loads(t[t.index(",") + 1:t.rindex(")")]); X0, Y0 = fond.X0, fond.Y0; Z = []
for k, v in d.items():
    if not k.startswith("meuse-08"): continue
    for o in v["o"]:
        A = [np.cumsum(np.array(a).reshape(-1, 2), 0) / 2 for a in o[6]]; A = [np.c_[X0 + a[:, 0] - c[0], c[1] - (Y0 - a[:, 1])] for a in A]      # mètres depuis le coin haut gauche, y vers le bas
        if any(((a > -5) & (a < 1029)).all(1).any() for a in A): Z.append([o[0], o[1], o[5], [np.rint(a * 2).astype(int).ravel().tolist() for a in A]])
print("zones", len(Z)); m.update(somme=so, OR=OR); json.dump(m, open("meta_page.json", "w"))
open(f"{P}/zones.js", "w").write("window.ZONES=" + json.dumps(Z, separators=(",", ":")) + ";")
