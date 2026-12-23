"""Niveaux fins de la carte : le fond à 50 cm (la maille d'origine du relevé) et la photo à 25 cm (la finesse d'origine du SPW) le long de l'eau.
Usage, après photo.py et relief.py (lire, plans) :
    python3 outils/fins.py lire      relevé brut -> cache/z05.npy, z05.json (pavés de 64 m, 128 x 128 mailles)
    python3 outils/bords.py          contour lissé de l'eau -> cache/bords.npy
    python3 outils/fins.py relief    -> planches site/c/r06-*.webp : hauteurs, bord, relief d'ensemble
    python3 outils/fins.py paves     pavés de photo utiles : l'eau relevée et MARGE m autour, sauf l'intérieur des grandes nappes
    python3 outils/fins.py photo     -> cache/photo_025.npy (relançable : les images du SPW restent en cache)
    python3 outils/fins.py planches  -> planches site/c/p025-*.webp
Une maille de 50 cm du relevé = un pixel, à 1 cm près (contrôlé à la fabrication). Seul le bord de l'eau est lissé (bords.py) ; au-delà de la dernière mesure, la hauteur est prolongée jusqu'à ce bord."""
import json, os, sys, time
from concurrent.futures import ThreadPoolExecutor
import cv2, numpy as np
from base import *
from atlas import C, couleur, planches, rang
from commun import Releve
cv2.setNumThreads(1)
M05, M025, CP, MARGE = .5, .25, 128, 25          # m/px du fond, de la photo ; côté d'un pavé de photo (px) ; berge gardée (m)
G = 8                                            # gouttière : 128 + 2 x 8 = 144 px, soit 9 blocs WebP de 16 px ; un pavé ne déteint plus sur son voisin de planche
NF, NP, NR = 22, 26, 21                                  # pavés par côté de planche
def lire():
    t0 = time.time(); r = Releve(); print("maille", r.px, r.py, "décalages", (r.gx - X0) / .5 % 1, (Y0 - r.gy) / .5 % 1, flush=True)
    Z1 = np.load(f"{CACHE}/z1.npy", mmap_mode="r"); D1 = np.load(f"{CACHE}/id1.npy", mmap_mode="r"); K = json.load(open(f"{CACHE}/z1.json")); Z, S, P = [], [], []
    for n in np.lexsort(np.array(K).T[::-1]):   # voisins à la suite : le fichier se lit par bandes
        i, j = K[n]; x0, y1 = X0 + i * C, Y0 - j * C; c0, l0 = r.maille(x0 + .01, y1 - .01); a = r.lire(int(c0) - 1, int(l0) - 1, 2 * C + 3, 2 * C + 3)
        l, c = np.nonzero(np.isfinite(a)); x, y = r.centre(c + int(c0) - 1, l + int(l0) - 1); u, v = np.floor((x - x0) / .5 + 1e-6).astype(int), np.floor((y1 - y) / .5 + 1e-6).astype(int); ok = (u >= 0) & (u < 2 * C) & (v >= 0) & (v < 2 * C)
        z = np.full((2 * C, 2 * C), np.nan, np.float32); z[v[ok], u[ok]] = a[l, c][ok]; d = np.repeat(np.repeat(np.where(np.isfinite(Z1[n]), D1[n], 0), 2, 0), 2, 1); z[d == 0] = np.nan; d = np.where(np.isfinite(z), d, 0).astype(np.uint8)
        for b in (0, 1):
            for e in (0, 1):
                s = np.s_[b * C:b * C + C, e * C:e * C + C]
                if d[s].any(): Z.append(z[s].copy()); S.append((2 * i + e, 2 * j + b)); P.append(int(n))
    np.save(f"{CACHE}/z05.npy", np.stack(Z)); json.dump({"paves": S, "pere": P}, open(f"{CACHE}/z05.json", "w")); print(len(S), "pavés à 50 cm,", round(time.time() - t0), "s")
