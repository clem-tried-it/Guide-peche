"""Un bief entier en 3D : données d'un lieu de la page commune (site/index.html + site/lieu/<id>/).

Usage : python3 -I scene_bief.py BIEF SITE --cache DOSSIER [--carte DOSSIER] [--etape tout|donnees|page]
        BIEF : identifiant de carte_wallonie/donnees/reseau.json (« sambre-09 »).

Même relevé, même lumière, mêmes règles que scene_spot.py ; seul le rangement change : le cadre d'un bief est surtout de la
terre, on ne garde que des pages de 64 x 64 mailles où il y a de l'eau (« tiles » dans META ; page commune : fonction « at »
du gabarit). Aucune altitude n'est lissée, déplacée ni complétée.

Écrit dans SITE/lieu/<id>/ : meta.js (window.LIEU), relief.js (bed, light, shade, around en PNG, en base64), photo.js et accueil.js.
En base64 et non en fichiers PNG : ouverte depuis un disque, la page n'a pas le droit de lire les points d'une image.

  bed     R·256+G = (altitude relative à l'eau + 20) x 200 ; B = 255 eau de ce lieu, 128 autre eau relevée, 0 berge
  light   relief x3 : R ciel visible, V ombre mouillée, B ombre à sec
  shade   R ombrage de la carte, V rugosité, B bord de l'eau adouci
          (ces trois-là en cases de 66 pixels : la page de 64 et une maille du voisinage tout autour)
  around  un pixel = 4 x 4 mailles, sur l'emprise de la photo : R part d'eau qui n'est pas à ce lieu, V poids du fond près d'une coupure,
          B trou de la photo (seulement si META.photo.trou)
"""
import argparse
import base64
import glob
import io
import json
import math
import os
import subprocess
import sys
import time

import numpy as np

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ICI)
import carte_ecarts as ce  # noqa: E402
import scene_spot as ss  # noqa: E402

TAILLE, BORD, VOISIN = 64, 1, 8  # mailles par page ; bord recopié ; une page sans eau est gardée si l'eau est à 8 mailles ou moins
MARGE = 96  # mailles entre l'eau du lieu et le bord du cadre (la page efface tout sur 26 m au bord du cadre)
AUTOUR_M = 160.0  # la photo dépasse le cadre d'au moins 160 m
COTE_MAX, PIXELS_MAX = 4096, 12_000_000
FONDU_M = 26.0
TIF = "/home/claude/spw/tif/BATHY_50CM_ALTITUDE_DNG.tif"
PREP = "/home/claude/travail/biefs/prep"  # découpage, appartenance de l'eau, niveaux, lieux, réglementation : prep/FORMAT.md
GX0, GY0, GC = 46079.243730912975 - 8151, 225572.0, 128  # grille à 1 m de carte_wallonie (base.py, relief.py)

T0 = time.time()
DUREES = {}


def dit(*a):
    print(f"{time.time() - T0:6.1f} s ", *a, flush=True)


def reseau():
    return json.load(open(os.path.join(ICI, "carte_wallonie", "donnees", "reseau.json"), encoding="utf-8"))


def trouver(ident):
    for v in reseau()["voies"]:
        for b in v["biefs"]:
            if b["id"] == ident:
                return v, b
    sys.exit("bief inconnu : " + ident)


