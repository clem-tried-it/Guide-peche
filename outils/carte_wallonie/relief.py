"""Relevé du SPW (50 cm) -> altitudes à 1 m, bief ou lac de chaque maille, fond médian de chacun.
Usage : python3 outils/relief.py lire     fenêtres du relevé -> cache/z1.npy, cache/id1.npy, cache/z1.json, cache/fonds.json
Rien n'est lissé ni complété : une maille de 1 m est la moyenne des mailles de 50 cm dont le centre tombe dedans."""
import json, sys, time
import cv2, numpy as np
from base import *
from scipy import ndimage as nd
from scipy.spatial import cKDTree
from commun import Releve
C = 128
# 0 = pas d'eau relevée ; 1.. = biefs ; LAC0.. = lacs
BIEFS = [(v["id"], b) for v in RES["voies"] for b in v["biefs"]]; LAC0 = 201; LACS = barrages(); LOIN = 600
def reperes():
    """Un point tous les 4 m sur les vrais axes du SPW, avec le numéro de son bief (les bouts sans bief prennent le plus proche)."""
    P, I, k = [], [], 0
    for v in RES["voies"]:
        a = AXES[v["id"]]; B = v["biefs"]; q = np.arange(a.debut, a.fin, 4.) if v["id"] != "ourthe" else np.arange(B[0]["pk0"], a.fin, 4.); e = np.searchsorted([b["pk1"] for b in B], q).clip(0, len(B) - 1)
        P.append(a.a(q)); I.append(k + 1 + e); k += len(B)
    # à une embouchure, le lit de la voie la plus large lui appartient : l'axe de l'affluent s'arrête à une largeur du sien
    try: F = {v["id"]: v["mailles"] for v in json.load(open(f"{CACHE}/fonds.json")).values()}
    except OSError: F = {}
    larg = np.array([F.get(b["id"], 0) / max(1, b["longueur_m"]) for _, b in BIEFS]); n = len(P); T = [cKDTree(p) for p in P]; W_ = [larg[i - 1] for i in I]; garde = [np.ones(len(p), bool) for p in P]
    for i in range(n):
        for j in range(n):
            if i == j: continue
            for bout in (0, -1):
                d, q = T[j].query(P[i][bout]); w = W_[j][q]
                if d > w or w <= 1.15 * W_[i][bout]: continue
                m = int(1.5 * w / 4); s = np.s_[:m] if bout == 0 else np.s_[-m:]
                g = garde[i].copy(); g[s] &= T[j].query(P[i][s])[0] > w
                for b in np.unique(I[i]):   # un bief court garde son axe
                    if g[I[i] == b].mean() < .6: g[I[i] == b] = garde[i][I[i] == b]
                garde[i] = g
    print("points d'axe retirés aux embouchures :", {RES["voies"][i]["id"]: int((~g).sum()) for i, g in enumerate(garde) if not g.all()})
    P = [p[g] for p, g in zip(P, garde)]; I = [i[g] for i, g in zip(I, garde)]
    return np.vstack(P), np.concatenate(I)
