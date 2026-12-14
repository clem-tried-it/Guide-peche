"""Carte des écarts de profondeur autour d'un point, à partir de la bathymétrie SPW (GeoTIFF 50 cm).

Usage : python3 -I carte_ecarts.py DOSSIER_TIF LON LAT DEMI_LARGEUR_M DEMI_HAUTEUR_M TITRE SORTIE.png [REPERE]
        [--langue fr|en] [--largeur PIXELS] [--json FICHIER.json] [--cercles] [--etiquettes]

Écart = altitude du fond moins altitude médiane du fond dans la fenêtre (0 = fond habituel).

Sans option : textes français, 1 360 px de large, mailles au plus proche voisin, sans cercles (depuis le 13/12/2026)
et sans étiquettes de profondeur (depuis le 14/12/2026) : la carte ne porte que ses couleurs.
--cercles        entoure les reliefs isolés et ajoute leur ligne au sous-titre, comme sur la carte d'origine.
--etiquettes     écrit la profondeur des creux les plus marqués (« −1,7 m »), comme sur la carte d'origine.
--langue en      textes anglais, point décimal (le TITRE reste celui donné en argument).
--largeur 4080   image plus grande ; au-delà de 1 360 px le rendu devient « net » : couleur interpolée
                 entre les centres des mailles (bilinéaire, donc jamais hors des valeurs mesurées voisines)
                 et bord de l'eau lissé (les marches d'une maille deviennent une ligne continue, déplacée
                 d'une demi-maille au plus le long d'une berge droite). Aucune valeur n'est créée.
--json FICHIER   écrit l'analyse (calage, fond habituel, creux, reliefs, cercles, étiquettes) pour les autres outils.

Le module s'importe aussi (lire_fenetre, analyser) : scene_spot.py s'en sert pour que la carte et la 3D
partent exactement des mêmes mailles et des mêmes reliefs.
"""
import argparse
import glob
import json
import math
import sys

import numpy as np

LARGEUR_ORIGINE = 1360  # 8 pouces à 170 points par pouce
BORNE = 1.5  # les berges saturent ; le fond garde tout le contraste
COULEURS = ["#0e3d7e", "#257de0", "#9dc8f7", "#efefef", "#f5b0a8", "#ec4647", "#9e1f20"]

TEXTES = {
    "fr": {
        "sous_titre": "Écart au fond habituel du secteur (0 = fond habituel).",
        "sous_titre_cercles": "\nCercles : reliefs isolés de plus de 25 cm, à plus de 8 m des berges.",
        "creux": "← plus creux",
        "haut": "moins profond →",
        "source": "Source : Service public de Wallonie (SPW), bathymétrie des voies navigables, maille 50 cm, CC-BY 4.0.",
        "courant": "Courant",
        "virgule": True,
    },
    "en": {
        "sous_titre": "Difference from the usual riverbed level in this area (0 = usual level).",
        "sous_titre_cercles": "\nCircles: isolated features more than 25 cm high or deep, more than 8 m from the banks.",
        "creux": "← deeper",
        "haut": "shallower →",
        "source": "Source: Service public de Wallonie (SPW), bathymetry of navigable waterways, 50 cm grid, CC BY 4.0.",
        "courant": "Flow",
        "virgule": False,
    },
}


def nombre(v, langue, signe_plus=False):
    """Écrit une valeur à une décimale, avec le vrai signe moins et le séparateur de la langue."""
    t = f"{v:.1f}"
    if TEXTES[langue]["virgule"]:
        t = t.replace(".", ",")
    t = t.replace("-", "−")
    return ("+" if signe_plus and v > 0 else "") + t


def lire_fenetre(dossier, lon, lat, dx, dy):
    """Lit les mailles du relevé autour du point. Renvoie les altitudes (NaN hors de l'eau sondée) et le calage.

    La fenêtre est calée sur des mailles entières du fichier (aucun rééchantillonnage) : la maille (i, j)
    de la grille renvoyée est la maille (col0 + i, lig0 + j) du GeoTIFF.
    """
    import rasterio
    from rasterio.warp import transform as warp_transform
    from rasterio.windows import Window, from_bounds

    fichiers = sorted(glob.glob(dossier + "/**/*.tif", recursive=True))
    if not fichiers:
        sys.exit("Aucun GeoTIFF trouvé dans " + dossier)
    for f in fichiers:
        with rasterio.open(f) as src:
            xs, ys = warp_transform("EPSG:4326", src.crs, [lon], [lat])
            x, y = xs[0], ys[0]
            b = src.bounds
            if not (b.left <= x <= b.right and b.bottom <= y <= b.top):
                continue
            win = from_bounds(x - dx, y - dy, x + dx, y + dy, src.transform)
            larg, haut = int(round(win.width)), int(round(win.height))
            col0 = int(math.floor(win.col_off + 0.5 * win.width / larg))
            lig0 = int(math.floor(win.row_off + 0.5 * win.height / haut))
            a = src.read(1, window=Window(col0, lig0, larg, haut), boundless=True, masked=True, fill_value=src.nodata)
            a = np.ma.masked_invalid(a.astype("float64"))
            if src.nodata is not None:
                a = np.ma.masked_equal(a, src.nodata)
            a = np.ma.masked_less(a, -1000)
            if a.count() > 1000:
                t = src.transform
                return {
                    "alt": a.filled(np.nan), "eau": ~np.ma.getmaskarray(a), "res": src.res[0], "fichier": f,
                    "col0": col0, "lig0": lig0, "pas_x": t.a, "pas_y": -t.e,
                    "x0": t.c + col0 * t.a, "y0": t.f + lig0 * t.e,  # coin haut-gauche de la grille (Lambert 72)
                    "crs": str(src.crs), "centre": (x, y),
                }
    sys.exit("Aucune donnée de fond autour de ce point")


