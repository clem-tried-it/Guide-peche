"""Pavés -> planches d'images de site/c/ + index site/carreaux.js
Usage : python3 outils/atlas.py fond          relevé coloré, niveaux 1 à 16 m/px
        python3 outils/atlas.py photo [m…]    photo, tous les niveaux prêts (ou ceux nommés)
        python3 outils/atlas.py index         réécrit site/carreaux.js d'après ce qui existe
Un niveau = planches de n x n pavés de c px (+ g px de gouttière), rangés dans l'ordre de `paves` ; planche = k // n², case = k % n²."""
import io, json, os, sys, time
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image
from base import *
from scipy.spatial import cKDTree
C = 128
# pavés par côté de planche : 512 fichiers au plus par version publiée, et des planches qui restent légères en mémoire sur un téléphone
N_FOND = {1: 18, 2: 16, 4: 16, 8: 12, 16: 12}; N_PHOTO = {1: 8, 2: 6, 4: 6, 8: 8, 16: 2, 32: 2, 64: 2}
NOM = lambda a, m: f"{a}{m}" + ("b" if a == "f" or m in (8, 32, 64) else "")   # « b » : planches regroupées le 23/12 (jamais le même nom pour un autre rangement, à cause des caches)
RAMPE = [(-1, (12, 52, 110)), (-.6, (30, 110, 212)), (-.25, (140, 190, 240)), (0, (245, 245, 245)), (.25, (245, 190, 178)), (.6, (226, 62, 58)), (1, (140, 24, 24))]
def couleur(n):
    x = [r[0] for r in RAMPE]; return np.stack([np.interp(n, x, [r[1][i] for r in RAMPE]) for i in range(3)], -1)
def rang(S, L):
    """Ordre des pavés : le long des voies puis des lacs, pour que des pavés voisins soient sur la même planche."""
    P, Q, k = [], [], 0
    for v in RES["voies"]:
        a = AXES[v["id"]]; q = np.arange(a.debut, a.fin, 50.); P.append(a.a(q)); Q.append(k + q - a.debut); k += a.longueur + 5e4
    for _, R in barrages():
        p = np.vstack([pas(r, 50) for r in R]); u, w = np.meshgrid(np.arange(p[:, 0].min(), p[:, 0].max() + 1, 50.), np.arange(p[:, 1].min(), p[:, 1].max() + 1, 50.)); P.append(np.c_[u.ravel(), w.ravel()]); B = max(1024., L * 4)
        Q.append(k + (np.floor((w - w.min()) / B) * 40 + np.floor((u - u.min()) / B)).ravel() * 100); k += 1e6
    S = np.array(S); _, i = cKDTree(np.vstack(P)).query(np.c_[X0 + (S[:, 0] + .5) * L, Y0 - (S[:, 1] + .5) * L]); return np.lexsort((S[:, 0], S[:, 1], np.concatenate(Q)[i]))
