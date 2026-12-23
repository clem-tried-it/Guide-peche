"""Données propres à chaque bief pour les pages 3D (format : FORMAT.md).
    python3 prepare.py sambre-14 [...]     un ou plusieurs biefs (toutes leurs parts)
    python3 prepare.py voie sambre [suite] toute une voie, puis son contrôle ; « suite » : seulement ce qui manque
    python3 prepare.py controle sambre     contrôle de la voie seul
Tout est mesuré sur le relevé 50 cm et le MNT laser du SPW, ou lu dans ses services. Aucun chiffre tapé à la main."""
from sources import *
from noms import reperes_voie, localites, avec, en
import cv2
from scipy import ndimage as nd
from scipy.spatial import cKDTree
COTE, MAX = 1800., 1_200_000; SAS = 255; _M = None
def releve():
    global _M
    if _M is None: _M = Mailles(); _M.D = np.load(ICI + "/carte/id1.npy", mmap_mode="r")
    return _M
# ---------------------------------------------------------------- découpage
class Voie:
    def __init__(self, ident):
        self.id = ident; self.v = VOIES[ident]; a = self.axe = axe(ident); self.pk = np.arange(a.debut, a.fin + .5, 1.); self.p = a.a(self.pk); self.arbre = cKDTree(self.p)
    def abscisse(self, x, y): d, k = self.arbre.query(np.c_[np.ravel(x), np.ravel(y)]); return self.pk[k], d, k
_V = {}
def voie(i): return _V.setdefault(i, Voie(i)) if i in _V else _V.setdefault(i, Voie(i))
def mailles_1m(num):
    M = releve(); X, Y = [], []
    for n, (i, j) in enumerate(M.K):
        if (M.D[n] == num).any(): l, c = np.nonzero(M.D[n] == num); X.append(X0 + i * C + c + .5); Y.append(Y0 - j * C - l - .5)
    return np.concatenate(X), np.concatenate(Y)
def parts(ident):
    """Le plus petit nombre de parts de longueur égale dont l'eau tient dans 1 800 x 1 800 m et 1,2 million de mailles -> [(id, pk0, pk1, emprise)]."""
    f = f"{CACHE}/parts/{ident}.json"
    if os.path.isfile(f) and os.path.getmtime(f) > os.path.getmtime(ICI + "/carte/id1.npy"): return [tuple(p) for p in json.load(open(f))]
    v, _, b = trouver(ident); V = voie(v["id"]); num = FONDS[ident]["num"]; x, y = mailles_1m(num); s = V.abscisse(x, y)[0]; n = 1
    while True:
        k = np.clip(((s - b["pk0"]) / (b["pk1"] - b["pk0"]) * n).astype(int), 0, n - 1); P = []
        for q in range(n):
            m = k == q
            if not m.any(): P.append(None); continue
            P.append((float(x[m].min() - .5), float(y[m].min() - .5), float(x[m].max() + .5), float(y[m].max() + .5), int(m.sum())))
        if all(p is None or (p[2] - p[0] <= COTE and p[3] - p[1] <= COTE and p[4] * 4 <= MAX) for p in P): break
        n += 1
    L = b["pk1"] - b["pk0"]; R = [(ident + (f"-{q + 1}" if n > 1 else ""), b["pk0"] + L * q / n, b["pk0"] + L * (q + 1) / n, P[q]) for q in range(n)]
    os.makedirs(CACHE + "/parts", exist_ok=True); json.dump(R, open(f, "w")); return R
def bief_de(ident):
    try: trouver_ = [b["id"] for v in RES["voies"] for b in v["biefs"]]; return ident if ident in trouver_ else next(b for b in trouver_ if ident.rsplit("-", 1)[0] == b)
    except StopIteration: sys.exit("inconnu : " + ident)
class Part:
    """Mailles de 50 cm d'une part : z (altitude), eau (masque), autre (eau qui n'est pas à elle), xs, ys, s (abscisse, seulement dans l'eau), cadre."""
