"""Échelle des couleurs de près, par bief : la valeur (0,5 à 1,5 m) sous laquelle tombent 70 % des écarts au fond médian. -> cache/serre.json, repris par atlas.py index."""
import json, numpy as np
from base import *
Z = np.load(f"{CACHE}/z1.npy", mmap_mode="r"); D = np.load(f"{CACHE}/id1.npy", mmap_mode="r"); F = json.load(open(f"{CACHE}/fonds.json")); H = np.zeros((256, 401), int); med = np.zeros(256)
for k, v in F.items(): med[int(k)] = v["median"]
for a in range(0, len(Z), 400):
    z = np.asarray(Z[a:a + 400]); d = np.asarray(D[a:a + 400]); m = np.isfinite(z) & (d > 0) & (d < 201); np.add.at(H, (d[m], np.clip(np.rint(np.abs(z[m] - med[d[m]]) * 100), 0, 400).astype(int)), 1)
json.dump({v["id"]: round(float(np.clip((H[int(k)].cumsum() / H[int(k)].sum() >= .7).argmax() / 100, .5, 1.5)), 1) for k, v in F.items() if int(k) < 201 and H[int(k)].sum()}, open(f"{CACHE}/serre.json", "w"))
