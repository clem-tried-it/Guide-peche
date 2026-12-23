"""À qui appartient chaque maille : id1.npy de la carte de Wallonie, corrigé aux écluses et aux barrages.
    python3 appartenance.py            -> carte/id1.npy (même rangement que l'original ; 0 = rien, 255 = sas d'écluse), carte/appartenance.json
    python3 appartenance.py isoler BIEF    nappes séparées et à un autre niveau que leur bief -> 254 (à relancer après le premier)
Deux règles, rien d'autre :
1. un sas (polygone « Ecluse » de la carte officielle de la pêche du SPW) n'est à aucun bief : son eau monte et descend ;
2. les sas retirés, une nappe d'un seul tenant est à un seul bief (celui qui en a le plus), ou aux biefs d'un même plan d'eau (« plan » de fonds.json), qui gardent leur limite."""
from sources import *
from scipy import ndimage as nd
import shutil
SAS = 255; H8 = np.ones((3, 3), int)
def main():
    D = np.load(CARTE + "/id1.npy"); Z = np.load(CARTE + "/z1.npy", mmap_mode="r"); K = [tuple(k) for k in json.load(open(CARTE + "/z1.json"))]; ou = {k: n for n, k in enumerate(K)}; avant = D.copy(); nom = {f["num"]: i for i, f in FONDS.items()}
    ecl = [f for f in tout("EAU/LEGIS_PECHE/MapServer/0") if f["attributes"]["DESC_INT"] == "Ecluse"]; n = 0
    for f in ecl:
        a = np.vstack(f["geometry"]["rings"]); 
        for i in range(int((a[:, 0].min() - X0) // C), int((a[:, 0].max() - X0) // C) + 1):
            for j in range(int((Y0 - a[:, 1].max()) // C), int((Y0 - a[:, 1].min()) // C) + 1):
                k = ou.get((i, j))
                if k is not None:
                    m = masque(f["geometry"]["rings"], (X0 + i * C, Y0 - j * C), C, C, 1., 1.); m = nd.binary_dilation(m) & (D[k] > 0) & (D[k] < 201); D[k][m] = SAS; n += int(m.sum())
    print("mailles de sas :", n, "dans", len(ecl), "écluses")
    # nappes d'un seul tenant, pavé par pavé, puis recollées (8 voisins)
    L = np.zeros(D.shape, np.int32); t = 0
    for k in range(len(K)):
        q, m = nd.label((D[k] > 0) & (D[k] < 201), H8); L[k] = np.where(q > 0, q + t, 0); t += m
    P = np.arange(t + 1)
    def chef(a):
        while P[a] != a: P[a] = P[P[a]]; a = P[a]
        return a
    def coller(u, v):
        m = (u > 0) & (v > 0)
        for a, b in set(zip(u[m].tolist(), v[m].tolist())): P[chef(a)] = chef(b)
    for k, (i, j) in enumerate(K):
        a = L[k]; d = ou.get((i + 1, j)); b = ou.get((i, j + 1)); e = ou.get((i + 1, j + 1)); g = ou.get((i - 1, j + 1))
        if d is not None: q = L[d][:, 0]; p = a[:, -1]; coller(p, q); coller(p[1:], q[:-1]); coller(p[:-1], q[1:])
        if b is not None: q = L[b][0]; p = a[-1]; coller(p, q); coller(p[1:], q[:-1]); coller(p[:-1], q[1:])
        if e is not None: coller(a[-1:, -1], L[e][:1, 0])
        if g is not None: coller(a[-1:, 0], L[g][:1, -1])
    R = np.array([chef(a) for a in range(t + 1)]); L = R[L]; v = D < 201; v &= D > 0
    cle = L[v].astype(np.int64) * 256 + D[v]; u, c = np.unique(cle, return_counts=True); G = {}
    for a, b in zip(u, c): G.setdefault(int(a // 256), {})[int(a % 256)] = int(b)
    plan = {f["num"]: {FONDS[q]["num"] for q in f.get("plan", [i])} for i, f in FONDS.items()}; T = {}; note = []
    for g, p in G.items():
        m = max(p, key=p.get); hors = {q: s for q, s in p.items() if q not in plan[m]}
        if not hors: continue
        if max(hors.values()) > .25 * sum(p.values()) and sum(p.values()) > 2000: note.append(dict(nappe_m2=sum(p.values()), parts={nom[q]: s for q, s in p.items()})); 
        for q in hors: T[g, q] = m
    if T:
        cles = np.array([a * 256 + b for a, b in T]); vals = np.array(list(T.values())); o = np.argsort(cles); cles, vals = cles[o], vals[o]; w = np.searchsorted(cles, cle).clip(0, len(cles) - 1); ok = cles[w] == cle; x = D[v]; x[ok] = vals[w][ok]; D[v] = x
    ch = {}; q = (avant != D) & (avant < 201) & (avant > 0); u, c = np.unique(avant[q].astype(int) * 256 + D[q], return_counts=True)
    for a, b in zip(u, c): ch[f"{nom[a // 256]} -> {'sas' if a % 256 == SAS else nom[a % 256]}"] = int(b)
    z = {}
    for i, f in FONDS.items():
        if f["num"] < 201: m = D == f["num"]; z[i] = [int(m.sum()), round(float(np.median(Z[m])), 3) if m.any() else None]
    np.save(ICI + "/carte/id1.npy", D); json.dump(dict(changements=ch, nappes_a_deux_biefs=note, mailles_et_median=z), open(ICI + "/carte/appartenance.json", "w"), ensure_ascii=False, indent=0)
    for n in ("z1.npy", "z1.json", "fonds.json"):
        if not os.path.exists(f"{ICI}/carte/{n}"): os.symlink(f"{CARTE}/{n}", f"{ICI}/carte/{n}")
def isoler(bief):
    """Une nappe séparée du bief, dont l'eau (lectures du laser) est à plus de 40 cm du niveau du bief, n'est pas à lui : 254."""
    from prepare import mailles, lectures, palier, parts
    D = np.load(ICI + "/carte/id1.npy"); K = [tuple(k) for k in json.load(open(CARTE + "/z1.json"))]; ou = {k: n for n, k in enumerate(K)}; J = json.load(open(ICI + "/carte/appartenance.json")); fait = []
    for p in parts(bief):
        o = mailles(p[0]); R = lectures(o); lab, k = nd.label(o.eau, H8); a = np.bincount(lab.ravel()); grand = 1 + int(a[1:].argmax()); q = lab[((o.ys[0] - R[:, 1]) / o.py).round().astype(int), ((R[:, 0] - o.xs[0]) / o.px).round().astype(int)]
        n = palier(R[q == grand, 3])[0]
        for j in range(1, k + 1):
            if j == grand or (q == j).sum() < 10: continue
            m = palier(R[q == j, 3])[0]
            if abs(m - n) < .4: continue
            l, c = np.nonzero(lab == j); u, v = np.floor(o.xs[c] - X0).astype(int), np.floor(Y0 - o.ys[l]).astype(int)
            for i in np.unique(u // C):
                for h in np.unique(v // C):
                    t = ou.get((int(i), int(h))); w = (u // C == i) & (v // C == h)
                    if t is not None and w.any(): b = D[t][v[w] % C, u[w] % C]; D[t][v[w] % C, u[w] % C] = np.where(b == o.num, 254, b)
            fait.append(dict(bief=bief, m2=round(float(a[j] * o.px * o.py)), niveau=round(m, 2), niveau_bief=round(n, 2), x=round(float(o.xs[c].mean())), y=round(float(o.ys[l].mean()))))
    J["nappes_isolees"] = J.get("nappes_isolees", []) + fait; json.dump(J, open(ICI + "/carte/appartenance.json", "w"), ensure_ascii=False, indent=0); np.save(ICI + "/carte/id1.npy", D); print(fait)
    for d in ("parts", "niveaux"):                  # seuls les fichiers de ce bief sont à refaire
        for f in os.listdir(f"{CACHE}/{d}"):
            if f.startswith(bief): os.remove(f"{CACHE}/{d}/{f}")
            else: os.utime(f"{CACHE}/{d}/{f}")
if __name__ == "__main__":
    if sys.argv[1:2] == ["isoler"]: isoler(sys.argv[2])
    else: main()
