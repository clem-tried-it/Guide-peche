"""Photo aérienne du SPW, assombrie comme dans les rendus approuvés -> cache/photo_<m>.npy + cache/photo_<m>.json
Usage : python3 outils/photo.py 256 128 64 32 16 8 4 2     (m/px, un niveau après l'autre ; tout est en cache, relançable)
Un « pavé » = c x c px + 1 px de gouttière. Niveaux 256 à 32 : c = 1024, toute la Wallonie ; 16 : toute la Wallonie en pavés de 1024 ;
8, 4, 2 : pavés de 256 le long des voies et des lacs seulement."""
import json, os, sys, time
from concurrent.futures import ThreadPoolExecutor
import cv2, numpy as np
from base import *
from scipy.spatial import cKDTree
cv2.setNumThreads(1)
SRV = "IMAGERIE/ORTHO_2026_PRINTEMPS/MapServer/export"
TAMPON = {8: 2500, 4: 1100, 2: 500, 1: 130}
CLAIR = {256: .80, 128: .80, 64: .78, 32: .76, 16: .74, 8: .70, 4: .66, 2: .64, 1: .64}
DEHORS = {256: 0, 128: 0, 64: 0, 32: 0, 16: .35, 8: .6, 4: .75, 2: .8, 1: .8}   # ce qui reste de la photo hors de la Région
NUIT = np.array([20, 15, 11], np.float32)
def region():
    return [np.array(r) for f in tout("LIMITES/LIMITES_ADMINISTRATIVES/MapServer/0", champs="OBJECTID") for r in f["geometry"]["rings"]]
REG = region()
def masque(x0, y1, m, w, h):
    M = np.zeros((h, w), np.uint8); q = []
    for r in REG:
        if r[:, 0].max() < x0 or r[:, 0].min() > x0 + w * m or r[:, 1].max() < y1 - h * m or r[:, 1].min() > y1: continue
        q.append(np.round(np.c_[(r[:, 0] - x0) / m, (y1 - r[:, 1]) / m] * 16).clip(-2e8, 2e8).astype(np.int32).reshape(-1, 1, 2))
    if q: cv2.fillPoly(M, q, 255, cv2.LINE_AA, 4)
    return M.astype(np.float32)[..., None] / 255
