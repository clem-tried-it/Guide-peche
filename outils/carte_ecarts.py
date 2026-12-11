"""Carte des écarts de profondeur autour d'un point, à partir de la bathymétrie SPW (GeoTIFF 50 cm).

Usage : python3 -I carte_ecarts.py DOSSIER_TIF LON LAT DEMI_LARGEUR_M DEMI_HAUTEUR_M TITRE SORTIE.png
Écart = altitude du fond moins altitude médiane du fond dans la fenêtre (0 = fond habituel).
"""
import glob
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import rasterio
from matplotlib.colors import LightSource, LinearSegmentedColormap, TwoSlopeNorm
from rasterio.warp import transform as warp_transform
from rasterio.windows import from_bounds
from scipy import ndimage

dossier, lon, lat, dx, dy, titre, sortie = sys.argv[1:8]
repere = sys.argv[8] if len(sys.argv) > 8 else ""  # texte facultatif pointant le centre de la carte
lon, lat, dx, dy = float(lon), float(lat), float(dx), float(dy)

fichiers = sorted(glob.glob(dossier + "/**/*.tif", recursive=True))
if not fichiers:
    sys.exit("Aucun GeoTIFF trouvé dans " + dossier)

z = None
for f in fichiers:
    with rasterio.open(f) as src:
        xs, ys = warp_transform("EPSG:4326", src.crs, [lon], [lat])
        x, y = xs[0], ys[0]
        b = src.bounds
        if not (b.left <= x <= b.right and b.bottom <= y <= b.top):
            continue
        win = from_bounds(x - dx, y - dy, x + dx, y + dy, src.transform)
        a = src.read(1, window=win, boundless=True, masked=True, fill_value=src.nodata)
        a = np.ma.masked_invalid(a.astype("float64"))
        if src.nodata is not None:
            a = np.ma.masked_equal(a, src.nodata)
        a = np.ma.masked_less(a, -1000)
        if a.count() > 1000:
            z, res, fichier = a, src.res[0], f
            break
if z is None:
    sys.exit("Aucune donnée de fond autour de ce point")

eau = ~np.ma.getmaskarray(z)
alt = z.filled(np.nan)
fond_habituel = float(np.nanmedian(alt))
ecart = alt - fond_habituel  # > 0 : moins profond ; < 0 : plus creux

# Statistiques utiles au commentaire
vals = ecart[eau]
p = np.nanpercentile(vals, [1, 5, 25, 50, 75, 95, 99])
print("fichier:", fichier.split("/")[-1], "| maille (m):", res, "| pixels d'eau:", int(eau.sum()))
print("altitude médiane du fond (m DNG):", round(fond_habituel, 2))
print("écarts (m) p1,p5,p25,p50,p75,p95,p99:", [round(float(v), 2) for v in p])

# Creux marqués : zones au moins 0,5 m sous le fond habituel, d'au moins 25 m²
creux = (ecart < -0.5) & eau
etiq, n = ndimage.label(creux)
zones = []
for i in range(1, n + 1):
    m = etiq == i
    surface = m.sum() * res * res
    if surface >= 25:
        cy, cx = np.unravel_index(np.nanargmin(np.where(m, ecart, np.inf)), ecart.shape)
        zones.append((float(np.nanmin(ecart[m])), surface, float(cx), float(cy)))
zones.sort()
print("creux >= 25 m² et >= 0,5 m:", len(zones))
for prof, surf, cx, cy in zones[:6]:
    print("  creux de", round(prof, 2), "m sur", int(surf), "m²")

# Reliefs isolés : écart à la médiane locale (10 m) de plus de 25 cm, à plus de 8 m des berges
interieur = ndimage.distance_transform_edt(eau) * res >= 8.0
locale = ndimage.median_filter(np.where(eau, alt, fond_habituel), size=int(10 / res) + 1)
ecart_local = np.where(eau & interieur, alt - locale, 0.0)
etiq2, n2 = ndimage.label(np.abs(ecart_local) > 0.25)
reliefs = []
for i in range(1, n2 + 1):
    m = etiq2 == i
    if m.sum() * res * res >= 1.0:
        cy, cx = ndimage.center_of_mass(m)
        v = ecart_local[m]
        reliefs.append((float(v[np.argmax(np.abs(v))]), m.sum() * res * res, cx, cy))
reliefs.sort(key=lambda r: -abs(r[0]))
print("reliefs isolés (>25 cm, >=1 m², >8 m des berges):", len(reliefs))
for v, surf, cx, cy in reliefs[:8]:
    print("  ", ("bosse" if v > 0 else "trou"), round(v, 2), "m sur", round(surf, 1), "m²")

# Rendu
bleu_rouge = LinearSegmentedColormap.from_list(
    "ecart", ["#0e3d7e", "#257de0", "#9dc8f7", "#efefef", "#f5b0a8", "#ec4647", "#9e1f20"]
)
borne = 1.5  # les berges saturent ; le fond garde tout le contraste
norme = TwoSlopeNorm(vmin=-borne, vcenter=0.0, vmax=borne)