def planches(nom, S, pave, W, n, qualite, alpha):
    """pave(k) -> image W x W du pavé k (déjà dans l'ordre)."""
    d = f"{SITE}/c"; os.makedirs(d, exist_ok=True); N = (len(S) + n * n - 1) // (n * n); o = 0
    for f in os.listdir(d):
        if f.startswith(nom + "-"): os.remove(f"{d}/{f}")
    def une(a):
        reste = len(S) - a * n * n; h = n if reste >= n * n else (reste + n - 1) // n; im = np.zeros((h * W, n * W, 4 if alpha else 3), np.uint8)
        for q in range(min(n * n, reste)): im[q // n * W:q // n * W + W, q % n * W:q % n * W + W] = pave(a * n * n + q)
        f = f"{d}/{nom}-{a}.webp"; Image.fromarray(im).save(f, "WEBP", quality=qualite, method=4, exact=False, **({"alpha_quality": 90} if alpha else {})); return os.path.getsize(f)
    with ThreadPoolExecutor(2) as ex: o = sum(ex.map(une, range(N)))
    print(nom, len(S), "pavés", N, "planches", round(o / 1e6, 1), "Mo", flush=True)
def fond():
    t0 = time.time(); Z = np.load(f"{CACHE}/z1.npy"); D = np.load(f"{CACHE}/id1.npy"); K = [tuple(k) for k in json.load(open(f"{CACHE}/z1.json"))]; F = {int(k): v for k, v in json.load(open(f"{CACHE}/fonds.json")).items()}
    med, ech = np.zeros(256, np.float32), np.ones(256, np.float32)
    for k, v in F.items(): med[k], ech[k] = v["median"], v["echelle"]
    ech[254:] = 1.5; P = np.load(f"{CACHE}/part1.npy", mmap_mode="r"); part = np.array([0 if x is None else x for x in json.load(open(f"{CACHE}/part.json"))], np.float32)
    N, A, E = np.zeros(Z.shape, np.float16), np.zeros(Z.shape, np.float16), (D > 200) & (D < 250)
    for k in range(len(Z)):
        zk = Z[k] - med[D[k]]; q = D[k] >= 254      # sas d'écluse et bassins à part : autour de leur propre médian
        if q.any(): zk[q] = Z[k][q] - part[P[k][q]]
        N[k] = np.nan_to_num(np.clip(zk / ech[D[k]], -1, 1)); A[k] = np.isfinite(Z[k])
    D16 = {}
    for k, (i, j) in enumerate(K): q = (i // 16, j // 16); D16[q] = D16.get(q, False) or bool(((D[k] > 200) & (D[k] < 250)).any())
    del D
    for m in (1, 2, 4, 8, 16):
        if m > 1:   # réduire les altitudes (moyenne des mailles relevées), puis colorer
            K2 = sorted({(i // 2, j // 2) for i, j in K}); ou = {k: n for n, k in enumerate(K2)}; q = len(K2); z2, n2, a2, e2 = np.zeros((q, C, C), np.float32), np.zeros((q, C, C), np.float16), np.zeros((q, C, C), np.float16), np.zeros((q, C, C), bool); h = C // 2
            for k, (i, j) in enumerate(K):
                s = np.s_[ou[(i // 2, j // 2)], (j % 2) * h:(j % 2) * h + h, (i % 2) * h:(i % 2) * h + h]; a = A[k].astype(np.float32); r = lambda x: x.reshape(h, 2, h, 2).sum((1, 3)); w = r(a); g = np.maximum(w, 1e-6)
                a2[s] = w / 4; z2[s] = np.where(w > 0, r(np.nan_to_num(Z[k]) * a) / g, np.nan); n2[s] = r(np.nan_to_num(N[k]) * a) / g; e2[s] = r(E[k] * a) > 0
            z2[a2 == 0] = np.nan; Z, N, A, E, K = z2, n2, a2, e2, K2
        O = rang(K, C * m); K = [K[k] for k in O]; Z = Z[O]; N = N[O]; A = A[O]; E = E[O]; ou = {k: n for n, k in enumerate(K)}
        lac = next((k for k, (i, j) in enumerate(K) if D16[(i * m // 16, j * m // 16)]), len(K))
        def pave(k, Z=Z, N=N, A=A, E=E, K=K, ou=ou, m=m):
            i, j = K[k]; W = C + 4; z = np.full((W, W), np.nan, np.float32); n = np.zeros((W, W), np.float32); a = np.zeros((W, W), np.float32); e = np.zeros((W, W), bool)
            for b in (-1, 0, 1):
                for c in (-1, 0, 1):
                    q = ou.get((i + c, j + b))
                    if q is None: continue
                    t = {-1: np.s_[0:2], 0: np.s_[2:C + 2], 1: np.s_[C + 2:W]}; f = {-1: np.s_[C - 2:C], 0: np.s_[0:C], 1: np.s_[0:2]}
                    z[t[b], t[c]] = Z[q][f[b], f[c]]; n[t[b], t[c]] = N[q][f[b], f[c]]; a[t[b], t[c]] = A[q][f[b], f[c]]; e[t[b], t[c]] = E[q][f[b], f[c]]
            def pente(z, ax):   # différence centrée, d'un seul côté au bord de l'eau, nulle si la maille est seule
                p, q = np.roll(z, -1, ax) - z, z - np.roll(z, 1, ax); u = np.isfinite(p); w = np.isfinite(q); return (np.where(u, p, 0) + np.where(w, q, 0)) / np.maximum(u.astype(int) + w, 1)
            g = (pente(z, 1) + pente(z, 0)) / m; ombre = np.clip(1 + g * np.where(e, 1.5, .75), .66, 1.28)[..., None]
            c = np.clip(couleur(n) * ombre, 0, 255); al = np.minimum(1, a * (1 if m < 4 else 1.35)) * 255
            return (np.dstack([c, al]) + .5).astype(np.uint8)[1:-1, 1:-1]
        planches(NOM("f", m), K, pave, C + 2, N_FOND[m], 84, True); json.dump({"m": m, "c": C, "g": 1, "n": N_FOND[m], "lac": lac, "paves": [list(map(int, k)) for k in K]}, open(f"{CACHE}/idx_f{m}.json", "w")); print(round(time.time() - t0), "s", flush=True)
def photo(niv):
    for m in niv:
        f = f"{CACHE}/photo_{m}.json"
        if not os.path.isfile(f): continue
        d = json.load(open(f)); S = d["paves"]; st = np.load(f"{CACHE}/photo_{m}.npy", mmap_mode="r"); n = N_PHOTO.get(m, 1); O = rang(S, d["c"] * m) if d["c"] == 256 else np.array(sorted(range(len(S)), key=lambda k: (S[k][1] // n, S[k][0] // n, S[k][1], S[k][0]))); W = d["c"] + 2 * d["g"]
        planches(NOM("p", m), S, lambda k: st[O[k]][..., ::-1], W, n, 62 if m < 32 else 74, False); json.dump({"m": m, "c": d["c"], "g": d["g"], "n": n, "paves": [S[k] for k in O]}, open(f"{CACHE}/idx_p{m}.json", "w"))
def ecart(p): a = np.array(p, int).reshape(-1, 2); return np.diff(a, axis=0, prepend=[[0, 0]]).ravel().tolist()   # chaque pavé par rapport au précédent : index trois fois plus court
def index():
    """Un niveau absent du cache garde ses planches et son entrée dans site/carreaux.js."""
    f = f"{SITE}/carreaux.js"; vieux = {}
    if os.path.isfile(f):
        t = open(f).read(); q = json.loads(t[t.index("{"):t.rindex("}") + 1]); vieux = {(k, n["m"]): n for k in ("photo", "fond") for n in q[k]}
    r = {"x0": X0, "y0": Y0, "photo": [], "fond": []}
    for a, k, L in (("p", "photo", (256, 128, 64, 32, 16, 8, 4, 2, 1, .25)), ("f", "fond", (16, 8, 4, 2, 1))):
        for m in L:
            e = {.25: "025", .5: "05"}.get(m, m); f = f"{CACHE}/idx_{a}{e}.json"
            if os.path.isfile(f): d = json.load(open(f)); r[k].append(dict(nom=f"{a}{e}" if m < 1 else NOM(a, m), m=m, c=d["c"], g=d["g"], n=d["n"], **({"lac": d["lac"]} if "lac" in d else {}), p=[x for q in d["paves"] for x in q]))
            elif (k, m) in vieux: r[k].append(vieux[k, m])
    for n in r["photo"]:
        if n["m"] < 1 and not n.get("d"): n["p"] = ecart(n["p"]); n["d"] = 1
    f = f"{CACHE}/idx_r06.json"
    if os.path.isfile(f): d = json.load(open(f)); r["relief"] = dict(nom="r06", d=1, **{x: d[x] for x in ("m", "c", "g", "n", "lac", "ech", "somme")}, p=ecart(d["paves"]))
    F = {v["id"]: v["mailles"] for v in json.load(open(f"{CACHE}/fonds.json")).values()}   # largeur moyenne de l'eau relevée de chaque bief (m) : la page en tire le zoom qui convient
    r["larg"] = {b["id"]: round(F[b["id"]] / b["longueur_m"]) for v in RES["voies"] for b in v["biefs"] if b["id"] in F}
    if os.path.isfile(f"{CACHE}/serre.json"): r["serre"] = json.load(open(f"{CACHE}/serre.json"))   # échelle des couleurs de près, par bief (serre.py)
    open(f"{SITE}/carreaux.js", "w").write("window.CARREAUX=" + json.dumps(r, separators=(",", ":")) + ";\n")
    c = [f"{n['nom']}-{q}.webp" for n in r["photo"] + r["fond"] + [r["relief"]] * ("relief" in r) for q in range(-(-len(n["p"]) // 2 // n["n"] ** 2))]; la = [x for x in c if os.path.isfile(f"{SITE}/c/{x}")]
    print("index :", len(c), "images, dont", len(la), "ici :", round(sum(os.path.getsize(f"{SITE}/c/{x}") for x in la) / 1e6, 1), "Mo")
if __name__ == "__main__":
    q = sys.argv[1]
    if q == "fond": fond()
    if q == "photo": photo([int(x) for x in sys.argv[2:]] or (256, 128, 64, 32, 16, 8, 4, 2, 1))
    index()