def pavage(m):
    """Pavés utiles (i, j) du niveau m et taille c."""
    if m >= 16:
        c = 1024; n = max(1, 256 // m); S = []
        for j in range(n):
            for i in range(n):
                if masque(X0 + i * c * m, Y0 - j * c * m, m * 8, 128, 128).any(): S.append((i, j))
        return c, S
    c = 256; L = c * m
    P = np.vstack([pas(AXES[v["id"]].p, 60) for v in RES["voies"]] + [pas(r, 60) for _, R in barrages() for r in R]); t = cKDTree(P)
    q = np.floor(np.c_[P[:, 0] - X0, Y0 - P[:, 1]] / L).astype(int); k = int(TAMPON[m] // L) + 2; S = set()
    for a in np.unique(q, axis=0):
        for di in range(-k, k + 1):
            for dj in range(-k, k + 1): S.add((a[0] + di, a[1] + dj))
    S = np.array(sorted(S)); cx, cy = X0 + (S[:, 0] + .5) * L, Y0 - (S[:, 1] + .5) * L
    best = np.full(len(S), 9e9)
    for ox in np.linspace(-.5, .5, 5):
        for oy in np.linspace(-.5, .5, 5): best = np.minimum(best, t.query(np.c_[cx + ox * L, cy + oy * L])[0])
    return c, [(int(a), int(b)) for a, b in S[best < TAMPON[m]]]
def assombrir(a, f):
    al = a[..., 3:].astype(np.float32) / 255 if a.shape[2] == 4 else 1.
    b = a[..., :3].astype(np.float32); g = b @ np.array([.114, .587, .299], np.float32)
    v = (b * .35 + g[..., None] * .65) * f * np.array([1.02, .93, .84], np.float32) + np.array([16, 11, 7], np.float32)
    return v, al
def niveau(m):
    c, S = pavage(m); g = 1 if c == 256 else 0; W = c + 2 * g; N = 4096 // c - (1 if g else 0); fin = f"{CACHE}/photo_{m}.json"
    if os.path.isfile(fin) and json.load(open(fin))["paves"] == [list(s) for s in S]: print(m, "déjà fait"); return
    bl = {}
    for k, (i, j) in enumerate(S): bl.setdefault((i // N, j // N), []).append(k)
    st = np.lib.format.open_memmap(f"{CACHE}/photo_{m}.npy", "w+", np.uint8, (len(S), W, W, 3)); t0 = time.time()
    def bloc(e):
        (I, J), K = e; n = N * c + 2 * g; x0, y1 = X0 + (I * N * c - g) * m, Y0 - (J * N * c - g) * m
        r = octets(SRV, dict(bbox=f"{x0},{y1 - n * m},{x0 + n * m},{y1}", bboxSR=31370, imageSR=31370, size=f"{n},{n}", format="jpg", compressionQuality=92, f="image"), f"ortho/{m}_{I}_{J}.jpg")
        a = cv2.imdecode(np.frombuffer(r, np.uint8), cv2.IMREAD_UNCHANGED)
        if a is None or a.shape[:2] != (n, n):
            os.remove(f"{CACHE}/ortho/{m}_{I}_{J}.jpg"); raise RuntimeError(f"image illisible {m} {I} {J} {r[:200]!r}")
        vide = cv2.morphologyEx((a[..., :3].min(2) > 251).astype(np.uint8), cv2.MORPH_OPEN, np.ones((15, 15), np.uint8)); vide = cv2.dilate(vide, np.ones((13, 13), np.uint8))   # blanc uni = hors de la photo
        a = np.dstack([a[..., :3], 255 * (1 - vide)])
        for k in K:
            i, j = S[k][0] - I * N, S[k][1] - J * N; v, al = assombrir(a[j * c:j * c + W, i * c:i * c + W], CLAIR[m])
            M = masque(x0 + i * c * m, y1 - j * c * m, m, W, W); f = al * (M + (1 - M) * DEHORS[m])
            st[k] = np.clip(v * f + NUIT * (1 - f) + .5, 0, 255)
        return len(r)
    with ThreadPoolExecutor(2) as ex: o = sum(ex.map(bloc, bl.items()))
    st.flush(); json.dump({"c": c, "g": g, "paves": S}, open(fin, "w")); print(m, "m/px :", len(S), "pavés,", len(bl), "demandes,", round(o / 1e6), "Mo,", round(time.time() - t0), "s", flush=True)
def loin():
    """Niveaux 32 à 256 : moyenne du niveau 16 (le serveur, lui, saute des pixels et l'image fourmille)."""
    c, S = pavage(16); M = np.zeros((8192, 8192, 3), np.uint8); V = np.zeros((8192, 8192), np.uint8)
    for f in os.listdir(f"{CACHE}/ortho"):
        if not (f.startswith("16_") and f.endswith(".jpg")): continue
        I, J = map(int, f[3:-4].split("_")); a = cv2.imread(f"{CACHE}/ortho/{f}")
        M[J * 2048:J * 2048 + 2048, I * 2048:I * 2048 + 2048] = cv2.resize(a, (2048, 2048), interpolation=cv2.INTER_AREA); V[J * 2048:J * 2048 + 2048, I * 2048:I * 2048 + 2048] = 255
    for m in (32, 64, 128, 256):
        if m > 32: M = cv2.resize(M, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA)
        c, S = pavage(m); st = np.lib.format.open_memmap(f"{CACHE}/photo_{m}.npy", "w+", np.uint8, (len(S), c, c, 3))
        for k, (i, j) in enumerate(S):
            v, _ = assombrir(M[j * c:j * c + c, i * c:i * c + c], CLAIR[m]); f = masque(X0 + i * c * m, Y0 - j * c * m, m, c, c); st[k] = np.clip(v * f + NUIT * (1 - f) + .5, 0, 255)
        st.flush(); json.dump({"c": c, "g": 0, "paves": S}, open(f"{CACHE}/photo_{m}.json", "w")); print(m, "m/px :", len(S), "pavés", flush=True)
if __name__ == "__main__":
    for m in map(int, sys.argv[1:]): loin() if m == 32 else niveau(m)