def analyser(alt, eau, res, bavard=True):
    """Fond habituel, creux marqués, reliefs isolés, cercles et étiquettes de la carte."""
    from scipy import ndimage

    dit = print if bavard else (lambda *a, **k: None)
    h, w = alt.shape
    fond_habituel = float(np.nanmedian(alt))
    ecart = alt - fond_habituel  # > 0 : moins profond ; < 0 : plus creux

    vals = ecart[eau]
    p = np.nanpercentile(vals, [1, 5, 25, 50, 75, 95, 99])
    dit("altitude médiane du fond (m DNG):", round(fond_habituel, 2))
    dit("écarts (m) p1,p5,p25,p50,p75,p95,p99:", [round(float(v), 2) for v in p])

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
    dit("creux >= 25 m² et >= 0,5 m:", len(zones))
    for prof, surf, cx, cy in zones[:6]:
        dit("  creux de", round(prof, 2), "m sur", int(surf), "m²")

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
    dit("reliefs isolés (>25 cm, >=1 m², >8 m des berges):", len(reliefs))
    for v, surf, cx, cy in reliefs[:8]:
        dit("  ", ("bosse" if v > 0 else "trou"), round(v, 2), "m sur", round(surf, 1), "m²")

    # Cercles tracés : les reliefs à plus de 12 mailles du bord de l'image
    cercles = [r for r in reliefs if 12 < r[2] < w - 12 and 12 < r[3] < h - 12]
    dit("reliefs isolés (entourés seulement avec --cercles):", len(cercles))

    # Étiquettes : les 2 creux les plus marqués, s'ils sont éloignés l'un de l'autre
    etiquettes, poses = [], []
    for prof, surf, cx, cy in zones:
        if len(poses) >= 2:
            break
        if any(abs(cx - px) + abs(cy - py) < 0.35 * w for px, py in poses):
            continue
        poses.append((cx, cy))
        tx = min(max(cx + w * 0.06, w * 0.10), w * 0.86)
        ty = min(max(cy - h * 0.08, h * 0.07), h * 0.93)
        etiquettes.append((prof, cx, cy, tx, ty))
    return {"fond_habituel": fond_habituel, "ecart": ecart, "zones": zones, "reliefs": reliefs,
            "cercles": cercles, "etiquettes": etiquettes}


def rendu_net(alt, eau, fond_habituel, res, larg_px, haut_px, bleu_rouge, norme):
    """Image de la carte à plus de mailles par pixel, sans marches d'escalier et sans rien inventer.

    - couleur : écart interpolé entre les centres des mailles (bilinéaire : toujours compris entre
      les valeurs mesurées voisines) ; jusqu'au bord, la dernière maille mesurée est prolongée d'une demi-maille ;
    - ombrage : calculé maille par maille comme sur la carte d'origine, puis interpolé de la même façon ;
    - bord de l'eau : contour de la zone sondée, lissé pour effacer les marches d'une maille (demi-maille au plus sur une berge droite).
    """
    import cv2
    from matplotlib.colors import LightSource
    from scipy import ndimage

    h, w = alt.shape
    idx = ndimage.distance_transform_edt(~eau, return_distances=False, return_indices=True)
    prolonge = alt[idx[0], idx[1]]
    ecart = np.clip(prolonge - fond_habituel, -BORNE, BORNE).astype(np.float32)
    ombre = LightSource(azdeg=315, altdeg=45).hillshade(np.where(eau, alt, fond_habituel), vert_exag=6, dx=res, dy=res)
    taille = (larg_px, haut_px)
    e_grand = cv2.resize(ecart, taille, interpolation=cv2.INTER_LINEAR)
    o_grand = np.clip(cv2.resize(ombre.astype(np.float32), taille, interpolation=cv2.INTER_LINEAR), 0, 1)
    sigma = 2.0  # en mailles : assez large pour qu'une marche d'une maille devienne une ligne continue
    m = cv2.GaussianBlur(eau.astype(np.float32), (0, 0), sigma)
    m_grand = cv2.resize(m, taille, interpolation=cv2.INTER_LINEAR)
    pente_px = (1.0 / (sigma * math.sqrt(2 * math.pi))) / (larg_px / w)  # pente du bord adouci, par pixel
    alpha = np.clip(0.5 + (m_grand - 0.5) / (pente_px * 1.4), 0, 1)[..., None]
    rvb = bleu_rouge(norme(e_grand))[..., :3] * (0.55 + 0.45 * o_grand)[..., None]
    image = np.ones((haut_px, larg_px, 4), dtype=np.float64)
    image[..., :3] = rvb * alpha + (1.0 - alpha)
    return image


