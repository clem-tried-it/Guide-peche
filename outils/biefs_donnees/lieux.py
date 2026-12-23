"""Lieux remarquables du fond pour la visite d'une part : tout est mesuré sur le relevé, rien sur le poisson.
Ordre : fosses, partie la plus creuse, marches et bords du chenal, hauts-fonds ; puis, s'il en manque pour arriver à 4, endroits les plus large, étroit, haut du milieu."""
from prepare import *
MINI, MAXI, ECART = 4, 8, 60.
def f1(v): return ("%.1f" % v)
def fr_(t): import re; return re.sub(r"(\d) (m\b)", "\\1\u00a0\\2", re.sub(r"(\d)\.(\d)", r"\1,\2", t))
def en_(t): import re; return re.sub(r"(\d) (m\b)", "\\1\u00a0\\2", t)
def m0(v): return str(int(round(v / 10.) * 10)) if v >= 20 else str(int(round(v)))
class Fond:
    def __init__(self, o, eau, median):
        self.o, self.eau, self.median, self.u = o, eau, median, eau - median; K = self.K = o.eau; self.p = np.where(K, eau - o.z, 0).astype(np.float32)
        def moy(n): a = cv2.blur(self.p, (n, n), borderType=cv2.BORDER_CONSTANT); c = cv2.blur(K.astype(np.float32), (n, n), borderType=cv2.BORDER_CONSTANT); return np.where(K, a / np.maximum(c, 1e-6), np.nan)
        self.L = moy(7); self.T = np.where(cv2.erode(K.astype(np.uint8), np.ones((3, 3), np.uint8), borderType=cv2.BORDER_CONSTANT, borderValue=0) > 0, moy(3), np.nan)
        T = terre(o); self.rive = (cv2.distanceTransform((~T).astype(np.uint8), cv2.DIST_L2, 5) * o.px); self.coupe = cv2.distanceTransform((~o.autre).astype(np.uint8), cv2.DIST_L2, 5) * o.px if o.autre.any() else np.full(K.shape, 1e6, np.float32)
        # pied de la berge : là où la profondeur médiane, à distance égale de la rive, atteint 85 % de celle du milieu
        jj, ii = np.nonzero(K); d = self.rive[jj, ii]; p = self.p[jj, ii]; D = np.arange(0, max(3., np.percentile(d, 90)), 1.); prof = np.array([np.median(p[(d >= a) & (d < a + 1)]) if ((d >= a) & (d < a + 1)).sum() > 20 else np.nan for a in D]); self.demi = float(np.percentile(d, 95))
        self.pied = float(D[np.nonzero(prof >= .85 * np.nanmax(prof))[0][0]]) + .5; self.pied = min(max(self.pied, 2.5), .6 * self.demi); self.dedans = K & (self.rive >= self.pied) & (self.coupe > 10)
        # profondeur du milieu, tous les 5 m d'axe, puis médiane glissante sur 150 m
        s = o.s[self.dedans]; b = ((s - o.pk0) // 5).astype(int); n = int((o.pk1 - o.pk0) // 5) + 1; q = self.p[self.dedans]; k = np.argsort(b, kind="stable"); c = np.searchsorted(b[k], np.arange(n + 1)); q = q[k]
        m = np.array([np.median(q[c[a]:c[a + 1]]) if c[a + 1] - c[a] > 15 else np.nan for a in range(n)]); self.milieu = m
        R = 15; g = np.array([np.nanmedian(m[max(0, a - R):a + R + 1]) if np.isfinite(m[max(0, a - R):a + R + 1]).sum() > 3 else np.nan for a in range(n)]); g[~np.isfinite(g)] = np.nanmedian(m); self.glis = g
        self.cl = np.full(K.shape, np.nan, np.float32); jj, ii = np.nonzero(K); self.cl[jj, ii] = g[np.clip(((o.s[jj, ii] - o.pk0) // 5).astype(int), 0, n - 1)]
        # profondeur attendue à cette distance de la rive (médiane de la part) : une berge n'est pas un haut-fond
        d = self.rive[jj, ii]; p = self.p[jj, ii]; b = (d * 2).astype(int); k = np.argsort(b, kind="stable"); c = np.searchsorted(b[k], np.arange(b.max() + 2)); q = p[k]; pr = np.array([np.median(q[c[a]:c[a + 1]]) if c[a + 1] - c[a] > 30 else np.nan for a in range(b.max() + 1)]); ok = np.isfinite(pr); pr = np.interp(np.arange(len(pr)), np.nonzero(ok)[0], pr[ok])
        self.att = np.full(K.shape, np.nan, np.float32); self.att[jj, ii] = np.minimum(pr[b], self.cl[jj, ii])
    def zone_de(self, q):
        """Même chose sur la seule fenêtre de la tache (rapide)."""
        a, b = nd.find_objects(q.astype(np.uint8))[0]; r = np.pad(q[a, b], 8); r = nd.binary_opening(nd.binary_closing(r, iterations=3), iterations=1); r = r if r.any() else np.pad(q[a, b], 8)
        return contour(r, 1, self.o.xs[0] + (b.start - 8) * self.o.px, self.o.ys[0] - (a.start - 8) * self.o.py, self.o.px, self.o.py, 2.)
    def aire(self, q): return float(q.sum()) * self.o.px * self.o.py
    def autour(self, q, seuil_bas, r0=3., r1=12.):
        """Profondeur médiane du milieu, entre 3 et 12 m de la tache."""
        a, b = nd.find_objects(q.astype(np.uint8))[0]; m = int(r1 / self.o.px) + 2; s = np.s_[max(0, a.start - m):a.stop + m, max(0, b.start - m):b.stop + m]; d = cv2.distanceTransform((~q[s]).astype(np.uint8), cv2.DIST_L2, 5) * self.o.px; w = self.dedans[s] & (d >= r0) & (d <= r1); return float(np.median(self.p[s][w])) if w.sum() > 40 else None
def taches(q, mini_m2, F):
    lab, n = nd.label(q); a = np.bincount(lab.ravel(), minlength=n + 1) * F.o.px * F.o.py; o = nd.find_objects(lab); return [(k, o[k - 1], float(a[k]), lab) for k in range(1, n + 1) if a[k] >= mini_m2]
def bandes(F):
    """Marches et bords : là où le fond, moyenné sur 3,5 m, plonge d'au moins 8 cm par mètre, hors des berges."""
    o = F.o; L = np.where(F.K, F.L, 0).astype(np.float32); w = F.K.astype(np.float32); k = (7, 7); L = cv2.blur(L, k) / np.maximum(cv2.blur(w, k), 1e-6); gx = cv2.Sobel(L, cv2.CV_32F, 1, 0, ksize=3) / (8 * o.px); gz = cv2.Sobel(L, cv2.CV_32F, 0, 1, ksize=3) / (8 * o.py); G = np.hypot(gx, gz); G[~(F.dedans & (F.rive >= F.pied + 1))] = 0; S = []
    for k, t, a, lab in taches(G >= .08, 25, F):
        q = lab[t] == k; g = np.where(q, G[t], 0); m = int(g.argmax()); j, i = m // q.shape[1] + t[0].start, m % q.shape[1] + t[1].start; ys, xs = np.nonzero(q); ys, xs = ys + t[0].start, xs + t[1].start; pr = (np.hypot((xs - i) * o.px, (ys - j) * o.py) < 15); ux, uy = float(gx[ys[pr], xs[pr]].sum()), float(gz[ys[pr], xs[pr]].sum()); n = math.hypot(ux, uy)
        if n == 0: continue
        ux, uy = ux / n, uy / n
        # profil dans le sens de la pente : médiane sur 6 m de large, 20 m de part et d'autre, dans l'eau seulement
        d = np.arange(-20, 20.01, .5); e = np.arange(-3, 3.01, .5); X = i + (d[:, None] * ux - e[None] * uy) / o.px; Y = j + (d[:, None] * uy + e[None] * ux) / o.py; xi, yi = np.round(X).astype(int), np.round(Y).astype(int); ok = (xi >= 0) & (yi >= 0) & (xi < F.K.shape[1]) & (yi < F.K.shape[0]); v = np.full(X.shape, np.nan); v[ok] = np.where(F.dedans, F.p, np.nan)[yi[ok], xi[ok]]
        with np.errstate(all="ignore"):
            import warnings; warnings.simplefilter("ignore"); r = np.nanmedian(np.where(np.isfinite(v).sum(1)[:, None] >= 5, v, np.nan), 1)
        c = len(d) // 2; h = c
        while h > 0 and np.isfinite(r[h - 1]): h -= 1
        b = c
        while b < len(d) - 1 and np.isfinite(r[b + 1]): b += 1
        if c - h < 6 or b - c < 6: continue
        # pied et tête de la pente : on s'éloigne tant que le fond continue de descendre (de monter) d'au moins 4 cm par mètre
        u, l = c, c
        while u + 4 <= b and r[u + 4] - r[u] >= .08: u += 1
        while l - 4 >= h and r[l] - r[l - 4] >= .08: l -= 1
        A, B = r[max(h, l - 6):l + 1], r[u:min(b, u + 6) + 1]
        if len(A) < 3 or len(B) < 3: continue
        A, B = float(np.median(A)), float(np.median(B))
        if B - A < .3: continue
        s = o.s[j, i]; ax = o.V.axe.a(np.array([s - 10, s + 10])); ax = ax[1] - ax[0]; cs = abs(ux * ax[0] - uy * ax[1]) / (math.hypot(*ax) + 1e-9); z = np.zeros_like(F.K); w = np.hypot((xs - i) * o.px, (ys - j) * o.py) < 45; z[ys[w], xs[w]] = True; lab2, _ = nd.label(z[t]); z2 = np.zeros_like(z); z2[t] = lab2 == lab2[j - t[0].start, i - t[1].start]
        S.append(dict(type="marche" if cs > .7 else "bord", j=j, i=i, A=A, B=B, sur=max(1., (u - l) * .5), q=z2, aire=F.aire(z2), score=(B - A) * math.sqrt(min(F.aire(z2), 600)) * (1.3 if cs > .7 else 1.)))
    return S
ROND = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
def bosses(F, signe, seuil=.3):
    """Hauts-fonds (signe -1) et creux (+1) : 30 cm au moins de différence avec ce qu'on a d'ordinaire à cette distance de la rive (et avec le milieu de la voie) ; 3,5 m de large au moins."""
    S = []; e = (F.att - F.L) if signe < 0 else (F.L - F.cl); e = np.where(F.dedans, e, -9); base = cv2.morphologyEx((e >= seuil).astype(np.uint8), cv2.MORPH_OPEN, ROND) > 0
    for k, t, a, lab in taches(base, 25, F):
        q = np.zeros_like(F.K); q[t] = lab[t] == k; v = np.where(q[t], e[t], -9); m = int(v.argmax()); j, i = m // v.shape[1] + t[0].start, m % v.shape[1] + t[1].start; h = float(v.max())
        if a > 2500 or a > .12 * F.aire(F.K):  # une grande nappe : on ne montre que sa partie la plus marquée
            for f in (.5, .65, .8):
                z = np.zeros_like(F.K); l2, _ = nd.label((e[t] >= max(seuil, f * h)) & (lab[t] == k)); z[t] = l2 == l2[j - t[0].start, i - t[1].start]
                if F.aire(z) >= 25: q = z
                if F.aire(z) <= 2500: break
        c = F.autour(q, 0)
        if c is None: continue
        w = np.where(q, F.T, np.nan); m = int(np.nanargmin(w) if signe < 0 else np.nanargmax(w)) if np.isfinite(w).any() else None
        if m is None: continue
        j, i = m // q.shape[1], m % q.shape[1]; T = float(np.nanmedian(w)) if signe < 0 else float(w[j, i])
        if signe < 0:      # le point montré est le cœur du haut-fond, pas son bord côté rive
            r = cv2.distanceTransform(np.pad(q[t], 1).astype(np.uint8), cv2.DIST_L2, 5)[1:-1, 1:-1]; m = int(r.argmax()); j, i = m // r.shape[1] + t[0].start, m % r.shape[1] + t[1].start
        if signe * (T - c) < seuil: continue
        S.append(dict(type="creux" if signe > 0 else "haut-fond", j=j, i=i, A=T, B=c, q=q, aire=F.aire(q), score=signe * (T - c) * math.sqrt(min(F.aire(q), 600))))
    return S
def chercher(o, eau, median, F_, reperes, nom_du_bief):
    F = Fond(o, eau, median); u = F.u; pris = []; L = []; loin = min(ECART, (o.pk1 - o.pk0) / 9)
    def libre(j, i): return all(math.hypot((j - b) * o.py, (i - a) * o.px) >= loin for b, a in pris)
    def ajouter(cle, typ, nf, ne, df, de, j, i, zone, aire, fosse=None, **mes):
        pris.append((j, i)); L.append(dict(cle=cle, type=typ, nom=dict(fr=nf, en=ne), ou=ou(reperes, float(o.s[j, i]), o, (float(o.xs[i]), float(o.ys[j]))), dit=dict(fr=fr_(df), en=en_(de)), x=round(float(o.xs[i]), 1), y=round(float(o.ys[j]), 1), pk=round(float(o.s[j, i])), zone=zone, surface_m2=round(aire), fosse=fosse, mesures={k: (round(v, 2) if isinstance(v, float) else v) for k, v in mes.items()}))
    maille = lambda x, y: (int(round((o.ys[0] - y) / o.py)), int(round((x - o.xs[0]) / o.px)))
    # 1. fosses : les plus profondes sous le médian, cinq au plus, à distance les unes des autres
    for f in F_:
        j, i = maille(f["x"], f["y"])
        if sum(l["type"] == "fosse" for l in L) >= 5 or not libre(j, i) or (f["surface_m2"] < 100 and len(L) >= 3): continue
        n = sum(l["type"] == "fosse" for l in L); lg = f["etendue_m"]; sil = lg >= 150 and f["surface_m2"] / lg < 15; pr_ = np.hypot(*np.meshgrid((np.arange(F.K.shape[1]) - i) * o.px, (np.arange(F.K.shape[0]) - j) * o.py)) < 45 if lg > 90 else None
        zone = f["contour"] if pr_ is None else F.zone_de(pr_ & o.eau & (F.L >= u + max(.5, .2 * u)))
        if pr_ is not None and not sil and f["surface_m2"] > 2500:     # grande fosse : on montre son cœur, le long d'une ligne de niveau
            for t in (.4, .55, .7, .8, .9):
                lab, _ = nd.label(o.eau & (F.L >= u + max(.5, .2 * u) + t * (float(F.L[j, i]) - u - max(.5, .2 * u))))
                if not lab[j, i]: break
                q_ = lab == lab[j, i]
                if F.aire(q_) >= 40: zone = F.zone_de(q_)
                if F.aire(q_) <= 2500: break
        fin = (f", dans un sillon de {m0(lg)} m de long", f", in a trench {m0(lg)} m long") if sil else (f", dans une zone creuse de {f['surface_m2'] / 1e4:.1f} ha", f", in a deep area of {f['surface_m2'] / 1e4:.1f} ha") if f["surface_m2"] >= 1e4 else (f", sur {m0(f['surface_m2'])} m²", f", over {m0(f['surface_m2'])} m²")
        ajouter(f"fosse-{f['n']}", "fosse", ("La fosse la plus creuse" if n == 0 else "Une fosse") if f["fermee"] else ("Le creux le plus profond" if n == 0 else "Un creux ouvert"), ("The deepest pit" if n == 0 else "A pit") if f["fermee"] else ("The deepest hollow" if n == 0 else "An open hollow"), f"{f1(f['profondeur'])} m de fond, {f1(f['sous_median'])} m sous le fond médian{fin[0]}", f"{f1(f['profondeur'])} m deep, {f1(f['sous_median'])} m below the median bed{fin[1]}", j, i, zone, f["surface_m2"], fosse=f["n"], profondeur=f["profondeur"], sous_median=f["sous_median"], etendue_m=lg)
    if len(L) == 1: L[0]["nom"] = dict(fr="La seule fosse", en="The only pit") if len(F_) == 1 and F_[0]["fermee"] else L[0]["nom"]
    # 2. la partie la plus creuse, si aucune fosse ne la montre déjà
    if not L:
        w = np.where(F.dedans, F.T, np.nan); k = int(np.nanargmax(w)); j, i = k // w.shape[1], k % w.shape[1]; T = float(w[j, i]); c = float(F.cl[j, i]); q = None
        for s in (max(u + .5, c + .3), c + .5 * (T - c), T - .15):
            if T <= s: continue
            lab, _ = nd.label(F.K & (F.L >= s)); z = lab == lab[j, i] if lab[j, i] else None
            if z is not None and 20 <= F.aire(z) <= 4000: q = z; break
        if q is None: q = np.zeros_like(F.K); cv2.circle(M_ := q.astype(np.uint8), (i, j), int(4 / o.px), 1, -1); q = (M_ > 0) & F.K
        sous = T - u; en_plus = f", {f1(sous)} m sous le fond médian" if sous >= .15 else ""; ep = f", {f1(sous)} m below the median bed" if sous >= .15 else ""
        ajouter("profond", "creux", "La partie la plus creuse", "The deepest part", f"jusqu'à {f1(T)} m de fond{en_plus}", f"up to {f1(T)} m deep{ep}", j, i, F.zone_de(q), F.aire(q), profondeur=T, sous_median=sous, autour=F.autour(q, 0) or c)
    # 3. marches et bords, hauts-fonds : les plus marqués, en alternant les genres
    B = bandes(F); H = bosses(F, -1); C_ = bosses(F, 1)
    if len(L) + len([1 for G in (B, H, C_) for _ in G]) < MINI: H = H + [h for h in bosses(F, -1, .2) if not any(abs(h["j"] - g["j"]) + abs(h["i"] - g["i"]) < 40 for g in H)]; C_ = C_ + [h for h in bosses(F, 1, .2) if not any(abs(h["j"] - g["j"]) + abs(h["i"] - g["i"]) < 40 for g in C_)]
    rang = {t: sorted([s for s in G if s["type"] == t], key=lambda s: -s["score"]) for t, G in (("marche", B), ("bord", B), ("haut-fond", H), ("creux", C_))}; quota = {"marche": 2, "bord": 2, "haut-fond": 2, "creux": 1}
    while len(L) < MAXI:
        neuf = False
        for t in ("bord", "marche", "haut-fond", "creux"):
            if len(L) >= MAXI or sum(l["type"] == t for l in L) - (t == "creux" and any(l["cle"] == "profond" for l in L)) >= quota[t]: continue
            c = next((s for s in rang[t] if libre(s["j"], s["i"])), None)
            if c is None: continue
            rang[t].remove(c); neuf = True; n = 1 + sum(l["type"] == t for l in L); z = F.zone_de(c["q"]); A, B_ = c["A"], c["B"]
            if t == "bord": ajouter(f"bord-{n}", t, "Le bord du chenal" if n == 1 else "Un autre bord du chenal", "The edge of the channel" if n == 1 else "Another edge of the channel", f"le fond passe de {f1(A)} m à {f1(B_)} m de profondeur en {round(c['sur'])} m environ", f"the bed drops from {f1(A)} m to {f1(B_)} m deep in about {round(c['sur'])} m", c["j"], c["i"], z, c["aire"], haut=A, bas=B_, sur_m=float(c["sur"]))
            elif t == "marche": ajouter(f"marche-{n}", t, "La marche la plus nette" if n == 1 else "Une autre marche", "The sharpest step" if n == 1 else "Another step", f"de {f1(A)} m à {f1(B_)} m de profondeur en {round(c['sur'])} m environ", f"from {f1(A)} m to {f1(B_)} m deep in about {round(c['sur'])} m", c["j"], c["i"], z, c["aire"], haut=A, bas=B_, sur_m=float(c["sur"]))
            elif t == "haut-fond": ajouter(f"haut-fond-{n}", t, "Le haut-fond le plus marqué" if n == 1 else "Un autre haut-fond", "The shallowest patch" if n == 1 else "Another shallow patch", f"{f1(A)} m de profondeur, à côté de {f1(B_)} m", f"{f1(A)} m deep, next to {f1(B_)} m", c["j"], c["i"], z, c["aire"], haut=A, autour=B_)
            else: ajouter(f"creux-{n}", t, "Un creux", "A deeper patch", f"{f1(A)} m de profondeur, à côté de {f1(B_)} m", f"{f1(A)} m deep, next to {f1(B_)} m", c["j"], c["i"], z, c["aire"], profondeur=A, autour=B_)
        if not neuf: break
    # 4. s'il en manque : le milieu le plus haut, la plus grande et la plus petite largeur
    if len(L) < MINI:
        n = len(F.milieu); jj, ii = np.nonzero(o.eau); b = ((o.s[jj, ii] - o.pk0) // 5).astype(int); larg = np.bincount(np.clip(b, 0, n - 1), minlength=n) * o.px * o.py / 5; bon = np.isfinite(F.milieu); bon[:2] = bon[-3:] = False; med = float(np.nanmedian(F.milieu)); lm = float(np.median(larg[bon]))
        def tranche(k): return o.eau & (o.s >= o.pk0 + 5 * k - 5) & (o.s < o.pk0 + 5 * k + 10)
        g = lambda v: np.array([np.nanmedian(v[max(0, k - 1):k + 2]) for k in range(n)]); mi, la = g(np.where(bon, F.milieu, np.nan)), g(np.where(bon, larg, np.nan)); import itertools
        def essai(ordre, typ, faire):
            for k in ordre:
                q = tranche(k)
                if not q.any(): continue
                j, i = np.nonzero(q & F.dedans) if (q & F.dedans).any() else np.nonzero(q); c = np.argmin((j - j.mean()) ** 2 + (i - i.mean()) ** 2); j, i = int(j[c]), int(i[c])
                if libre(j, i): faire(int(k), j, i, q); return
        ok = np.nonzero(np.isfinite(mi) & np.isfinite(la) & bon)[0]
        def seuil_(k, j, i, q): f1(mi[k]) != f1(med) and ajouter("seuil", "seuil", "Le milieu le moins profond", "The shallowest middle", f"{f1(mi[k])} m au milieu, contre {f1(med)} m en médiane sur la longueur", f"{f1(mi[k])} m in the middle, against a median of {f1(med)} m along the reach", j, i, F.zone_de(q & F.dedans if (q & F.dedans).any() else q), F.aire(q), milieu=float(mi[k]), median_milieu=med)
        def large_(k, j, i, q): ajouter("large", "large", "L'endroit le plus large", "The widest spot", f"{round(la[k])} m d'une rive à l'autre, contre {round(lm)} m en médiane, et {f1(mi[k])} m de profondeur au milieu", f"{round(la[k])} m from bank to bank, against a median of {round(lm)} m, and {f1(mi[k])} m deep in the middle", j, i, F.zone_de(q), F.aire(q), largeur_m=float(la[k]), mediane_m=lm, milieu=float(mi[k]))
        def etroit_(k, j, i, q): ajouter("etroit", "etroit", "L'endroit le plus étroit", "The narrowest spot", f"{round(la[k])} m d'une rive à l'autre, contre {round(lm)} m en médiane, et {f1(mi[k])} m de profondeur au milieu", f"{round(la[k])} m from bank to bank, against a median of {round(lm)} m, and {f1(mi[k])} m deep in the middle", j, i, F.zone_de(q), F.aire(q), largeur_m=float(la[k]), mediane_m=lm, milieu=float(mi[k]))
        def regulier_(k, j, i, q):
            R_ = 10; a, b_ = max(0, k - R_), min(n, k + R_ + 1); r = mi[a:b_]; w = o.eau & (o.s >= o.pk0 + 5 * a) & (o.s < o.pk0 + 5 * b_); lo, hi = float(np.nanmin(r)), float(np.nanmax(r)); lgr = (b_ - a) * 5
            txt = (f"environ {f1(np.nanmedian(r))} m au milieu", f"about {f1(np.nanmedian(r))} m in the middle") if f1(lo) == f1(hi) else (f"entre {f1(lo)} m et {f1(hi)} m au milieu", f"between {f1(lo)} m and {f1(hi)} m in the middle")
            ajouter("regulier", "regulier", "La partie la plus régulière", "The most even stretch", f"{txt[0]} sur {lgr} m de long", f"{txt[1]} over {lgr} m", j, i, F.zone_de(w), F.aire(w), mini=lo, maxi=hi, longueur_m=lgr)
        var = np.array([np.nanmax(mi[max(0, k - 10):k + 11]) - np.nanmin(mi[max(0, k - 10):k + 11]) if np.isfinite(mi[max(0, k - 10):k + 11]).sum() > 12 else np.nan for k in range(n)]); kr = np.nonzero(np.isfinite(var))[0]
        for ordre, typ, faire in ((ok[mi[ok] <= med - .2][np.argsort(mi[ok][mi[ok] <= med - .2])], "seuil", seuil_), (ok[la[ok] >= 1.2 * lm][np.argsort(-la[ok][la[ok] >= 1.2 * lm])], "large", large_), (ok[la[ok] <= .8 * lm][np.argsort(la[ok][la[ok] <= .8 * lm])], "etroit", etroit_), (kr[np.argsort(var[kr])], "regulier", regulier_), (ok[np.argsort(mi[ok])], "seuil", seuil_)):
            if len(L) < MINI and not any(l["type"] == typ for l in L): essai(ordre, typ, faire)
        if len(L) < MINI:              # bief court et régulier : lieux plus proches les uns des autres, écarts de largeur plus petits
            loin = loin / 2
            for ordre, typ, faire in ((ok[la[ok] >= 1.08 * lm][np.argsort(-la[ok][la[ok] >= 1.08 * lm])], "large", large_), (ok[la[ok] <= .92 * lm][np.argsort(la[ok][la[ok] <= .92 * lm])], "etroit", etroit_), (kr[np.argsort(var[kr])], "regulier", regulier_), (ok[np.argsort(mi[ok])], "seuil", seuil_), (ok[np.argsort(-la[ok])], "large", large_)):
                if len(L) < MINI and not any(l["type"] == typ for l in L): essai(ordre, typ, faire)
    return L, F
def ou(reperes, pk, o, xy=None):
    """Où c'est, par rapport au repère du SPW le plus proche le long de l'axe."""
    C_ = [r for r in reperes if r.get("sert") and r["nom"] and r["axe_m"] <= (130 if r["genre"] == "barrage" else 45) and r["genre"] in ("ecluse", "barrage", "pont", "passerelle", "porte de garde")]
    if not C_ and getattr(o, "vol", None):     # voie sans ouvrage à elle (Grands Larges) : ouvrage le plus proche de la voie voisine, en ligne droite
        V_ = [r for r in o.vol if r["sert"] and r["nom"] and r["genre"] in ("ecluse", "barrage", "pont", "porte de garde") and r["axe_m"] <= 45]
        if V_:
            x, y = xy; r = min(V_, key=lambda r: math.hypot(r["x"] - x, r["y"] - y)); d = math.hypot(r["x"] - x, r["y"] - y); t = f"{round(d / 10) * 10} m" if d < 950 else f"{d / 1000:.1f} km"; e = en(r["nom"])
            return dict(fr=fr_(f"à {t} {avec(r['nom'], 'de')}, en ligne droite").replace(" km", "\u00a0km"), en=en_(t).replace(" km", "\u00a0km") + (" from the " if e != r["nom"] else " from ") + e + ", in a straight line", repere=r["nom"], distance_m=round(d))
    if not C_: return None
    r = min(C_, key=lambda r: abs(r["pk"] - pk) + (30 if r["genre"] == "passerelle" else 0)); d = abs(r["pk"] - pk); n, e = r["nom"], en(r["nom"]); f = avec(n, "de")
    if d < 25: return dict(fr="près " + f, en=("near the " if e != n else "near ") + e, repere=n, distance_m=round(d))
    t = f"{round(d / 10) * 10} m" if d < 950 else (f"{d / 1000:.1f} km")
    return dict(fr=fr_(f"à {t} {f}").replace(" km", "\u00a0km"), en=en_(t).replace(" km", "\u00a0km") + (" from the " if e != n else " from ") + e, repere=n, distance_m=round(d))
