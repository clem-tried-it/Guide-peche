"""Fichiers d'une page « carte zoomable + 3D » pour un spot, à partir de la bathymétrie SPW (GeoTIFF 50 cm).

Usage : python3 -I scene_spot.py DOSSIER_TIF LON LAT DEMI_LARGEUR_M DEMI_HAUTEUR_M DOSSIER_SORTIE
        --titre "Sambre–Meuse confluence" --titre-carte "Sambre – Meuse at Namur: depth differences"
        [--lieu "Namur, Belgium"] [--arrets "nom 1|nom 2|nom 3"] [--cache DOSSIER] [--apercu-3d IMAGE.jpg] [--sans-reseau]
        [--titre-fr "Confluence Sambre–Meuse" --titre-carte-fr "Sambre – Meuse à Namur : écarts de profondeur"
         --lieu-fr "Namur, Belgique" --arrets-fr "nom 1|nom 2|nom 3"] [--etiquettes]
        [--couches DOSSIER [DOSSIER ...]] [--page-seule] [--gabarit FICHIER.html]

--couches : dossiers où chercher courant.json (+ courant.png, courant_zones.png ; contrat V2 : courant_mi.png, courant_fond.png,
            cisaillement.png), carnassiers.json (+ carnassiers.png) et
arrivees.json. Ce que la page affiche est fusionné dans META.layers, les images sont copiées dans DOSSIER_SORTIE.
Une couche sans fichier n'a pas d'entrée dans META.layers, donc pas de bouton dans la page.
--page-seule : ne réécrit que index.html et les couches, à partir du META gardé dans le cache par une construction
précédente (le relevé n'est pas relu ; bed.png, light.png, photo.jpg… doivent déjà être dans DOSSIER_SORTIE).

La page est en deux langues : les textes anglais et français sont dans le gabarit, les noms propres au spot (titres,
lieu, arrêts du Tour) viennent des arguments. Sans les arguments « -fr », la page française reprend les noms anglais.

Même cadre et mêmes reliefs que carte_ecarts.py (le module est importé : une seule lecture, une seule analyse).
Rien n'est inventé dans le relief : bed.png contient les altitudes du relevé, maille par maille, au demi-centimètre.

Fichiers écrits dans DOSSIER_SORTIE :
  index.html     la page (gabarit scene_spot/gabarit.html + bloc META)
  bed.png        altitude sur 16 bits (rouge x 256 + vert, pas de 5 mm, 0 = surface de l'eau) ; bleu = eau sondée
  light.png      4 panneaux empilés : ciel visible x1 x2 x3 | ombre mouillée x1 x2 x3 | ombre à sec x1 x2 x3 |
                 rouge = ombrage de la carte, vert = rugosité mesurée, bleu = bord de l'eau adouci
  around.png     eau sondée autour du cadre (pour découper la photo aérienne là où il y a la rivière)
  photo.jpg      orthophoto SPW, 25 cm, cadre élargi
  home-map.jpg   miniature de la carte ; home-3d.jpg : aperçu 3D (capture de la page, voir --apercu-3d)

Sources en ligne (mises en cache) : MNT laser 2021-2022 du SPW (niveau de l'eau, hauteur des berges),
orthophotos 2026 du SPW (photo et date de vol).
"""
import argparse
import json
import math
import os
import shutil
import ssl
import subprocess
import sys
import time
import urllib.parse
import urllib.request

import numpy as np

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ICI)
import carte_ecarts as ce  # noqa: E402

GEO = "https://geoservices.wallonie.be/arcgis/rest/services/"
MNT = GEO + "RELIEF/WALLONIE_MNT_2021_2022/MapServer/identify"
ORTHO = GEO + "IMAGERIE/ORTHO_2026_PRINTEMPS/MapServer/export"
ORTHO_MAILLES = GEO + "IMAGERIE/ORTHO_MAILLAGE_TUILAGE_2026_PRINTEMPS/MapServer/0/query"
ECHELLE, DECALAGE = 200.0, 20.0  # 5 mm par pas ; les altitudes relatives restent positives une fois décalées
PHOTO_PX_M = 0.25  # taille du pixel de l'orthophoto
PHOTO_MAX = 4096  # limite du service par appel, et taille de texture sûre


def lire_url(url, params, binaire=False, essais=3, delai=60):
    ctx = ssl.create_default_context(cafile=os.environ.get("SSL_CERT_FILE"))
    err = None
    for _ in range(essais):
        try:
            with urllib.request.urlopen(url + "?" + urllib.parse.urlencode(params), timeout=delai, context=ctx) as r:
                d = r.read()
            return d if binaire else json.loads(d)
        except Exception as e:  # réseau capricieux : on réessaie
            err = e
            time.sleep(1.5)
    raise RuntimeError(f"lecture impossible : {url} ({err})")