remplie = np.where(eau, alt, fond_habituel)
ombre = LightSource(azdeg=315, altdeg=45).hillshade(remplie, vert_exag=6, dx=res, dy=res)
couleurs = bleu_rouge(norme(np.clip(ecart, -borne, borne)))
couleurs[..., :3] *= (0.55 + 0.45 * ombre)[..., None]
couleurs[~eau] = (1, 1, 1, 1)

h, w = ecart.shape
fig_w = 8.0
fig_h = fig_w * h / w + 2.6
fig = plt.figure(figsize=(fig_w, fig_h), dpi=170)
ax = fig.add_axes([0.03, 1.55 / fig_h, 0.94, (fig_h - 2.6) / fig_h])
ax.imshow(couleurs, interpolation="nearest")
ax.set_xticks([]), ax.set_yticks([])
for s in ax.spines.values():
    s.set_edgecolor("#c2c2c2")

taille = 11 if len(reliefs) <= 30 else (8 if len(reliefs) <= 80 else 6)
for v, surf, cx, cy in reliefs:
    if not (12 < cx < w - 12 and 12 < cy < h - 12):
        continue
    ax.plot(cx, cy, marker="o", ms=taille, mfc="none", mec="white", mew=2.6 if taille < 11 else 3.2)
    ax.plot(cx, cy, marker="o", ms=taille, mfc="none", mec="#191919", mew=1.1 if taille < 11 else 1.4)

# Étiquettes : les 2 creux les plus marqués, s'ils sont éloignés l'un de l'autre
poses = []
for prof, surf, cx, cy in zones:
    if len(poses) >= 2:
        break
    if any(abs(cx - px) + abs(cy - py) < 0.35 * w for px, py in poses):
        continue
    poses.append((cx, cy))
    tx = min(max(cx + w * 0.06, w * 0.10), w * 0.86)
    ty = min(max(cy - h * 0.08, h * 0.07), h * 0.93)
    ax.annotate(
        f"{prof:.1f} m".replace(".", ",").replace("-", "−"),
        xy=(cx, cy), xytext=(tx, ty),
        fontsize=12, color="#191919", fontweight="bold",
        arrowprops=dict(arrowstyle="-", color="#191919", lw=1),
        bbox=dict(boxstyle="round,pad=0.25", fc="white", ec="#c2c2c2", lw=0.8),
    )

if repere:
    ax.annotate(repere, xy=(w / 2, h / 2), xytext=(w * 0.60, h * 0.80), fontsize=12, color="#191919",
                arrowprops=dict(arrowstyle="->", color="#191919", lw=1.2),
                bbox=dict(boxstyle="round,pad=0.25", fc="white", ec="#c2c2c2", lw=0.8))

# Échelle de 50 m et nord, sous la carte
L = 50 / res
bande = fig.add_axes([0.03, 1.22 / fig_h, 0.94, 0.26 / fig_h])
bande.set_xlim(0, w)
bande.set_ylim(0, 1)
bande.axis("off")
bande.plot([w * 0.02, w * 0.02 + L], [0.5, 0.5], color="#191919", lw=3, solid_capstyle="butt")
bande.text(w * 0.02 + L + w * 0.015, 0.5, "50 m", ha="left", va="center", fontsize=12, color="#191919")
bande.text(w * 0.98, 0.5, "N ↑", ha="right", va="center", fontsize=13, color="#191919", fontweight="bold")

fig.text(0.03, 1 - 0.32 / fig_h, titre, fontsize=19, fontweight="bold", color="#191919", va="top")
fig.text(0.03, 1 - 0.72 / fig_h,
         "Écart au fond habituel du secteur (0 = fond habituel).\nCercles : reliefs isolés de plus de 25 cm, à plus de 8 m des berges.",
         fontsize=12.5, color="#666666", va="top")

cax = fig.add_axes([0.10, 0.95 / fig_h, 0.80, 0.22 / fig_h])
sm = plt.cm.ScalarMappable(norm=norme, cmap=bleu_rouge)
cb = fig.colorbar(sm, cax=cax, orientation="horizontal")
ticks = np.arange(-borne, borne + 0.01, 0.5)
cb.set_ticks(ticks)
cb.set_ticklabels([("+" if t > 0 else "") + f"{t:.1f}".replace(".", ",").replace("-", "−") + " m" for t in ticks])
cb.ax.tick_params(labelsize=12, colors="#666666", length=3)
cb.outline.set_edgecolor("#c2c2c2")
fig.text(0.10, 0.50 / fig_h, "← plus creux", fontsize=12.5, color="#191919", ha="left", va="center")
fig.text(0.90, 0.50 / fig_h, "moins profond →", fontsize=12.5, color="#191919", ha="right", va="center")
fig.text(0.03, 0.14 / fig_h,
         "Source : Service public de Wallonie (SPW), bathymétrie des voies navigables, maille 50 cm, CC-BY 4.0.",
         fontsize=10.5, color="#666666", va="center")
fig.savefig(sortie, facecolor="white")
print("image:", sortie, couleurs.shape)