def fond():
    t0 = time.time(); Z = np.load(f"{CACHE}/z05.npy", mmap_mode="r"); q = json.load(open(f"{CACHE}/z05.json")); K, P = [tuple(k) for k in q["paves"]], q["pere"]
    F = {int(k): v for k, v in json.load(open(f"{CACHE}/fonds.json")).items()}; med, ech = np.zeros(256, np.float32), np.ones(256, np.float32)
    for k, v in F.items(): med[k], ech[k] = v["median"], v["echelle"]
    ech[254:] = 1.5; part = np.array([0 if x is None else x for x in json.load(open(f"{CACHE}/part.json"))], np.float32)
    D1 = np.load(f"{CACHE}/id1.npy", mmap_mode="r"); P1 = np.load(f"{CACHE}/part1.npy", mmap_mode="r"); h = C // 2
    def quart(k, A):   # bief (ou sas) de chaque maille de 50 cm : celui de la maille de 1 m qui la contient
        i, j = K[k]; return np.repeat(np.repeat(A[P[k]][(j % 2) * h:(j % 2) * h + h, (i % 2) * h:(i % 2) * h + h], 2, 0), 2, 1)
    O = rang(K, C * M05); ou = {K[k]: k for k in range(len(K))}; est_lac = lambda k: bool(((quart(k, D1) > 200) & (quart(k, D1) < 250)).any())
    lac = next((n for n, k in enumerate(O) if est_lac(k)), len(O))
    def pave(p):
        k0 = O[p]; i, j = K[k0]; g_ = G + 1; W = C + 2 * g_; z = np.full((W, W), np.nan, np.float32); d = np.zeros((W, W), np.uint8); mm = np.zeros((W, W), np.float32)
        t = {-1: np.s_[0:g_], 0: np.s_[g_:C + g_], 1: np.s_[C + g_:W]}; f = {-1: np.s_[C - g_:C], 0: np.s_[0:C], 1: np.s_[0:g_]}
        for b in (-1, 0, 1):
            for c in (-1, 0, 1):
                k = ou.get((i + c, j + b))
                if k is None: continue
                z[t[b], t[c]] = Z[k][f[b], f[c]]; e = quart(k, D1)[f[b], f[c]]; d[t[b], t[c]] = e; mm[t[b], t[c]] = np.where(e >= 254, part[quart(k, P1)[f[b], f[c]]], med[e]) if (e >= 254).any() else med[e]
        n = np.nan_to_num(np.clip((z - mm) / ech[d], -1, 1))
        def pente(ax): a, b = np.roll(z, -1, ax) - z, z - np.roll(z, 1, ax); u, w = np.isfinite(a), np.isfinite(b); return (np.where(u, a, 0) + np.where(w, b, 0)) / np.maximum(u.astype(int) + w, 1)
        g = (pente(1) + pente(0)) / M05; ombre = np.clip(1 + g * np.where((d > 200) & (d < 250), 1.5, .75), .66, 1.28)[..., None]
        return (np.dstack([np.clip(couleur(n) * ombre, 0, 255), np.isfinite(z) * 255.]) + .5).astype(np.uint8)[1:-1, 1:-1]
    planches("f05", K, pave, C + 2 * G, NF, 84, True); json.dump({"m": M05, "c": C, "g": G, "n": NF, "lac": lac, "paves": [list(map(int, K[k])) for k in O]}, open(f"{CACHE}/idx_f05.json", "w")); print(round(time.time() - t0), "s")