def dessiner(g, an, titre, sortie, repere="", langue="fr", largeur=LARGEUR_ORIGINE, courant=None, cercles=False, etiquettes=False):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import LightSource, LinearSegmentedColormap, TwoSlopeNorm

    T = TEXTES[langue]
    alt, eau, res = g["alt"], g["eau"], g["res"]
    ecart, fond_habituel = an["ecart"], an["fond_habituel"]
    bleu_rouge = LinearSegmentedColormap.from_list("ecart", COULEURS)
    norme = TwoSlopeNorm(vmin=-BORNE, vcenter=0.0, vmax=BORNE)

    h, w = ecart.shape
    fig_w = 8.0
    fig_h = fig_w * h / w + 2.6
    net = largeur > LARGEUR_ORIGINE
    if not net:
        remplie = np.where(eau, alt, fond_habituel)
        ombre = LightSource(azdeg=315, altdeg=45).hillshade(remplie, vert_exag=6, dx=res, dy=res)
        couleurs = bleu_rouge(norme(np.clip(ecart, -BORNE, BORNE)))
        couleurs[..., :3] *= (0.55 + 0.45 * ombre)[..., None]
        couleurs[~eau] = (1, 1, 1, 1)
        fig = plt.figure(figsize=(fig_w, fig_h), dpi=170)
        ax = fig.add_axes([0.03, 1.55 / fig_h, 0.94, (fig_h - 2.6) / fig_h])
        ax.imshow(couleurs, interpolation="nearest")
    else:
        # Même mise en page, plus de points par pouce ; la carte tombe exactement sur des pixels entiers.
        ppp = largeur / fig_w
        haut_fig = int(round(fig_h * ppp))
        fig = plt.figure(figsize=(fig_w, haut_fig / ppp), dpi=ppp)
        larg_px = int(round(0.94 * largeur))
        haut_px = int(round(larg_px * h / w))
        gauche_px = int(round(0.03 * largeur))
        bas_px = int(round((1.55 + (fig_h - 2.6 - haut_px / ppp) / 2) * ppp))
        ax = fig.add_axes([gauche_px / largeur, bas_px / haut_fig, larg_px / largeur, haut_px / haut_fig])
        couleurs = rendu_net(alt, eau, fond_habituel, res, larg_px, haut_px, bleu_rouge, norme)
        ax.imshow(couleurs, interpolation="nearest", extent=(-0.5, w - 0.5, h - 0.5, -0.5), aspect="auto")
    ax.set_xticks([]), ax.set_yticks([])
    for s in ax.spines.values():
        s.set_edgecolor("#c2c2c2")

    reliefs = an["reliefs"]
    taille = 11 if len(reliefs) <= 30 else (8 if len(reliefs) <= 80 else 6)
    for v, surf, cx, cy in (an["cercles"] if cercles else []):  # sans cercles par défaut depuis le 13/12/2026
        ax.plot(cx, cy, marker="o", ms=taille, mfc="none", mec="white", mew=2.6 if taille < 11 else 3.2)
        ax.plot(cx, cy, marker="o", ms=taille, mfc="none", mec="#191919", mew=1.1 if taille < 11 else 1.4)

    for prof, cx, cy, tx, ty in (an["etiquettes"] if etiquettes else []):  # sans étiquettes par défaut depuis le 14/12/2026
        ax.annotate(
            nombre(prof, langue) + " m",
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
    if courant is not None:  # sens du courant, arrondi au huitième de tour
        fleche = "↑↗→↘↓↙←↖"[int(((courant % 360) + 22.5) // 45) % 8]
        bande.text(w * 0.60, 0.5, T["courant"] + " " + fleche, ha="center", va="center", fontsize=13, color="#191919")

    fig.text(0.03, 1 - 0.32 / fig_h, titre, fontsize=19, fontweight="bold", color="#191919", va="top")
    fig.text(0.03, 1 - 0.72 / fig_h, T["sous_titre"] + (T["sous_titre_cercles"] if cercles else ""), fontsize=12.5, color="#666666", va="top")

    cax = fig.add_axes([0.10, 0.95 / fig_h, 0.80, 0.22 / fig_h])
    sm = plt.cm.ScalarMappable(norm=norme, cmap=bleu_rouge)
    cb = fig.colorbar(sm, cax=cax, orientation="horizontal")
    ticks = np.arange(-BORNE, BORNE + 0.01, 0.5 if BORNE <= 2 else 1.0)
    cb.set_ticks(ticks)
    cb.set_ticklabels([nombre(t, langue, signe_plus=True) + " m" for t in ticks])
    cb.ax.tick_params(labelsize=12, colors="#666666", length=3)
    cb.outline.set_edgecolor("#c2c2c2")
    fig.text(0.10, 0.50 / fig_h, T["creux"], fontsize=12.5, color="#191919", ha="left", va="center")
    fig.text(0.90, 0.50 / fig_h, T["haut"], fontsize=12.5, color="#191919", ha="right", va="center")
    fig.text(0.03, 0.14 / fig_h, T["source"], fontsize=10.5, color="#666666", va="center")
    fig.savefig(sortie, facecolor="white")
    print("image:", sortie, couleurs.shape)


def exporter(g, an, fichier):
    """Analyse au format JSON, pour scene_spot.py et pour vérifier une carte."""
    def rel(r):
        return {"valeur": round(r[0], 3), "surface_m2": round(float(r[1]), 2), "i": round(float(r[2]), 2), "j": round(float(r[3]), 2)}
    h, w = g["alt"].shape
    d = {
        "grille": {"largeur": w, "hauteur": h, "col0": g["col0"], "lig0": g["lig0"], "pas_x": g["pas_x"], "pas_y": g["pas_y"],
                   "x0": g["x0"], "y0": g["y0"], "crs": g["crs"], "fichier": g["fichier"].split("/")[-1]},
        "mailles_eau": int(g["eau"].sum()), "fond_habituel": round(an["fond_habituel"], 3), "borne": BORNE, "couleurs": COULEURS,
        "creux": [{"valeur": round(z[0], 3), "surface_m2": round(float(z[1]), 1), "i": z[2], "j": z[3]} for z in an["zones"]],
        "reliefs": [rel(r) for r in an["reliefs"]], "cercles": [rel(r) for r in an["cercles"]],
        "etiquettes": [{"valeur": round(e[0], 3), "i": e[1], "j": e[2], "texte_i": round(e[3], 2), "texte_j": round(e[4], 2)} for e in an["etiquettes"]],
    }
    with open(fichier, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
    print("analyse:", fichier)


def main():
    ap = argparse.ArgumentParser(description="Carte des écarts de profondeur (bathymétrie SPW, 50 cm)")
    ap.add_argument("dossier"), ap.add_argument("lon", type=float), ap.add_argument("lat", type=float)
    ap.add_argument("dx", type=float), ap.add_argument("dy", type=float)
    ap.add_argument("titre"), ap.add_argument("sortie")
    ap.add_argument("repere", nargs="?", default="")  # texte facultatif pointant le centre de la carte
    ap.add_argument("--langue", choices=sorted(TEXTES), default="fr")
    ap.add_argument("--largeur", type=int, default=LARGEUR_ORIGINE, help="largeur de l'image en pixels")
    ap.add_argument("--json", default="", help="fichier où écrire l'analyse")
    ap.add_argument("--borne", type=float, default=BORNE, help="échelle de couleur ± (m) ; 3 pour une fosse")
    ap.add_argument("--courant", type=float, default=None, help="cap du courant en degrés (0 = nord)")
    ap.add_argument("--cercles", action="store_true", help="entoure les reliefs isolés (carte d'origine) ; sans cette option, aucun cercle")
    ap.add_argument("--etiquettes", action="store_true", help="écrit la profondeur des creux les plus marqués (carte d'origine) ; sans cette option, aucune étiquette")
    a = ap.parse_args()

    g = lire_fenetre(a.dossier, a.lon, a.lat, a.dx, a.dy)
    print("fichier:", g["fichier"].split("/")[-1], "| maille (m):", g["res"], "| pixels d'eau:", int(g["eau"].sum()))
    an = analyser(g["alt"], g["eau"], g["res"])
    globals()["BORNE"] = a.borne
    dessiner(g, an, a.titre, a.sortie, a.repere, a.langue, a.largeur, a.courant, a.cercles, a.etiquettes)
    if a.json:
        exporter(g, an, a.json)


if __name__ == "__main__":
    main()