def sonder_mnt(g, cache):
    """Niveau de l'eau et hauteur des berges lus dans le MNT laser 2021-2022, sur beaucoup de points."""
    from concurrent.futures import ThreadPoolExecutor

    from scipy import ndimage

    f = os.path.join(cache, "mnt_points.json")
    if os.path.isfile(f):
        return json.load(open(f))
    eau, res = g["eau"], g["res"]
    rng = np.random.default_rng(20261212)
    d_dans = ndimage.distance_transform_edt(eau) * res
    d_hors = ndimage.distance_transform_edt(~eau) * res

    def tirer(masque, n):
        jj, ii = np.nonzero(masque)
        k = rng.choice(len(jj), size=min(n, len(jj)), replace=False)
        return [(int(ii[a]), int(jj[a])) for a in k]

    def lire(p):
        i, j = p
        x = g["x0"] + (i + 0.5) * g["pas_x"]
        y = g["y0"] - (j + 0.5) * g["pas_y"]
        try:
            d = lire_url(MNT, {"geometry": f"{x},{y}", "geometryType": "esriGeometryPoint", "sr": 31370, "layers": "all",
                               "tolerance": 0, "mapExtent": f"{x-5},{y-5},{x+5},{y+5}", "imageDisplay": "100,100,96",
                               "returnGeometry": "false", "f": "json"})
            att = d["results"][0]["attributes"]  # « Pixel Value » ou « Stretch.Pixel Value » selon le service
            return [i, j, float(next(v for k, v in att.items() if k.endswith("Pixel Value")))]
        except Exception:
            return [i, j, None]

    pts = {"eau_large": tirer(d_dans >= 12, 220), "berge_2_6": tirer((d_hors >= 2) & (d_hors < 6), 160)}
    out = {}
    with ThreadPoolExecutor(8) as ex:
        for k, liste in pts.items():
            out[k] = list(ex.map(lire, liste))
    lus = sum(1 for liste in out.values() for p in liste if p[2] is not None)
    if lus < 0.8 * sum(len(liste) for liste in out.values()):
        sys.exit("MNT : trop de points illisibles, niveau de l'eau non déterminé")
    json.dump(out, open(f, "w"))
    return out


def niveau_eau(g, pts):
    """Cote de l'eau : médiane de la tranche de 10 cm la plus fournie des points lus sur l'eau, loin des berges.

    Un point isolé ne vaut rien (interpolations du MNT sur l'eau, bateaux, ponts) : on prend le niveau le plus fréquent,
    puis on le recoupe avec le point le plus haut sondé sous l'eau, qui doit rester en dessous.
    """
    v = np.sort(np.array([p[2] for p in pts["eau_large"] if p[2] is not None]))
    meilleur, debut = 0, v[0]
    for a in v:
        n = int(((v >= a) & (v < a + 0.10)).sum())
        if n > meilleur:
            meilleur, debut = n, a
    eau = round(float(np.median(v[(v >= debut) & (v < debut + 0.10)])), 2)
    berge = np.array([p[2] for p in pts["berge_2_6"] if p[2] is not None])
    plus_haut = float(np.nanmax(g["alt"]))
    if plus_haut > eau + 0.05:
        print("ATTENTION : le point le plus haut sondé (", plus_haut, ") dépasse le niveau retenu (", eau, ")")
    return {"eau": eau, "n": int(len(v)), "n_tranche": meilleur, "mini": round(float(v[0]), 2), "mediane": round(float(np.median(v)), 2),
            "plus_haut_sonde": round(plus_haut, 2), "berge_mediane": round(float(np.median(berge)), 2), "n_berge": int(len(berge)),
            "quai": max(0.3, round(float(np.median(berge)) - eau, 1))}


def photo_aerienne(g, cache, sans_reseau=False):
    """Orthophoto 2026 calée sur la grille : cadre élargi (au plus 2 fois le cadre et 4 096 px), pixel de 25 cm."""
    h, w = g["alt"].shape
    larg_m, haut_m = w * g["pas_x"], h * g["pas_y"]
    pl = min(2 * larg_m, PHOTO_MAX * PHOTO_PX_M)
    ph = min(2 * haut_m, PHOTO_MAX * PHOTO_PX_M)
    gauche = round((pl - larg_m) / 2 / PHOTO_PX_M) * PHOTO_PX_M  # marge à gauche, en pixels entiers de photo
    haut = round((ph - haut_m) / 2 / PHOTO_PX_M) * PHOTO_PX_M
    px_l, px_h = int(round(pl / PHOTO_PX_M)), int(round(ph / PHOTO_PX_M))
    xmin, ymax = g["x0"] - gauche, g["y0"] + haut
    xmax, ymin = xmin + px_l * PHOTO_PX_M, ymax - px_h * PHOTO_PX_M
    f = os.path.join(cache, f"ortho2026_{px_l}x{px_h}.png")
    if not os.path.isfile(f):
        if sans_reseau:
            sys.exit("photo absente du cache : " + f)
        d = lire_url(ORTHO, {"bbox": f"{xmin},{ymin},{xmax},{ymax}", "bboxSR": 31370, "imageSR": 31370, "size": f"{px_l},{px_h}",
                             "format": "png24", "f": "image"}, binaire=True, delai=300)
        open(f, "wb").write(d)
    fm = os.path.join(cache, "ortho2026_vol.json")
    if not os.path.isfile(fm):
        x, y = g["x0"] + larg_m / 2, g["y0"] - haut_m / 2
        d = lire_url(ORTHO_MAILLES, {"geometry": f"{x},{y}", "geometryType": "esriGeometryPoint", "inSR": 31370,
                                     "spatialRel": "esriSpatialRelIntersects", "outFields": "ACQ_TIME,SUN_ELEVAT,SUN_AZIMUT,PROVIDER",
                                     "returnGeometry": "false", "f": "json"})
        json.dump(d["features"][0]["attributes"], open(fm, "w"))
    vol = json.load(open(fm))
    return {"fichier": f, "px": (px_l, px_h), "gauche_m": gauche, "haut_m": haut, "larg_m": px_l * PHOTO_PX_M, "haut_tot_m": px_h * PHOTO_PX_M,
            "date": time.strftime("%Y-%m-%d", time.gmtime(vol["ACQ_TIME"] / 1000)), "soleil_elev": vol["SUN_ELEVAT"], "soleil_azim": vol["SUN_AZIMUT"]}