def identites(carte, xs, ys):
    """Numéro de bief de chaque maille de 50 cm : celui de la maille de 1 m (id1.npy) où tombe son centre."""
    D = np.load(carte + "/id1.npy", mmap_mode="r")
    ou = {tuple(k): n for n, k in enumerate(json.load(open(carte + "/z1.json")))}
    u, w = np.floor(xs - GX0).astype(int), np.floor(GY0 - ys).astype(int)
    I = np.zeros((len(ys), len(xs)), np.uint8)
    for bi in np.unique(u // GC):
        su = np.nonzero(u // GC == bi)[0]
        for bj in np.unique(w // GC):
            k = ou.get((int(bi), int(bj)))
            if k is not None:
                sv = np.nonzero(w // GC == bj)[0]
                I[np.ix_(sv, su)] = D[k][np.ix_(w[sv] % GC, u[su] % GC)]
    return I


def preparation(dossier):
    """Le module « prep » (découpage, à qui est l'eau, lectures du relevé laser) : voir FORMAT.md dans son dossier."""
    sys.path.insert(0, dossier)
    sys.dont_write_bytecode = True
    import prepare
    return prepare


def fiche(dossier, ident):
    """Données propres au bief (niveau, fond médian, noms, lieux, réglementation), si elles sont prêtes."""
    for d in (dossier, os.path.join(dossier, "sortie")):
        f = os.path.join(d, ident + ".json")
        if os.path.isfile(f):
            return json.load(open(f, encoding="utf-8"))
    return None


def berges(P, eau, autre, xs, ys, cache):
    """Hauteur du sol à moins de 6 m de l'eau : médiane de 160 lectures du MNT laser."""
    from scipy import ndimage

    if not os.path.isfile(cache):
        d = ndimage.distance_transform_edt(~eau).astype(np.float32) * 0.5
        j, i = np.nonzero((d >= 2) & (d < 6) & ~autre)
        k = np.random.default_rng(20261212).choice(len(j), min(160, len(j)), replace=False)
        v = [float(q) for q in P.mnt([(float(xs[i[a]]), float(ys[j[a]])) for a in k]) if math.isfinite(q)]
        if len(v) < 0.8 * len(k):
            sys.exit("MNT : trop de points illisibles sur les berges")
        json.dump(v, open(cache, "w"))
    return float(np.median(json.load(open(cache))))


def tracer(anneaux, W, H, vers):
    """Masque des mailles dans des anneaux Lambert (pair-impair : un trou reste un trou)."""
    import cv2

    m = np.zeros((H, W), np.uint8)
    for r in anneaux:
        q = np.zeros((H, W), np.uint8)
        cv2.fillPoly(q, [np.round(np.array([vers(x, y) for x, y in r]) * 16).astype(np.int32)], 1, shift=4)
        m ^= q
    return m > 0


def choisir_pages(eau):
    h, w = eau.shape
    out = []
    for tj in range(h // TAILLE):
        for ti in range(w // TAILLE):
            j, i = tj * TAILLE, ti * TAILLE
            if eau[max(0, j - VOISIN):j + TAILLE + VOISIN, max(0, i - VOISIN):i + TAILLE + VOISIN].any():
                out.append([ti, tj])
    return out


def ranger(plan, pages, cols):
    """Les pages d'un plan, chacune dans une case de 66 x 66 : elle-même et une maille du voisinage tout autour."""
    c = TAILLE + 2 * BORD
    rows = math.ceil(len(pages) / cols)
    p = np.pad(plan, [(BORD, BORD), (BORD, BORD)] + [(0, 0)] * (plan.ndim - 2), mode="edge")
    atlas = np.zeros((rows * c, cols * c) + plan.shape[2:], plan.dtype)
    for k, (ti, tj) in enumerate(pages):
        atlas[(k // cols) * c:(k // cols + 1) * c, (k % cols) * c:(k % cols + 1) * c] = p[tj * TAILLE:tj * TAILLE + c, ti * TAILLE:ti * TAILLE + c]
    assert max(atlas.shape[:2]) <= COTE_MAX and atlas.shape[0] * atlas.shape[1] <= PIXELS_MAX
    return atlas


def png(img):
    from PIL import Image
    f = io.BytesIO()
    Image.fromarray(img).save(f, "PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(f.getvalue()).decode()


def octets(p):
    return np.round(np.clip(p, 0, 1) * 255).astype(np.uint8)


def ombrage(z, res):
    """Même calcul que LightSource(315, 45).hillshade(vert_exag=6) de matplotlib, en simple précision et par bandes."""
    az, al = math.radians(90 - 315), math.radians(45)
    L = (math.cos(az) * math.cos(al), math.sin(az) * math.cos(al), math.sin(al))
    out = np.empty(z.shape, np.float32)
    for a in range(0, z.shape[0], 512):
        b = min(z.shape[0], a + 512)
        a0, b0 = max(0, a - 1), min(z.shape[0], b + 1)
        gy, gx = np.gradient(z[a0:b0] * 6.0, -res, res)
        n = (-gx * L[0] - gy * L[1] + L[2]) / np.sqrt(gx * gx + gy * gy + 1)
        out[a:b] = n[a - a0:a - a0 + b - a]
    lo, hi = float(out.min()), float(out.max())
    return np.clip((out - lo) / (hi - lo), 0, 1)


def poser(chemin, texte):
    """Écrit d'un coup : une page ouverte pendant la fabrication ne lit jamais un fichier à moitié écrit."""
    with open(chemin + ".tmp", "w", encoding="utf-8") as f:
        f.write(texte)
    os.replace(chemin + ".tmp", chemin)


SOMBRE = (71, 30, 0)  # couleur qui, passée par le ton de nuit de la page (nightPhoto), donne le fond sombre de ses bords


def sans_image(img, metres):
    """Là où le service n'a pas de photo (hors Wallonie), il rend un aplat blanc : on y met le fond sombre de la page, fondu sur 40 m.

    Aplat : au moins 25 m de blanc pur dans les deux sens, touchant le bord de la photo (un toit blanc ne suffit pas). Rend la photo et le poids du trou (0 à 1, None s'il n'y en a pas)."""
    import cv2

    m = (img >= 253).all(2).astype(np.uint8)
    k = max(3, int(25 / metres))
    m = cv2.dilate(cv2.erode(m, np.ones((k, k), np.uint8), borderValue=1), np.ones((k, k), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(m)
    h, w = m.shape
    bord = [q for q in range(1, n) if st[q][0] == 0 or st[q][1] == 0 or st[q][0] + st[q][2] == w or st[q][1] + st[q][3] == h]
    if not bord:
        return img, None
    vide = np.isin(lab, bord)
    d = cv2.distanceTransform((~vide).astype(np.uint8), cv2.DIST_L2, 5) * metres
    t = np.clip((d - 2) / 40, 0, 1)
    t = (t * t * (3 - 2 * t))[..., None]
    trou = np.clip(1 - np.clip(d - 2, 0, None) / 90, 0, 1).astype(np.float32)  # en 3D, fondu plus long, comme au bord de la photo
    return np.round(img * t + np.array(SOMBRE) * (1 - t)).astype(np.uint8), trou * trou * (3 - 2 * trou)


def ecrire_photo(source, sortie, metres):
    from PIL import Image

    Image.MAX_IMAGE_PIXELS = None
    img, trou = sans_image(np.asarray(Image.open(source).convert("RGB")), metres)
    jpg = io.BytesIO()
    Image.fromarray(img).save(jpg, "JPEG", quality=82, subsampling=1, progressive=True)
    poser(os.path.join(sortie, "photo.js"), 'LIEU.fichiers["photo.jpg"]="data:image/jpeg;base64,' + base64.b64encode(jpg.getvalue()).decode() + '";')
    if trou is not None:
        dit(f"photo : {100 * float((trou > 0.999).mean()):.1f} % sans image (hors Wallonie), remplacés par le fond sombre de la page")
    return trou


def noter_trou(trou, autour):
    """Le trou de la photo dans le bleu de around.png (0 = photo, 255 = pas de photo) : la 3D l'efface comme les bords de la photo."""
    import cv2

    autour = autour.copy()
    autour[..., 2] = octets(cv2.resize(trou, (autour.shape[1], autour.shape[0]), interpolation=cv2.INTER_AREA))
    return autour


def refaire_photo(a):
    """--etape photo : photo.js seul, depuis la photo en cache."""
    import page_biefs

    for ident in page_biefs.fabriques(a):
        m = json.load(open(os.path.join(a.cache, ident + ".json"), encoding="utf-8"))
        q = m["photo"]
        f = glob.glob(os.path.join(a.cache, f"ortho_{ident}_*_{q['w']}x{q['h']}.png"))
        if len(f) != 1:
            sys.exit(f"{ident} : photo absente du cache, ou plusieurs ; relancer sans --etape")
        d = os.path.join(a.sortie, "lieu", ident)
        trou = ecrire_photo(f[0], d, q["width"] / q["w"])
        if trou is not None:
            from PIL import Image

            t = open(d + "/relief.js", encoding="utf-8").read()
            F = json.loads(t[t.index("{"):t.rindex(")")])
            F["around.png"] = png(noter_trou(trou, np.asarray(Image.open(io.BytesIO(base64.b64decode(F["around.png"].split(",")[1]))).convert("RGB"))))
            poser(d + "/relief.js", "Object.assign(LIEU.fichiers," + json.dumps(F, separators=(",", ":")) + ");")
            q["trou"] = True
            json.dump(m, open(os.path.join(a.cache, ident + ".json"), "w"), ensure_ascii=False, indent=1)


def donnees(a, v, b):
    import rasterio
    from PIL import Image
    from rasterio.windows import Window
    from scipy import ndimage
    import cv2

    Image.MAX_IMAGE_PIXELS = None
    P = preparation(a.prep)
    src = rasterio.open(TIF)
    t = src.transform
    cx, cz = t.a, -t.e
    vol, lieux = None, []
    for ident, d0, d1, _ in P.parts(b["id"]):
        t1 = time.time()
        sortie = os.path.join(a.sortie, "lieu", ident)
        os.makedirs(sortie, exist_ok=True)
        o, F0 = P.mailles(ident), fiche(a.fiches or a.prep, ident)
        c1, l1, W, H = (o.cadre[q] for q in ("col0", "lig0", "w", "h"))
        eau, xs, ys = o.eau, o.xs, o.ys
        # niveau de l'eau, sol des berges, fond médian : la fiche du bief si elle est prête, sinon les mêmes lectures
        R = P.lectures(o)
        quoi = "fiche" if F0 else "PROVISOIRE : fiche absente"
        eau_m = F0["niveau"]["eau"] if F0 else round(P.palier(R[:, 3])[0], 2)
        fond = F0["fond"]["median"] if F0 else P.FONDS[b["id"]]["median"]
        berge = berges(P, eau, o.autre, xs, ys, os.path.join(a.cache, ident + "-berges.json"))
        niv = {"eau": eau_m, "n": len(R), "pres": int((np.abs(R[:, 3] - eau_m) <= 0.05).sum()), "mini": round(float(R[:, 3].min()), 2), "berge_mediane": round(berge, 2), "quai": max(0.3, round(berge - eau_m, 1)),
               "plus_haut_sonde": round(float(o.z[eau].max()), 2), "pente_cm": F0["niveau"]["pente_cm"] if F0 else None}
        dit(ident, "niveau (" + quoi + ")", niv, "| fond médian", round(fond, 3))
        # emprise de la photo : le cadre et au moins 160 m autour, en mailles multiples de 4 ; 4 096 px et 12 Mpx au plus
        ma = int(math.ceil(AUTOUR_M / cx / 4)) * 4
        LW, LH = W + 2 * ma, H + 2 * ma
        zl = src.read(1, window=Window(c1 - ma, l1 - ma, LW, LH), boundless=True, fill_value=-9999)
        xl, yl = t.c + (c1 - ma + np.arange(LW) + 0.5) * cx, t.f - (l1 - ma + np.arange(LH) + 0.5) * cz
        C = np.s_[ma:ma + H, ma:ma + W]
        mien = np.zeros((LH, LW), bool)
        mien[C] = eau
        autre = np.isfinite(zl) & (zl > -1000) & ~mien
        coupe = autre & (identites(a.prep + "/carte", xl, yl) == o.num)
        alt = o.z.astype(np.float32)
        rel = np.where(eau, alt - np.float32(niv["eau"]), np.where(autre[C], 0.0, niv["quai"])).astype(np.float32)
        pages = choisir_pages(eau)
        cols = math.ceil(math.sqrt(len(pages)))
        dit(ident, "cadre", W, "x", H, ";", int(eau.sum()), "mailles d'eau,", len(pages), "pages ; autre eau dans l'emprise", int(autre.sum()))
        # 1. relief
        vv = np.round((rel.astype(np.float64) + ss.DECALAGE) * ss.ECHELLE).astype(np.int64)
        assert vv.min() >= 0 and vv.max() < 65536
        bed = ranger(np.stack([vv >> 8, vv & 255, np.where(eau, 255, np.where(autre[C], 128, 0))], -1).astype(np.uint8), pages, cols)
        somme = 0
        for q in range(len(pages)):
            y, x = (q // cols) * 66 + 1, (q % cols) * 66 + 1
            somme += int((bed[y:y + 64, x:x + 64, 0].astype(np.int64) * 256 + bed[y:y + 64, x:x + 64, 1]).sum())
        # 2. photo et soleil du jour de vol
        larg, haut = LW * cx, LH * cz
        res = max(larg / COTE_MAX, haut / COTE_MAX, math.sqrt(larg * haut / PIXELS_MAX), 0.25)
        pw, ph = int(larg / res), int(haut / res)
        x0, y0 = t.c + (c1 - ma) * cx, t.f - (l1 - ma) * cz
        f = os.path.join(a.cache, f"ortho_{ident}_{c1}_{l1}_{pw}x{ph}.png")
        if not os.path.isfile(f):
            d = ss.lire_url(ss.ORTHO, {"bbox": f"{x0},{y0 - haut},{x0 + larg},{y0}", "bboxSR": 31370, "imageSR": 31370, "size": f"{pw},{ph}", "format": "png24", "f": "image"}, binaire=True, delai=300)
            open(f, "wb").write(d)
        if vol is None:
            fm = os.path.join(a.cache, "vol.json")
            if not os.path.isfile(fm):
                d = ss.lire_url(ss.ORTHO_MAILLES, {"geometry": f"{x0 + larg/2},{y0 - haut/2}", "geometryType": "esriGeometryPoint", "inSR": 31370, "spatialRel": "esriSpatialRelIntersects",
                                                   "outFields": "ACQ_TIME,SUN_ELEVAT,SUN_AZIMUT,PROVIDER", "returnGeometry": "false", "f": "json"})
                json.dump(d["features"][0]["attributes"], open(fm, "w"))
            vol = json.load(open(fm))
        trou = ecrire_photo(f, sortie, res)
        dit("photo", pw, "x", ph, "px,", round(res, 3), "m par pixel")
        # 3. lumière (relief x3, comme la page) et couches de la carte
        az, el = math.radians(vol["SUN_AZIMUT"]), math.radians(vol["SUN_ELEVAT"])
        soleil = [math.sin(az) * math.cos(el), math.sin(el), -math.cos(az) * math.cos(el)]
        q = math.cos(el) / 1.333
        mouille = [math.sin(az) * q, math.sqrt(1 - q * q), -math.cos(az) * q]
        exe, cs = os.path.join(a.cache, "lumiere"), os.path.join(ICI, "scene_spot", "lumiere.c")
        if not os.path.isfile(exe) or os.path.getmtime(exe) < os.path.getmtime(cs):
            subprocess.run(["gcc", "-O3", "-march=native", "-ffast-math", "-fopenmp", "-o", exe, cs, "-lm"], check=True)
        fe, fs, fq = (os.path.join(a.cache, n) for n in ("hauteurs.f32", "lumiere.u8", "masque.u8"))
        rel.tofile(fe)
        cv2.dilate(eau.astype(np.uint8), np.ones((7, 7), np.uint8)).tofile(fq)
        subprocess.run([exe, fe, str(W), str(H), str(cx), str(cz)] + [f"{q:.6f}" for q in soleil + mouille] + [fs, fq], check=True, stderr=subprocess.DEVNULL)
        light = ranger(np.moveaxis(np.fromfile(fs, np.uint8).reshape(3, H, W), 0, -1), pages, cols)
        for q in (fe, fs, fq):
            os.remove(q)
        dit("lumière")
        omb = ombrage(np.where(eau, alt, np.float32(fond)), cx)
        plein = np.where(eau, alt, 0)
        rug = np.zeros((H, W), np.float32)
        for tj in range(0, H, 512):  # rugosité : comme scene_spot.py, par carrés de 512 mailles
            for ti in range(0, W, 512):
                A = np.s_[max(0, tj - 16):tj + 528, max(0, ti - 16):ti + 528]
                if not eau[A].any():
                    continue
                e = eau[A]
                g = alt[A][tuple(ndimage.distance_transform_edt(~e, return_distances=False, return_indices=True))]
                g = ndimage.gaussian_filter(np.abs(g - ndimage.median_filter(g, size=5)), 1.2)
                oy, ox = tj - A[0].start, ti - A[1].start
                B = rug[tj:tj + 512, ti:ti + 512]
                B[:] = g[oy:oy + B.shape[0], ox:ox + B.shape[1]]
        rug = np.where(eau, np.clip(rug / max(1e-6, float(np.percentile(rug[eau], 97))), 0, 1), 0)
        bord = cv2.GaussianBlur(eau.astype(np.float32), (0, 0), 2.0)
        shade = ranger(np.stack([octets(omb), octets(rug), octets(bord)], -1), pages, cols)
        dit("ombrage")
        # 4. autour
        g = lambda q: q.reshape(LH // 4, 4, LW // 4, 4).mean((1, 3))  # noqa: E731
        part, ici = g(autre.astype(np.float32)), g(mien.astype(np.float32)) > 0
        poids = np.ones(part.shape, np.float32)
        if coupe.any():
            poids = np.minimum(1.0, ndimage.distance_transform_edt(g(coupe.astype(np.float32)) == 0) * 4 * cx / FONDU_M)
        autour = np.stack([octets(part), octets(poids), np.where(ici, 255, 0).astype(np.uint8)], -1)
        # 5. endroits interdits, d'après la fiche (noms, voisins, lieux de la visite et ligne du bief : étape « page », page_biefs.py)
        vers = lambda x, y: ((x - t.c) / cx - 0.5 - c1, (t.f - y) / cz - 0.5 - l1)  # noqa: E731
        F0 = F0 or {}
        regl, couche = F0.get("reglementation") or {}, None
        rouge = np.zeros((H, W), bool)
        for q in (regl.get("interdites") or []) + (regl.get("ponts") or []):
            rouge |= tracer(q["anneaux"], W, H, vers)
        rouge &= eau
        if rouge.any():
            h4 = lambda m: m.reshape(H // 4, 4, W // 4, 4).any((1, 3))  # noqa: E731
            couche = np.where(h4(rouge)[..., None], np.uint8([255, 1, 1]), 0).astype(np.uint8)
        dit("fiche :", len(F0.get("lieux") or []), "lieux,", len(regl.get("interdites") or []), "endroits interdits,", len(regl.get("ponts") or []), "ponts,", int(rouge.sum()), "mailles en rouge")
        if trou is not None:
            autour = noter_trou(trou, autour)
        F = {"bed.png": png(bed), "light.png": png(light), "shade.png": png(shade), "around.png": png(autour)}
        if couche is not None:
            F["reglementation.png"] = png(couche)
        poser(os.path.join(sortie, "relief.js"), "Object.assign(LIEU.fichiers," + json.dumps(F, separators=(",", ":")) + ");")
        # 6. description
        dd = ndimage.distance_transform_edt(eau) * cx
        mil = np.abs(np.arange(W)[None] - W / 2) + np.abs(np.arange(H)[:, None] - H / 2)
        k0 = int(np.argmax(np.where(eau, dd - 0.02 * mil * cx, -1e9)))
        meta = {
            "id": ident, "bief": b["id"], "partie": [o.q + 1, o.n] if o.n > 1 else None, "voie": v["id"], "riviere": v["nom"], "nom": b["nom"],
            "longueur_m": round(d1 - d0),
            "w": W, "h": H, "cellX": cx, "cellZ": round(cz, 9), "scale": ss.ECHELLE, "shift": ss.DECALAGE, "sum": somme % 4294967296, "cells": int(eau.sum()),
            "tiles": {"size": TAILLE, "pad": BORD, "cols": cols, "rows": math.ceil(len(pages) / cols), "list": [q for r in pages for q in r]},
            "water": niv["eau"], "quay": niv["quai"], "usual": round(fond, 3), "bound": ce.BORNE, "colors": ce.COULEURS,
            "grid": {"epsg": 31370, "x0": round(t.c + c1 * cx, 3), "y0": round(t.f - l1 * cz, 3), "col0": c1, "row0": l1},
            "level": {"n": niv["n"], "low": niv["mini"], "sounded": niv["plus_haut_sonde"], "bank": niv["berge_mediane"], "near": niv["pres"]},
            "start": {"i": k0 % W, "j": k0 // W}, "markers": [], "labels": [], "tour": None,
            "sun": [round(q, 4) for q in soleil], "sunWater": [round(q, 4) for q in mouille],
            "photo": {"w": pw, "h": ph, "left": ma * cx, "top": ma * cz, "width": larg, "height": haut, "date": time.strftime("%Y-%m-%d", time.gmtime(vol["ACQ_TIME"] / 1000))},
            "around": {"w": LW // 4, "h": LH // 4, "left": ma, "top": ma, "cell": 4},
        }
        if trou is not None:
            meta["photo"]["trou"] = True
        if couche is not None:
            meta["layers"] = {"w2": W // 4, "h2": H // 4, "reglementation": {"png": "reglementation.png", "existe": True}}
        meta["depthMedian"], meta["depthMax"] = round(niv["eau"] - meta["usual"], 2), round(niv["eau"] - float(np.nanmin(alt)), 2)
        json.dump(meta, open(os.path.join(a.cache, ident + ".json"), "w"), ensure_ascii=False, indent=1)
        lieux.append(ident)
        DUREES["données " + ident] = time.time() - t1
    return lieux


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("bief"), ap.add_argument("sortie"), ap.add_argument("--cache", required=True), ap.add_argument("--prep", default=PREP), ap.add_argument("--fiches", default="", help="dossier des <id>.json, s'il n'est pas dans --prep")
    ap.add_argument("--etape", default="tout", choices=["tout", "donnees", "page", "accueil", "photo"])
    ap.add_argument("--vendor", default="/home/claude/vendor", help="three.js et polices hors ligne (README.md, section 3)")
    a = ap.parse_args()
    a.cache = os.path.join(a.cache, a.bief)
    os.makedirs(a.cache, exist_ok=True)
    v, b = trouver(a.bief)
    if a.etape == "photo":
        refaire_photo(a)
    if a.etape in ("tout", "donnees"):
        for f in glob.glob(os.path.join(a.cache, a.bief + "*.json")):  # un découpage d'avant ne laisse rien derrière lui
            if not f.endswith("-berges.json"):
                os.remove(f)
        donnees(a, v, b)
    import page_biefs
    page_biefs.ecrire(a, [q["id"] for w in reseau()["voies"] for q in w["biefs"]])
    lieux = page_biefs.fabriques(a)
    for ident in lieux:  # images de l'accueil, prises dans la page elle-même ; gardées si elles existent (étape « accueil » pour les refaire)
        d = os.path.join(a.sortie, "lieu", ident)
        if a.etape in ("tout", "accueil", "photo") or not os.path.isfile(d + "/accueil.js"):
            t1 = time.time()
            subprocess.run([sys.executable, "-I", os.path.join(ICI, "scene_spot", "accueil.py"), a.sortie, a.vendor, "--lieu", ident], check=True)
            L = {n: "data:image/jpeg;base64," + base64.b64encode(open(f"{d}/{n}", "rb").read()).decode() for n in ("accueil-riviere.jpg", "accueil-3d.jpg", "accueil-carte.jpg")}
            poser(d + "/accueil.js", "Object.assign(LIEU.fichiers," + json.dumps(L, separators=(",", ":")) + ");")
            for n in L:  # un seul fichier par bief pour les trois images : la page publiée a un nombre de fichiers limité
                os.remove(f"{d}/{n}")
            DUREES["accueil " + ident] = time.time() - t1
    mal = len(page_biefs.PERIME)
    for ident in lieux:
        dit("contrôle", ident)
        mal += subprocess.run([sys.executable, "-I", os.path.join(ICI, "controle_bief.py"), a.sortie, ident, a.prep + "/carte"]).returncode
    dit("durées (s) :", {k: round(q, 1) for k, q in DUREES.items()}, "| total", round(time.time() - T0, 1))
    sys.exit(1 if mal else 0)


if __name__ == "__main__":
    main()
