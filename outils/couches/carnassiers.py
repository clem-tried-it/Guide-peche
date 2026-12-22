"""Couche « Carnassiers » : où le poisson peut se tenir selon la situation de débit. Une HYPOTHÈSE.

Usage :
    python3 -I carnassiers.py DOSSIER_TIF LON LAT DEMI_LARGEUR_M DEMI_HAUTEUR_M SORTIE
        [--courant DOSSIER] [--courant-essai] [--regles regles.json] [--ponts ponts.geojson]
        [--arrivees arrivees.json] [--niveau-eau 78.71] [--retex retex.csv --spot-retex MOT[,MOT]] [--sans-apercu]

    # la confluence Sambre–Meuse
    python3 -I carnassiers.py /home/claude/data/bathy 4.8710 50.4612 260 220 /home/claude/livraison/carnassiers \
        --courant /home/claude/livraison/courant --ponts /home/claude/livraison/donnees/ponts.geojson \
        --arrivees /home/claude/livraison/donnees/arrivees.json --spot-retex "Namur,Sambre-Meuse"

Principe : chaque zone vient d'une ligne de `regles.json` (règle écrite dans les documents de Clément, avec sa
source). Sans ligne, pas de zone ; retirer une ligne retire ses zones. L'outil ne connaît aucune règle par lui-même :
il calcule des champs mesurables (forme du fond, courant, géométrie) et applique les critères du fichier.

Champs, sur la grille « 2 m » du contrat (un pixel = 4 x 4 mailles du relevé) :
- du relevé (carte_ecarts.lire_fenetre) : profondeur, ecart, pente, courbure, rupture, rugosite, creux, dist_berge,
  dist_pile (trous du relevé entourés d'eau) ;
- de la géométrie du masque d'eau : pointe de la confluence (pointe de terre la plus aiguë), dist_aval_pointe ;
- des emprises de ponts (GeoJSON en Lambert 72) : sous_pont, dist_pont ; des arrivées publiables : dist_arrivee ;
- de la couche Courant (format du contrat, section 5) : intensite, classe, type, lisiere, dist_courant, dist_calme,
  dist_tire, dist_veine, dist_abri.

Sorties (contrat, section 5) : `carnassiers.png` (RGB 8 bits, 4 panneaux empilés : R = densité, G = règle dominante,
B = nombre de règles qui se recoupent), `carnassiers.json`, et un aperçu de contrôle par situation
(`apercu_<situation>.png`, à regarder avant de livrer ; il ne va pas sur la page).

Rien n'est inventé : aucune maille n'est modifiée, aucun point n'est ajouté. Aucun chiffre ni nom d'espèce dans les
textes destinés à l'écran. `--courant-essai` fabrique un courant d'essai (pour avancer sans la couche Courant) :
la sortie le dit et ne doit pas être publiée.
"""
import argparse
import json
import os
import sys
import warnings

import numpy as np

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(ICI))  # outils/ : carte_ecarts.py

SITUATIONS = ["etiage", "normal", "crue", "grosse_crue"]
NOMS_SITUATIONS = {"etiage": "étiage", "normal": "débit normal", "crue": "crue", "grosse_crue": "grosse crue"}
PAS = 4  # un pixel de couche = 4 x 4 mailles
NIVEAU_EAU = 78.71
CLASSES = {"hors": 0, "calme": 1, "moyen": 2, "tire": 3}
TYPES = {"principal": 0, "contre_courant": 1, "abritee": 2}
PILE_MAX_M2 = 400.0  # au-delà, un trou entouré d'eau est une île, donc une berge


# ---------------------------------------------------------------- outils de grille