def masque_autour(g, photo):
    """Eau sondée autour du cadre, dans la même grille de 50 cm (sert seulement à découper la photo des berges)."""
    import rasterio
    from rasterio.windows import Window

    h, w = g["alt"].shape
    ex = int(math.ceil(photo["gauche_m"] / g["pas_x"]))
    ey = int(math.ceil(photo["haut_m"] / g["pas_y"])) + 1
    with rasterio.open(g["fichier"]) as src:
        a = src.read(1, window=Window(g["col0"] - ex, g["lig0"] - ey, w + 2 * ex, h + 2 * ey), boundless=True, fill_value=-9999)
    m = np.isfinite(a) & (a > -1000)
    assert np.array_equal(m[ey:ey + h, ex:ex + w], g["eau"]), "le masque élargi ne recouvre pas le cadre"
    return m, ex, ey


def eclairage(rel, g, soleil, soleil_eau, tmp):
    """Lance lumiere.c (compilé au besoin) : ciel visible et ombres portées, pour le relief x1, x2 et x3."""
    h, w = rel.shape
    exe = os.path.join(tmp, "lumiere")
    src = os.path.join(ICI, "scene_spot", "lumiere.c")
    if not os.path.isfile(exe) or os.path.getmtime(exe) < os.path.getmtime(src):
        subprocess.run(["gcc", "-O3", "-march=native", "-ffast-math", "-fopenmp", "-o", exe, src, "-lm"], check=True)
    fe, fs = os.path.join(tmp, "hauteurs.f32"), os.path.join(tmp, "lumiere.u8")
    rel.astype("<f4").tofile(fe)
    subprocess.run([exe, fe, str(w), str(h), str(g["pas_x"]), str(g["pas_y"])] + [f"{v:.6f}" for v in soleil] + [f"{v:.6f}" for v in soleil_eau] + [fs], check=True)
    return np.fromfile(fs, dtype=np.uint8).reshape(9, h, w)