PAS_H, OR_H = 3641, 2250   # hauteurs codées par pas de 2 cm (1 cm d'erreur au plus), de -45 m à +27,8 m, sur 9 échelles de couleurs
def relief(essai=None):
    """Planches r06. R, G : 1 + 3641 x rang d'échelle + (hauteur au-dessus du fond médian, en pas de 2 cm, + 2250), 0 sans relevé. B sous 128 : distance au bord lissé (64 = le bord, 80 par mètre) ;
    B au-dessus : à plus de 80 cm du bord, relief d'ensemble mesuré (bosse claire, creux sombre, à 1,5, 4 et 10 m), une valeur par carré de 2 m.
    Une version de la page tient au plus 256 Mio : au centimètre et au carré de 50 cm, ces planches pesaient 127 Mo et ne passaient pas."""
    from PIL import Image
    t0 = time.time(); Z = np.load(f"{CACHE}/z05.npy", mmap_mode="r"); q = json.load(open(f"{CACHE}/z05.json")); P0 = q["pere"]; n0 = len(P0); K = [tuple(k) for k in json.load(open(f"{CACHE}/bords.json"))]; S = np.load(f"{CACHE}/bords.npy", mmap_mode="r"); assert K[:n0] == [tuple(k) for k in q["paves"]]
    F = {int(k): v for k, v in json.load(open(f"{CACHE}/fonds.json")).items()}; med, ech = np.zeros(256, np.float32), np.ones(256, np.float32) * 1.5
    for k, v in F.items(): med[k], ech[k] = v["median"], v["echelle"]
    ech[254:] = 1.5; T = sorted({float(e) for e in ech}); rg = np.array([T.index(float(e)) for e in ech], np.float32); assert len(T) <= 9
    part = np.array([0 if x is None else x for x in json.load(open(f"{CACHE}/part.json"))], np.float32); D1 = np.load(f"{CACHE}/id1.npy", mmap_mode="r"); P1 = np.load(f"{CACHE}/part1.npy", mmap_mode="r"); h = C // 2
    def quart(k, A): i, j = K[k]; return np.repeat(np.repeat(A[P0[k]][(j % 2) * h:(j % 2) * h + h, (i % 2) * h:(i % 2) * h + h], 2, 0), 2, 1)   # bief (ou sas) de chaque maille : celui de la maille de 1 m qui la contient
    O = rang(K, C * M05); ou = {K[k]: k for k in range(len(K))}; est_lac = lambda k: k < n0 and bool(((quart(k, D1) > 200) & (quart(k, D1) < 250)).any()); lac = next((n for n, k in enumerate(O) if est_lac(k)), len(O)); G, N, g_ = 2, NR, 48; W, L = C + 2 * G, C + 2 * g_
    t = {-1: np.s_[0:g_], 0: np.s_[g_:C + g_], 1: np.s_[C + g_:L]}; f = {-1: np.s_[C - g_:C], 0: np.s_[0:C], 1: np.s_[0:g_]}; mou = lambda x: x / np.sqrt(1 + x * x)
    def pave(p):
        i, j = K[O[p]]; z = np.full((L, L), np.nan, np.float32); d = np.zeros((L, L), np.uint8); mm = np.zeros((L, L), np.float32); s = np.full((L, L), -64, np.int16)
        for b in (-1, 0, 1):
            for c in (-1, 0, 1):
                k = ou.get((i + c, j + b)); r = (t[b], t[c]); u = (f[b], f[c])
                if k is None: continue
                s[r] = S[k][u]
                if k >= n0: continue
                z[r] = Z[k][u]; e = quart(k, D1)[u]; d[r] = e; mm[r] = np.where(e >= 254, part[quart(k, P1)[u]], med[e]) if (e >= 254).any() else med[e]
        v = np.isfinite(z); z0 = np.nan_to_num(z); a = np.zeros((L, L), np.float32); vf = v.astype(np.float32); base = float(z0[v].mean()) if v.any() else 0.; w = cv2.GaussianBlur(vf, (0, 0), 3); lisse = cv2.GaussianBlur((z0 - base) * vf, (0, 0), 3) / np.maximum(w, 1e-3); raide = np.hypot(cv2.Sobel(lisse, cv2.CV_32F, 1, 0), cv2.Sobel(lisse, cv2.CV_32F, 0, 1)) / 8   # dénivelé par maille : sur un talus raide, l'escalier des mailles n'est pas du relief
        for sg, am, po in ((3, .05, .34), (8, .12, .33), (20, .30, .33)):
            if sg == 20: q4 = lambda x: cv2.resize(cv2.GaussianBlur(cv2.resize(x, (L // 4, L // 4), interpolation=cv2.INTER_AREA), (0, 0), 5), (L, L), interpolation=cv2.INTER_LINEAR)
            else: q4 = lambda x: cv2.GaussianBlur(x, (0, 0), sg)
            w = q4(vf); a += po * mou((z0 - base - q4((z0 - base) * vf) / np.maximum(w, 1e-3)) / (am + (6 - sg * .25) * raide))
        c = np.s_[g_ - 8:C + g_ + 8, g_ - 8:C + g_ + 8]; H = np.where(v, z0 - mm, 0)[c].astype(np.float32); R = rg[d][c]; V = vf[c]; s, a = s[c], a[c]; m0 = V > 0
        for _ in range(5):   # au-delà de la dernière mesure, la surface se prolonge à plat pour que le bord lissé soit rempli
            if not ((s > -64) & (V == 0)).any(): break
            w = cv2.blur(V, (3, 3), borderType=cv2.BORDER_CONSTANT); x = cv2.blur(H * V, (3, 3), borderType=cv2.BORDER_CONSTANT) / np.maximum(w, 1e-6); y = cv2.dilate(R * V, np.ones((3, 3))); nv = (V == 0) & (w > 1e-3); H = np.where(nv, x, H); R = np.where(nv, y, R); V = np.where(nv, 1, V).astype(np.float32); H, R = H.astype(np.float32), R.astype(np.float32)
        x = np.rint(H * 50).astype(np.int64) + OR_H; assert x[m0].min(initial=0) >= 0 and x[m0].max(initial=0) < PAS_H; garde = (V > 0) & (m0 | (s > -64)); q = np.where(garde, 1 + R.astype(np.int64) * PAS_H + np.clip(x, 0, PAS_H - 1), 0)
        if O[p] < n0: y = Z[O[p]]; w = np.isfinite(y); assert w.sum() == m0[8:-8, 8:-8].sum() and np.abs((q[8:-8, 8:-8] - 1) % PAS_H - OR_H - (y - mm[g_:-g_, g_:-g_]) * 50)[w & (q[8:-8, 8:-8] > 0)].max(initial=0) < .51   # le relevé est bien à sa place, à 1 cm près
        e4 = lambda x: x[4:-4, 4:-4].reshape(34, 4, 34, 4).sum((1, 3)); w = e4(m0.astype(np.float32)); y = np.where(w > 0, e4(np.where(m0, a, 0)) / np.maximum(w, 1), 0); a = np.pad(np.repeat(np.repeat(y, 4, 0), 4, 1), 4, mode="edge")
        B = np.where(s >= 63, 128 + np.clip(np.rint((a * .5 + .5) * 15), 0, 15) * 8, np.rint(s / 2) * 2 + 64); o = np.s_[8 - G:C + 8 + G]; return np.dstack([q >> 8, q & 255, B]).astype(np.uint8)[o, o]
    nb = (len(K) + N * N - 1) // (N * N)
    if essai is None:
        for x in os.listdir(f"{SITE}/c"):
            if x.startswith("r06-"): os.remove(f"{SITE}/c/{x}")
    def faire(q):
        P = np.zeros((N * W, N * W, 3), np.uint8)
        for c in range(N * N):
            p = q * N * N + c
            if p < len(K): P[c // N * W:c // N * W + W, c % N * W:c % N * W + W] = pave(p)
        x = f"{SITE}/c/r06-{q}.webp" if essai is None else f"/tmp/r06-{q}.webp"; Image.fromarray(P).save(x, lossless=True, quality=60, method=4, exact=True); assert (np.asarray(Image.open(x).convert("RGB")) == P).all(); print(q, os.path.getsize(x) // 1000, round(time.time() - t0), flush=True); return os.path.getsize(x), P[:W, :W].astype(np.int64).sum()
    with ThreadPoolExecutor(2) as ex: R = list(ex.map(faire, range(nb) if essai is None else essai))
    print("r06", len(K), "pavés", nb, "planches", round(sum(a for a, _ in R) / 1e6, 1), "Mo", round(time.time() - t0), "s")
    if essai is None: json.dump({"m": M05, "c": C, "g": G, "n": N, "lac": lac, "ech": T, "somme": [int(b) for _, b in R], "paves": [list(map(int, K[k])) for k in O]}, open(f"{CACHE}/idx_r06.json", "w"))
def paves():
    Z = np.load(f"{CACHE}/z05.npy", mmap_mode="r"); K = json.load(open(f"{CACHE}/z05.json"))["paves"]; L = CP * M025; S = set()
    for k in range(0, len(K), 512):
        a = np.isfinite(np.asarray(Z[k:k + 512])); b = a.copy(); b[:, 1:-1, 1:-1] = a[:, 1:-1, 1:-1] & a[:, :-2, 1:-1] & a[:, 2:, 1:-1] & a[:, 1:-1, :-2] & a[:, 1:-1, 2:]   # mailles du bord de l'eau (et bords de pavé pleins, retirés ici)
        e = a & ~b; e[:, 0] = a[:, 0] & ~(a[:, 1]); e[:, -1] = a[:, -1] & ~a[:, -2]; n, v, u = np.nonzero(e); ij = np.array(K[k:k + 512])
        x, y = (ij[n, 0] * C + u + .5) * M05, (ij[n, 1] * C + v + .5) * M05
        for dx in (-MARGE, 0, MARGE):
            for dy in (-MARGE, 0, MARGE): S |= set(map(tuple, np.unique(np.c_[np.floor((x + dx) / L), np.floor((y + dy) / L)].astype(int), axis=0).tolist()))
    S = sorted(S); json.dump(S, open(f"{CACHE}/paves_025.json", "w")); N = 30; B = {(i // N, j // N) for i, j in S}
    print(len(S), "pavés,", round(len(S) * CP * CP / 1e6), "Mpx,", (len(S) + NP * NP - 1) // (NP * NP), "planches,", len(B), "demandes")
def photo():
    from photo import SRV, assombrir, masque, NUIT, CLAIR, DEHORS
    from spw import octets
    S = [tuple(s) for s in json.load(open(f"{CACHE}/paves_025.json"))]; m, c, g, N = M025, CP, 1, 30; W = c + 2 * G; bl = {}; t0 = time.time(); fait = [0, 0]
    for k, (i, j) in enumerate(S): bl.setdefault((i // N, j // N), []).append(k)
    st = np.lib.format.open_memmap(f"{CACHE}/photo_025.npy", "w+", np.uint8, (len(S), W, W, 3))
    def bloc(e):
        (I, J), T = e; ii = [S[k][0] for k in T]; jj = [S[k][1] for k in T]; i0, i1, j0, j1 = min(ii), max(ii) + 1, min(jj), max(jj) + 1   # seulement le rectangle utile
        w, h = (i1 - i0) * c + 2 * g, (j1 - j0) * c + 2 * g; x0, y1 = X0 + (i0 * c - g) * m, Y0 - (j0 * c - g) * m; nom = f"ortho/025_{I}_{J}.jpg"
        r = octets(SRV, dict(bbox=f"{x0},{y1 - h * m},{x0 + w * m},{y1}", bboxSR=31370, imageSR=31370, size=f"{w},{h}", format="jpg", compressionQuality=88, f="image"), nom)
        a = cv2.imdecode(np.frombuffer(r, np.uint8), cv2.IMREAD_UNCHANGED)
        if a is None or a.shape[:2] != (h, w): os.remove(f"{CACHE}/{nom}"); raise RuntimeError(f"image illisible {I} {J} {r[:200]!r}")
        vide = cv2.resize((cv2.resize(a[..., :3].min(2), None, fx=.25, fy=.25, interpolation=cv2.INTER_AREA) > 251).astype(np.uint8), (w, h), interpolation=cv2.INTER_NEAREST) if a[..., :3].min(2)[::16, ::16].max() > 251 else None
        a = cv2.copyMakeBorder(a[..., :3], G - g, G - g, G - g, G - g, cv2.BORDER_REPLICATE); vide = None if vide is None else cv2.copyMakeBorder(vide, G - g, G - g, G - g, G - g, cv2.BORDER_REPLICATE); x0 -= (G - g) * m; y1 += (G - g) * m
        for k in T:
            i, j = S[k][0] - i0, S[k][1] - j0; q = a[j * c:j * c + W, i * c:i * c + W]; v, _ = assombrir(q, CLAIR[1]); M = masque(x0 + i * c * m, y1 - j * c * m, m, W, W); f = M + (1 - M) * DEHORS[1]
            if vide is not None and vide[j * c:j * c + W, i * c:i * c + W].mean() > .5: f = f * (1 - vide[j * c:j * c + W, i * c:i * c + W, None].astype(np.float32))
            st[k] = np.clip(v * f + NUIT * (1 - f) + .5, 0, 255)
        fait[0] += 1; fait[1] += len(r)
        if fait[0] % 50 == 0: print(fait[0], "/", len(bl), round(fait[1] / 1e6), "Mo", round(time.time() - t0), "s", flush=True)
    with ThreadPoolExecutor(3) as ex: list(ex.map(bloc, sorted(bl.items())))
    st.flush(); json.dump({"c": c, "g": G, "paves": S}, open(f"{CACHE}/photo_025.json", "w")); print("photo", len(S), "pavés", round(time.time() - t0), "s")
def tirer(q=58):
    S = [tuple(s) for s in json.load(open(f"{CACHE}/photo_025.json"))["paves"]]; st = np.load(f"{CACHE}/photo_025.npy", mmap_mode="r"); O = rang(S, CP * M025); planches("p025", S, lambda k: st[O[k]][..., ::-1], CP + 2 * G, NP, q, False)
    json.dump({"m": M025, "c": CP, "g": G, "n": NP, "paves": [list(S[k]) for k in O]}, open(f"{CACHE}/idx_p025.json", "w"))
if __name__ == "__main__":
    for a in sys.argv[1:]: dict(lire=lire, fond=fond, relief=relief, paves=paves, photo=photo, planches=tirer)[a]()
