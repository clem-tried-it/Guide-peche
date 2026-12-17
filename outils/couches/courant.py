"""Couche « Courant » d'un spot : une TENDANCE tirée du fond relevé et des débits mesurés. Pas une mesure.

Usage (confluence Sambre–Meuse) :
    python3 -I outils/couches/courant.py DOSSIER_TIF 4.8710 50.4612 260 220 SORTIE --historique data/historique.csv \
        --entree sambre:290 --entree meuse:215 --sortie 60 [--niveau-b --travail DOSSIER] [--niveau-eau 78.71]
        [--prolongement 600] [--arrivees arrivees.json --debit-arrivee 0.5] [--cas NOM:sambre=Q,meuse=Q]

Arguments : dossier du GeoTIFF, longitude, latitude, demi-largeur et demi-hauteur du cadre (m), dossier de sortie.
--entree NOM:CAP  un bras par lequel l'eau entre : nom de la rivière (celui de situations.py) et cap du bout du bras vu du
                  centre du cadre (degrés, 0 = nord, 90 = est). --sortie CAP : le bras par lequel elle sort.
                  Sans ces options, l'outil liste les bouts ouverts qu'il a trouvés, avec leur cap.
--niveau-b        tente le calcul 2D (courant_2d.c) et ne le garde que s'il passe ses trois critères.

Niveau A (toujours calculé). Le débit de chaque entrée est réparti selon la profondeur relevée : la « débitance »
  d'une maille vaut h^(5/3) (plus d'eau = moins de frein), réduite près des berges (rayon hydraulique h·d/(h+d), d =
  distance à la berge). On résout div(T grad H) = 0 sur les mailles d'eau de 2 m, du cadre jusqu'à 600 m plus loin dans
  chaque bras : le débit est conservé par construction, le courant contourne les piles et les îlots, il ralentit sur
  les hauts-fonds et aux bords. Ce calcul ne connaît pas l'élan de l'eau : pas de contre-courant, et dans un coude il
  ne pousse pas l'eau vers l'extérieur. Abris par règle géométrique, en remontant le courant depuis chaque maille :
  derrière un trou du relevé entouré d'eau (pile, îlot) sur 5 fois sa largeur ; derrière une avancée de berge prise
  de face, sur 20 m ; derrière un relief du fond d'au moins 25 cm, dans son « ombre » de pente 1 pour 8.
Niveau B (option). Équations de Saint-Venant 2D à toit rigide (le niveau de l'eau est supposé plat : nombre de Froude
  très petit), maille de 2 m, frottement de Manning supposé (non calé), sans modèle de turbulence. Les contre-courants
  viennent du calcul. Gardé seulement si : débit sortant = débit entrant à 2 % près, calcul stable, zones de retour
  au même endroit quand le frottement change de ± 30 %.

Sorties (format du contrat) : courant.png, courant_zones.png, courant.json, apercu_<situation>.png.
Aucun chiffre de vitesse n'est écrit : trois classes (calme, moyen, ça tire) et une intensité relative.
"""
import argparse
import heapq
import json
import math
import os
import shutil
import subprocess
import sys
import time

import numpy as np
from scipy import ndimage
from scipy.sparse import coo_array
from scipy.sparse.linalg import splu

ICI = os.path.dirname(os.path.abspath(__file__))
SITUATIONS = ("etiage", "normal", "crue", "grosse_crue")
BLOC = 4                 # un pixel de couche = 4 x 4 mailles du relevé
H_MIN = 0.10             # profondeur minimale comptée (m)
BANDE = 3                # épaisseur des bandes d'entrée et de sortie (mailles de 2 m)
ABRI_TROU = 5.0          # abri derrière une pile : 5 fois sa largeur (supposé)
ABRI_BERGE_M = 20.0      # abri derrière une avancée de berge (supposé)
ABRI_PENTE = 8.0         # ombre d'un relief du fond : pente 1 pour 8 (supposé)
RELIEF_MIN_M = 0.25      # relief compté à partir de 25 cm (comme carte_ecarts.py)
PORTEE_M = 40.0          # on ne remonte pas le courant plus loin pour chercher un abri
FREIN_ABRI = 0.3         # niveau A : vitesse derrière un obstacle = 0,3 fois la vitesse sans obstacle (supposé)
EAU_MORTE = 0.10         # sous 10 % de la vitesse de référence de la situation : eau morte
SEUIL_MOYEN, SEUIL_TIRE = 0.50, 0.85   # classes : parts de la vitesse de référence de la situation (centile 98 du cadre)
ZONE_MIN_MAILLES = 4      # une zone abritée de moins de 4 pixels (16 m²) n'est pas dessinée
MANNING = 0.030          # niveau B : frottement supposé (s/m^(1/3)), non calé
C_REL = 2.0              # niveau B : célérité artificielle = 2 fois la vitesse de référence (n'agit pas sur le résultat établi)
CFL = 0.45               # niveau B : nombre de Courant
ORDRE = 2                # niveau B : advection amont d'ordre deux à pente limitée (1 = ordre un, qui lisse les remous)
MELANGE = 0.5            # niveau B : coefficient de mélange turbulent d'Elder, supposé (0 = sans viscosité)
TRAVERSEES = 4.0         # niveau B : durée simulée, en temps de traversée du domaine (volume / débit)
TRAVERSEES_SENSIBILITE = 2.0   # niveau B : durée des calculs à frottement modifié, qui repartent du calcul de base
RESIDU_MAX = 0.05        # niveau B : écart relatif maximal entre les deux dernières moyennes pour dire « stable »
SEUIL_RETOUR = 0.02      # contre-courant : vitesse à rebours du sens général d'au moins 2 % de la vitesse de référence
RECOUVREMENT_MIN = 0.60  # zones de retour « au même endroit » : 60 % de chacune à moins de 4 m de l'autre
RETOUR_MIN_MAILLES = 10  # un contre-courant de moins de 10 pixels (40 m²) n'est ni dessiné ni compté comme notable

TEXTES = {
    "mot": {"fr": "Tendance", "en": "Trend"},
    "info": {"fr": "Tendance calculée d'après la forme du fond et le débit. Pas une mesure.",
             "en": "Trend worked out from the shape of the riverbed and the flow. Not a measurement."},
    "classes": {"fr": ["calme", "moyen", "ça tire"], "en": ["calm", "medium", "strong pull"]},
    "types": {"fr": {"retour": "contre-courant", "abri": "zone abritée ou morte"},
              "en": {"retour": "return current", "abri": "sheltered or dead water"}},
    "methode": {
        "A": {"fr": "Le débit mesuré est réparti selon la profondeur du relevé : plus il y a d'eau, moins le fond "
                    "freine ; le fond et les bords ralentissent ; les abris derrière les piles, les avancées de berge "
                    "et les reliefs suivent une règle géométrique.",
              "en": "The measured flow is shared out according to the surveyed depth: deeper water is slowed less; "
                    "the bed and the banks slow it down; shelters behind piers, bank outcrops and bed features "
                    "follow a geometric rule."},
        "B": {"fr": "Calcul d'écoulement en deux dimensions sur le fond relevé, à la maille de deux mètres, non calé : "
                    "le frottement et le mélange de l'eau sont supposés ; eaux mortes et contre-courants viennent du "
                    "calcul, les abris derrière les reliefs du fond d'une règle géométrique.",
              "en": "Two-dimensional flow calculation over the surveyed bed, on a two-metre grid, not calibrated: "
                    "friction and mixing are assumed; dead water and return currents come from the calculation, "
                    "shelters behind bed features from a geometric rule."}},
    "niveau_dit": {
        "A": {"fr": "Niveau A : répartition du débit selon la profondeur, sans calcul d'écoulement ; aucun "
                    "contre-courant calculé.",
              "en": "Level A: flow shared out by depth, with no flow calculation; no return current computed."},
        "B": {"fr": "Niveau B : calcul d'écoulement en deux dimensions, non calé.",
              "en": "Level B: two-dimensional flow calculation, not calibrated."}},
    "plus_loin": {"fr": "Pour passer de la tendance à une valeur : un calage sur des vitesses mesurées sur place, les "
                        "niveaux d'eau mesurés en amont et en aval, et un frottement du fond réglé sur ces mesures.",
                  "en": "To go from a trend to actual values: calibration against flow speeds measured on site, water "
                        "levels measured upstream and downstream, and a bed friction tuned to those measurements."},
    "constat_sans_retour": {
        "fr": "Le calcul ne trouve aucun contre-courant dans ce cadre : l'eau ralentit derrière la pointe et le long "
              "des berges, sans repartir vers l'amont.",
        "en": "The calculation finds no return current in this frame: the water slows down behind the point and "
              "along the banks, without flowing back upstream."},
    "constat_retour": {
        "fr": "Les contre-courants dessinés viennent du calcul ; ils restent au même endroit quand le frottement "
              "supposé change.",
        "en": "The return currents shown come from the calculation; they stay in the same place when the assumed "
              "friction changes."},
    "situations": {"fr": {"etiage": "eaux basses", "normal": "débit habituel", "crue": "crue",
                          "grosse_crue": "grosse crue"},
                   "en": {"etiage": "low water", "normal": "usual flow", "crue": "high water",
                          "grosse_crue": "major flood"}},
}