def grappe(cercles, res, rayon_m=12.0):
    """Le groupe de reliefs le plus fourni (reliefs à moins de 12 m les uns des autres) ; None s'il compte moins de 3 reliefs."""
    n = len(cercles)
    parent = list(range(n))

    def racine(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    for a in range(n):
        for b in range(a + 1, n):
            if math.hypot(cercles[a][2] - cercles[b][2], cercles[a][3] - cercles[b][3]) * res <= rayon_m:
                parent[racine(a)] = racine(b)
    groupes = {}
    for a in range(n):
        groupes.setdefault(racine(a), []).append(a)
    g = max(groupes.values(), key=len) if groupes else []
    return g if len(g) >= 3 else None


def trajet_du_tour(g, an, niveau):
    """Trajet sous l'eau du Tour : du creux le plus marqué au groupe de reliefs, puis au second creux, au large des berges."""
    from scipy import ndimage
    from skimage.graph import route_through_array

    eau, res, alt = g["eau"], g["res"], g["alt"]
    h, w = eau.shape
    d = ndimage.distance_transform_edt(eau) * res
    arrets = []
    for prof, cx, cy, tx, ty in an["etiquettes"]:
        arrets.append({"type": "hollow", "i": float(cx), "j": float(cy), "v": round(prof, 2)})
    gr = grappe(an["cercles"], res)
    if gr:
        ci = float(np.mean([an["cercles"][a][2] for a in gr]))
        cj = float(np.mean([an["cercles"][a][3] for a in gr]))
        arrets.insert(1 if len(arrets) >= 1 else 0, {"type": "cluster", "i": ci, "j": cj, "n": len(gr)})
    if len(arrets) < 2:
        return None

    def au_large(i, j, marge=6.0):  # maille d'eau la plus proche, à plus de 6 m des berges si possible
        jj, ii = np.nonzero(d >= marge) if (d >= marge).any() else np.nonzero(eau)
        k = np.argmin((ii - i) ** 2 + (jj - j) ** 2)
        return int(ii[k]), int(jj[k])

    cout = np.where(eau, 1.0 + 60.0 / (1.0 + d) ** 1.5, 1e6)
    pts, cumul = [], [0.0]
    for a in arrets:
        a["pi"], a["pj"] = au_large(a["i"], a["j"])
    for a, b in zip(arrets[:-1], arrets[1:]):
        chemin, _ = route_through_array(cout, (a["pj"], a["pi"]), (b["pj"], b["pi"]), fully_connected=True, geometric=True)
        seg = [(c[1], c[0]) for c in chemin]
        pts += seg if not pts else seg[1:]
    p = np.array(pts, dtype=float)

    def degage(a, b):  # le segment reste-t-il dans l'eau, à plus de 5 m des berges (ou aussi loin que ses extrémités) ?
        n = int(np.hypot(*(b - a)) * res) + 2
        s = np.linspace(0, 1, n)
        ii, jj = np.round(a[0] + (b[0] - a[0]) * s).astype(int), np.round(a[1] + (b[1] - a[1]) * s).astype(int)
        return bool((d[jj, ii] >= min(5.0, d[jj[0], ii[0]], d[jj[-1], ii[-1]]) - 0.5).all())

    passages = sorted({int(np.argmin((p[:, 0] - a["pi"]) ** 2 + (p[:, 1] - a["pj"]) ** 2)) for a in arrets})
    garde, k = [0], 0  # on tend la corde : chaque point visible du précédent remplace les détours, les arrêts restent
    while k < len(p) - 1:
        limite = min([q for q in passages if q > k] + [len(p) - 1])
        j = limite
        while j > k + 1 and not degage(p[k], p[j]):
            j -= 1
        garde.append(j)
        k = j
    p = p[garde]
    fin = [p[0]]  # points intermédiaires tous les 12 m au plus, pour que le lissage n'arrondisse que les angles
    for a, b in zip(p[:-1], p[1:]):
        n = max(1, int(np.hypot(*(b - a)) * res / 12))
        fin += [a + (b - a) * (m + 1) / n for m in range(n)]
    p = np.array(fin)
    for _ in range(4):  # coins coupés (Chaikin) : la courbe reste entre les points
        q = [p[0]]
        for a, b in zip(p[:-1], p[1:]):
            q += [0.75 * a + 0.25 * b, 0.25 * a + 0.75 * b]
        q.append(p[-1])
        p = np.array(q)
    seg = np.hypot(np.diff(p[:, 0]) * g["pas_x"], np.diff(p[:, 1]) * g["pas_y"])
    s = np.concatenate([[0], np.cumsum(seg)])
    cible = np.arange(0, s[-1], 1.5)
    pi, pj = np.interp(cible, s, p[:, 0]), np.interp(cible, s, p[:, 1])
    dans = eau[np.clip(np.round(pj).astype(int), 0, h - 1), np.clip(np.round(pi).astype(int), 0, w - 1)]
    assert dans.all(), "le trajet du Tour sort de l'eau"
    for a in arrets:  # abscisse de chaque arrêt le long du trajet
        k = int(np.argmin((pi - a["pi"]) ** 2 + (pj - a["pj"]) ** 2))
        a["s"] = round(float(cible[k]), 1)
        jj, ii = int(round(a["j"])), int(round(a["i"]))
        a["d"] = round(niveau - float(alt[jj, ii]), 2) if eau[jj, ii] else None
    x = (pi - (w - 1) / 2) * g["pas_x"]
    z = (pj - (h - 1) / 2) * g["pas_y"]
    return {"path": [round(float(v), 1) for xz in zip(x, z) for v in xz], "length": round(float(cible[-1]), 1),
            "stops": [{k: a[k] for k in a if k in ("type", "v", "n", "s", "d")} | {"i": round(a["i"], 1), "j": round(a["j"], 1)} for a in arrets]}


SITUATIONS = ["etiage", "normal", "crue", "grosse_crue"]  # ordre des 4 panneaux empilés dans chaque image de couche


FOURNISSEURS = (("inasep.be", "INASEP"), ("wallonie.be", "SPW"))


def dire_la_licence(d):
    """Source et licence d'un jeu de données d'arrivées, en une phrase propre par langue.

    Le texte brut de la licence (souvent coupé, écrit dans une seule langue, avec des mots techniques) ne part jamais vers
    la page : il est rangé dans une des quatre cases ci-dessous. Une licence qu'aucune case ne reconnaît donne « à lire à
    la source », jamais une citation.
    """
    import re
    brut = " ".join((d.get("licence") or "").lower().split())
    source = (d.get("source") or "").strip()
    hote = urllib.parse.urlparse(source).hostname or ""
    qui = next((nom for suffixe, nom in FOURNISSEURS if hote == suffixe or hote.endswith("." + suffixe)), hote)
    if not qui and source and "/" not in source and len(source) <= 40:
        qui = source
    cc = re.search(r"cc[ -]?by(?:[ -](?:sa|nc|nd))*(?:[ -]?\d\.\d)?", brut)
    if not brut or "aucune licence" in brut or "licenseinfo vide" in brut or "no licen" in brut:
        fr, en = "aucune licence affichée", "no licence shown"
    elif re.search(r"ne peut pas redistribuer|sans redistribution|interdit de redistribuer|not (?:be )?redistribut", brut):
        fr, en = "conditions d'utilisation sans redistribution de la donnée", "terms of use that do not allow redistributing the data"
    elif cc:
        nom = cc.group(0).upper().replace("-", " ")
        fr, en = "licence " + nom, nom + " licence"
    else:
        fr, en = "conditions d'utilisation à lire à la source", "terms of use to be read at the source"
    if d.get("publiable") != "oui":
        fr, en = fr + " ; ces données ne sont pas reprises dans la page", en + "; this data is not shown on the page"
    return {"fr": ("Source : %s. " % qui if qui else "") + fr[0].upper() + fr[1:] + ".",
            "en": ("Source: %s. " % qui if qui else "") + en[0].upper() + en[1:] + "."}


def fusionner_arrivees(arrivees):
    """Arrivées d'égouts et de bassins d'orage, telles que la page les reçoit.

    Une donnée dont la licence n'est pas clairement ouverte (« publiable » différent de « oui ») n'envoie aucun point à la
    page : seul leur nombre est gardé (« retenus »), pour que la page ne dise pas « aucune arrivée » à tort.
    Fonction à part : c'est ici qu'une option « page privée / page partagée » trouvera sa place.
    La licence n'est jamais citée telle quelle : « dit » en donne une phrase propre, en français et en anglais.
    """
    sortie = {}
    for cle in ("egouts", "bassins"):
        d = arrivees.get(cle)
        if not d:
            continue
        ouverte = d.get("publiable") == "oui"
        points = d.get("points") or []
        sortie[cle] = {"existe": bool(d.get("existe")), "publiable": d.get("publiable", "incertain"), "dit": dire_la_licence(d),
                       "source": d.get("source", ""), "date": d.get("date", ""),
                       "points": [{"i": p["i"], "j": p["j"], "type": p.get("type", ""), "nom": p.get("nom", "")} for p in points] if ouverte else [],
                       "retenus": 0 if ouverte else len(points)}
        if isinstance(d.get("note"), dict):
            sortie[cle]["note"] = {k: d["note"][k] for k in ("fr", "en") if d["note"].get(k)}
    return sortie


def fusionner_couches(dossiers, sortie, w, h):
    """META.layers : ce que la page lit des couches (courant, carnassiers, arrivées), et copie des images dans le site.

    Grille des couches : un pixel = 4 x 4 mailles ; chaque image empile 4 panneaux (une situation par panneau), en RGB
    sans canal alpha. Seules les clés destinées à l'écran sont gardées ; le reste (contrôles, validations) reste dans les
    fichiers des outils.
    """
    from PIL import Image

    w2, h2 = math.ceil(w / 4), math.ceil(h / 4)
    for d in dossiers:
        if not os.path.isdir(d):
            sys.exit("couches : dossier absent : " + d)

    def trouve(nom):
        return next((os.path.join(d, nom) for d in dossiers if os.path.isfile(os.path.join(d, nom))), None)

    def image(nom):
        f = trouve(nom)
        if not f:
            sys.exit("couches : image absente : " + nom)
        im = Image.open(f)
        if im.mode != "RGB" or im.size != (w2, 4 * h2):
            sys.exit(f"couches : {f} est en {im.mode} {im.size}, attendu RGB {(w2, 4 * h2)} (4 panneaux de {w2} x {h2})")
        if os.path.abspath(f) != os.path.abspath(os.path.join(sortie, nom)):
            shutil.copyfile(f, os.path.join(sortie, nom))
        return nom

    def garde(d, cles):
        return {k: d[k] for k in cles if k in d}

    couches = {"w2": w2, "h2": h2, "situations": SITUATIONS}
    f = trouve("courant.json")
    if f:
        c = json.load(open(f, encoding="utf-8"))
        if [s.get("id") for s in c.get("situations", [])] != SITUATIONS:
            sys.exit("couches : courant.json doit décrire les 4 situations, dans l'ordre " + ", ".join(SITUATIONS))
        riviere = ("station", "station_en", "seuil", "seuil_en")
        couches["courant"] = {"png": image("courant.png"), "zones": image("courant_zones.png"),
                              **garde(c, ("niveau", "methode", "pour_aller_plus_loin", "mot", "info", "niveau_dit", "classes", "types")),
                              "situations": [{"id": s["id"], **garde(s, ("regle",)), **{r: garde(s[r], riviere) for r in ("sambre", "meuse") if r in s}} for s in c["situations"]],
                              "niveau_eau": garde(c.get("niveau_eau", {}), ("valeur_m_dng", "note"))}
        note = (c.get("contre_courants") or {}).get("note")
        if isinstance(note, dict):  # la limite dite par le calcul (aucun contre-courant trouvé…) ; ses comptes de pixels restent dans l'outil
            couches["courant"]["contre_courants"] = {"note": {k: note[k] for k in ("fr", "en") if note.get(k)}}
        # Contrat V2 (17/12/2026) : deux nappes (mi-hauteur, fond), zones de Best, modèle de turbulence, ligne de cisaillement.
        # Tout est facultatif : les anciennes données (une seule image de courant) passent sans changement.
        deux = lambda d: {k: d[k] for k in ("fr", "en") if isinstance(d, dict) and d.get(k)}
        if c.get("nappes"):
            couches["courant"]["nappes"] = {n: image("courant_%s.png" % n) for n in c["nappes"]}
        if c.get("zones_best"):
            couches["courant"]["zones_best"] = [{"id": z["id"], "cle": z["cle"], "nom": deux(z["nom"]), "explique": deux(z["explique"]),
                                                 "trouvee": {s: bool(z.get("trouvee", {}).get(s)) for s in SITUATIONS}} for z in c["zones_best"]]
        if isinstance(c.get("turbulence"), dict):
            couches["courant"]["turbulence"] = {k: deux(c["turbulence"][k]) for k in ("modele", "pourquoi") if k in c["turbulence"]}
        if isinstance(c.get("source_scientifique"), dict):
            couches["courant"]["source_scientifique"] = deux(c["source_scientifique"])
        v = c.get("vertical")
        if isinstance(v, dict) and v.get("png") == "courant_vertical.png" and trouve("courant_vertical.png"):
            # Contrat V3 (17/12/2026) : montées et descentes de l'eau (bouillons), tirées du même calcul ; image à 4 panneaux.
            couches["courant"]["vertical"] = {"png": image("courant_vertical.png"), **{k: float(v[k]) for k in ("w_max_m_s", "wt_max_m_s", "tl_max_s", "v_max_m_s", "manning") if k in v}}
        if trouve("cisaillement.png"):
            couches["cisaillement"] = {"png": image("cisaillement.png"), **({"note": deux(c["cisaillement"]["note"])} if (c.get("cisaillement") or {}).get("note") else {})}
    f = trouve("carnassiers.json")
    if f:
        c = json.load(open(f, encoding="utf-8"))
        couches["carnassiers"] = {"png": image("carnassiers.png"), **garde(c, ("methode", "trous", "mot")),
                                  "regles": [garde(r, ("id", "titre", "source", "source_en", "situations")) for r in c.get("regles", [])]}
    f = trouve("arrivees.json")
    if f:
        couches.update(fusionner_arrivees(json.load(open(f, encoding="utf-8"))))
    f = trouve("reglementation.json")      # couche « Réglementation » (outils/couches/reglementation.py) : un seul panneau, la règle ne change pas avec le débit
    if f:
        r = json.load(open(f, encoding="utf-8"))
        g = trouve(r["png"])
        im = Image.open(g)
        if im.mode != "RGB" or im.size != (w2, h2):
            sys.exit(f"couches : {g} est en {im.mode} {im.size}, attendu RGB {(w2, h2)}")
        if os.path.abspath(g) != os.path.abspath(os.path.join(sortie, r["png"])):
            shutil.copyfile(g, os.path.join(sortie, r["png"]))
        couches["reglementation"] = garde(r, ("png", "existe", "mot", "zones", "source", "carte", "date_lecture"))      # pas d'explication ni d'autres endroits sur la carte : ils iront dans l'onglet Réglementation
    return couches


def ecrire_page(meta, a, cache):
    """Bloc META + gabarit -> index.html. Les couches (--couches) entrent dans META.layers ; META est gardé dans le cache."""
    fr = {"title": a.titre_fr, "mapTitle": a.titre_carte_fr, "place": a.lieu_fr,
          "stops": [n.strip() for n in a.arrets_fr.split("|")] if a.arrets_fr else None}
    fr = {k: v for k, v in fr.items() if v}
    if fr:  # noms français du spot : la page les affiche quand elle est en français
        meta["fr"] = fr
    if a.couches:
        meta["layers"] = fusionner_couches(a.couches, a.sortie, meta["w"], meta["h"])
    spot = json.load(open(a.spot, encoding="utf-8")) if a.spot else {}      # ce qui est propre au spot : nature de l'eau, phrases, lieux mesurés
    for cle in ("eau", "mots", "lieux", "exemple"):
        meta.pop(cle, None)
        if spot.get(cle):
            meta[cle] = spot[cle]
    gabarit = open(a.gabarit or os.path.join(ICI, "scene_spot", "gabarit.html"), encoding="utf-8").read()
    assert "/*META*/" in gabarit
    import re
    if meta.get("eau") == "canal":  # aucun débit mesuré : le mode d'emploi et la réglementation ne gardent que ce qui vaut ici
        sys.path.insert(0, os.path.join(ICI, "scene_spot"))
        import guide_canal
        gabarit = guide_canal.adapter(gabarit, meta)
        for k in ("meuse", "sambre"):  # noms des rivières du panneau des débits, qui n'existe pas ici
            gabarit = gabarit.replace('%s: "%s"' % (k, k.capitalize()), '%s: ""' % k)
    if spot.get("recherche"):  # description lue par la recherche, juste après le titre
        assert len(spot["recherche"]) < 600 and '"' not in spot["recherche"]
        gabarit, n = re.subn(r'(<meta name="claude:search" content=")[^"]*"', lambda k: k.group(1) + spot["recherche"] + '"', gabarit)
        assert n == 1
    for cle, texte in (spot.get("mots", {}).get("en") or {}).items():  # textes affichés avant que le script ne tourne
        gabarit = re.sub(r'(data-t="%s">)[^<]*' % re.escape(cle), lambda k: k.group(1) + texte, gabarit)
    for n in ("lightHD.png", "light2.png"):  # lumière cuite par Blender, facultative : sans le fichier, la page ne le demande pas
        if not os.path.isfile(os.path.join(a.sortie, n)):
            assert gabarit.count('one("%s", ' % n) == 1, n
            gabarit = gabarit.replace('one("%s", ' % n, 'false && one("%s", ' % n)
    page = gabarit.replace("/*META*/", json.dumps(meta, ensure_ascii=False, separators=(",", ":")))
    page = page.replace("%%TITLE%%", a.titre)
    open(os.path.join(a.sortie, "index.html"), "w", encoding="utf-8").write(page)
    json.dump(meta, open(os.path.join(cache, "meta.json"), "w"), ensure_ascii=False, indent=1)

    manque = [n for n in ("accueil-riviere.jpg", "accueil-3d.jpg", "accueil-carte.jpg") if not os.path.isfile(os.path.join(a.sortie, n))]
    if manque:
        print("  ATTENTION : images d'accueil absentes (" + ", ".join(manque) + ") : lancer scene_spot/accueil.py avant de publier")

    total = 0
    for f in sorted(os.listdir(a.sortie)):
        p = os.path.join(a.sortie, f)
        if os.path.isfile(p):
            total += os.path.getsize(p)
            print(f"  {f:18s} {os.path.getsize(p)/1e6:6.2f} Mo")
    print(f"  total              {total/1e6:6.2f} Mo | repères: {len(meta['markers'])} | somme de contrôle: {meta['sum']}"
          + (" | couches: " + ", ".join(k for k in meta["layers"] if k not in ("w2", "h2", "situations")) if meta.get("layers") else ""))


def main():
    from PIL import Image
    from scipy import ndimage

    ap = argparse.ArgumentParser(description="Page « carte + 3D » d'un spot (bathymétrie SPW, 50 cm)")
    ap.add_argument("dossier"), ap.add_argument("lon", type=float), ap.add_argument("lat", type=float)
    ap.add_argument("dx", type=float), ap.add_argument("dy", type=float), ap.add_argument("sortie")
    ap.add_argument("--titre", required=True, help="nom du spot, en tête de page")
    ap.add_argument("--titre-carte", required=True, help="titre de la carte zoomable")
    ap.add_argument("--lieu", default="", help="où se trouve le spot, pour la page d'accueil (ex. « Namur, Belgium »)")
    ap.add_argument("--cache", default="", help="dossier des téléchargements (MNT, photo)")
    ap.add_argument("--apercu-3d", default="", help="capture de la vue 3D pour la page d'accueil")
    ap.add_argument("--sans-reseau", action="store_true")
    ap.add_argument("--arrets", default="", help="noms des arrêts du Tour, séparés par |, dans l'ordre du trajet")
    ap.add_argument("--etiquettes", action="store_true", help="pose sur la carte zoomable la profondeur des creux les plus marqués ; sans cette option, aucune étiquette")
    ap.add_argument("--titre-fr", default="", help="nom du spot en français")
    ap.add_argument("--titre-carte-fr", default="", help="titre de la carte zoomable en français")
    ap.add_argument("--lieu-fr", default="", help="où se trouve le spot, en français (ex. « Namur, Belgique »)")
    ap.add_argument("--arrets-fr", default="", help="noms français des arrêts du Tour, séparés par |, dans le même ordre que --arrets")
    ap.add_argument("--couches", nargs="+", default=[], metavar="DOSSIER", help="dossiers des couches (courant, carnassiers, arrivées) à fusionner dans META.layers")
    ap.add_argument("--page-seule", action="store_true", help="ne réécrit que index.html et les couches, à partir du META gardé dans le cache")
    ap.add_argument("--gabarit", default="", help="autre gabarit que scene_spot/gabarit.html (page en cours de travail)")
    ap.add_argument("--spot", default="", help="JSON propre au spot : eau (« canal »), mots {en, fr}, lieux mesurés (visite), exemple, recherche")
    a = ap.parse_args()
    os.makedirs(a.sortie, exist_ok=True)
    cache = a.cache or os.path.join(a.sortie, "_cache")
    os.makedirs(cache, exist_ok=True)
    Image.MAX_IMAGE_PIXELS = None

    if a.page_seule:  # le relief, la lumière et la photo ne changent pas : seuls les noms, les couches et la page sont réécrits
        f = os.path.join(cache, "meta.json")
        if not os.path.isfile(f):
            sys.exit("--page-seule : pas de META dans le cache (" + f + ") ; construire une première fois sans cette option")
        meta = json.load(open(f, encoding="utf-8"))
        for cle in ("layers", "fr", "eau", "mots", "lieux", "exemple"):
            meta.pop(cle, None)
        meta.update({"title": a.titre, "mapTitle": a.titre_carte, "place": a.lieu})
        if meta.get("tour") and a.arrets:
            for arret, nom in zip(meta["tour"]["stops"], a.arrets.split("|")):
                if nom.strip():
                    arret["name"] = nom.strip()
        ecrire_page(meta, a, cache)
        return

    g = ce.lire_fenetre(a.dossier, a.lon, a.lat, a.dx, a.dy)
    an = ce.analyser(g["alt"], g["eau"], g["res"])
    alt, eau, res = g["alt"], g["eau"], g["res"]
    h, w = alt.shape

    # 1. Niveau de l'eau et hauteur du plateau des berges
    niv = niveau_eau(g, sonder_mnt(g, cache))
    print("niveau de l'eau:", niv)
    rel = np.where(eau, alt - niv["eau"], niv["quai"])

    # 2. Relief sur 16 bits + masque ; somme de contrôle
    v = np.round((rel + DECALAGE) * ECHELLE).astype(np.int64)
    assert v.min() >= 0 and v.max() < 65536
    assert np.abs(v / ECHELLE - DECALAGE - rel).max() < 0.0026, "le pas de 5 mm ne suffit pas"
    img = np.zeros((h, w, 3), np.uint8)
    img[..., 0], img[..., 1], img[..., 2] = v >> 8, v & 255, np.where(eau, 255, 0)
    Image.fromarray(img).save(os.path.join(a.sortie, "bed.png"))
    somme = int(v.sum() % 4294967296)

    # 3. Photo aérienne (et soleil du jour de vol, pour que les ombres du fond aillent dans le même sens)
    photo = photo_aerienne(g, cache, a.sans_reseau)
    az, el = math.radians(photo["soleil_azim"]), math.radians(photo["soleil_elev"])
    soleil = [math.sin(az) * math.cos(el), math.sin(el), -math.cos(az) * math.cos(el)]  # x est, y haut, z sud
    c = math.cos(el) / 1.333  # loi de Snell : le rayon se redresse en entrant dans l'eau
    soleil_eau = [math.sin(az) * c, math.sqrt(1 - c * c), -math.cos(az) * c]
    Image.open(photo["fichier"]).convert("RGB").save(os.path.join(a.sortie, "photo.jpg"), quality=84, subsampling=1, progressive=True)

    # 4. Eau sondée autour du cadre
    autour, ex, ey = masque_autour(g, photo)
    Image.fromarray(np.where(autour, 255, 0).astype(np.uint8)).save(os.path.join(a.sortie, "around.png"))

    # 5. Éclairage précalculé + couches de la carte
    plans = eclairage(rel.astype(np.float32), g, soleil, soleil_eau, cache)
    from matplotlib.colors import LightSource
    import cv2
    ombrage = LightSource(azdeg=315, altdeg=45).hillshade(np.where(eau, alt, an["fond_habituel"]), vert_exag=6, dx=res, dy=res)
    plein = alt[tuple(ndimage.distance_transform_edt(~eau, return_distances=False, return_indices=True))]
    fin = plein - ndimage.median_filter(plein, size=5)  # ce qui dépasse du fond lissé sur 2,5 m
    rug = ndimage.gaussian_filter(np.abs(fin), 1.2)  # rugosité : écart moyen au fond lissé, autour de chaque maille
    rug = np.where(eau, np.clip(rug / max(1e-6, float(np.percentile(rug[eau], 97))), 0, 1), 0)
    bord = cv2.GaussianBlur(eau.astype(np.float32), (0, 0), 2.0)  # même lissage du bord que la carte en image
    atlas = np.zeros((4 * h, w, 3), np.uint8)
    for k in range(3):
        atlas[k * h:(k + 1) * h] = np.moveaxis(plans[3 * k:3 * k + 3], 0, -1)
    atlas[3 * h:, :, 0] = np.round(np.clip(ombrage, 0, 1) * 255)
    atlas[3 * h:, :, 1] = np.round(rug * 255)
    atlas[3 * h:, :, 2] = np.round(bord * 255)
    Image.fromarray(atlas).save(os.path.join(a.sortie, "light.png"))

    # 6. Repères (les cercles de la carte), étiquettes, départ, Tour
    def maille(r):
        i, j = int(round(r[2])), int(round(r[3]))
        return {"i": i, "j": j, "ci": round(float(r[2]), 2), "cj": round(float(r[3]), 2), "v": round(r[0], 2), "d": round(niv["eau"] - float(plein[j, i]), 2)}
    reperes = [maille(r) for r in an["cercles"]]
    etiquettes = [{"i": int(e[1]), "j": int(e[2]), "v": round(e[0], 2), "d": round(niv["eau"] - float(alt[int(e[2]), int(e[1])]), 2)} for e in an["etiquettes"]]
    d_berge = ndimage.distance_transform_edt(eau) * res
    jj, ii = np.mgrid[0:h, 0:w]
    pres = np.hypot((ii - w / 2) * res, (jj - h / 2) * res) <= 60
    k = np.argmax(np.where(pres, d_berge, -1))
    depart = {"i": int(k % w), "j": int(k // w)}
    tour = trajet_du_tour(g, an, niv["eau"])
    if tour and a.arrets:  # noms donnés aux arrêts du Tour, dans l'ordre du trajet
        for arret, nom in zip(tour["stops"], a.arrets.split("|")):
            if nom.strip():
                arret["name"] = nom.strip()

    # 7. Miniature de la carte (même rendu que la carte en image)
    from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm
    mini = ce.rendu_net(alt, eau, an["fond_habituel"], res, 1300, int(round(1300 * h / w)),
                        LinearSegmentedColormap.from_list("ecart", ce.COULEURS), TwoSlopeNorm(vmin=-ce.BORNE, vcenter=0.0, vmax=ce.BORNE))
    Image.fromarray(np.round(mini[..., :3] * 255).astype(np.uint8)).save(os.path.join(a.sortie, "home-map.jpg"), quality=88)
    if a.apercu_3d:
        shutil.copyfile(a.apercu_3d, os.path.join(a.sortie, "home-3d.jpg"))

    # 8. META + page
    meta = {
        "title": a.titre, "mapTitle": a.titre_carte, "place": a.lieu,
        "w": w, "h": h, "cellX": g["pas_x"], "cellZ": round(g["pas_y"], 9), "scale": ECHELLE, "shift": DECALAGE, "sum": somme,
        "water": niv["eau"], "quay": niv["quai"], "usual": round(an["fond_habituel"], 3), "bound": ce.BORNE, "colors": ce.COULEURS,
        "depthMedian": round(niv["eau"] - an["fond_habituel"], 2), "depthMax": round(niv["eau"] - float(np.nanmin(alt)), 2),
        "grid": {"epsg": 31370, "x0": round(g["x0"], 3), "y0": round(g["y0"], 3), "col0": g["col0"], "row0": g["lig0"]},
        "level": {"n": niv["n"], "low": niv["mini"], "sounded": niv["plus_haut_sonde"], "bank": niv["berge_mediane"]},
        "start": depart, "markers": reperes, "labels": etiquettes if a.etiquettes else [], "tour": tour,
        "sun": [round(s, 4) for s in soleil], "sunWater": [round(s, 4) for s in soleil_eau],
        "photo": {"w": photo["px"][0], "h": photo["px"][1], "left": photo["gauche_m"], "top": photo["haut_m"],
                  "width": photo["larg_m"], "height": photo["haut_tot_m"], "date": photo["date"]},
        "around": {"w": int(autour.shape[1]), "h": int(autour.shape[0]), "left": ex, "top": ey},
    }
    ecrire_page(meta, a, cache)


if __name__ == "__main__":
    main()
