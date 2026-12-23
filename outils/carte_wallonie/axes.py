"""Lignes de la carte tirées du relevé du fond (CC BY 4.0), et non du service VOIESNAVIGABLES du SPW, dont les tracés ne peuvent pas être republiés.
Le tracé du SPW sert seulement à dire où chercher : tous les 10 m, la ligne passe au milieu de l'eau relevée du bief.
Usage : python3 outils/axes.py   -> cache/axes_releve.json (Lambert 72) ; un bief sans relevé n'a pas de ligne."""
import json, sys
import numpy as np
from base import *
from commun import simplifier
C = 128
def main():
    D = np.load(f"{CACHE}/id1.npy"); K = {tuple(k): n for n, k in enumerate(json.load(open(f"{CACHE}/z1.json")))}; Z = np.load(f"{CACHE}/z1.npy", mmap_mode="r")
    def code(x, y):
        u, v = np.floor(x - X0).astype(int), np.floor(Y0 - y).astype(int); r = np.zeros(u.shape, np.uint8); q = np.array([K.get((a, b), -1) for a, b in zip((u // C).ravel(), (v // C).ravel())]).reshape(u.shape); ok = q >= 0
        r[ok] = D[q[ok], (v % C)[ok], (u % C)[ok]]; w = np.zeros(u.shape, bool); w[ok] = np.isfinite(Z[q[ok], (v % C)[ok], (u % C)[ok]]); r[~w] = 0; return r
    n, R, bilan = 0, {}, []; O = np.arange(-170, 171, 1.)
    for v in RES["voies"]:
        a = AXES[v["id"]]
        for b in v["biefs"]:
            n += 1; s = np.arange(b["pk0"], b["pk1"] + 1, 10.); p = a.a(s); t = a.a(np.clip(s + 30, a.debut, a.fin)) - a.a(np.clip(s - 30, a.debut, a.fin)); t /= np.maximum(np.hypot(*t.T), 1e-6)[:, None]; m = np.c_[-t[:, 1], t[:, 0]]
            c = code(p[:, :1] + m[:, :1] * O, p[:, 1:] + m[:, 1:] * O) == n; M = np.full(len(s), np.nan)
            for i, l in enumerate(c):
                if not l.any(): continue
                e = np.diff(np.r_[0, l.astype(int), 0]); d, f = np.nonzero(e == 1)[0], np.nonzero(e == -1)[0] - 1; k = np.argmin(np.maximum(np.maximum(O[d], -O[f]), 0) * 1000 - (f - d)); M[i] = (O[d[k]] + O[f[k]]) / 2
            ok = np.isfinite(M); bilan.append((b["id"], round(100 * ok.mean())))
            if ok.mean() < .3: continue
            M = np.interp(s, s[ok], M[ok]); g = np.ones(7) / 7; M = np.convolve(np.pad(M, 3, "edge"), g, "valid"); q = p + m * M[:, None]
            R[b["id"]] = np.round(simplifier(q, 1.5), 1).tolist()
    json.dump(R, open(f"{CACHE}/axes_releve.json", "w")); print(len(R), "lignes ;", "sous 95 % :", [x for x in bilan if x[1] < 95])
if __name__ == "__main__": main()