def _blocs(a, remplissage=np.nan):
    """Découpe une grille de mailles en blocs de 4 x 4 : renvoie (H2, W2, 16)."""
    h, w = a.shape
    H2, W2 = -(-h // PAS), -(-w // PAS)
    b = np.full((H2 * PAS, W2 * PAS), remplissage, dtype=float)
    b[:h, :w] = a
    return b.reshape(H2, PAS, W2, PAS).swapaxes(1, 2).reshape(H2, W2, PAS * PAS)


def _reduire(a, masque, comment="moyenne"):
    """Passe un champ de la maille au pixel de 2 m, en ne comptant que les mailles du masque."""
    b = _blocs(np.where(masque, a, np.nan))
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", category=RuntimeWarning)
        if comment == "max":
            return np.nanmax(b, axis=2)
        if comment == "min":
            return np.nanmin(b, axis=2)
        return np.nanmean(b, axis=2)


def _distance(masque_cible, pas_m):
    """Distance (m) de chaque pixel au pixel vrai le plus proche ; infini s'il n'y en a aucun."""
    from scipy import ndimage

    if not masque_cible.any():
        return np.full(masque_cible.shape, np.inf)
    return ndimage.distance_transform_edt(~masque_cible) * pas_m


# ---------------------------------------------------------------- champs tirés du relevé et de la géométrie

def _bouts_d_eau(eau2, longueur_min=4):
    """Nombre de bouts par lesquels l'eau sort du cadre (suites d'eau le long du bord, d'au moins 8 m)."""
    bord = np.concatenate([eau2[0, :], eau2[1:, -1], eau2[-1, -2::-1], eau2[-2:0:-1, 0]]).astype(int)
    if bord.all():
        return 1
    if not bord.any():
        return 0
    k = int(np.argmin(bord))  # on part d'un pixel de terre pour ne couper aucune suite
    bord = np.roll(bord, -k)
    debuts = np.flatnonzero(np.diff(np.concatenate([[0], bord])) == 1)
    fins = np.flatnonzero(np.diff(np.concatenate([bord, [0]])) == -1)
    return int(((fins - debuts + 1) >= longueur_min).sum())


def _pointe(berge2, pas_m, rayons_m=(30.0,), part_min=0.68):
    """Pointe de la confluence = point de berge le plus entouré d'eau (pointe de terre la plus aiguë).

    berge2 : la terre sur la grille de 2 m (les piles n'en font pas partie : elles comptent comme de l'eau ici).
    Il faut d'abord une confluence : l'eau doit sortir du cadre par trois bouts au moins (deux arrivées, une sortie).
    Renvoie ((J, I), (axe_i, axe_j)) en pixels de 2 m, l'axe pointant de la terre vers l'eau (donc vers l'aval),
    ou (None, None) si aucune pointe assez aiguë (une berge droite voit 50 % d'eau autour d'elle).
    Limite : dans une confluence en T, les deux coins se valent ; l'aperçu marque la pointe retenue d'une croix.
    """
    from scipy import ndimage, signal

    eau2 = ~berge2
    H2, W2 = eau2.shape
    if _bouts_d_eau(eau2) < 3:
        return None, None
    parts = []
    for rayon in rayons_m:
        r = max(2, int(round(rayon / pas_m)))
        yy, xx = np.mgrid[-r:r + 1, -r:r + 1]
        disque = (xx * xx + yy * yy <= r * r).astype(float)
        num = signal.fftconvolve(eau2.astype(float), disque, mode="same")
        den = signal.fftconvolve(np.ones(eau2.shape), disque, mode="same")
        parts.append(num / np.maximum(den, 1e-9))
    part = np.minimum.reduce(parts)
    r = max(2, int(round(max(rayons_m) / pas_m)))
    rive = berge2 & ndimage.binary_dilation(eau2)
    dedans = np.zeros_like(eau2)
    m = r // 2
    dedans[m:H2 - m, m:W2 - m] = True
    cand = rive & dedans
    if not cand.any():
        return None, None
    score = np.where(cand, part, -1.0)
    J, I = np.unravel_index(int(np.argmax(score)), score.shape)
    if score[J, I] < part_min:
        return None, None
    etiq, _ = ndimage.label(~eau2)
    jj, ii = np.mgrid[0:H2, 0:W2]
    pres = (etiq == etiq[J, I]) & ((ii - I) ** 2 + (jj - J) ** 2 <= r * r)
    axe = np.array([I - ii[pres].mean(), J - jj[pres].mean()])
    n = float(np.hypot(*axe))
    if n < 1e-6:
        return None, None
    return (int(J), int(I)), (float(axe[0] / n), float(axe[1] / n))


def _emprises(ponts, calage, forme):
    """Dessine les emprises de ponts (polygones GeoJSON en Lambert 72) sur la grille des mailles."""
    from skimage.draw import polygon

    sous = np.zeros(forme, dtype=bool)
    n = 0
    if not ponts or not calage:
        return sous, n
    x0, y0, px, py = calage["x0"], calage["y0"], calage["pas_x"], calage["pas_y"]
    for f in ponts.get("features", []):
        g = f.get("geometry") or {}
        polys = g.get("coordinates", [])
        if g.get("type") == "Polygon":
            polys = [polys]
        elif g.get("type") != "MultiPolygon":
            continue
        touche = False
        for poly in polys:
            m = np.zeros(forme, dtype=bool)
            for k, anneau in enumerate(poly):
                a = np.asarray(anneau, dtype=float)
                cols = (a[:, 0] - x0) / px - 0.5
                ligs = (y0 - a[:, 1]) / py - 0.5
                rr, cc = polygon(ligs, cols, shape=forme)
                if k == 0:
                    m[rr, cc] = True
                else:
                    m[rr, cc] = False  # trou du polygone
            touche = touche or bool(m.any())
            sous |= m
        n += int(touche)
    return sous, n


def champs_du_fond(alt, eau, res, niveau_eau=NIVEAU_EAU, calage=None, ponts=None, arrivees=None, parametres=None):
    """Champs mesurables sur la grille de 2 m, tirés des mailles du relevé (aucune maille n'est modifiée).

    alt : altitudes en m DNG (NaN hors de l'eau sondée) ; eau : masque ; res : taille d'une maille en m.
    calage : {x0, y0, pas_x, pas_y} du coin nord-ouest (pour placer les ponts) ; ponts : GeoJSON d'emprises ;
    arrivees : contenu de arrivees.json (contrat, section 5).
    """
    from scipy import ndimage

    P = dict(parametres or {})
    eau = np.asarray(eau, dtype=bool)
    alt = np.where(eau, np.asarray(alt, dtype=float), np.nan)
    h, w = alt.shape
    pas_m = PAS * res
    eau2 = _blocs(eau.astype(float), 0.0).mean(axis=2) >= 0.5
    H2, W2 = eau2.shape
    f = {"eau": eau2, "pas_m": pas_m, "res": res, "niveau_eau": niveau_eau, "forme_mailles": (h, w)}

    # fond prolongé hors de l'eau par la maille sondée la plus proche (pour les filtres seulement)
    idx = ndimage.distance_transform_edt(~eau, return_distances=False, return_indices=True)
    prol = alt[idx[0], idx[1]]
    fond_habituel = float(np.nanmedian(alt[eau]))
    f["fond_habituel"] = fond_habituel
    f["profondeur"] = _reduire(niveau_eau - alt, eau)
    f["ecart"] = _reduire(alt - fond_habituel, eau)

    lisse = ndimage.gaussian_filter(prol, 1.0 / res)
    gy, gx = np.gradient(lisse, res)
    f["pente"] = _reduire(np.hypot(gx, gy) * 100.0, eau)
    courbure = ndimage.laplace(ndimage.gaussian_filter(prol, 2.0 / res)) / (res * res) * 100.0
    f["courbure"] = _reduire(courbure, eau)
    f["rupture"] = np.abs(f["courbure"])
    locale = ndimage.median_filter(prol, size=int(10 / res) + 1)
    f["rugosite"] = _reduire(np.abs(alt - locale), eau, "max")

    # berges et piles : un trou du relevé entouré d'eau et petit est une pile, le reste est une berge
    etiq, n = ndimage.label(~eau)
    piles = np.zeros_like(eau)
    if n:
        bord = np.unique(np.concatenate([etiq[0], etiq[-1], etiq[:, 0], etiq[:, -1]]))
        surfaces = np.bincount(etiq.ravel(), minlength=n + 1) * res * res
        petits = [k for k in range(1, n + 1) if k not in set(bord.tolist()) and surfaces[k] <= PILE_MAX_M2]
        if petits:
            piles = np.isin(etiq, petits)
    berge = ~eau & ~piles
    f["n_piles"] = int(ndimage.label(piles)[1])
    f["dist_berge"] = _reduire(_distance(berge, res), eau)
    f["dist_pile"] = _reduire(_distance(piles, res), eau, "min") if piles.any() else np.full((H2, W2), np.inf)

    # creux local, sur la grille de 2 m : fond voisin (médiane des pixels d'eau à 20 m à la ronde) moins fond
    alt2 = _reduire(alt, eau)
    alt2 = np.where(eau2, alt2, np.nan)
    k = 2 * int(round(20.0 / pas_m)) + 1
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", category=RuntimeWarning)
        voisin = ndimage.generic_filter(alt2, np.nanmedian, size=k, mode="constant", cval=np.nan)
    f["creux"] = voisin - alt2

    # pointe de la confluence
    berge2 = _blocs(berge.astype(float), 0.0).mean(axis=2) > 0.5
    pointe, axe = _pointe(berge2, pas_m, tuple(P.get("rayons_pointe_m", (30.0,))), P.get("part_eau_pointe_min", 0.68))
    f["pointe"], f["axe_pointe"] = pointe, axe
    f["dist_aval_pointe"] = np.full((H2, W2), np.inf)
    if pointe:
        jj, ii = np.mgrid[0:H2, 0:W2]
        di, dj = (ii - pointe[1]) * pas_m, (jj - pointe[0]) * pas_m
        aval = (di * axe[0] + dj * axe[1]) >= -pas_m
        f["dist_aval_pointe"] = np.where(aval & eau2, np.hypot(di, dj), np.inf)

    # ponts (emprises des tabliers)
    sous, n_ponts = _emprises(ponts, calage, (h, w))
    f["n_ponts"] = n_ponts
    f["sous_pont"] = _blocs(sous.astype(float), 0.0).mean(axis=2)
    f["dist_pont"] = _distance(f["sous_pont"] >= 0.5, pas_m)

    # arrivées d'égouts : seulement si la donnée est publiable (contrat) ; les bassins d'orage n'ont aucune règle
    f["dist_arrivee"] = np.full((H2, W2), np.inf)
    f["n_arrivees"] = 0
    eg = (arrivees or {}).get("egouts") or {}
    f["arrivees_publiables"] = eg.get("publiable") == "oui"
    if f["arrivees_publiables"] and eg.get("points"):
        cible = np.zeros((H2, W2), dtype=bool)
        for p in eg["points"]:
            J, I = int(p["j"] // PAS), int(p["i"] // PAS)
            if 0 <= J < H2 and 0 <= I < W2:
                cible[J, I] = True
                f["n_arrivees"] += 1
        f["dist_arrivee"] = _distance(cible, pas_m)

    for nom in ("profondeur", "ecart", "pente", "courbure", "rupture", "rugosite", "creux", "dist_berge"):
        f[nom] = np.where(eau2, f[nom], np.nan)
    return f


# ---------------------------------------------------------------- courant

def courant_essai(fond):
    """Courant D'ESSAI au format du contrat, pour avancer sans la couche Courant. Ce n'est pas un calcul.

    Plus vite loin des berges, quatre échelles pour les quatre situations, un contre-courant inventé juste à l'aval
    de la pointe et une zone abritée inventée autour des piles. À ne jamais publier.
    """
    eau = fond["eau"]
    H2, W2 = eau.shape
    d = np.where(eau, np.nan_to_num(fond["dist_berge"], nan=0.0), 0.0)
    base = d / (d + 8.0)
    base = base / max(float(base.max()), 1e-9)
    contre = eau & (fond["dist_aval_pointe"] <= 24.0)
    abri = eau & (fond["dist_pile"] <= 12.0) & ~contre
    c = np.zeros((4 * H2, W2, 3), dtype=np.uint8)
    z = np.zeros((4 * H2, W2, 3), dtype=np.uint8)
    for n, echelle in enumerate((0.15, 0.35, 0.70, 1.00)):
        v = np.where(contre | abri, 0.12, 1.0) * base * echelle
        vmax = max(float(v[eau].max()), 1e-9)
        s = slice(n * H2, (n + 1) * H2)
        c[s, :, 0] = np.where(eau, 255, 128)
        c[s, :, 1] = 128
        c[s, :, 2] = np.where(eau, 1 + np.rint(254 * v), 0)
        z[s, :, 0] = np.where(eau, np.where(v >= 0.75 * vmax, 255, np.where(v >= 0.40 * vmax, 170, 85)), 0)
        z[s, :, 1] = np.where(contre, 128, np.where(abri, 255, 0))
    return c, z


def lire_courant(dossier, forme2):
    """Lit courant.png, courant_zones.png et courant.json (contrat, section 5) et contrôle leur taille."""
    from PIL import Image

    H2, W2 = forme2
    images = []
    for nom in ("courant.png", "courant_zones.png"):
        im = Image.open(os.path.join(dossier, nom))
        if im.mode != "RGB":
            im = im.convert("RGB")
        a = np.asarray(im)
        if a.shape != (4 * H2, W2, 3):
            sys.exit(f"{nom} : taille {a.shape[1]} x {a.shape[0]}, attendu {W2} x {4 * H2} (grille de 2 m du contrat)")
        images.append(a)
    meta = {}
    chemin = os.path.join(dossier, "courant.json")
    if os.path.exists(chemin):
        meta = json.load(open(chemin, encoding="utf-8"))
    return images[0], images[1], meta


CODES_CONFLUENCE = (40, 120, 200, 240)   # stagnation, décollement, cisaillement, récupération (courant_zones.png, B)


def zone_confluence(zb, pas_m, elargir_m=8.0, rayon_pointe_m=40.0):
    """Zone hydrodynamique de la confluence, lue dans le canal B de courant_zones.png (zones de Best, 1987) :
    stagnation, décollement, cisaillement et récupération, élargis de 8 m, plus 40 m autour de la stagnation (la
    pointe). La vitesse maximale (milieu du chenal) et la déviation (entrée des rivières) n'en font pas partie."""
    from scipy import ndimage

    zb = np.asarray(zb)
    m = np.isin(zb, CODES_CONFLUENCE)
    if m.any():
        m = ndimage.binary_dilation(m, structure=np.ones((3, 3), bool), iterations=max(int(round(elargir_m / pas_m)), 1))
    stag = zb == 40
    if stag.any():
        m |= ndimage.distance_transform_edt(~stag) * pas_m <= rayon_pointe_m
    return m


def lire_cisaillement(dossier, forme2):
    """cisaillement.png (contrat V2) s'il existe : R = force relative, G = 255 côté lent."""
    from PIL import Image

    chemin = os.path.join(dossier, "cisaillement.png")
    if not os.path.exists(chemin):
        return None
    a = np.asarray(Image.open(chemin).convert("RGB"))
    if a.shape != (4 * forme2[0], forme2[1], 3):
        sys.exit(f"cisaillement.png : taille {a.shape[1]} x {a.shape[0]}, attendu {forme2[1]} x {4 * forme2[0]}")
    return a


def champs_du_courant(img_courant, img_zones, n, fond, img_cis=None):
    """Champs de la situation numéro n, lus dans les images de la couche Courant (et cisaillement.png s'il existe)."""
    from scipy import ndimage

    eau2, pas_m = fond["eau"], fond["pas_m"]
    H2 = eau2.shape[0]
    pc = img_courant[n * H2:(n + 1) * H2]
    pz = img_zones[n * H2:(n + 1) * H2]
    eau_c = (pc[..., 2] > 0) & eau2
    inten = np.where(eau_c, (pc[..., 2].astype(float) - 1.0) / 254.0, np.nan)
    classe = np.where(eau_c, np.rint(pz[..., 0] / 85.0), 0).astype(int)
    type_ = np.where(eau_c, np.rint(pz[..., 1] / 127.5), 0).astype(int)
    ref = float(np.nanpercentile(inten[eau_c], 90)) if eau_c.any() else 0.0
    ref = max(ref, 0.02)
    k = 2 * int(round(4.0 / pas_m)) + 1
    haut = ndimage.maximum_filter(np.where(eau_c, inten, -np.inf), size=k)
    bas = ndimage.minimum_filter(np.where(eau_c, inten, np.inf), size=k)
    lisiere = np.where(eau_c, (haut - bas) / ref, np.nan)
    veine = eau_c & (type_ == TYPES["principal"]) & (classe >= CLASSES["moyen"])
    zb = pz[..., 2]
    if img_cis is not None:
        pc2 = img_cis[n * H2:(n + 1) * H2]
        force = np.where(eau_c, pc2[..., 0].astype(float) / 255.0, np.nan)
        lent = eau_c & (pc2[..., 0] > 0) & (pc2[..., 1] == 255)
        bande = eau_c & (pc2[..., 0] > 0)
    else:
        force = np.where(eau_c, 0.0, np.nan)
        lent = bande = np.zeros_like(eau_c)
    v2 = {
        "cisaillement": force, "cote_lent": np.where(eau_c, lent.astype(float), np.nan),
        "dist_cisaillement": _distance(bande, pas_m),
        "dist_cote_rapide": _distance(bande & ~lent, pas_m),
        "zone_confluence": np.where(eau_c, zone_confluence(zb, pas_m).astype(float), np.nan),
        "best_decollement": np.where(eau_c, (zb == 120).astype(float), np.nan),
        "best_stagnation": np.where(eau_c, (zb == 40).astype(float), np.nan),
    }
    return {**v2,
        "intensite": inten, "classe": classe, "type": type_, "lisiere": lisiere,
        "dist_courant": _distance(eau_c & (classe >= CLASSES["moyen"]), pas_m),
        "dist_calme": _distance(eau_c & (classe == CLASSES["calme"]), pas_m),
        "dist_tire": _distance(eau_c & (classe == CLASSES["tire"]), pas_m),
        "dist_veine": _distance(veine, pas_m),
        "dist_abri": _distance(eau_c & (type_ != TYPES["principal"]), pas_m),
    }


# ---------------------------------------------------------------- règles

def evaluer(critere, champs):
    """Applique un critère de regles.json aux champs ; renvoie un masque. Un champ inconnu est une erreur."""
    if "tous" in critere:
        m = None
        for c in critere["tous"]:
            e = evaluer(c, champs)
            m = e if m is None else (m & e)
        return m
    if "un_de" in critere:
        m = None
        for c in critere["un_de"]:
            e = evaluer(c, champs)
            m = e if m is None else (m | e)
        return m
    if "sauf" in critere:
        return ~evaluer(critere["sauf"], champs)
    nom = critere["champ"]
    if nom not in champs:
        raise ValueError(f"regles.json : champ inconnu « {nom} »")
    v = champs[nom]
    if "dans" in critere:
        noms = CLASSES if nom == "classe" else TYPES if nom == "type" else None
        if noms is None:
            raise ValueError(f"regles.json : « dans » ne s'applique qu'à classe et type (champ « {nom} »)")
        return np.isin(v, [noms[x] for x in critere["dans"]])
    with np.errstate(invalid="ignore"):
        m = ~np.isnan(v)  # un champ inconnu au pixel (hors de l'eau, par exemple) ne remplit aucun critère
        if "min" in critere:
            m = m & (v >= critere["min"])
        if "max" in critere:
            m = m & (v <= critere["max"])
    return m


def _poids(regle, situation):
    p = regle.get("poids", 1)
    return float(p.get(situation, 0) if isinstance(p, dict) else p)


def zone_de_regle(regle, champs, eau2, pas_m, surface_min_m2):
    """Zone d'une règle dans une situation : critère, puis élargissement et retrait des miettes."""
    from scipy import ndimage

    m = evaluer(regle["critere"], champs) & eau2
    carre = np.ones((3, 3), dtype=bool)
    tours = int(round(regle.get("elargir_m", 0) / pas_m))
    if tours > 0 and m.any():
        m = ndimage.binary_dilation(m, structure=carre, iterations=tours) & eau2
    mini = regle.get("surface_min_m2", surface_min_m2)
    if mini and m.any():
        etiq, n = ndimage.label(m, structure=carre)
        tailles = np.bincount(etiq.ravel(), minlength=n + 1) * pas_m * pas_m
        m = np.isin(etiq, [k for k in range(1, n + 1) if tailles[k] >= mini])
    return m


def calculer(fond, img_courant, img_zones, regles, img_cis=None):
    """Densité, règle dominante et nombre de règles, pour les quatre situations.

    Densité = somme des poids des règles actives au pixel, rapportée à `densite_pleine` (réglage fixe : retirer une
    règle ne change rien ailleurs que dans ses propres zones). Dominante = la règle active de plus fort poids
    (à égalité, la première du fichier).
    """
    eau2, pas_m = fond["eau"], fond["pas_m"]
    H2, W2 = eau2.shape
    P = regles.get("parametres", {})
    pleine = float(P.get("densite_pleine", 6))
    seuil = float(P.get("densite_min", 0))   # en dessous, rien n'est dessiné (une règle de berge seule reste discrète)
    mini = float(P.get("surface_min_m2", 0))
    image = np.zeros((4 * H2, W2, 3), dtype=np.uint8)
    masques = {r["id"]: np.zeros((4, H2, W2), dtype=bool) for r in regles["regles"] if r.get("situations")}
    fixes = {k: v for k, v in fond.items() if isinstance(v, np.ndarray) and v.shape == eau2.shape}
    for n, situation in enumerate(SITUATIONS):
        champs = dict(fixes)
        champs.update(champs_du_courant(img_courant, img_zones, n, fond, img_cis=img_cis))
        somme = np.zeros((H2, W2))
        nombre = np.zeros((H2, W2), dtype=int)
        meilleur = np.zeros((H2, W2))
        dominante = np.zeros((H2, W2), dtype=int)
        for r in regles["regles"]:
            poids = _poids(r, situation)
            if situation not in r.get("situations", []) or poids <= 0:
                continue
            m = zone_de_regle(r, champs, eau2, pas_m, mini)
            masques[r["id"]][n] = m
            somme += poids * m
            nombre += m
            prend = m & (poids > meilleur)
            dominante[prend] = r["id"]
            meilleur[prend] = poids
        s = slice(n * H2, (n + 1) * H2)
        actif = (nombre > 0) & (somme >= seuil)
        image[s, :, 0] = np.where(actif, np.clip(np.rint(255.0 * somme / pleine), 1, 255), 0)
        image[s, :, 1] = np.where(actif, dominante, 0)
        image[s, :, 2] = np.where(actif, np.minimum(nombre, 255), 0)
    return {"image": image, "masques": masques, "fond": fond}


# ---------------------------------------------------------------- écriture

def _meta(res, regles, infos):
    fond = res["fond"]
    eau2 = fond["eau"]
    H2, W2 = eau2.shape
    msg = regles.get("messages", {})
    liste, inactives = [], []
    trous = {"fr": list(regles["trous"]["fr"]), "en": list(regles["trous"]["en"])}
    for r in regles["regles"]:
        ligne = {"id": r["id"], "titre": r["titre"], "source": r["source"]["affichage"]["fr"],
                 "source_en": r["source"]["affichage"]["en"], "situations": r.get("situations", []),
                 "solidite": r["source"].get("solidite", ""), "a_verifier": bool(r.get("a_verifier", False))}
        if not r.get("situations"):
            ligne["raison"] = r.get("raison_inactive", {"fr": "", "en": ""})
            inactives.append(ligne)
            continue
        ligne["zones_ici"] = bool(res["masques"][r["id"]].any())
        if r.get("explique"):                      # la phrase dite par l'analyse automatique de la 3D
            ligne["explique"] = r["explique"]
        liste.append(ligne)
        if not ligne["zones_ici"]:
            vide = r.get("si_vide") or msg.get(r.get("si_vide_message", ""))
            if not vide and "regle_vide" in msg:
                vide = {k: msg["regle_vide"][k].format(titre=r["titre"][k]) for k in ("fr", "en")}
            if vide:
                trous["fr"].append(vide["fr"])
                trous["en"].append(vide["en"])
    if fond.get("n_ponts", 0) and not fond.get("n_piles", 0) and "sans_pile" in msg:
        trous["fr"].append(msg["sans_pile"]["fr"])
        trous["en"].append(msg["sans_pile"]["en"])
    controle = []
    n_eau = max(int(eau2.sum()), 1)
    for n, s in enumerate(SITUATIONS):
        p = res["image"][n * H2:(n + 1) * H2]
        controle.append({"id": s, "part_eau_couverte": round(float((p[..., 0] > 0).sum()) / n_eau, 4),
                         "part_eau_deux_regles_ou_plus": round(float((p[..., 2] >= 2).sum()) / n_eau, 4),
                         "pixels_par_regle": {str(k): int(m[n].sum()) for k, m in res["masques"].items() if m[n].any()}})
    infos = dict(infos or {})
    validation = infos.pop("validation", None) or msg.get("validation_inconnue") or {"fr": "", "en": ""}
    meta = {
        "mot": {"fr": "hypothèse", "en": "hypothesis"},
        "regles": liste,
        "trous": trous,
        "methode": regles["methode"],
        "validation": validation,
        "regles_inactives": inactives,
        "grille": {"W2": W2, "H2": H2, "pas_m": fond["pas_m"], "situations": SITUATIONS},
        "controle": {"par_situation": controle, "pointe_pixel_2m": fond.get("pointe"),
                     "ponts": fond.get("n_ponts", 0), "piles": fond.get("n_piles", 0),
                     "arrivees": fond.get("n_arrivees", 0), "arrivees_publiables": fond.get("arrivees_publiables", False)},
    }
    meta.update(infos)
    return meta


COULEURS = ["#e6194b", "#3cb44b", "#4363d8", "#f58231", "#911eb4", "#00a7b5", "#f032e6", "#7a9a01", "#c2185b",
            "#008080", "#9a6324", "#800000", "#5b7fff", "#808000", "#ff7f50", "#000075"]


def apercu(res, regles, n, chemin, sous_titre=""):
    """Image de contrôle d'une situation (pas pour la page) : zones teintées par règle dominante, sur la profondeur."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import to_rgb
    from matplotlib.patches import Patch

    fond = res["fond"]
    eau2 = fond["eau"]
    H2, W2 = eau2.shape
    p = res["image"][n * H2:(n + 1) * H2]
    prof = np.nan_to_num(fond["profondeur"], nan=0.0)
    gris = 0.93 - 0.45 * np.clip(prof / max(float(np.nanmax(prof)), 0.1), 0, 1)
    rvb = np.dstack([gris, gris, gris])
    rvb[~eau2] = (1.0, 1.0, 1.0)
    par_id = {r["id"]: r for r in regles["regles"]}
    n_eau = max(int(eau2.sum()), 1)
    legende = []
    for k in [int(x) for x in np.unique(p[..., 1]) if x]:
        coul = np.array(to_rgb(COULEURS[(k - 1) % len(COULEURS)]))
        m = p[..., 1] == k
        a = (0.45 + 0.55 * p[..., 0][m] / 255.0)[:, None]
        rvb[m] = rvb[m] * (1 - a) + coul * a
        part = 100.0 * res["masques"][k][n].sum() / n_eau
        legende.append(Patch(color=coul, label=f"{k}. {par_id[k]['titre']['fr']} ({part:.1f} % de l'eau)"))
    for k, m in res["masques"].items():  # règles actives mais jamais dominantes
        if m[n].any() and not (p[..., 1] == k).any():
            legende.append(Patch(color="#bbbbbb", label=f"{k}. {par_id[k]['titre']['fr']} (jamais dominante)"))
    fig = plt.figure(figsize=(13.5, 13.5 * H2 / W2 * 0.62 + 2.2), dpi=100)
    ax = fig.add_axes([0.01, 0.02, 0.66, 0.90])
    ax.imshow(rvb, interpolation="nearest")
    recoupe = p[..., 2] >= 2
    if recoupe.any():
        ax.contour(recoupe.astype(float), levels=[0.5], colors="k", linewidths=0.5)
    if fond.get("pointe"):
        J, I = fond["pointe"]
        ax.plot([I], [J], marker="+", color="k", ms=9, mew=1.2)
    ax.set_xticks([])
    ax.set_yticks([])
    couvert = 100.0 * (p[..., 0] > 0).sum() / n_eau
    fig.suptitle(f"Carnassiers — hypothèse — {NOMS_SITUATIONS[SITUATIONS[n]]}  ·  {couvert:.0f} % de l'eau couverte"
                 f"  ·  trait noir : au moins deux règles  ·  + : pointe trouvée\n{sous_titre}", fontsize=11, x=0.34, y=0.985)
    if legende:
        fig.legend(handles=legende, loc="center left", bbox_to_anchor=(0.675, 0.5), fontsize=9, frameon=False)
    fig.savefig(chemin)
    plt.close(fig)


def ecrire(res, regles, dossier, apercus=True, infos=None, sous_titre=""):
    """Écrit carnassiers.png, carnassiers.json et, sauf demande contraire, un aperçu par situation."""
    from PIL import Image

    os.makedirs(dossier, exist_ok=True)
    Image.fromarray(res["image"], "RGB").save(os.path.join(dossier, "carnassiers.png"), optimize=True)
    meta = _meta(res, regles, infos)
    with open(os.path.join(dossier, "carnassiers.json"), "w", encoding="utf-8") as fh:
        json.dump(meta, fh, ensure_ascii=False, indent=1)
        fh.write("\n")
    if apercus:
        for n, s in enumerate(SITUATIONS):
            apercu(res, regles, n, os.path.join(dossier, f"apercu_{s}.png"), sous_titre)
    return meta


def _validation(regles, chemin, mots):
    """Message de validation locale, d'après retex.csv : aucune sortie ici, ou des sorties pas encore exploitées."""
    import csv

    msg = regles.get("messages", {})
    if not chemin or not os.path.exists(chemin) or not mots:
        return msg.get("validation_inconnue"), None
    mots = [m.strip().lower() for m in mots.split(",") if m.strip()]
    total = ici = 0
    with open(chemin, encoding="utf-8") as fh:
        for ligne in csv.DictReader(fh):
            total += 1
            texte = " ".join(str(ligne.get(k, "")) for k in ("Spot", "Riviere", "Poste", "Remarques")).lower()
            ici += any(m in texte for m in mots)
    return msg.get("validation_existe" if ici else "validation_aucune"), {"sorties": total, "sorties_ici": ici}


def main():
    ap = argparse.ArgumentParser(description="Couche « Carnassiers » (hypothèse) à partir de regles.json")
    ap.add_argument("dossier_tif")
    ap.add_argument("lon", type=float)
    ap.add_argument("lat", type=float)
    ap.add_argument("demi_largeur", type=float)
    ap.add_argument("demi_hauteur", type=float)
    ap.add_argument("sortie")
    ap.add_argument("--courant", help="dossier de la couche Courant (courant.png, courant_zones.png, courant.json)")
    ap.add_argument("--courant-essai", action="store_true", help="courant d'essai inventé : à ne pas publier")
    ap.add_argument("--regles", default=os.path.join(ICI, "regles.json"))
    ap.add_argument("--ponts", help="GeoJSON des emprises de ponts, en Lambert 72")
    ap.add_argument("--arrivees", help="arrivees.json (contrat, section 5)")
    ap.add_argument("--niveau-eau", type=float, default=NIVEAU_EAU)
    ap.add_argument("--retex", default=os.path.join(os.path.dirname(os.path.dirname(ICI)), "data", "retex.csv"))
    ap.add_argument("--spot-retex", help="mots (séparés par des virgules) qui désignent ce spot dans retex.csv")
    ap.add_argument("--sans-apercu", action="store_true")
    a = ap.parse_args()
    if bool(a.courant) == bool(a.courant_essai):
        sys.exit("Donner --courant DOSSIER ou --courant-essai (l'un ou l'autre).")

    import carte_ecarts as ce

    regles = json.load(open(a.regles, encoding="utf-8"))
    g = ce.lire_fenetre(a.dossier_tif, a.lon, a.lat, a.demi_largeur, a.demi_hauteur)
    calage = {"x0": g["x0"], "y0": g["y0"], "pas_x": g["pas_x"], "pas_y": g["pas_y"]}
    ponts = json.load(open(a.ponts, encoding="utf-8")) if a.ponts else None
    arrivees = json.load(open(a.arrivees, encoding="utf-8")) if a.arrivees else None
    fond = champs_du_fond(g["alt"], g["eau"], g["res"], a.niveau_eau, calage, ponts, arrivees, regles.get("parametres"))
    H2, W2 = fond["eau"].shape
    print(f"grille de 2 m : {W2} x {H2} ; pointe (pixel J, I) : {fond['pointe']} ; ponts : {fond['n_ponts']} ; "
          f"piles : {fond['n_piles']} ; arrivées publiables : {fond['n_arrivees']}")
    infos = {"cadre": {"lon": a.lon, "lat": a.lat, "demi_largeur_m": a.demi_largeur, "demi_hauteur_m": a.demi_hauteur,
                       "niveau_eau_m_dng": a.niveau_eau, "w": int(g["alt"].shape[1]), "h": int(g["alt"].shape[0])}}
    if a.courant_essai:
        c, z = courant_essai(fond)
        infos["courant"] = {"niveau": "essai", "note": regles.get("messages", {}).get("courant_essai")}
        sous_titre = "COURANT D'ESSAI INVENTÉ : image à ne pas publier"
    else:
        c, z, mc = lire_courant(a.courant, (H2, W2))
        cis = lire_cisaillement(a.courant, (H2, W2))
        infos["courant"] = {"niveau": mc.get("niveau", "inconnu"), "dossier": a.courant,
                            "definitif": os.path.exists(os.path.join(a.courant, "PRET"))}
        sous_titre = f"courant : niveau {infos['courant']['niveau']}" + ("" if infos["courant"]["definitif"] else " (provisoire)")
    validation, compte = _validation(regles, a.retex, a.spot_retex)
    infos["validation"] = validation
    if compte:
        infos["retex"] = compte
    res = calculer(fond, c, z, regles, img_cis=None if a.courant_essai else cis)
    meta = ecrire(res, regles, a.sortie, apercus=not a.sans_apercu, infos=infos, sous_titre=sous_titre)
    for s in meta["controle"]["par_situation"]:
        print(f"{s['id']:12s} eau couverte {100 * s['part_eau_couverte']:5.1f} % ; deux règles ou plus "
              f"{100 * s['part_eau_deux_regles_ou_plus']:5.1f} % ; pixels par règle {s['pixels_par_regle']}")
    print("règles sans zone ici :", [r["id"] for r in meta["regles"] if not r["zones_ici"]])


if __name__ == "__main__":
    main()
