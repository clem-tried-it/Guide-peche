"""Terrain de la confluence : relevé du fond à 50 cm (le même que la page), berges du relevé laser 2021-2022, collines sur 4 km. Sorties dans page/."""
import numpy as np, json, os, cv2, fond, sys
from PIL import Image
CX, CY = 185661.244, 127939.211; M = json.load(open("meta_live.json")); WL, MED = M["water"], M["usual"]; OR = 60.; N = 2048; P = "page"; f32 = np.float32
z, s, c = fond.fenetre(CX, CY, N); print("coin", c, "attendu", CX - 512, CY + 512); BRUT = c
# le relevé a 0,49995 m par ligne et non 0,5 : les lignes sont recalées pour tomber sur celles de la page en ligne au milieu du cadre (2 cm d'écart au plus en haut et en bas)
j0 = int(round((BRUT[1] - (M["grid"]["y0"] - .5 * M["cellZ"])) * 2 - .5)); jm = M["h"] // 2; c = (c[0], M["grid"]["y0"] - (jm + .5) * M["cellZ"] + (j0 + jm + .5) * .5); print("ligne 0 du cadre :", j0, "coin recalé", c)
def bouche(a): return np.where(np.isfinite(a), a, np.nanmedian(a)).astype(f32)
m2 = bouche(np.load("don/mns2.npy")); m05 = bouche(np.load("don/mns05.npy")) if os.path.exists("don/mns05.npy") else cv2.resize(m2[768:1280, 768:1280], (N, N), interpolation=cv2.INTER_LINEAR)
def sans_pointes(a, k, h): m = cv2.medianBlur(a, k); return np.where(np.abs(a - m) > h, m, a).astype(f32)      # grues, mâts, câbles : un point isolé très haut n'est ni un toit ni un arbre
m05, m2 = sans_pointes(sans_pointes(m05, 5, 2.5), 5, 2.5), sans_pointes(m2, 3, 6.)
# --- lit prolongé jusqu'au bord lissé
v = np.isfinite(z).astype(f32); h = np.nan_to_num(z)
for _ in range(5): w = cv2.blur(v, (3, 3)); b = cv2.blur(h * v, (3, 3)) / np.maximum(w, 1e-6); n = (v == 0) & (w > 1e-3); h = np.where(n, b, h).astype(f32); v = np.where(n, 1, v).astype(f32)
dedans = (s > 0) & (v > 0)
gx, gy = np.meshgrid((c[0] + (np.arange(N) + .5) * .5 - (CX - 512)) * 2 - .5, ((CY + 512) - (c[1] - (np.arange(N) + .5) * .5)) * 2 - .5); t = cv2.remap(m05, gx.astype(f32), gy.astype(f32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
eau = s > .7; q = t[eau]; print("laser sur l'eau : centiles", np.percentile(q, [5, 25, 50, 75, 95]).round(2), "niveau retenu", WL)
# --- ponts et bateaux : au bord de l'eau, le terrain ne monte pas d'un coup au-dessus de la rivière
d = cv2.distanceTransform((s <= -.79).astype(np.uint8), cv2.DIST_L2, 5) * .5; terre = np.maximum(t, WL + .15); bord = s > -.79; terre = np.where(bord, np.minimum(terre, WL + 1.2), terre)
H = np.where(dedans, h, terre).astype(f32); b = np.clip(1 - np.abs(s) / .75, 0, 1); lis = cv2.GaussianBlur(H, (0, 0), 1.3); H = np.where(np.isfinite(z) & (s > .76), H, H * (1 - b) + lis * b).astype(f32)
ok = np.isfinite(z) & (s > .76); print("fond mesuré gardé tel quel :", int(ok.sum()), "mailles, écart max", float(np.abs(H - z)[ok].max()))
# --- le même relevé que la page en ligne ? (bed.png, maille par maille)
bed = np.asarray(Image.open("live/bed.png").convert("RGB")).astype(int); hb = (bed[..., 0] * 256 + bed[..., 1]) / M["scale"] - M["shift"] + WL; mb = bed[..., 2] > 127; g = M["grid"]
X = g["x0"] + (np.arange(M["w"]) + .5) * M["cellX"]; Y = g["y0"] - (np.arange(M["h"]) + .5) * M["cellZ"]; u = np.clip(np.rint((X - c[0]) * 2 - .5).astype(int), 0, N - 1); w_ = np.clip(np.rint((c[1] - Y) * 2 - .5).astype(int), 0, N - 1); zz = z[np.ix_(w_, u)]; k = mb & np.isfinite(zz); e = np.abs(zz - hb)[k]; print("contre bed.png :", int(k.sum()), "mailles sur", int(mb.sum()), "écart médian", round(float(np.median(e)), 4), "max", round(float(e.max()), 3), "au centile 99,9", round(float(np.percentile(e, 99.9)), 3)); np.save("don/ecart.npy", (zz - hb))
# --- collines, 2 m ; la rivière y garde son lit dans le bief de Namur
CB = "/home/claude/travail/biefs/carte/cache"; D1 = np.load(CB + "/id1.npy", mmap_mode="r"); Z1 = np.load(CB + "/z1.npy", mmap_mode="r"); K = {tuple(k): n for n, k in enumerate(json.load(open(CB + "/z1.json")))}; F = json.load(open(CB + "/fonds.json"))
print("pavés 1 m :", Z1.shape, "exemple", list(K)[:2]); n1 = 4096; u0, v0 = int(round(CX - fond.X0)) - n1 // 2, int(round(fond.Y0 - CY)) - n1 // 2; z1 = np.full((n1, n1), np.nan, f32); id1 = np.zeros((n1, n1), np.uint8); T = Z1.shape[1]
for j in range(v0 // T, (v0 + n1 - 1) // T + 1):
    for i in range(u0 // T, (u0 + n1 - 1) // T + 1):
        if (i, j) in K: q = K[i, j]; a, b_ = max(u0, i * T), min(u0 + n1, (i + 1) * T); c0, d0 = max(v0, j * T), min(v0 + n1, (j + 1) * T); D = np.s_[c0 - v0:d0 - v0, a - u0:b_ - u0]; O = np.s_[c0 - j * T:d0 - j * T, a - i * T:b_ - i * T]; z1[D] = Z1[q][O]; id1[D] = D1[q][O]
ici = id1[n1 // 2 - 200:n1 // 2 + 200, n1 // 2 - 200:n1 // 2 + 200]; nums = [int(x) for x in np.unique(ici[ici > 0])]; print("biefs présents", np.unique(id1).tolist(), "au centre", nums, {k: F.get(str(k)) for k in np.unique(id1).tolist()})
g1 = np.isfinite(z1) & np.isin(id1, nums); z1 = np.where(g1, z1, 0); part = cv2.resize(g1.astype(f32), (N, N), interpolation=cv2.INTER_AREA); z2 = cv2.resize(z1.astype(f32), (N, N), interpolation=cv2.INTER_AREA) / np.maximum(part, 1e-6); v = (part > .5).astype(f32); h2 = z2 * v
part = cv2.dilate(part, np.ones((3, 3)))
for _ in range(2): w = cv2.blur(v, (3, 3)); b = cv2.blur(h2 * v, (3, 3)) / np.maximum(w, 1e-6); n = (v == 0) & (w > 1e-3); h2 = np.where(n, b, h2).astype(f32); v = np.where(n, 1, v).astype(f32)
mb2 = (part > .5) & (v > 0); L = np.where(mb2, h2, np.maximum(m2, WL + .15)).astype(f32); pr = cv2.dilate(mb2.astype(np.uint8), np.ones((3, 3))) > 0; L = np.where(pr & ~mb2, np.minimum(L, WL + 1.5), L)
np.save("don/H.npy", H); np.save("don/L.npy", L)
def ecrit(f, *b): a = np.dstack(b).astype(np.uint8); Image.fromarray(a).save(f"{P}/{f}", lossless=True, quality=70, method=4, exact=True); assert (np.asarray(Image.open(f"{P}/{f}").convert("RGB")) == a).all(); print(f, os.path.getsize(f"{P}/{f}") // 1000, "ko"); return int(a.astype(np.int64).sum())
sb = np.clip((s + .8) / 1.6 * 255, 0, 255).astype(np.uint8); q0 = np.where(sb > 127, np.rint((H - OR) * 100), np.rint((H - OR) * 20) * 5).astype(np.int64); q1 = np.rint((L - OR) * 4).astype(np.int64); som = [ecrit("terrain-fond.webp", q0 >> 8, q0 & 255, sb), ecrit("terrain-loin.webp", q1 >> 8, q1 & 255, np.where(mb2, 255, 0))]
for a, b, q in (("don/ph025.jpg", "terrain-photo.webp", 84), ("don/ph2.jpg", "terrain-photo-loin.webp", 84)): Image.open(a).convert("RGB").save(f"{P}/{b}", quality=q, method=4); print(b, os.path.getsize(f"{P}/{b}") // 1000, "ko")
hexa = lambda x: [int(x[i:i + 2], 16) for i in (1, 3, 5)]; col = M["colors"]; R = [[-1 + 2 * i / (len(col) - 1)] + hexa(x) for i, x in enumerate(col)]
lon, lat = 4.8710, 50.4612      # centre du cadre de la page
json.dump(dict(WL=WL, med=MED, OR=OR, coin=[c[0] - CX, c[1] - CY], mid=[0, 0], somme=som, bound=M["bound"], rampe=R, lat=round(lat, 5), lon=round(lon, 5)), open("don/terrain.json", "w"))
open(f"{P}/terrain.js", "w").write("window.TERRAIN = " + open("don/terrain.json").read() + ";\n"); print(open(f"{P}/terrain.js").read())