def mailles(ident):
    bid = bief_de(ident); P = parts(bid); q = [p[0] for p in P].index(ident); _, d0, d1, e = P[q]; v, _, b = trouver(bid); V = voie(v["id"]); M = releve(); num = FONDS[bid]["num"]; o = Part()
    def fenetre(e):      # même cadre que scene_bief.py : 96 mailles de marge, arrondi à 64
        t = M.r; c0, c1 = int((e[0] - t.gx) / t.px) - 96, int(math.ceil((e[2] - t.gx) / t.px)) + 96; l0, l1 = int((t.gy - e[3]) / t.py) - 96, int(math.ceil((t.gy - e[1]) / t.py)) + 96
        w, h = -(-(c1 - c0) // 64) * 64, -(-(l1 - l0) // 64) * 64; return c0 - (w - (c1 - c0)) // 2, l0 - (h - (l1 - l0)) // 2, w, h
    f = fenetre((e[0] - 1, e[1] - 1, e[2] + 1, e[3] + 1))
    for tour in range(2):
        z, I, xs, ys = M.lire(*f); ok = np.isfinite(z); du = ok & (I == num); jj, ii = np.nonzero(du); s = np.full(z.shape, np.nan, np.float32); k = np.zeros(0, int)
        if len(jj): pk = V.abscisse(xs[ii], ys[jj])[0]; s[jj, ii] = pk
        with np.errstate(invalid="ignore"): eau = du & ((s >= d0) | (q == 0)) & ((s < d1) | (q == len(P) - 1))
        jj, ii = np.nonzero(eau)
        if tour == 0: f = fenetre((xs[ii.min()], ys[jj.max()], xs[ii.max()], ys[jj.min()]))      # le cadre part des centres des mailles extrêmes, comme scene_bief.py
    o.id, o.bief, o.b, o.v, o.V, o.q, o.n, o.pk0, o.pk1 = ident, bid, b, v, V, q, len(P), d0, d1; o.z, o.eau, o.autre, o.I, o.xs, o.ys, o.s = np.where(eau, z, np.nan).astype(np.float32), eau, ok & ~eau, I, xs, ys, np.where(eau, s, np.nan)
    o.cadre = dict(col0=f[0], lig0=f[1], w=f[2], h=f[3]); o.du, o.num, o.px, o.py = du, num, M.px, M.py; assert eau.sum() <= MAX; return o
# ---------------------------------------------------------------- niveau
def palier(v, part=.06, mini=8):
    """Niveau de l'eau d'après le laser. Là où le laser n'a pas touché l'eau, le MNT est tendu entre les berges : il se trompe toujours vers le haut.
    On prend donc le plus bas palier : la première tranche de 10 cm qui réunit 6 % des lectures, recalée sur la plus fournie dans les 10 cm au-dessus -> (médiane, lectures)."""
    v = np.sort(np.asarray(v, float)); n = np.searchsorted(v, v + .10, "left") - np.arange(len(v)); b = np.nonzero(n >= max(min(mini, len(v)), part * len(v)))[0]; i = int(b[0]) if len(b) else 0
    k = i + int(np.argmax(n[i:np.searchsorted(v, v[i] + .10, "right")])); return float(np.median(v[k:k + n[k]])), int(n[k])
N_T, N_L = 24, 16
def lectures(o):
    """24 tronçons égaux, 16 lectures du MNT laser au large dans chacun (384 par part)."""
    f = f"{CACHE}/niveaux/{o.id}.json"
    if os.path.isfile(f) and os.path.getmtime(f) > os.path.getmtime(ICI + "/carte/id1.npy"): return np.array(json.load(open(f)), float)
    rng = np.random.default_rng(20261223); d = cv2.distanceTransform(np.pad(o.eau, 1).astype(np.uint8), cv2.DIST_L2, 5)[1:-1, 1:-1]; jj, ii = np.nonzero(o.eau); s, d = o.s[jj, ii], d[jj, ii]; Q = []
    for t in range(N_T):
        m = np.nonzero((s >= o.pk0 + (o.pk1 - o.pk0) * t / N_T) & (s < o.pk0 + (o.pk1 - o.pk0) * (t + 1) / N_T))[0]
        if len(m): m = m[d[m] >= .6 * np.percentile(d[m], 98)]; m = rng.choice(m, min(N_L, len(m)), replace=False); Q += [(float(o.xs[ii[k]]), float(o.ys[jj[k]]), float(s[k])) for k in m]
    while len(Q) < 240: k = rng.integers(len(jj)); Q.append((float(o.xs[ii[k]]), float(o.ys[jj[k]]), float(s[k])))
    v = mnt([q[:2] for q in Q], 64); R = [[*q, float(a)] for q, a in zip(Q, v) if math.isfinite(a) and a > -100]
    if len(R) < 200: sys.exit(f"{o.id} : MNT illisible, niveau non mesuré ({len(R)} lectures sur {len(Q)})")
    os.makedirs(CACHE + "/niveaux", exist_ok=True); json.dump(R, open(f, "w")); return np.array(R)
def troncons(R, d0, d1, N=12):
    T = []
    for t in range(N):
        a, b = d0 + (d1 - d0) * t / N, d0 + (d1 - d0) * (t + 1) / N; m = (R[:, 2] >= a) & (R[:, 2] < b)
        if m.sum() >= 5: T.append(dict(pk=round((a + b) / 2), n=int(m.sum()), niveau=round(palier(R[m, 3], .15, 4)[0], 2)))
    return T
def pente(R, d0, d1, riviere):
    """Pente du début à la fin (cm, + = l'eau monte avec l'abscisse), sur les tronçons où le laser a touché l'eau ; None si ces tronçons couvrent moins de la moitié de la longueur."""
    from scipy.stats import theilslopes
    n = palier(R[:, 3])[0]; tous = troncons(R, d0, d1, max(12, min(48, len(R) // 32))); T = [(t["pk"], t["niveau"]) for t in tous if abs(t["niveau"] - n) <= (.45 if riviere else .10)]
    if len(T) < max(5, .6 * len(tous)) or T[-1][0] - T[0][0] < .5 * (d1 - d0): return None
    p = 100 * float(theilslopes([b for _, b in T], [a for a, _ in T])[0]) * (d1 - d0); return 0.0 if abs(p) < 3 else round(p, 1)      # 3 cm : ce que ces lectures savent distinguer
RIVIERES = {"sambre", "meuse-mitoyenne-amont", "meuse", "basse-meuse", "meuse-mitoyenne-sud", "derivation-meuse", "dendre", "haut-escaut", "lys-mitoyenne", "lys-petit-gabarit", "bras-basse-ville", "bras-warneton"}
def niveau(o, R, Rb):
    n, k = palier(R[:, 3]); nb, kb = palier(Rb[:, 3]); T = troncons(R, o.pk0, o.pk1); z = o.z[o.eau]; n = round(n, 2); w = z > n
    return dict(eau=n, bas=round(min(n, float(np.percentile(R[:, 3], 3))), 2), n=len(R), pres=int((abs(R[:, 3] - n) <= .05).sum()), bief=round(nb, 2), n_bief=len(Rb), pente_cm=(pt := pente(Rb, o.b["pk0"], o.b["pk1"], o.v["id"] in RIVIERES)), pente_brute_cm=pt, troncons=T, troncons_a_10_cm=sum(abs(t["niveau"] - n) <= .10 for t in T),
                plus_haut_fond=round(float(z.max()), 2), au_dessus=dict(mailles=int(w.sum()), max_cm=round(max(0., 100 * (float(z.max()) - n)), 1)), source="SPW, MNT laser 2021-2022, plus bas palier de 10 cm")
# ---------------------------------------------------------------- fosses : « pitsFind » de gabarit.html (commit 526918b), porté dans fosses.c
def terre(o):
    """Vraie rive : un point sec entouré d'eau, plus petit que 400 m², n'en est pas une (pile, trou du relevé). L'eau voisine non plus."""
    sec = ~(o.eau | o.autre); lab, n = nd.label(sec); t = np.bincount(lab.ravel()); bord = np.unique(np.r_[lab[0], lab[-1], lab[:, 0], lab[:, -1]]); ok = t >= 400 / (o.px * o.py); ok[bord] = True; ok[0] = False; return ok[lab]
COTES = [("à l'est", "to the east"), ("au sud-est", "to the southeast"), ("au sud", "to the south"), ("au sud-ouest", "to the southwest"), ("à l'ouest", "to the west"), ("au nord-ouest", "to the northwest"), ("au nord", "to the north"), ("au nord-est", "to the northeast")]
def contour(q, pas, x0, y0, px, py, tol):
    """Contour extérieur d'une tache, en Lambert 72."""
    from skimage import measure
    L = measure.find_contours(np.pad(q, 1).astype(float), .5); c = max(L, key=len) - 1; c = measure.approximate_polygon(c, tol)[:-1]; return [[round(float(x0 + (a * pas + (pas - 1) / 2) * px), 1), round(float(y0 - (b * pas + (pas - 1) / 2) * py), 1)] for b, a in c]
def detecteur():
    import ctypes, subprocess
    so = CACHE + "/fosses.so"
    if not os.path.isfile(so) or os.path.getmtime(so) < os.path.getmtime(ICI + "/fosses.c"): subprocess.run(["gcc", "-O2", "-shared", "-fPIC", "-o", f"{so}.{os.getpid()}", ICI + "/fosses.c", "-lm"], check=True); os.replace(f"{so}.{os.getpid()}", so)
    f = ctypes.CDLL(so).fosses; D = ctypes.c_double; P = ctypes.c_void_p; f.argtypes = [P, P, ctypes.c_int, ctypes.c_int, D, D, D, D, D, P, P, P, P, ctypes.c_int]; return f
def zones(L, K, usual, seuil, carre):
    """-> étiquettes, [(id, fermée, hauteur à remonter pour en sortir)] : fosses fermées de tous côtés, et creux ouverts."""
    L = np.ascontiguousarray(L, np.float32); K = np.ascontiguousarray(K, np.uint8); lab = np.zeros(L.shape, np.int32); a, b, c = np.zeros(20000, np.int32), np.zeros(20000, np.int32), np.zeros(20000); p = lambda x: x.ctypes.data
    n = detecteur()(p(L), p(K), L.shape[1], L.shape[0], usual, seuil, carre, 50., .5, p(lab), p(a), p(b), p(c), 20000); return lab, [(int(a[k]), bool(b[k]), float(c[k])) for k in range(n)]
def fosses(o, eau, median):
    h, w = o.eau.shape; prof = np.where(o.eau, eau - o.z, 0.); a = prof.reshape(h // 2, 2, w // 2, 2).sum((1, 3)); m = o.eau.reshape(h // 2, 2, w // 2, 2).sum((1, 3)); K = m > 1; Z = np.where(K, a / np.maximum(m, 1), 0.).astype(np.float32).astype(np.float64)
    s = cv2.blur(Z, (3, 3), borderType=cv2.BORDER_CONSTANT) * 9; c = cv2.blur(K.astype(np.float64), (3, 3), borderType=cv2.BORDER_CONSTANT) * 9; L = np.where(K, s / np.maximum(c, 1), 0.); u = eau - median; seuil = u + max(.5, .2 * u)
    lab, trouve = zones(L, K, u, seuil, 4 * o.px * o.py); S = []; aire = np.bincount(lab.ravel(), minlength=max([t[0] for t in trouve], default=0) + 1) * 4 * o.px * o.py; obj = nd.find_objects(lab); bloc3 = cv2.blur(prof, (3, 3), borderType=cv2.BORDER_CONSTANT); plein = cv2.erode(o.eau.astype(np.uint8), np.ones((3, 3), np.uint8), borderType=cv2.BORDER_CONSTANT, borderValue=0) > 0; T = None
    for k, fermee, rim in trouve:
        if T is None: T = nd.distance_transform_edt(~terre(o), sampling=(o.py, o.px), return_indices=True)
        t = obj[k - 1]; q = lab[t] == k; j0, i0 = t[0].start, t[1].start; b = int(np.where(q, L[t], -1).argmax()); bj, bi = 2 * (b // q.shape[1] + j0), 2 * (b % q.shape[1] + i0); y0, x0 = max(1, bj - 4), max(1, bi - 4)
        v = np.where(plein, bloc3, -1)[y0:min(h - 1, bj + 6), x0:min(w - 1, bi + 6)]; c = int(v.argmax()); j, i = y0 + c // v.shape[1], x0 + c % v.shape[1]; deep = float(v.max())
        if deep < 0: deep, j, i = float(L[t].ravel()[b]), bj, bi
        jj, ii = np.nonzero(q); cov = np.cov(np.stack([ii * 2 * o.px, jj * 2 * o.py]), bias=True); vp = np.sqrt(np.maximum(.01, np.linalg.eigvalsh(cov))) * 4; rj, ri = T[1][0][j, i], T[1][1][j, i]
        sm = o.s[2 * (jj + j0), 2 * (ii + i0)]; coupee = bool((o.q > 0 and np.nanmin(sm) < o.pk0 + 2) or (o.q < o.n - 1 and np.nanmax(sm) > o.pk1 - 2)); cot = int(round(math.atan2((rj - j) * o.py, (ri - i) * o.px) / (math.pi / 4))) % 8
        S.append(dict(_ordre=deep - u, fermee=fermee, sortie_m=round(rim, 2), x=round(float(o.xs[i]), 1), y=round(float(o.ys[j]), 1), pk=round(float(o.s[j, i])) if np.isfinite(o.s[j, i]) else None, profondeur=round(deep, 2), sous_median=round(deep - u, 2), surface_m2=round(float(aire[k])), long_m=round(float(vp[1])), large_m=round(float(vp[0])),
                      etendue_m=round(float(np.nanmax(sm) - np.nanmin(sm))), rive_m=round(float(T[0][j, i])), cote=dict(fr=COTES[cot][0], en=COTES[cot][1]), coupee=coupee, contour=contour(q, 2, o.xs[2 * i0], o.ys[2 * j0], o.px, o.py, 1.)))
    S.sort(key=lambda f: -f["_ordre"]); return [dict(n=k + 1, **{a: b for a, b in f.items() if a != "_ordre"}) for k, f in enumerate(S)], round(seuil - u, 3)
if __name__ == "__main__":
    import bief; bief.principal(sys.argv[1:])
