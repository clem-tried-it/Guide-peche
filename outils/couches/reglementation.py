"""Couche « Réglementation » : là où la pêche est interdite, d'après la cartographie officielle du SPW.

    python3 -I reglementation.py META_JSON BED_PNG PONTS_GEOJSON SORTIE [--marge 3000] [--hors-ligne JSON]

Sources :
- SPW, « Cartographie de la législation sur la pêche dans les voies hydrauliques wallonnes »,
  service EAU/LEGIS_PECHE (couche 0 : pêche de jour, couche 1 : pêche de nuit). Chaque tronçon dit si la pêche de jour
  est « Autorisée, excepté des ponts et passerelles » ou « Interdite » (avec la raison : écluse, 50 m en aval d'un
  barrage ou d'un déversoir, 50 m d'une échelle à poissons, frayère…).
- PICC (SPW, CC BY 4.0) : emprise des ponts et passerelles, pour la règle « excepté des ponts et passerelles »
  (pêche interdite du haut des ponts et passerelles enjambant les voies hydrauliques, AGW du 8 décembre 2016, art. 6, 4°).

Sorties dans SORTIE :
- reglementation.png : grille des couches (w2 x h2, 2 m), un seul panneau. R = 255 là où la pêche est interdite,
  G = type (1 zone interdite officielle, 2 pont, 3 passerelle), B = numéro de la zone dans reglementation.json (1, 2…).
- reglementation.json : bloc META.layers.reglementation (zones du cadre, règle du cadre, zones interdites proches).
Aucune règle n'est inventée : les textes viennent des attributs du service officiel ; seules les traductions anglaises
des raisons connues sont écrites ici.
"""
import argparse
import json
import math
import os
import time
import urllib.parse
import urllib.request

import numpy as np
from PIL import Image, ImageDraw
from shapely.geometry import Point, Polygon, shape, box
from shapely.ops import unary_union

SERVICE = "https://geoservices.wallonie.be/arcgis/rest/services/EAU/LEGIS_PECHE/MapServer"
CARTE = "https://portalarcgis.spw.wallonie.be/portail/apps/webappviewer/index.html?id=49f3afa6301b4457a3c6d4e7c3f6e808"

# Raisons d'interdiction lues dans le service (DESC_INT), en clair dans les deux langues.
RAISONS = {
    "ecluse": ("écluse", "lock"),
    "echelle a poissons": ("échelle à poissons", "fish ladder"),
    "50m echelle a poissons": ("50 m autour de l'échelle à poissons", "50 m around the fish ladder"),
    "50 m aval echelle a poissons et pied du deversoir": ("50 m en aval de l'échelle à poissons et du pied du déversoir",
                                                         "50 m downstream of the fish ladder and the foot of the weir"),
    "50m aval pied du deversoir": ("50 m en aval du pied du déversoir", "50 m downstream of the foot of the weir"),
}


def _plat(s):
    import unicodedata
    s = unicodedata.normalize("NFD", (s or "").lower())
    return " ".join("".join(c for c in s if unicodedata.category(c) != "Mn").split())


def raison(desc):
    """Raison officielle (DESC_INT) en clair ; une raison inconnue garde le texte officiel dans les deux langues."""
    return RAISONS.get(_plat(desc), (desc, desc))


def interroger(couche, env, where="1=1"):
    q = {"geometry": ",".join("%.1f" % v for v in env), "geometryType": "esriGeometryEnvelope", "inSR": 31370,
         "spatialRel": "esriSpatialRelIntersects", "where": where, "outFields": "*", "returnGeometry": "true",
         "outSR": 31370, "f": "json"}
    url = SERVICE + "/%d/query?" % couche + urllib.parse.urlencode(q)
    for essai in range(3):
        try:
            with urllib.request.urlopen(url, timeout=90) as r:
                d = json.load(r)
            if "error" in d:
                raise RuntimeError(d["error"])
            return d.get("features", [])
        except Exception:
            if essai == 2:
                raise
            time.sleep(3)