def lire():
    t0 = time.time(); r = Releve(); P, I = reperes(); arbre = cKDTree(P); W = 1024
    Q = np.vstack([P[::15]] + [pas(q, 60) for _, R in LACS for q in R]); S = set()
    for ox in (-650, 0, 650):
        for oy in (-650, 0, 650): S |= set(map(tuple, np.floor(np.c_[Q[:, 0] + ox - X0, Y0 - Q[:, 1] - oy] / W).astype(int)))
    S = sorted(S); print(len(S), "fenêtres", flush=True); Z, D, K = [], [], []; loin = {}
    for n, (i, j) in enumerate(S):
        x0, y1 = X0 + i * W, Y0 - j * W; c0, l0 = r.maille(x0 + .01, y1 - .01); c1, l1 = r.maille(x0 + W - .01, y1 - W + .01)
        a = r.lire(int(c0), int(l0), int(c1 - c0 + 1), int(l1 - l0 + 1)); l, c = np.nonzero(np.isfinite(a))
        if not len(l): continue
        x, y = r.centre(c + int(c0), l + int(l0)); u, v = np.floor(x - x0).astype(int), np.floor(y1 - y).astype(int); ok = (u >= 0) & (u < W) & (v >= 0) & (v < W); f = v[ok] * W + u[ok]
        nb = np.bincount(f, minlength=W * W); z = np.bincount(f, a[l, c][ok].astype(np.float64), minlength=W * W); m = nb > 0
        z = np.where(m, z / np.maximum(nb, 1), np.nan).astype(np.float32).reshape(W, W); m = m.reshape(W, W); vv, uu = np.nonzero(m); ident = np.zeros((W, W), np.uint8)
        d, k = arbre.query(np.c_[x0 + uu + .5, y1 - vv - .5], distance_upper_bound=LOIN); q = np.where(np.isfinite(d), I[np.minimum(k, len(I) - 1)], 0); ident[vv, uu] = q
        for e, (nom, R) in enumerate(LACS):
            M = np.zeros((W, W), np.uint8); G = [np.c_[(np.array(p)[:, 0] - x0), (y1 - np.array(p)[:, 1])] for p in R]
            if any(g[:, 0].max() > -30 and g[:, 0].min() < W + 30 and g[:, 1].max() > -30 and g[:, 1].min() < W + 30 for g in G):
                cv2.fillPoly(M, [np.round(g).astype(np.int32).reshape(-1, 1, 2) for g in G], 1); M = cv2.dilate(M, np.ones((41, 41), np.uint8)); ident[(M > 0) & m & ((ident == 0) | (ident >= LAC0))] = LAC0 + e; M = cv2.dilate(M, np.ones((201, 201), np.uint8)); ident[(M > 0) & m & (ident == 0)] = LAC0 + e
        h = m & (ident == 0)
        if h.any(): loin[f"{x0 + 512:.0f},{y1 - 512:.0f}"] = int(h.sum()); z[h] = np.nan; m &= ~h
        for b in range(8):
            for e in range(8):
                s = np.s_[b * C:b * C + C, e * C:e * C + C]
                if m[s].any(): Z.append(z[s].copy()); D.append(ident[s].copy()); K.append((i * 8 + e, j * 8 + b))
        if n % 200 == 0: print(n, len(K), round(time.time() - t0), "s", flush=True)
    Z, D = np.stack(Z), np.stack(D); print("pavés", len(K), "mailles", int(np.isfinite(Z).sum()), "| hors voies et lacs :", loin)
    # près d'un ouvrage : une nappe d'un seul tenant appartient au bief qui en a presque toute la surface
    ou = {k: n for n, k in enumerate(K)}; change = 0
    for v in RES["voies"]:
        for b in v["biefs"][:-1]:
            for o in (b.get("ouvrage_aval") or {}).get("ouvrages", []):
                ci, cj = int((o["x"] - X0) // C), int((Y0 - o["y"]) // C); R = 3; n = 2 * R + 1; zz = np.full((n * C, n * C), np.nan, np.float32); dd = np.zeros((n * C, n * C), np.uint8)
                for a in range(n):
                    for e in range(n):
                        k = ou.get((ci - R + e, cj - R + a))
                        if k is not None: zz[a * C:a * C + C, e * C:e * C + C] = Z[k]; dd[a * C:a * C + C, e * C:e * C + C] = D[k]
                lab, nl = nd.label(np.isfinite(zz), np.ones((3, 3)))
                for q, s in enumerate(nd.find_objects(lab), 1):
                    g = lab[s] == q; cpt = np.bincount(dd[s][g], minlength=256); t = cpt.argmax(); w = g & (dd[s] != t)
                    if cpt[t] >= .85 * cpt.sum() and w.any() and t: change += int(w.sum()); dd[s][w] = t
                for a in range(n):
                    for e in range(n):
                        k = ou.get((ci - R + e, cj - R + a))
                        if k is not None: D[k] = dd[a * C:a * C + C, e * C:e * C + C]
    print("mailles rendues à leur nappe près des ouvrages :", change)
    F = {}
    for t in np.unique(D):
        if not t: continue
        z = Z[(D == t) & np.isfinite(Z)]; med = float(np.median(z)); q = np.percentile(z, [0, 2, 98, 100]); e = 1.5 if t < LAC0 else float(np.ceil(np.percentile(np.abs(z - med), 96)))
        nom = BIEFS[t - 1][1]["id"] if t < LAC0 else LACS[t - LAC0][0]; F[int(t)] = dict(id=nom, median=round(med, 3), echelle=e, mailles=int(len(z)), bas=round(float(q[0]), 2), p2=round(float(q[1]), 2), p98=round(float(q[2]), 2), haut=round(float(q[3]), 2))
    np.save(f"{CACHE}/z1.npy", Z); np.save(f"{CACHE}/id1.npy", D); json.dump([list(map(int, k)) for k in K], open(f"{CACHE}/z1.json", "w")); json.dump(F, open(f"{CACHE}/fonds.json", "w"), ensure_ascii=False, indent=0); print("fait", round(time.time() - t0), "s")
def plans():
    """Deux biefs qui se touchent sans écluse ni barrage entre eux forment un seul plan d'eau : même fond médian, sinon la couleur invente une marche à l'embouchure.
    Relançable : repart toujours du fond médian propre à chaque bief (cache/fonds-propres.json)."""
    Z = np.load(f"{CACHE}/z1.npy"); D = np.load(f"{CACHE}/id1.npy"); K = [tuple(k) for k in json.load(open(f"{CACHE}/z1.json"))]; ou = {k: n for n, k in enumerate(K)}; m = np.isfinite(Z)
    F = json.load(open(f"{CACHE}/fonds.json")); F = {k: {a: b for a, b in v.items() if a not in ("plan", "median_propre")} | {"median": v.get("median_propre", v["median"])} for k, v in F.items()}
    contacts = {}
    def note(a, b, ma, mb, x, y):
        w = ma & mb & (a != b) & (a > 0) & (b > 0)
        for i, j, u, v in zip(a[w], b[w], x[w], y[w]): contacts.setdefault((min(i, j), max(i, j)), []).append((u, v))
    vv, uu = np.mgrid[0:C, 0:C]
    for n, (ci, cj) in enumerate(K):
        x, y = X0 + ci * C + uu + .5, Y0 - cj * C - vv - .5; d, g = D[n], m[n]
        note(d[:, :-1], d[:, 1:], g[:, :-1], g[:, 1:], x[:, 1:], y[:, 1:]); note(d[:-1], d[1:], g[:-1], g[1:], x[1:], y[1:])
        k = ou.get((ci + 1, cj)); q = ou.get((ci, cj + 1))
        if k is not None: note(d[:, -1], D[k][:, 0], g[:, -1], m[k][:, 0], x[:, -1], y[:, -1])
        if q is not None: note(d[-1], D[q][0], g[-1], m[q][0], x[-1], y[-1])
    O = np.array([[o["x"], o["y"]] for v in RES["voies"] for b in v["biefs"] for c in ("ouvrage_amont", "ouvrage_aval") for o in (b.get(c) or {}).get("ouvrages", []) if o["genre"] in ("ecluse", "barrage")]); T = cKDTree(O)
    pere = {}
    def chef(i):
        while pere.get(i, i) != i: i = pere[i]
        return i
    for (i, j), pts in sorted(contacts.items()):
        if j >= LAC0 or len(pts) < 8: continue
        pts = np.array(pts); d = T.query(pts)[0].min(); meme = BIEFS[i - 1][0] == BIEFS[j - 1][0]; uni = d > 60 and not meme and abs(F[str(j)]["median"] - F[str(i)]["median"]) < 2   # au-delà, la couleur serait saturée partout dans la plus petite des deux (ou une digue les sépare)
        print(f'{F[str(i)]["id"]:26s} {F[str(j)]["id"]:26s} contact {len(pts):4d} m  ouvrage à {d:5.0f} m  écart des médians {F[str(j)]["median"] - F[str(i)]["median"]:+.2f}', "-> un seul plan d'eau" if uni else "")
        if uni: pere[chef(j)] = chef(i)
    G = {}
    for i in {k for c in pere.items() for k in c}: G.setdefault(chef(i), []).append(int(i))
    for c, L in G.items():
        L.sort(); med = round(float(np.median(Z[np.isin(D, L) & m])), 3); print(med, [F[str(i)]["id"] for i in L])
        for i in L: F[str(i)].update(median_propre=F[str(i)]["median"], median=med, plan=[F[str(k)]["id"] for k in L])
    json.dump(F, open(f"{CACHE}/fonds.json", "w"), ensure_ascii=False, indent=0)
if __name__ == "__main__": {"lire": lire, "plans": plans}[sys.argv[1]]()
