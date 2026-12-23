"""Niveaux fins de la carte : le fond à 50 cm (la maille d'origine du relevé) et la photo à 25 cm (la finesse d'origine du SPW) le long de l'eau.
Usage, après photo.py et relief.py (lire, plans) :
    python3 outils/fins.py lire      relevé brut -> cache/z05.npy, z05.json (pavés de 64 m, 128 x 128 mailles)
    python3 outils/fins.py fond      -> planches site/c/f05-*.webp
    python3 outils/fins.py paves     pavés de photo utiles : l'eau relevée et MARGE m autour, sauf l'intérieur des grandes nappes
    python3 outils/fins.py photo     -> cache/photo_025.npy (relançable : les images du SPW restent en cache)
    python3 outils/fins.py planches  -> planches site/c/p025-*.webp
Rien n'est lissé ni complété : une maille de 50 cm du relevé = un pixel."""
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
def fond(code=False, essai=None, G=G):
    """code=False : couleurs prêtes (f05). code=True : hauteur par rapport au fond médian, en centimètres, sans perte (r05) ; la page calcule elle-même couleurs et lumière entre les mesures."""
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
        if code:   # R, G : 32768 + centimètres au-dessus du fond médian (0 : pas de relevé) ; B : échelle des couleurs en huitièmes de mètre (12 en rivière et en canal, 216 au plus)
            q = np.where(np.isfinite(z), np.clip(np.rint(np.nan_to_num(z - mm) * 100), -32000, 32000) + 32768, 0).astype(np.int32)[1:-1, 1:-1]; e = d[1:-1, 1:-1]
            return np.dstack([q >> 8, q & 255, np.where(q > 0, np.rint(ech[e] * 8), 0)]).astype(np.uint8)
        n = np.nan_to_num(np.clip((z - mm) / ech[d], -1, 1))
        def pente(ax): a, b = np.roll(z, -1, ax) - z, z - np.roll(z, 1, ax); u, w = np.isfinite(a), np.isfinite(b); return (np.where(u, a, 0) + np.where(w, b, 0)) / np.maximum(u.astype(int) + w, 1)
        g = (pente(1) + pente(0)) / M05; ombre = np.clip(1 + g * np.where((d > 200) & (d < 250), 1.5, .75), .66, 1.28)[..., None]
        return (np.dstack([np.clip(couleur(n) * ombre, 0, 255), np.isfinite(z) * 255.]) + .5).astype(np.uint8)[1:-1, 1:-1]
    if code: return relief(K, O, pave, lac, ech, essai, t0)
    planches("f05", K, pave, C + 2 * G, NF, 84, True); json.dump({"m": M05, "c": C, "g": G, "n": NF, "lac": lac, "paves": [list(map(int, K[k])) for k in O]}, open(f"{CACHE}/idx_f05.json", "w")); print(round(time.time() - t0), "s")
def relief(K, O, pave, lac, ech, essai, t0):
    from PIL import Image
    G = 2; n, W = NR, C + 2 * G; nb = (len(K) + n * n - 1) // (n * n); poids = []
    if essai is None:
        for f in os.listdir(f"{SITE}/c"):
            if f.startswith("r05-"): os.remove(f"{SITE}/c/{f}")
    def faire(q):
        P = np.zeros((n * W, n * W, 3), np.uint8)
        for c in range(n * n):
            p = q * n * n + c
            if p < len(K): P[c // n * W:c // n * W + W, c % n * W:c % n * W + W] = pave(p)
        f = f"{SITE}/c/r05-{q}.webp" if essai is None else f"/tmp/r05-{q}.webp"; Image.fromarray(P).save(f, lossless=True, quality=60, method=4, exact=True); assert (np.asarray(Image.open(f).convert("RGB")) == P).all(); return os.path.getsize(f), P[:W, :W].astype(np.int64).sum()
    with ThreadPoolExecutor(2) as ex: R = list(ex.map(faire, range(nb) if essai is None else essai))
    print("r05", len(K), "pavés", nb, "planches", round(sum(a for a, _ in R) / 1e6, 1), "Mo", round(time.time() - t0), "s", [a // 1000 for a, _ in R][:12])
    if essai is None: json.dump({"m": M05, "c": C, "g": G, "n": n, "lac": lac, "somme": [int(b) for _, b in R], "paves": [list(map(int, K[k])) for k in O]}, open(f"{CACHE}/idx_r05.json", "w"))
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
    for a in sys.argv[1:]: dict(lire=lire, fond=fond, relief=lambda: fond(True, G=2), paves=paves, photo=photo, planches=tirer)[a]()