def poly_esri(geom):
    rings = [r for r in geom.get("rings", []) if len(r) >= 4]
    polys = [Polygon(r) for r in rings]
    polys = [p.buffer(0) for p in polys if p.area > 0]
    return unary_union(polys) if polys else None


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("meta"), ap.add_argument("bed"), ap.add_argument("ponts"), ap.add_argument("sortie")
    ap.add_argument("--marge", type=float, default=3000.0, help="rayon de recherche des zones interdites proches (m)")
    ap.add_argument("--hors-ligne", default="", help="réponses du service déjà lues (JSON {jour: [...], nuit: [...]}) : pas de réseau")
    a = ap.parse_args()
    os.makedirs(a.sortie, exist_ok=True)
    meta = json.load(open(a.meta, encoding="utf-8"))
    g, W, H, cx, cz = meta["grid"], meta["w"], meta["h"], meta["cellX"], meta["cellZ"]
    W2, H2 = meta.get("layers", {}).get("w2", math.ceil(W / 4)), meta.get("layers", {}).get("h2", math.ceil(H / 4))
    x0, y0 = g["x0"], g["y0"]
    cadre = box(x0, y0 - H * cz, x0 + W * cx, y0)
    centre = cadre.centroid
    env = (cadre.bounds[0] - a.marge, cadre.bounds[1] - a.marge, cadre.bounds[2] + a.marge, cadre.bounds[3] + a.marge)

    if a.hors_ligne:
        lu = json.load(open(a.hors_ligne, encoding="utf-8"))
        jour, nuit = lu["jour"], lu["nuit"]
    else:
        jour, nuit = interroger(0, env), interroger(1, env)
        json.dump({"jour": jour, "nuit": nuit, "date": time.strftime("%Y-%m-%d")}, open(os.path.join(a.sortie, "reglementation_brut.json"), "w"), ensure_ascii=False)
    nuit_par_id = {f["attributes"].get("ID_CARTO"): f["attributes"] for f in nuit}

    # eau relevée, ramenée à la grille de 2 m (une maille de 2 m est mouillée si l'une de ses 16 mailles l'est)
    bed = np.array(Image.open(a.bed).convert("RGB"))[..., 2] > 127
    eau2 = np.zeros((H2, W2), bool)
    hh, ww = bed.shape
    for j in range(H2):
        for i in range(W2):
            eau2[j, i] = bed[4 * j:min(4 * j + 4, hh), 4 * i:min(4 * i + 4, ww)].any()

    def vers_px(geom):
        """Lambert 72 -> mailles de 50 cm (pour dessiner à 4 fois la grille des couches)."""
        def pt(x, y):
            return ((x - x0) / cx, (y0 - y) / cz)
        out = []
        for p in getattr(geom, "geoms", [geom]):
            out.append(([pt(*c) for c in p.exterior.coords], [[pt(*c) for c in r.coords] for r in p.interiors]))
        return out

    def raster(geom):
        im = Image.new("L", (W, H), 0)
        d = ImageDraw.Draw(im)
        for ext, trous in vers_px(geom):
            d.polygon(ext, fill=255)
            for t in trous:
                d.polygon(t, fill=0)
        m = np.array(im) > 0
        m2 = np.zeros((H2, W2), bool)
        for j in range(H2):
            for i in range(W2):
                m2[j, i] = m[4 * j:4 * j + 4, 4 * i:4 * i + 4].any()
        return m2

    img = np.zeros((H2, W2, 3), np.uint8)
    zones, regles_cadre, proches = [], {}, []
    # 1. tronçons officiels : règle du cadre et zones interdites
    for f in jour:
        at, geom = f["attributes"], poly_esri(f.get("geometry", {}))
        if geom is None:
            continue
        pj = at.get("PECH_JOUR") or ""
        dedans = geom.intersects(cadre)
        if pj.lower().startswith("interdite"):
            fr, en = raison(at.get("DESC_INT"))
            nom = at.get("NOM_VH") or at.get("NOM") or ""
            if dedans:
                m = raster(geom) & eau2
                if m.any():
                    k = len(zones) + 1
                    zones.append({"id": k, "type": "officielle", "riviere": at.get("NOM"), "lieu": nom,
                                  "raison": {"fr": fr, "en": en}, "source_id": at.get("ID_CARTO")})
                    sel = m & (img[..., 0] == 0)
                    img[sel] = (255, 1, k)
            else:
                proches.append({"riviere": at.get("NOM"), "lieu": nom, "raison": {"fr": fr, "en": en},
                                "distance_m": float(geom.distance(centre)), "geom": geom})
        elif dedans:
            nt = nuit_par_id.get(at.get("ID_CARTO"), {})
            cle = (pj, at.get("ZONE_EAUX"), at.get("PRELEVEMENT"), nt.get("PE_NUIT"))
            r = regles_cadre.setdefault(cle, {"peche_jour": pj, "zone_eaux": at.get("ZONE_EAUX"), "prelevement": at.get("PRELEVEMENT"),
                                              "peche_nuit": nt.get("PE_NUIT"), "rivieres": [], "federations": []})
            for k2, v in (("rivieres", at.get("NOM")), ("federations", at.get("FED_PECH"))):
                if v and v not in r[k2]:
                    r[k2].append(v)
    # 2. ponts et passerelles (règle « excepté des ponts et passerelles »)
    sauf_ponts = any("ponts et passerelles" in (r["peche_jour"] or "") for r in regles_cadre.values())
    if sauf_ponts:
        pg = json.load(open(a.ponts, encoding="utf-8"))
        for f in pg["features"]:
            p = f["properties"]
            geom = shape(f["geometry"]).buffer(0)
            if not geom.intersects(cadre):
                continue
            m = raster(geom) & eau2
            if not m.any():
                continue
            passerelle = (p.get("NATUR_CODE") == "PAS")
            k = len(zones) + 1
            zones.append({"id": k, "type": "passerelle" if passerelle else "pont", "nom": p.get("nom") or "",
                          "source_id": p.get("GEOREF_ID"), "pixels": int(m.sum())})
            sel = m & (img[..., 0] == 0)
            img[sel] = (255, 3 if passerelle else 2, k)
    for z in zones:
        z["pixels"] = int((img[..., 2] == z["id"]).sum())

    # 3. zones interdites proches, regroupées par site (moins de 400 m entre elles)
    sites = []
    for p in sorted(proches, key=lambda q: q["distance_m"]):
        for s in sites:
            if p["geom"].distance(s["geom"]) < 400 and p["riviere"] == s["riviere"]:
                s["geom"] = s["geom"].union(p["geom"])
                s["distance_m"] = min(s["distance_m"], p["distance_m"])
                if p["raison"] not in s["raisons"]:
                    s["raisons"].append(p["raison"])
                if "/" in (p["lieu"] or "") and not s["nom"]:
                    s["nom"] = p["lieu"].split("/", 1)[1].strip()
                break
        else:
            sites.append({"riviere": p["riviere"], "nom": p["lieu"].split("/", 1)[1].strip() if "/" in (p["lieu"] or "") else "",
                          "raisons": [p["raison"]], "distance_m": p["distance_m"], "geom": p["geom"]})
    ordre = [v[0] for v in RAISONS.values()]
    for s in sites:
        s["raisons"].sort(key=lambda r: ordre.index(r["fr"]) if r["fr"] in ordre else len(ordre))
        c = s.pop("geom").centroid
        s["distance_m"] = int(round(s["distance_m"] / 100.0) * 100)      # le sens (amont, aval) n'est pas dans la donnée : non écrit
        s["centre_lambert72"] = [round(c.x, 1), round(c.y, 1)]

    Image.fromarray(img).save(os.path.join(a.sortie, "reglementation.png"))
    bloc = {
        "png": "reglementation.png", "existe": True, "mot": {"fr": "officiel", "en": "official"},
        "regles": list(regles_cadre.values()), "zones": zones, "proches": sites[:6],
        "source": {"fr": "SPW, Cartographie de la législation sur la pêche dans les voies hydrauliques wallonnes ; ponts et passerelles : PICC (SPW, CC BY 4.0).",
                   "en": "SPW, map of fishing legislation on Walloon waterways; bridges and footbridges: PICC (SPW, CC BY 4.0)."},
        "service": SERVICE, "carte": CARTE, "date_lecture": time.strftime("%Y-%m-%d"),
        "licence": "Carte web du SPW « utilisable sans restriction » ; fiche de la donnée non lisible depuis l'espace de travail ; PICC CC BY 4.0.",
    }
    json.dump(bloc, open(os.path.join(a.sortie, "reglementation.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("zones interdites dans le cadre :", [(z["type"], z.get("nom") or z.get("lieu", ""), z["pixels"]) for z in zones])
    print("règle du cadre :", [(r["peche_jour"], r["zone_eaux"], r["prelevement"], r["peche_nuit"]) for r in regles_cadre.values()])
    print("zones interdites proches :", [(s["riviere"], s["nom"], s["distance_m"], [r["fr"] for r in s["raisons"]]) for s in sites[:6]])


if __name__ == "__main__":
    main()