# ------------------------------------------------------------------------------------------------ lecture et domaine

def grille_2m(alt, bloc=BLOC):
    """Moyenne des mailles sondées par bloc de 4 x 4 ; NaN si moins de la moitié du bloc est sondée."""
    h, w = alt.shape
    H2, W2 = math.ceil(h / bloc), math.ceil(w / bloc)
    a = np.full((H2 * bloc, W2 * bloc), np.nan, dtype="float64")
    a[:h, :w] = alt
    b = a.reshape(H2, bloc, W2, bloc)
    n = np.isfinite(b).sum(axis=(1, 3))
    z = np.nansum(b, axis=(1, 3)) / np.maximum(n, 1)
    z[n < bloc * bloc // 2] = np.nan
    return z


def lire_domaine(dossier, lon, lat, dx, dy, prolongement=600.0, niveau=78.71, bloc=BLOC):
    """Lit le cadre (mêmes mailles que carte_ecarts.py) et ses alentours, puis construit le domaine de calcul.

    bloc : mailles du relevé (50 cm) par maille de calcul ; 4 = 2 m (grille des couches), 3 = 1,5 m, 2 = 1 m.
    """
    import rasterio
    from rasterio.windows import Window
    sys.path.insert(0, os.path.join(ICI, ".."))
    import carte_ecarts
    f = carte_ecarts.lire_fenetre(dossier, lon, lat, dx, dy)
    h, w = f["alt"].shape
    marge = int(math.ceil((prolongement + 40.0) / f["res"] / bloc)) * bloc
    H2, W2 = math.ceil(h / bloc), math.ceil(w / bloc)
    with rasterio.open(f["fichier"]) as src:
        a = src.read(1, window=Window(f["col0"] - marge, f["lig0"] - marge, W2 * bloc + 2 * marge, H2 * bloc + 2 * marge),
                     boundless=True, masked=True, fill_value=src.nodata)
        a = np.ma.masked_invalid(a.astype("float64"))
        if src.nodata is not None:
            a = np.ma.masked_equal(a, src.nodata)
        a = np.ma.masked_less(a, -1000).filled(np.nan)
    # hors du cadre exact (bord droit ou bas quand w ou h n'est pas multiple de 4), on garde ce que dit le relevé
    z = grille_2m(a, bloc)
    dom = construire_domaine(z, (marge // bloc, marge // bloc, H2, W2), bloc * f["pas_x"], bloc * f["pas_y"],
                             prolongement, niveau)
    dom["bloc"], dom["marge_releve"] = bloc, marge
    dom["calage"] = {"x0": f["x0"], "y0": f["y0"], "pas_x": f["pas_x"], "pas_y": f["pas_y"], "w": w, "h": h,
                     "col0": f["col0"], "lig0": f["lig0"], "fichier": os.path.basename(f["fichier"]),
                     "centre": [lon, lat], "demi": [dx, dy]}
    return dom


def _distance_dans_l_eau(eau, depart, limite):
    """Distance par l'eau (en mailles, 8 voisins) depuis les mailles de départ, jusqu'à la limite."""
    H, W = eau.shape
    dist = np.full((H, W), np.inf)
    tas = []
    for j, i in zip(*np.nonzero(depart & eau)):
        dist[j, i] = 0.0
        tas.append((0.0, int(j), int(i)))
    heapq.heapify(tas)
    r2 = math.sqrt(2.0)
    voisins = ((-1, 0, 1.0), (1, 0, 1.0), (0, -1, 1.0), (0, 1, 1.0), (-1, -1, r2), (-1, 1, r2), (1, -1, r2), (1, 1, r2))
    while tas:
        d, j, i = heapq.heappop(tas)
        if d > dist[j, i]:
            continue
        for dj, di, c in voisins:
            jj, ii = j + dj, i + di
            if 0 <= jj < H and 0 <= ii < W and eau[jj, ii]:
                nd = d + c
                if nd < dist[jj, ii] and nd <= limite:
                    dist[jj, ii] = nd
                    heapq.heappush(tas, (nd, jj, ii))
    return dist


def construire_domaine(z, cadre, pas_x, pas_z, prolongement, niveau):
    """Domaine de calcul : l'eau du cadre et celle qu'on atteint par l'eau à moins de `prolongement` mètres.

    z : altitude du fond à 2 m (NaN hors de l'eau sondée) ; cadre = (j0, i0, H2, W2) dans cette grille.
    Les bouts ouverts sont les endroits où un bras continue au-delà du prolongement.
    """
    j0, i0, H2, W2 = cadre
    eau = np.isfinite(z)
    dans_cadre = np.zeros_like(eau)
    dans_cadre[j0:j0 + H2, i0:i0 + W2] = True
    portee = prolongement / pas_x
    dist = _distance_dans_l_eau(eau, dans_cadre, portee + 4)
    dom = eau & (dist <= portee)
    h = np.where(eau, np.maximum(niveau - np.where(eau, z, 0.0), H_MIN), 0.0)
    d_berge = np.maximum(ndimage.distance_transform_edt(eau) * pas_x - 0.5 * pas_x, 0.5 * pas_x)
    R = np.where(eau, h * d_berge / (d_berge + h), 0.0)          # rayon hydraulique : le fond et la berge freinent
    T = np.where(dom, h * R ** (2.0 / 3.0), 0.0)                 # débitance : h^(5/3) loin des berges

    # bouts ouverts : bande au bout du prolongement, là où l'eau continue plus loin
    bande = dom & (dist > portee - BANDE)
    au_dela = eau & np.isfinite(dist) & (dist > portee)
    etiq, n = ndimage.label(bande, structure=np.ones((3, 3)))
    cj, ci = j0 + H2 / 2.0, i0 + W2 / 2.0
    bouts = []
    for k in range(1, n + 1):
        m = etiq == k
        if not (ndimage.binary_dilation(m, structure=np.ones((3, 3))) & au_dela).any():
            continue  # cul-de-sac qui s'arrête pile au bout : fermé
        jj, ii = np.nonzero(m)
        est, nord = (ii.mean() - ci) * pas_x, -(jj.mean() - cj) * pas_z
        bouts.append({"masque": m, "cap": (math.degrees(math.atan2(est, nord)) + 360.0) % 360.0,
                      "mailles": int(m.sum()), "role": None, "nom": None})
    # trous du relevé entourés d'eau (piles, îlots) : morceaux hors de l'eau qui ne touchent pas le grand dehors
    et, nt = ndimage.label(~eau, structure=np.ones((3, 3)))
    trous = np.zeros(eau.shape, dtype=np.int32)
    longueur_trou = [0.0]
    if nt:
        tailles = ndimage.sum(np.ones_like(et), et, index=np.arange(1, nt + 1))
        boites = ndimage.find_objects(et)
        bord = set(np.unique(np.concatenate([et[0], et[-1], et[:, 0], et[:, -1]])))
        for k in range(1, nt + 1):
            if k in bord or tailles[k - 1] * pas_x * pas_z > 2000.0:
                continue
            sj, si = boites[k - 1]
            largeur = max(sj.stop - sj.start, si.stop - si.start) * pas_x
            longueur_trou.append(float(np.clip(ABRI_TROU * largeur, 6.0, PORTEE_M)))
            trous[et == k] = len(longueur_trou) - 1
    return {"z": z, "eau": eau, "dom": dom, "h": h, "T": T, "R": R, "dist": dist * pas_x, "cadre": cadre,
            "pas": (pas_x, pas_z), "niveau": niveau, "bouts": bouts, "trous": trous,
            "longueur_trou": np.array(longueur_trou), "prolongement": prolongement,
            "prolongement_atteint_m": float(min([dist[b["masque"]].max() for b in bouts], default=0.0) * pas_x)}


def affecter_bouts(dom, entrees, sortie, tolerance=60.0):
    """Donne son rôle à chaque bout ouvert d'après son cap vu du centre du cadre (entrees : {nom: cap})."""
    def ecart(a, b):
        return abs((a - b + 180.0) % 360.0 - 180.0)

    caps = ", ".join(f"{b['cap']:.0f}°" for b in dom["bouts"])
    demandes = [("entree", nom, cap) for nom, cap in entrees.items()] + [("sortie", None, sortie)]
    for role, nom, cap in demandes:
        libres = [b for b in dom["bouts"] if b["role"] is None]
        if not libres:
            sys.exit(f"Pas assez de bouts ouverts (caps trouvés : {caps}) pour {role} {nom or ''} au cap {cap}.")
        b = min(libres, key=lambda x: ecart(x["cap"], cap))
        if ecart(b["cap"], cap) > tolerance:
            sys.exit(f"Aucun bout ouvert près du cap {cap}° pour {role} {nom or ''} ; caps trouvés : {caps}.")
        b["role"], b["nom"] = role, nom
    reste = [b for b in dom["bouts"] if b["role"] is None]
    if reste:
        sys.exit("Bout ouvert sans rôle, au cap " + ", ".join(f"{b['cap']:.0f}°" for b in reste)
                 + f" ; dites s'il est une entrée (--entree NOM:CAP). Caps trouvés : {caps}.")
    return dom


# ------------------------------------------------------------------------------------------------------- niveau A

def niveau_a(dom, arrivees=None):
    """Résout div(T grad H) = 0 pour un débit unité par entrée (et par arrivée ponctuelle) : dom["unitaire"]."""
    m, T = dom["dom"], dom["T"]
    px, pz = dom["pas"]
    sortie = np.zeros_like(m)
    for b in dom["bouts"]:
        if b["role"] == "sortie":
            sortie |= b["masque"]
    if not sortie.any():
        sys.exit("Aucune sortie : le courant n'a nulle part où aller.")
    # seule l'eau reliée à la sortie par des faces de mailles porte du courant
    etiq, _ = ndimage.label(m)
    relie = np.isin(etiq, np.unique(etiq[sortie])) & m
    inc = relie & ~sortie
    idx = -np.ones(m.shape, dtype=np.int64)
    N = int(inc.sum())
    idx[inc] = np.arange(N)

    def faces(a, b_, rapport):
        ouvert = relie_a(a) & relie_a(b_)
        ta, tb = T_a(a), T_a(b_)
        return ouvert, np.where(ouvert, 2.0 * ta * tb / np.maximum(ta + tb, 1e-30), 0.0) * rapport

    def relie_a(s):
        return relie[s]

    def T_a(s):
        return T[s]

    ouest, est = (slice(None), slice(None, -1)), (slice(None), slice(1, None))
    nord, sud = (slice(None, -1), slice(None)), (slice(1, None), slice(None))
    oe, te = faces(ouest, est, pz / px)
    os_, ts = faces(nord, sud, px / pz)
    lig, col, val = [], [], []
    for (a, b_), ouvert, t in (((ouest, est), oe, te), ((nord, sud), os_, ts)):
        i1, i2, tt = idx[a][ouvert], idx[b_][ouvert], t[ouvert]
        for p, q in ((i1, i2), (i2, i1)):
            ok = p >= 0
            lig.append(p[ok]); col.append(p[ok]); val.append(tt[ok])
            ok2 = ok & (q >= 0)
            lig.append(p[ok2]); col.append(q[ok2]); val.append(-tt[ok2])
    A = coo_array((np.concatenate(val), (np.concatenate(lig), np.concatenate(col))), shape=(N, N)).tocsc()

    sources = {}
    for b in dom["bouts"]:
        if b["role"] == "entree":
            s = np.where(b["masque"] & inc, T, 0.0)
            if s.sum() <= 0:
                sys.exit(f"L'entrée {b['nom']} n'est pas reliée à la sortie par l'eau du relevé.")
            sources[b["nom"]] = s / s.sum()
    j0, i0, H2, W2 = dom["cadre"]
    dom["arrivees"] = []
    for a in arrivees or []:
        J, I = j0 + int(float(a["j"]) // BLOC), i0 + int(float(a["i"]) // BLOC)
        if not (0 <= J < m.shape[0] and 0 <= I < m.shape[1] and inc[J, I]):  # maille d'eau la plus proche, à 10 m au plus
            dd = np.where(inc, np.hypot(np.arange(m.shape[0])[:, None] - J, np.arange(m.shape[1])[None, :] - I), np.inf)
            J, I = np.unravel_index(np.argmin(dd), dd.shape)
            if dd[J, I] * px > 10.0:
                print(f"Arrivée {a.get('nom')} : à plus de 10 m de l'eau relevée, ignorée.")
                continue
        s = np.zeros(m.shape)
        s[J, I] = 1.0
        sources[a["nom"]] = sources.get(a["nom"], 0.0) + s
        dom["arrivees"].append({"nom": a["nom"], "J": int(J), "I": int(I)})
    noms = list(sources)
    B = np.stack([sources[n][inc] for n in noms], axis=1)
    X = splu(A).solve(B)
    dom["unitaire"], dom["sources"], dom["relie"], dom["sortie"], dom["charges"] = {}, sources, relie, sortie, {}
    for k, nom in enumerate(noms):
        Hc = np.zeros(m.shape)
        Hc[inc] = X[:, k]
        dom["charges"][nom] = Hc
        qx = np.zeros(m.shape)   # débit à travers la face est de la maille (j, i), positif vers l'est
        qz = np.zeros(m.shape)   # débit à travers la face sud, positif vers le sud
        qx[:, :-1] = te * (Hc[:, :-1] - Hc[:, 1:])
        qz[:-1, :] = ts * (Hc[:-1, :] - Hc[1:, :])
        dom["unitaire"][nom] = (qx, qz)
    return dom


def vitesses_aux_centres(dom, qx, qz):
    """Vitesse moyenne sur la hauteur au centre des mailles, à partir des débits des faces."""
    px, pz = dom["pas"]
    h = np.where(dom["dom"], dom["h"], 1.0)
    ux = qx.copy()
    ux[:, 1:] += qx[:, :-1]
    uz = qz.copy()
    uz[1:, :] += qz[:-1, :]
    return np.where(dom["dom"], 0.5 * ux / (h * pz), 0.0), np.where(dom["dom"], 0.5 * uz / (h * px), 0.0)


def champ(dom, debits):
    """Champ du niveau A pour un débit par entrée (m³/s) : superposition des solutions unité."""
    qx = np.zeros(dom["dom"].shape)
    qz = np.zeros(dom["dom"].shape)
    for nom, (ux_, uz_) in dom["unitaire"].items():
        if nom not in debits:
            sys.exit(f"Pas de débit donné pour l'entrée « {nom} ».")
        qx += float(debits[nom]) * ux_
        qz += float(debits[nom]) * uz_
    ux, uz = vitesses_aux_centres(dom, qx, qz)
    return {"qx": qx, "qz": qz, "ux": ux, "uz": uz}


def controle(dom, ch):
    """Débit entrant et sortant relus dans le champ (m³/s), aux bouts du domaine et aux bords du cadre."""
    qx, qz = ch["qx"], ch["qz"]
    div = qx + qz
    div[:, 1:] -= qx[:, :-1]
    div[1:, :] -= qz[:-1, :]
    entree = np.zeros_like(dom["dom"])
    for b in dom["bouts"]:
        if b["role"] == "entree":
            entree |= b["masque"]
    for a in dom.get("arrivees", []):
        entree[a["J"], a["I"]] = True
    j0, i0, H2, W2 = dom["cadre"]
    bords = np.concatenate([-qx[j0:j0 + H2, i0 - 1], qx[j0:j0 + H2, i0 + W2 - 1],
                            -qz[j0 - 1, i0:i0 + W2], qz[j0 + H2 - 1, i0:i0 + W2]])   # positif = sort du cadre
    dans = np.zeros_like(entree)
    dans[j0:j0 + H2, i0:i0 + W2] = True
    apport = float(div[entree & dans].sum())           # arrivées ponctuelles situées dans le cadre
    return {"debit_entrant": float(div[entree].sum()), "debit_sortant": float(-div[dom["sortie"]].sum()),
            "entrant_cadre": float(-bords[bords < 0].sum()) + apport, "sortant_cadre": float(bords[bords > 0].sum())}


# ----------------------------------------------------------------------------------------- abris (règle géométrique)

def _fond_entre_les_mailles(z, eau, pj, pi):
    """Altitude du fond au point (pj, pi), interpolée entre les centres des mailles d'eau voisines (NaN si aucune).

    Sans cela, un trajet parallèle à une berge en biais saute d'une rangée à l'autre du talus et croit voir un relief.
    """
    H, W = z.shape
    j0 = np.clip(np.floor(pj).astype(np.int64), 0, H - 2)
    i0 = np.clip(np.floor(pi).astype(np.int64), 0, W - 2)
    fj = np.clip(pj - j0, 0.0, 1.0)
    fi = np.clip(pi - i0, 0.0, 1.0)
    somme = np.zeros(len(pj))
    poids = np.zeros(len(pj))
    for dj, di, w in ((0, 0, (1 - fj) * (1 - fi)), (0, 1, (1 - fj) * fi), (1, 0, fj * (1 - fi)), (1, 1, fj * fi)):
        e = eau[j0 + dj, i0 + di]
        somme += np.where(e, w * np.where(e, z[j0 + dj, i0 + di], 0.0), 0.0)
        poids += np.where(e, w, 0.0)
    return np.where(poids > 0.5, somme / np.maximum(poids, 1e-12), np.nan)


def direction_lissee(dom, ch, sigma_m=12.0):
    """Sens général du courant : débit par mètre de largeur lissé sur une douzaine de mètres."""
    m = dom["dom"]
    s = sigma_m / dom["pas"][0]
    poids = np.maximum(ndimage.gaussian_filter(m.astype("float64"), s), 1e-9)
    sx = ndimage.gaussian_filter(np.where(m, ch["ux"] * dom["h"], 0.0), s) / poids
    sz = ndimage.gaussian_filter(np.where(m, ch["uz"] * dom["h"], 0.0), s) / poids
    n = np.hypot(sx, sz)
    ok = n > 1e-12 * max(float(n.max()), 1e-30)
    return np.where(ok, sx / np.maximum(n, 1e-30), 0.0), np.where(ok, sz / np.maximum(n, 1e-30), 0.0)


def abris(dom, ch, avec_obstacles=True):
    """Abris par règle géométrique : on remonte le courant depuis chaque maille, par pas d'une maille.

    obstacle : on bute sur un trou du relevé (pile, îlot) à moins de 5 fois sa largeur, ou de face sur une avancée de
               berge à moins de 20 m ;
    relief   : un point du fond rencontré en chemin dépasse le fond d'ici d'au moins 25 cm et d'un huitième de la
               distance (ombre de pente 1 pour 8).
    """
    m, eau, z = dom["dom"], dom["eau"], dom["z"]
    H, W = m.shape
    pas = dom["pas"][0]
    dx, dz = direction_lissee(dom, ch)
    terre = ndimage.gaussian_filter((~eau).astype("float64"), 1.5)
    gz, gx = np.gradient(terre)
    gn = np.maximum(np.hypot(gx, gz), 1e-12)
    gx, gz = gx / gn, gz / gn
    jj, ii = np.nonzero(m)
    pj, pi = jj.astype("float64"), ii.astype("float64")
    di, dj = dx[jj, ii], dz[jj, ii]
    z0 = z[jj, ii]
    vivant = np.hypot(di, dj) > 0.5
    obst = np.zeros(len(jj), dtype=bool)
    rel = np.zeros(len(jj), dtype=bool)
    for k in range(1, int(round(PORTEE_M / pas)) + 1):
        pj -= dj
        pi -= di
        rj = np.clip(np.rint(pj).astype(np.int64), 0, H - 1)
        ri = np.clip(np.rint(pi).astype(np.int64), 0, W - 1)
        dehors = (pj < -0.5) | (pj > H - 0.5) | (pi < -0.5) | (pi > W - 0.5)
        mouille = eau[rj, ri] & ~dehors
        d = k * pas
        bute = vivant & ~mouille
        if avec_obstacles:
            t = dom["trous"][rj, ri]
            obst |= bute & (t > 0) & (d <= dom["longueur_trou"][t] + 0.5 * pas)
            face = np.abs(di * gx[rj, ri] + dj * gz[rj, ri]) >= 0.5
            obst |= bute & (t == 0) & ~dehors & face & (d <= ABRI_BERGE_M + 0.5 * pas)
        zi = _fond_entre_les_mailles(z, eau, pj, pi)
        rel |= vivant & mouille & np.isfinite(zi) & (np.nan_to_num(zi, nan=-1e9) - z0 >= max(RELIEF_MIN_M, d / ABRI_PENTE))
        vivant &= mouille
        di = np.where(vivant, dx[rj, ri], di)
        dj = np.where(vivant, dz[rj, ri], dj)
        vivant &= np.hypot(di, dj) > 0.5
    sortie = {"obstacle": np.zeros(m.shape, dtype=bool), "relief": np.zeros(m.shape, dtype=bool)}
    sortie["obstacle"][jj, ii] = obst
    sortie["relief"][jj, ii] = rel
    return sortie


# ------------------------------------------------------------------------------------- classes, intensité, images

def _sans_miettes(masque, mini=None):
    """Retire les zones de moins de ZONE_MIN_MAILLES pixels : une zone se lit, un pixel isolé non."""
    mini = ZONE_MIN_MAILLES if mini is None else mini
    etiq, n = ndimage.label(masque, structure=np.ones((3, 3)))
    if not n:
        return masque
    tailles = ndimage.sum(masque, etiq, index=np.arange(1, n + 1))
    return masque & np.isin(etiq, 1 + np.nonzero(tailles >= mini)[0])


def calculer(dom, cas, champs_b=None):
    """Pour chaque cas (identifiant, {entrée: débit}) : direction, intensité relative, classe et type dans le cadre.

    champs_b : {identifiant: résultat de niveau_b} ; s'il est donné, le champ vient du calcul 2D et les zones de
    retour sont marquées ; sinon niveau A seul (aucun contre-courant).
    """
    j0, i0, H2, W2 = dom["cadre"]
    c = (slice(j0, j0 + H2), slice(i0, i0 + W2))
    eau = dom["dom"][c]
    sorties = []
    for ident, debits in cas:
        a = champ(dom, debits)
        ch = champs_b[ident] if champs_b else a
        ab = abris(dom, a, avec_obstacles=not champs_b)
        v = np.hypot(ch["ux"], ch["uz"])
        retour = zones_de_retour(dom, a, ch) if champs_b else np.zeros_like(dom["dom"])
        if not champs_b:
            v = np.where(ab["obstacle"], FREIN_ABRI * v, v)
        vc = v[c]
        ref = float(np.percentile(vc[eau], 98)) if eau.any() else 0.0
        classe = np.zeros(eau.shape, dtype=np.uint8)
        if ref > 0:
            classe[eau] = 1 + (vc[eau] >= SEUIL_MOYEN * ref) + (vc[eau] >= SEUIL_TIRE * ref)
        else:
            classe[eau] = 1
        va = np.hypot(a["ux"], a["uz"])[c]
        if champs_b:   # abrité : le calcul donne bien moins que ce que la profondeur seule laisse attendre
            abrite = (vc < 0.35 * va) & (vc < SEUIL_MOYEN * ref)
        else:
            abrite = ab["obstacle"][c]
        morte = vc < EAU_MORTE * ref
        typ = np.zeros(eau.shape, dtype=np.uint8)
        typ[_sans_miettes(eau & (abrite | morte | ab["relief"][c]))] = 2
        typ[_sans_miettes(eau & retour[c], mini=RETOUR_MIN_MAILLES)] = 1
        n = np.maximum(np.hypot(ch["ux"][c], ch["uz"][c]), 1e-30)
        bouge = eau & (vc > 1e-9 * max(ref, 1e-30))
        sorties.append({"id": ident, "debits": dict(debits), "vitesse": np.where(eau, vc, 0.0), "reference": ref,
                        "ux": np.where(bouge, ch["ux"][c] / n, 0.0), "uz": np.where(bouge, ch["uz"][c] / n, 0.0),
                        "classe": classe, "type": typ, "abri_relief": ab["relief"][c] & eau,
                        "retour_brut": int((eau & retour[c]).sum()),
                        "controle": controle(dom, ch)})
    vmax = max([float(np.percentile(s["vitesse"][eau], 99.5)) for s in sorties if eau.any()], default=0.0)
    for s in sorties:   # échelle commune à tous les cas, en racine carrée pour que les eaux basses restent lisibles
        s["intensite"] = np.where(eau, np.sqrt(np.clip(s["vitesse"] / max(vmax, 1e-30), 0.0, 1.0)), 0.0)
    return {"cas": sorties, "eau": eau, "niveau": "B" if champs_b else "A"}


def ecrire_images(res, dom, dossier):
    """courant.png et courant_zones.png : panneaux empilés dans l'ordre des cas, RGB 8 bits sans alpha."""
    from PIL import Image
    eau = res["eau"]
    a, b = [], []
    for s in res["cas"]:
        r = np.where(eau, np.rint(128 + 127 * s["ux"]), 128)
        g = np.where(eau, np.rint(128 + 127 * s["uz"]), 128)
        bl = np.where(eau, 1 + np.rint(254 * s["intensite"]), 0)
        a.append(np.dstack([r, g, bl]).astype(np.uint8))
        zr = np.array([0, 85, 170, 255], dtype=np.uint8)[s["classe"]]
        zg = np.array([0, 128, 255], dtype=np.uint8)[s["type"]]
        b.append(np.dstack([zr, np.where(eau, zg, 0), np.zeros_like(zr)]).astype(np.uint8))
    os.makedirs(dossier, exist_ok=True)
    Image.fromarray(np.vstack(a), "RGB").save(os.path.join(dossier, "courant.png"), optimize=True)
    Image.fromarray(np.vstack(b), "RGB").save(os.path.join(dossier, "courant_zones.png"), optimize=True)


def apercu(dom, s, chemin, langue="fr"):
    """Image de contrôle d'un cas : lignes de courant sur le fond, zones abritées et contre-courants teintés."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import BoundaryNorm, ListedColormap
    from matplotlib.lines import Line2D
    from matplotlib.patches import Patch
    j0, i0, H2, W2 = dom["cadre"]
    c = (slice(j0, j0 + H2), slice(i0, i0 + W2))
    eau = s["classe"] > 0
    prof = np.where(eau, dom["h"][c], np.nan)
    fig = plt.figure(figsize=(W2 * 4 / 100, H2 * 4 / 100 + 0.9), dpi=100)
    ax = fig.add_axes([0, 0, 1, H2 * 4 / (H2 * 4 + 90)])
    ax.set_facecolor("#e9e4d8")
    ax.imshow(prof, cmap="Greys", vmin=-4, vmax=np.nanmax(prof) * 1.9, interpolation="nearest")
    teinte = np.zeros((H2, W2, 4))
    teinte[s["type"] == 2] = (0.10, 0.55, 0.85, 0.60)
    teinte[s["type"] == 1] = (0.80, 0.15, 0.75, 0.70)
    ax.imshow(teinte, interpolation="nearest")
    couleurs = ["#f4d35e", "#ee964b", "#d62828"]
    u = np.where(eau, s["ux"], np.nan)
    v = np.where(eau, s["uz"], np.nan)
    cl = np.where(eau, s["classe"], 1).astype(float)
    ax.streamplot(np.arange(W2), np.arange(H2), u, v, density=(2.6 * W2 / 260, 2.6 * H2 / 260), color=cl,
                  cmap=ListedColormap(couleurs), norm=BoundaryNorm([0.5, 1.5, 2.5, 3.5], 3),
                  linewidth=0.5 + 0.55 * cl, arrowsize=0.8, minlength=0.03)
    ax.set_xlim(-0.5, W2 - 0.5)
    ax.set_ylim(H2 - 0.5, -0.5)
    ax.set_axis_off()
    t = TEXTES
    titre = {"fr": "Courant — tendance — ", "en": "Flow — trend — "}[langue] + t["situations"][langue].get(s["id"], s["id"])
    fig.text(0.012, 0.975, titre, fontsize=13, weight="bold", va="top")
    fig.text(0.012, 0.975 - 0.045, t["info"][langue], fontsize=9, va="top")
    lignes = [Line2D([0], [0], color=couleurs[k], lw=1.2 + 0.8 * k, label=t["classes"][langue][k]) for k in range(3)]
    if (s["type"] == 2).any():
        lignes.append(Patch(color=(0.10, 0.55, 0.85, 0.60), label=t["types"][langue]["abri"]))
    if (s["type"] == 1).any():   # le niveau A ne calcule aucun contre-courant : pas de ligne de légende pour lui
        lignes.append(Patch(color=(0.80, 0.15, 0.75, 0.70), label=t["types"][langue]["retour"]))
    fig.legend(handles=lignes, loc="upper right", ncol=5, fontsize=8.5, frameon=False, bbox_to_anchor=(0.995, 0.962),
               handlelength=1.6, columnspacing=1.2)
    fig.savefig(chemin, dpi=100, facecolor="white")
    plt.close(fig)


def bloc_json(niveau, situations_tab, niveau_eau, controles, plus=None):
    """courant.json au format du contrat (section 5). Aucun chiffre dans les textes de la couche."""
    d = {"niveau": niveau, "situations": situations_tab,
         "methode": TEXTES["methode"][niveau], "pour_aller_plus_loin": TEXTES["plus_loin"],
         "niveau_eau": niveau_eau, "controle": {"par_situation": controles},
         "mot": TEXTES["mot"], "info": TEXTES["info"], "niveau_dit": TEXTES["niveau_dit"][niveau],
         "classes": TEXTES["classes"], "types": TEXTES["types"],
         "intensite": {"echelle": "racine carrée de la vitesse relative, commune aux situations ; 1 = eau immobile"}}
    d.update(plus or {})
    return d


# ------------------------------------------------------------------------------------------------------- niveau B

def gcc_present():
    return shutil.which("gcc") is not None


_BIBLIOTHEQUE = None


def _bibliotheque():
    """Compile courant_2d.c une fois (dossier temporaire, nom lié au contenu du fichier) et charge la bibliothèque."""
    global _BIBLIOTHEQUE
    if _BIBLIOTHEQUE is not None:
        return _BIBLIOTHEQUE
    import ctypes
    import hashlib
    import tempfile
    source = os.path.join(ICI, "courant_2d.c")
    with open(source, "rb") as f:
        empreinte = hashlib.sha1(f.read()).hexdigest()[:12]
    so = os.path.join(tempfile.gettempdir(), f"courant_2d_{empreinte}.so")
    if not os.path.exists(so):
        provisoire = f"{so}.{os.getpid()}"
        r = subprocess.run(["gcc", "-O3", "-march=native", "-shared", "-fPIC", "-o", provisoire, source, "-lm"],
                           capture_output=True, text=True)
        if r.returncode:
            sys.exit("Compilation de courant_2d.c impossible :\n" + r.stderr)
        os.replace(provisoire, so)
    lib = ctypes.CDLL(so)
    d = np.ctypeslib.ndpointer(dtype=np.float64, flags="C_CONTIGUOUS")
    o = np.ctypeslib.ndpointer(dtype=np.uint8, flags="C_CONTIGUOUS")
    lib.saint_venant.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_double, ctypes.c_double, d, d, o, o, d,
                                 ctypes.c_double, ctypes.c_double, ctypes.c_double, ctypes.c_int, ctypes.c_double,
                                 ctypes.c_double, ctypes.c_long,
                                 ctypes.c_double, d, d, d, d, d, d, ctypes.c_int,
                                 ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_long)]
    lib.saint_venant.restype = ctypes.c_int
    _BIBLIOTHEQUE = lib
    return lib


def niveau_b(dom, debits, frottement=1.0, depart=None, traversees=TRAVERSEES, pas_max=4_000_000, ordre=None,
             melange=None):
    """Calcul 2D (courant_2d.c) pour un débit par entrée. Départ : le champ du niveau A, ou un calcul précédent.

    frottement : facteur sur le coefficient de Manning supposé (0,7 et 1,3 pour l'essai de sensibilité).
    Renvoie les débits des faces et les vitesses aux centres (moyenne de la dernière demi-traversée), le journal,
    « stable » (calcul allé au bout, vitesses finies et bornées) et « etabli » (l'écart entre les deux dernières
    moyennes est petit : sinon l'écoulement bat encore, et la moyenne est moins sûre).
    """
    import ctypes
    lib = _bibliotheque()
    a = champ(dom, debits)
    m = dom["relie"]
    px, pz = dom["pas"]
    P = 2  # deux mailles de marge : le calcul en C ne teste pas les bords du tableau
    ordre = ORDRE if ordre is None else ordre
    melange = MELANGE if melange is None else melange

    def marge(t, **k):
        return np.ascontiguousarray(np.pad(t, P, **k))

    h = marge(np.where(m, dom["h"], 0.0))
    R = marge(np.where(m, np.maximum(dom["R"], 1e-3), 1.0))
    dm = marge(m.astype(np.uint8))
    puits = marge((dom["sortie"] & m).astype(np.uint8))
    src = np.zeros(m.shape)
    for nom, s in dom["sources"].items():
        src += float(debits[nom]) * s
    total = float(src.sum())
    src = marge(src)
    n = MANNING * frottement
    va = np.hypot(a["ux"], a["uz"])
    vref = float(np.percentile(va[m], 99.9))
    c = C_REL * vref
    volume = float((dom["h"][m]).sum() * px * pz)
    t_tr = volume / total
    hu = np.zeros(m.shape)
    hu[:, :-1] = 0.5 * (dom["h"][:, :-1] + dom["h"][:, 1:])
    hv = np.zeros(m.shape)
    hv[:-1, :] = 0.5 * (dom["h"][:-1, :] + dom["h"][1:, :])
    fu = np.zeros(m.shape, dtype=bool)
    fu[:, :-1] = m[:, :-1] & m[:, 1:]
    fv = np.zeros(m.shape, dtype=bool)
    fv[:-1, :] = m[:-1, :] & m[1:, :]
    if depart is None:
        u0 = np.where(fu, a["qx"] / np.maximum(hu * pz, 1e-12), 0.0)
        v0 = np.where(fv, a["qz"] / np.maximum(hv * px, 1e-12), 0.0)
        # pression de départ : la charge du niveau A, mise à l'échelle du frottement de Manning
        Hc = np.zeros(m.shape)
        for nom, hk in dom["charges"].items():
            Hc += float(debits[nom]) * hk
        pente = va / np.maximum(np.where(m, dom["R"], 1.0), 1e-3) ** (2.0 / 3.0)
        poids = np.where(m, va * dom["h"], 0.0)
        p0 = 9.81 * n * n * float((pente * poids).sum() / max(poids.sum(), 1e-30)) * Hc
    else:
        u0, v0, p0 = depart["u"], depart["v"], depart["p"]
    u, v, p = marge(u0.astype(np.float64)), marge(v0.astype(np.float64)), marge(np.asarray(p0, dtype=np.float64))
    um, vm = np.zeros_like(u), np.zeros_like(v)
    lignes = int(2 * traversees) + 8
    journal = np.zeros((lignes, 5))
    n_ecrit, n_pas = ctypes.c_int(0), ctypes.c_long(0)
    t0 = time.time()
    statut = lib.saint_venant(u.shape[0], u.shape[1], px, pz, h, R, dm, puits, src, n, c, CFL, int(ordre), float(melange),
                              traversees * t_tr, pas_max, 0.5 * t_tr, u, v, p, um, vm,
                              journal, lignes, ctypes.byref(n_ecrit), ctypes.byref(n_pas))
    coupe = (slice(P, -P), slice(P, -P))
    um, vm = um[coupe], vm[coupe]
    qx = np.where(fu, um * hu * pz, 0.0)
    qz = np.where(fv, vm * hv * px, 0.0)
    ux, uz = vitesses_aux_centres(dom, qx, qz)
    jr = [{"temps_en_traversees": round(float(l[0] / t_tr), 3), "pas": int(l[1]), "vitesse_max_sur_reference":
           round(float(l[2] / vref), 3), "residu": float(l[3])} for l in journal[:n_ecrit.value]]
    fini = bool(np.isfinite(um).all() and np.isfinite(vm).all())
    vmax = float(np.hypot(ux, uz)[m].max()) if fini else float("inf")
    residu = jr[-1]["residu"] if jr else 1.0
    stable = bool(statut == 0 and fini and vmax <= 5.0 * vref)      # le calcul va au bout sans s'emballer
    etabli = bool(stable and residu <= RESIDU_MAX)                 # et la moyenne ne bouge plus d'une fenêtre à l'autre
    return {"qx": qx, "qz": qz, "ux": ux, "uz": uz, "u": u[coupe], "v": v[coupe], "p": p[coupe],
            "stable": stable, "etabli": etabli, "statut": int(statut), "journal": jr, "pas": int(n_pas.value),
            "residu": residu,
            "vitesse_max_sur_reference": vmax / vref, "frottement": frottement, "manning": n, "ordre": int(ordre), "melange": float(melange),
            "secondes": round(time.time() - t0, 1), "traversee_s": t_tr}


def zones_de_retour(dom, a, b):
    """Contre-courants : là où le calcul 2D (b) va à rebours du sens général du courant (niveau A lissé)."""
    j0, i0, H2, W2 = dom["cadre"]
    c = (slice(j0, j0 + H2), slice(i0, i0 + W2))
    dx_, dz_ = direction_lissee(dom, a)
    v = np.hypot(b["ux"], b["uz"])
    eau = dom["dom"][c]
    ref = float(np.percentile(v[c][eau], 98)) if eau.any() else 0.0
    if ref <= 0:
        return np.zeros_like(dom["dom"])
    return dom["dom"] & ((b["ux"] * dx_ + b["uz"] * dz_) < -SEUIL_RETOUR * ref)


def meme_endroit(a, b, tolerance=2, mini=RETOUR_MIN_MAILLES):
    """Deux zones (masques) sont-elles au même endroit ? Part de chacune à moins de `tolerance` mailles de l'autre."""
    na, nb = int(a.sum()), int(b.sum())
    if max(na, nb) < mini:   # rien de notable dans les deux cas
        return {"recouvrement": 1.0, "ok": True, "mailles": [na, nb]}
    if min(na, nb) == 0:
        return {"recouvrement": 0.0, "ok": False, "mailles": [na, nb]}
    s = ndimage.generate_binary_structure(2, 2)
    da = ndimage.binary_dilation(a, structure=s, iterations=tolerance)
    db = ndimage.binary_dilation(b, structure=s, iterations=tolerance)
    r = min(float((a & db).sum()) / na, float((b & da).sum()) / nb)
    return {"recouvrement": round(r, 3), "ok": bool(r >= RECOUVREMENT_MIN), "mailles": [na, nb]}


def _une_situation_b(args):
    """Un cas du niveau B : calcul de base, puis frottement à -30 % et +30 % en repartant du calcul de base."""
    dom, ident, debits, travail = args
    j0, i0, H2, W2 = dom["cadre"]
    c = (slice(j0, j0 + H2), slice(i0, i0 + W2))
    a = champ(dom, debits)
    base = niveau_b(dom, debits)
    zr = zones_de_retour(dom, a, base)[c]
    ct = controle(dom, base)
    s = {"id": ident, "stable": base["stable"], "etabli": base["etabli"], "statut": base["statut"], "pas": base["pas"],
         "secondes": base["secondes"], "residu": base["residu"],
         "vitesse_max_sur_reference": round(base["vitesse_max_sur_reference"], 3), "journal": base["journal"],
         "retour_mailles": int(zr.sum()), **{k: round(v, 4) for k, v in ct.items()}}
    np.savez_compressed(os.path.join(travail, f"champ_{ident}.npz"), qx=base["qx"], qz=base["qz"], ux=base["ux"],
                        uz=base["uz"], u=base["u"], v=base["v"], p=base["p"], retour=zr)
    bon = bool(base["stable"] and abs(ct["debit_sortant"] / ct["debit_entrant"] - 1) < 0.02
               and abs(ct["sortant_cadre"] / ct["entrant_cadre"] - 1) < 0.02)
    for cle, f in (("frottement_moins_30", 0.7), ("frottement_plus_30", 1.3)):
        b2 = niveau_b(dom, debits, frottement=f, depart=base, traversees=TRAVERSEES_SENSIBILITE)
        z2 = zones_de_retour(dom, a, b2)[c]
        s[cle] = {"stable": b2["stable"], "etabli": b2["etabli"], "residu": b2["residu"], "secondes": b2["secondes"],
                  **meme_endroit(zr, z2)}
        np.savez_compressed(os.path.join(travail, f"retour_{ident}_{cle}.npz"), retour=z2, ux=b2["ux"][c], uz=b2["uz"][c])
        bon = bon and b2["stable"] and s[cle]["ok"]
    s["ok"] = bool(bon)
    return s


def tenter_niveau_b(dom, cas, res_a, travail, processus=2, reprendre=False):
    """Lance le niveau B pour chaque cas et ne le garde que s'il passe ses trois critères (criteres.json).

    reprendre : relit criteres.json et les champs déjà calculés dans le dossier de travail (pour refaire les images
    sans refaire un quart d'heure de calcul). Les débits doivent être ceux du calcul gardé : ils sont comparés.
    """
    os.makedirs(travail, exist_ok=True)
    fichier = os.path.join(travail, "criteres.json")
    resultats = None
    if reprendre and os.path.exists(fichier):
        with open(fichier, encoding="utf-8") as f:
            ancien = json.load(f)
        memes = [s["id"] for s in ancien["situations"]] == [i for i, _ in cas] and all(
            abs(s["debit_entrant"] - sum(q.values())) < 0.02 * sum(q.values()) for s, (_, q) in zip(ancien["situations"], cas))
        if memes and all(os.path.exists(os.path.join(travail, f"champ_{i}.npz")) for i, _ in cas):
            resultats = ancien["situations"]
            print("niveau B : champs et critères relus dans", travail)
    if resultats is None:
        _bibliotheque()
        taches = [(dom, ident, debits, travail) for ident, debits in cas]
        if processus > 1:
            import multiprocessing
            with multiprocessing.get_context("fork").Pool(processus) as bassin:
                resultats = bassin.map(_une_situation_b, taches, chunksize=1)
        else:
            resultats = [_une_situation_b(t) for t in taches]
    crit = {"manning_suppose": MANNING, "melange_suppose": MELANGE, "ordre_advection": ORDRE,
            "celerite_relative": C_REL, "traversees": TRAVERSEES,
            "criteres": {"debit": "sortant = entrant à 2 % près, aux bouts du domaine et aux bords du cadre",
                         "stable": "calcul allé au bout, vitesses finies et bornées (« etabli » dit en plus si l'écart "
                                   f"entre les deux dernières moyennes est <= {RESIDU_MAX})",
                         "retour": f"zones de retour du cadre : {int(100 * RECOUVREMENT_MIN)} % de chacune à moins de 4 m "
                                   "de l'autre quand le coefficient de Manning change de -30 % et de +30 %"},
            "situations": resultats, "retenu": bool(all(s["ok"] for s in resultats))}
    with open(fichier, "w", encoding="utf-8") as f:
        json.dump(crit, f, ensure_ascii=False, indent=1)
    for s in resultats:
        print("niveau B", s["id"], "ok" if s["ok"] else "REFUSÉ", {k: s[k] for k in ("stable", "residu", "debit_entrant",
              "debit_sortant", "retour_mailles", "secondes")}, s["frottement_moins_30"], s["frottement_plus_30"])
    resume = {"retenu": crit["retenu"], "manning_suppose": MANNING, "melange_suppose": MELANGE,
              "situations": [{k: s[k] for k in ("id", "ok", "stable", "residu", "retour_mailles")}
                             | {"recouvrement_moins_30": s["frottement_moins_30"]["recouvrement"],
                                "recouvrement_plus_30": s["frottement_plus_30"]["recouvrement"]} for s in resultats]}
    if not crit["retenu"]:
        return res_a, {"niveau_b": resume}
    champs = {}
    for ident, _ in cas:
        z = np.load(os.path.join(travail, f"champ_{ident}.npz"))
        champs[ident] = {k: z[k] for k in ("qx", "qz", "ux", "uz")}
    return calculer(dom, cas, champs_b=champs), {"niveau_b": resume}


# ------------------------------------------------------------------------------------------------ ligne de commande

def _paire(texte):
    nom, cap = texte.split(":")
    return nom, float(cap)


def main():
    p = argparse.ArgumentParser(description="Couche « Courant » : tendance tirée du fond relevé et des débits mesurés.")
    p.add_argument("dossier_tif")
    p.add_argument("lon", type=float)
    p.add_argument("lat", type=float)
    p.add_argument("dx", type=float)
    p.add_argument("dy", type=float)
    p.add_argument("sortie")
    p.add_argument("--historique", required=True, help="data/historique.csv (débits journaliers mesurés)")
    p.add_argument("--entree", action="append", default=[], type=_paire, metavar="NOM:CAP")
    p.add_argument("--sortie-cap", "--sortie", dest="sortie_cap", type=float)
    p.add_argument("--niveau-eau", type=float, default=78.71)
    p.add_argument("--note-niveau", help="fichier JSON {fr, en, mesures} à écrire dans niveau_eau")
    p.add_argument("--prolongement", type=float, default=600.0)
    p.add_argument("--arrivees", help="arrivees.json (format du contrat) : points d'égouts et de bassins d'orage")
    p.add_argument("--debit-arrivee", type=float, default=0.0, help="débit supposé par point d'arrivée (m³/s)")
    p.add_argument("--niveau-b", action="store_true")
    p.add_argument("--reprendre", action="store_true", help="niveau B : relire les champs déjà calculés dans --travail")
    p.add_argument("--travail", help="dossier de travail (champs, critères du niveau B)")
    p.add_argument("--cas", action="append", default=[], help="cas en plus, aperçu seul : NOM:sambre=Q,meuse=Q")
    a = p.parse_args()
    sys.path.insert(0, ICI)   # python3 -I ne met pas le dossier du script dans le chemin
    import situations
    t0 = time.time()
    dom = lire_domaine(a.dossier_tif, a.lon, a.lat, a.dx, a.dy, a.prolongement, a.niveau_eau)
    print("domaine :", int(dom["dom"].sum()), "mailles de 2 m ; bouts ouverts aux caps",
          ", ".join(f"{b['cap']:.0f}°" for b in dom["bouts"]), f"({time.time() - t0:.1f} s)")
    if not a.entree or a.sortie_cap is None:
        sys.exit("Donnez --entree NOM:CAP pour chaque bras d'entrée et --sortie CAP (caps listés ci-dessus).")
    affecter_bouts(dom, dict(a.entree), a.sortie_cap)
    points = []
    if a.arrivees and a.debit_arrivee > 0:
        with open(a.arrivees, encoding="utf-8") as f:
            arr = json.load(f)
        for theme in ("egouts", "bassins"):
            for k, pt in enumerate(arr.get(theme, {}).get("points", [])):
                points.append({"nom": f"{theme}_{k}", "i": pt["i"], "j": pt["j"]})
    niveau_a(dom, arrivees=points)
    tab = situations.situations(a.historique)
    cas = [(ident, dict(q, **{pt["nom"]: a.debit_arrivee for pt in dom["arrivees"]}))
           for ident, q in situations.debits_des_situations(tab).items()]
    manque = [nom for nom in dom["unitaire"] if nom not in cas[0][1]]
    if manque:
        sys.exit(f"Entrée sans débit mesuré dans situations.py : {manque}")
    res = calculer(dom, cas)
    plus = {}
    if a.niveau_b:
        res, plus = tenter_niveau_b(dom, cas, res, a.travail or os.path.join(a.sortie, "travail_b"),
                                    reprendre=a.reprendre)
        if res["niveau"] == "B":   # dire franchement ce que le calcul a trouvé
            retours = {s["id"]: int((s["type"] == 1).sum()) for s in res["cas"]}
            plus["contre_courants"] = {"pixels_dessines_par_situation": retours,
                                       "pixels_bruts_par_situation": {s["id"]: s["retour_brut"] for s in res["cas"]},
                                       "regle": "dessiné à partir de 10 pixels d'un seul tenant (40 m²)",
                                       "trouves": bool(sum(retours.values()) > 0),
                                       "note": TEXTES["constat_retour" if sum(retours.values()) else "constat_sans_retour"]}
    os.makedirs(a.sortie, exist_ok=True)
    ecrire_images(res, dom, a.sortie)
    for s in res["cas"]:
        apercu(dom, s, os.path.join(a.sortie, f"apercu_{s['id']}.png"))
    for texte in a.cas:
        nom, reste = texte.split(":")
        q = {k: float(v) for k, v in (x.split("=") for x in reste.split(","))}
        extra = calculer(dom, [(nom, q)])["cas"][0]
        extra["intensite"] = np.zeros_like(extra["vitesse"])
        apercu(dom, extra, os.path.join(a.sortie, f"apercu_{nom}.png"))
    note = {"fr": "Niveau d'eau gardé identique dans les quatre situations.",
            "en": "Same water level kept for all four situations."}
    mesures = None
    if a.note_niveau:
        with open(a.note_niveau, encoding="utf-8") as f:
            nn = json.load(f)
        note, mesures = {"fr": nn["fr"], "en": nn["en"]}, nn.get("mesures")
    niveau_eau = {"valeur_m_dng": a.niveau_eau, "note": note}
    if mesures:
        niveau_eau["mesures"] = mesures
    controles = []
    for s in res["cas"]:
        c = s["controle"]
        controles.append({"id": s["id"], "debit_entrant": round(c["debit_entrant"], 2),
                          "debit_sortant": round(c["debit_sortant"], 2),
                          "entrant_cadre": round(c["entrant_cadre"], 2), "sortant_cadre": round(c["sortant_cadre"], 2),
                          "ecart_pct": round(100 * abs(c["debit_sortant"] / c["debit_entrant"] - 1), 3)})
        print(s["id"], controles[-1])
    plus["domaine"] = {"prolongement_m": a.prolongement, "prolongement_atteint_m": round(dom["prolongement_atteint_m"], 1),
                       "mailles": int(dom["dom"].sum()), "maille_m": round(dom["pas"][0], 3),
                       "grille": {"W2": dom["cadre"][3], "H2": dom["cadre"][2]},
                       "bouts": [{"role": b["role"], "nom": b["nom"], "cap": round(b["cap"], 1)} for b in dom["bouts"]],
                       "arrivees": dom["arrivees"]}
    plus["debits_m3s"] = {s["id"]: s["debits"] for s in res["cas"]}
    d = bloc_json(res["niveau"], tab["situations"], niveau_eau, controles, plus)
    with open(os.path.join(a.sortie, "courant.json"), "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print("niveau retenu :", res["niveau"], f"({time.time() - t0:.1f} s)")


if __name__ == "__main__":
    main()
