"""Image de contrôle d'une voie : python3 planche.py VOIE -> controle-VOIE.png (profil en long, puis une vignette par fiche et une par genre de lieu)."""
from prepare import *
import bief as bf
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
def vignette(o, D, x, y, r, T, titre, l=None):
    i, j = int(round((x - o.xs[0]) / o.px)), int(round((o.ys[0] - y) / o.py)); R = int(r / o.px); h, w = o.eau.shape; a0, a1, b0, b1 = max(0, j - R), min(h, j + R + 1), max(0, i - R), min(w, i + R + 1)
    k = max(1, (2 * R + 1) // (2 * T)); P = np.full((2 * R + 1, 2 * R + 1), np.nan, np.float32); P[a0 - j + R:a1 - j + R, b0 - i + R:b1 - i + R] = o.z[a0:a1, b0:b1] - D["fond"]["median"]; A = np.zeros(P.shape, bool); A[a0 - j + R:a1 - j + R, b0 - i + R:b1 - i + R] = o.autre[a0:a1, b0:b1]
    c = plt.get_cmap("RdBu_r")(np.clip(np.nan_to_num(P[::k, ::k]) / 3 + .5, 0, 1))[..., :3]; im = (c * 255).astype(np.uint8); v = ~np.isfinite(P[::k, ::k]); im[v] = 28; im[A[::k, ::k]] = 90
    im = cv2.resize(im, (T, T), interpolation=cv2.INTER_AREA if im.shape[0] > T else cv2.INTER_NEAREST); f = T / (2 * R + 1); q = lambda p: np.round(np.c_[((np.asarray(p)[:, 0] - o.xs[0]) / o.px - i + R + .5) * f, ((o.ys[0] - np.asarray(p)[:, 1]) / o.py - j + R + .5) * f]).astype(np.int32)
    for L in ([l] if l else D["lieux"]):
        cv2.polylines(im, [q(L["zone"]).reshape(-1, 1, 2)], True, (255, 220, 0), 1, cv2.LINE_AA)
        if l is None: cv2.circle(im, tuple(int(a) for a in q([[L["x"], L["y"]]])[0]), 3, (255, 220, 0), -1, cv2.LINE_AA)
    for I in D["reglementation"]["interdites"]: [cv2.polylines(im, [q(a).reshape(-1, 1, 2)], True, (255, 60, 60), 1, cv2.LINE_AA) for a in I["anneaux"]]
    for t, yy in zip([titre[k:k + 46] for k in range(0, len(titre), 46)][:3], (12, 25, 38)): cv2.putText(im, commun.sans_accent(t), (4, yy), 0, .36, (0, 0, 0), 3, cv2.LINE_AA); cv2.putText(im, commun.sans_accent(t), (4, yy), 0, .36, (255, 255, 255), 1, cv2.LINE_AA)
    return im
def main(vid, T=300, col=6):
    S = []; G = {}; V1 = []; fiches = [(p, bf.lire(p[0])) for b in biefs(vid) for p in parts(b["id"])]
    for p, D in fiches:
        o = mailles(p[0]); jj, ii = np.nonzero(o.eau); b = ((o.s[jj, ii] - o.pk0) // 20).astype(int); z = o.z[jj, ii]; k = np.argsort(b, kind="stable"); c = np.searchsorted(b[k], np.arange(b.max() + 2)); z = z[k]
        for a in range(b.max() + 1):
            if c[a + 1] - c[a] > 50: S.append((o.pk0 + a * 20 + 10, *np.percentile(z[c[a]:c[a + 1]], [1, 50]), D["niveau"]["eau"], D["fond"]["median"]))
        S.append((np.nan,) * 5); e = D["emprise"]; r = max(e[2] - e[0], e[3] - e[1]) / 2 * 1.06; V1.append(vignette(o, D, (e[0] + e[2]) / 2, (e[1] + e[3]) / 2, r, T, f"{D['id']} {D['nom']['fr']} | {len(D['fosses'])} fosses, {D['niveau']['eau']:.2f} m"))
        for l in D["lieux"]:
            n = len(G.setdefault(l["type"], []))
            if n < 6 and (l["type"] != "fosse" or l["fosse"] != 1 or n < 3): zz = np.array(l["zone"]); G[l["type"]].append(vignette(o, D, l["x"], l["y"], max(40, 1.1 * np.abs(zz - [l["x"], l["y"]]).max()), T, f"{D['id'][-8:]} {l['nom']['fr']} : {l['dit']['fr']}", l))
    S = np.array(S); fg = plt.figure(figsize=(T * col / 100, 4.2), dpi=100); ax = fg.add_axes([.04, .1, .95, .82]); ax.fill_between(S[:, 0] / 1000, S[:, 1], S[:, 3], color="#9ecae8", lw=0); ax.plot(S[:, 0] / 1000, S[:, 3], color="#1260a8", lw=1.2, label="eau (laser)"); ax.plot(S[:, 0] / 1000, S[:, 1], color="#7a4a1e", lw=.7, label="point le plus bas tous les 20 m"); ax.plot(S[:, 0] / 1000, S[:, 4], color="#c03028", lw=.8, ls="--", label="fond médian (carte)"); ax.legend(loc="best", fontsize=8); ax.set_title(f"{vid} : altitude (m DNG) selon l'abscisse (km)", fontsize=10); ax.margins(x=.005); ax.tick_params(labelsize=8)
    fg.canvas.draw(); H = np.asarray(fg.canvas.buffer_rgba())[..., :3].copy(); H = cv2.resize(H, (T * col, H.shape[0])); L = V1 + [v for g in G.values() for v in g]; L += [np.zeros((T, T, 3), np.uint8)] * (-len(L) % col); cv2.imwrite(f"{ICI}/controle-{vid}.png", np.vstack([H] + [np.hstack(L[i:i + col]) for i in range(0, len(L), col)])[..., ::-1]); print(vid, len(V1), "fiches,", {t: len(g) for t, g in G.items()}, "vignettes")
if __name__ == "__main__":
    for v in sys.argv[1:]: main(v)
