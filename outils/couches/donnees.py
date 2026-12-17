#!/usr/bin/env python3
"""Données publiques utiles au pêcheur autour d'un spot de Wallonie, avec la licence lue sur la fiche de chaque donnée.

    python3 -I donnees.py LON LAT DEMI_LARGEUR_M DEMI_HAUTEUR_M SORTIE [--marge M] [--meta meta.json]

Mêmes quatre premiers arguments que carte_ecarts.py. Écrit dans SORTIE :
  egouts.geojson, bassins.geojson, zones_inondables.geojson (aléa d'inondation, CC BY 4.0),
  zones_inondables_zi.geojson (zones inondables Directive 2007/60, licence non ouverte), ponts.geojson,
  rivieres.geojson, sources.json, arrivees.json (format du contrat, section 5).

Géométries en Lambert 72 (EPSG:31370). Chaque objet porte en propriétés : x, y (point représentatif, Lambert 72),
lon, lat (WGS84), i, j (mailles du relevé, si --meta), dans_cadre (vrai si l'objet touche le cadre).
Rien n'est ajouté ni déplacé : les objets sont ceux des services, tels quels.
"""
import argparse
import datetime
import json
import os
import re
import sys
import time
import urllib.parse
import xml.etree.ElementTree as ET

import requests
from pyproj import Transformer

SPW = "https://geoservices.wallonie.be/arcgis/rest/services"
INASEP = "https://geoportail.inasep.be/server/rest/services/PASH/MapServer"
METAWAL = "https://metawal.wallonie.be/geonetwork/srv/api/records/{}/formatters/xml"
FICHE = "https://geoportail.wallonie.be/catalogue/{}.html"

# Couches : (clé, service, couche, filtre SQL, type d'objet)
COUCHES = {
    "deversoirs": (INASEP, 3, "1=1", "deversoir"),
    "exutoires": (INASEP, 4, "1=1", "exutoire"),
    "inasep_zone": (INASEP, 8, "1=1", None),  # régime d'assainissement : sert à savoir si l'INASEP couvre le cadre
    "bassins": (SPW + "/MOBILITE/BASSINS_ORAGE/MapServer", 0, "1=1", "bassin"),
    "alea": (SPW + "/EAU/ALEA_INOND/MapServer", 2, "1=1", "alea"),
    "zi_deb_ext": (SPW + "/EAU/ZI/MapServer", 2, "1=1", "debordement_extreme"),
    "zi_deb_100": (SPW + "/EAU/ZI/MapServer", 5, "1=1", "debordement_100ans"),
    "zi_deb_50": (SPW + "/EAU/ZI/MapServer", 8, "1=1", "debordement_50ans"),
    "zi_deb_25": (SPW + "/EAU/ZI/MapServer", 11, "1=1", "debordement_25ans"),
    "ponts_emprise": (SPW + "/TOPOGRAPHIE/PICC_VDIFF/MapServer", 12, "NATUR_CODE IN ('PON','PAS')", "emprise"),
    "ponts_piles": (SPW + "/TOPOGRAPHIE/PICC_VDIFF/MapServer", 10, "NATUR_CODE = 'PDP'", "pile"),
    "toponymes_ponts": (SPW + "/TOPOGRAPHIE/PICC_VDIFF/MapServer", 0, "LIEU_NOM LIKE 'Pont%' OR LIEU_NOM LIKE 'Passerelle%'", None),
    "rivieres": (SPW + "/EAU/RES_HYDRO_WAL/MapServer", 1, "1=1", "axe"),
}

# Thèmes : couches, fiche de la donnée (Metawal) ; None = pas de fiche trouvée
THEMES = {
    "egouts": {"couches": ["deversoirs", "exutoires"], "fiche": None,
               "fiche_url": "https://geoportail.inasep.be/portal/home/item.html?id=4045fc1e58d240acb1facf14d7f6cf19",
               "licence_fixe": "Aucune licence affichée : service PASH et élément du portail INASEP (licenseInfo vide)."},
    "bassins": {"couches": ["bassins"], "fiche": "92e1ca5c-4344-4334-ba8c-9658ddc364fc"},
    "zones_inondables": {"couches": ["alea"], "fiche": "14084108-2c7b-4091-b62d-ff0fc235213a"},
    "zones_inondables_zi": {"couches": ["zi_deb_ext", "zi_deb_100", "zi_deb_50", "zi_deb_25"],
                            "fiche": "5b165b25-0b59-4c64-8908-3a82ae1ba304"},
    "ponts": {"couches": ["ponts_emprise", "ponts_piles"], "fiche": "b795de68-726c-4bdf-a62a-a42686aa5b6f"},
    "rivieres": {"couches": ["rivieres"], "fiche": "407d2651-e652-4652-8767-459453155bbe"},
}

L72 = Transformer.from_crs("EPSG:4326", "EPSG:31370", always_xy=True)
WGS = Transformer.from_crs("EPSG:31370", "EPSG:4326", always_xy=True)
SESSION = requests.Session()
SESSION.headers["User-Agent"] = "outil-donnees-spot/1.0"


# ---------- calculs purs ----------

def maille(meta, x, y):
    """Lambert 72 -> maille (i, j) du relevé (formule du contrat, section 4)."""
    g = meta["grid"]
    return (x - g["x0"]) / meta["cellX"] - 0.5, (g["y0"] - y) / meta["cellZ"] - 0.5


def cadre_lambert(lon, lat, dx, dy):
    x, y = L72.transform(lon, lat)
    return (x - dx, y - dy, x + dx, y + dy)


def verdict(texte):
    """« oui » seulement si une licence ouverte est écrite ; « non » si la publication web est interdite ; sinon « incertain »."""
    if not texte:
        return "incertain"
    t = texte.lower()
    if re.search(r"\bcc[- ]?by\b|creative commons|licence ouverte|open data commons", t):
        return "oui"
    if "ni publier les données sur internet" in t or "publication interdite" in t:
        return "non"
    return "incertain"


def citation(texte, n=14):
    mots = (texte or "").split()
    return " ".join(mots[:n]) + (" …" if len(mots) > n else "")


# ---------- réseau ----------

def _get(url, params, essais=3):
    for k in range(essais):
        try:
            r = SESSION.get(url, params=params, timeout=60)
            r.raise_for_status()
            d = r.json()
            if "error" in d:
                raise RuntimeError(f"{url} : {d['error']}")
            return d
        except Exception:
            if k == essais - 1:
                raise
            time.sleep(2 + 3 * k)


def _env_params(env, sr):
    return {"geometry": ",".join(f"{v:.6f}" for v in env), "geometryType": "esriGeometryEnvelope",
            "inSR": sr, "spatialRel": "esriSpatialRelIntersects"}


def compter(cle, env, sr=31370):
    service, couche, where, _ = COUCHES[cle]
    p = {"where": where, "returnCountOnly": "true", "f": "json", **_env_params(env, sr)}
    return _get(f"{service}/{couche}/query", p)["count"]


def compter_wgs84(cle, env):
    return compter(cle, env, sr=4326)


def telecharger(cle, env, sr=31370):
    """Tous les objets de la couche qui touchent l'enveloppe, géométrie en Lambert 72 (Esri JSON), par pages."""
    service, couche, where, _ = COUCHES[cle]
    info = _get(f"{service}/{couche}", {"f": "json"})
    page = int(info.get("maxRecordCount") or 1000)
    objets, offset = [], 0
    while True:
        p = {"where": where, "outFields": "*", "returnGeometry": "true", "outSR": 31370, "f": "json",
             "resultOffset": offset, "resultRecordCount": page, "orderByFields": info.get("objectIdField") or "OBJECTID",
             **_env_params(env, sr)}
        d = _get(f"{service}/{couche}/query", p)
        objets += d.get("features", [])
        if not d.get("exceededTransferLimit") and len(d.get("features", [])) < page:
            break
        offset += page
    return objets


def lire_fiche(uuid):
    """Texte des contraintes légales de la fiche Metawal (toutes les sections, dans l'ordre)."""
    r = SESSION.get(METAWAL.format(uuid), timeout=60)
    r.raise_for_status()
    t = ET.fromstring(r.content)
    textes = []
    for e in t.iter():
        if e.tag.endswith("}MD_LegalConstraints") or e.tag.endswith("}MD_Constraints"):
            textes.append(" ".join(x.strip() for x in e.itertext() if x.strip()))
    titre = ""
    for e in t.iter():
        if e.tag.endswith("}citation"):
            titre = next((x.strip() for x in e.itertext() if x.strip()), "")
            break
    return titre, textes


def texte_licence(textes):
    """Choisit la phrase de licence : celle qui parle de licence, de CPU ou de CGU (pas la simple condition d'accès)."""
    for motif in (r"licence", r"\bCPU\b|\bCGU\b", r"redistribu|publier"):
        for s in textes:
            if re.search(motif, s, re.I):
                m = re.search(r"(Licence[^:]*:|CPU[^:]*:|CGU[^:]*:)", s)
                return s[m.start():] if m else s
    return " ".join(textes)


# ---------- géométrie ----------

def _aire(r):
    return sum(r[k][0] * r[k + 1][1] - r[k + 1][0] * r[k][1] for k in range(len(r) - 1)) / 2


def esri_vers_geojson(g):
    if g is None:
        return None, None
    if "x" in g:
        return {"type": "Point", "coordinates": [g["x"], g["y"]]}, (g["x"], g["y"])
    if "paths" in g:
        pts = [p for ch in g["paths"] for p in ch]
        milieu = pts[len(pts) // 2]
        return {"type": "MultiLineString", "coordinates": g["paths"]}, (milieu[0], milieu[1])
    if "rings" in g:
        polys = []
        for r in g["rings"]:
            if _aire(r) <= 0 or not polys:  # Esri : anneau extérieur dans le sens horaire (aire négative)
                polys.append([r])
            else:
                polys[-1].append(r)
        pts = [p for r in g["rings"] for p in r]
        cx = sum(p[0] for p in pts) / len(pts)
        cy = sum(p[1] for p in pts) / len(pts)
        return {"type": "MultiPolygon", "coordinates": polys}, (cx, cy)
    return None, None


def _bbox_geom(g):
    pts = [g["coordinates"]] if g["type"] == "Point" else (
        [p for ch in g["coordinates"] for p in ch] if g["type"] == "MultiLineString"
        else [p for poly in g["coordinates"] for r in poly for p in r])
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    return min(xs), min(ys), max(xs), max(ys)


def touche(g, cadre):
    a = _bbox_geom(g)
    return not (a[2] < cadre[0] or a[0] > cadre[2] or a[3] < cadre[1] or a[1] > cadre[3])


def collection(objets, cle, cadre, ids_cadre, meta, extra=None):
    feats = []
    for o in objets:
        geom, rep = esri_vers_geojson(o.get("geometry"))
        if geom is None:
            continue
        a = dict(o["attributes"])
        oid = a.get("OBJECTID")
        lon, lat = WGS.transform(*rep)
        p = {"couche": cle, "type": COUCHES[cle][3], **a, "x": round(rep[0], 2), "y": round(rep[1], 2),
             "lon": round(lon, 7), "lat": round(lat, 7), "dans_cadre": oid in ids_cadre}
        if meta:
            i, j = maille(meta, *rep)
            p["i"], p["j"] = round(i, 2), round(j, 2)
        if extra:
            p.update(extra(o, rep))
        feats.append({"type": "Feature", "geometry": geom, "properties": p})
    return feats


def ecrire_geojson(chemin, feats, nom):
    with open(chemin, "w", encoding="utf-8") as f:
        json.dump({"type": "FeatureCollection", "name": nom,
                   "crs": {"type": "name", "properties": {"name": "urn:ogc:def:crs:EPSG::31370"}},
                   "features": feats}, f, ensure_ascii=False)


# ---------- programme ----------

def main():
    ap = argparse.ArgumentParser(description="Données publiques autour d'un spot (Wallonie) et licences")
    ap.add_argument("lon", type=float), ap.add_argument("lat", type=float)
    ap.add_argument("dx", type=float), ap.add_argument("dy", type=float)
    ap.add_argument("sortie")
    ap.add_argument("--marge", type=float, default=500.0, help="marge autour du cadre, en mètres (défaut 500)")
    ap.add_argument("--meta", default="", help="meta.json du socle (bloc META) pour calculer les mailles i, j")
    a = ap.parse_args()

    os.makedirs(a.sortie, exist_ok=True)
    meta = json.load(open(a.meta, encoding="utf-8")) if a.meta and os.path.exists(a.meta) else None
    if a.meta and not meta:
        print(f"meta absent ({a.meta}) : pas de mailles i, j", file=sys.stderr)
    cadre = cadre_lambert(a.lon, a.lat, a.dx, a.dy)
    large = (cadre[0] - a.marge, cadre[1] - a.marge, cadre[2] + a.marge, cadre[3] + a.marge)
    jour = datetime.date.today().isoformat()

    # objets du cadre élargi, puis repérage de ceux qui touchent le cadre (requête du serveur, pas de calcul maison)
    brut, ids = {}, {}
    for cle in COUCHES:
        if cle == "inasep_zone":
            continue
        brut[cle] = telecharger(cle, large)
        ids[cle] = {o["attributes"].get("OBJECTID") for o in telecharger(cle, cadre)} if brut[cle] else set()

    # noms des ponts : toponyme PICC « Pont … » / « Passerelle … » le plus proche, à 120 m au plus
    topos = []
    for o in brut.pop("toponymes_ponts"):
        g = o.get("geometry") or {}
        if "x" in g:
            topos.append((o["attributes"].get("LIEU_NOM"), g["x"], g["y"]))
        elif "paths" in g or "rings" in g:
            _, rep = esri_vers_geojson(g)
            topos.append((o["attributes"].get("LIEU_NOM"), rep[0], rep[1]))
    ids.pop("toponymes_ponts")

    def nom_pont(o, rep):
        best = None
        for nom, x, y in topos:
            d = ((x - rep[0]) ** 2 + (y - rep[1]) ** 2) ** 0.5
            if d <= 120 and (best is None or d < best[1]):
                best = (nom, d)
        return {"nom": best[0] if best else "", "nom_source": "toponyme PICC le plus proche" if best else "aucun toponyme à 120 m",
                "nom_distance_m": round(best[1], 1) if best else None}

    sources = {"date_lecture": jour, "outil": "outils/couches/donnees.py",
               "cadre": {"lon": a.lon, "lat": a.lat, "demi_largeur_m": a.dx, "demi_hauteur_m": a.dy, "marge_m": a.marge,
                         "lambert72": [round(v, 2) for v in cadre], "lambert72_avec_marge": [round(v, 2) for v in large]},
               "themes": {}}
    fichiers = {"egouts": "egouts.geojson", "bassins": "bassins.geojson", "zones_inondables": "zones_inondables.geojson",
                "zones_inondables_zi": "zones_inondables_zi.geojson", "ponts": "ponts.geojson", "rivieres": "rivieres.geojson"}

    for theme, d in THEMES.items():
        feats = []
        for cle in d["couches"]:
            feats += collection(brut[cle], cle, cadre, ids[cle], meta, nom_pont if theme == "ponts" else None)
        ecrire_geojson(os.path.join(a.sortie, fichiers[theme]), feats, theme)
        if d["fiche"]:
            titre, textes = lire_fiche(d["fiche"])
            lic = texte_licence(textes)
            fiche_url = FICHE.format(d["fiche"])
        else:
            titre, lic, fiche_url = "", d["licence_fixe"], d["fiche_url"]
        couverture = None
        if theme == "egouts":
            couverture = compter("inasep_zone", cadre) > 0
        n_cadre = sum(1 for f in feats if f["properties"]["dans_cadre"])
        sources["themes"][theme] = {
            "service": sorted({f"{COUCHES[c][0]}/{COUCHES[c][1]}" for c in d["couches"]}),
            "fiche": fiche_url, "titre_fiche": titre, "date_lecture": jour,
            "n_cadre": n_cadre, "n_marge": len(feats) - n_cadre, "n_cadre_et_marge": len(feats),
            "par_couche": {c: {"cadre": len(ids[c]), "cadre_et_marge": len(brut[c])} for c in d["couches"]},
            "licence": citation(lic), "publiable": verdict(lic), "fichier": fichiers[theme]}
        if couverture is not None:
            sources["themes"][theme]["zone_couverte_par_le_service"] = couverture

    # arrivées (format du contrat) : points du cadre seulement, et seulement si la licence est clairement ouverte
    arr = {}
    for theme in ("egouts", "bassins"):
        s = sources["themes"][theme]
        feats = json.load(open(os.path.join(a.sortie, fichiers[theme]), encoding="utf-8"))["features"]
        dedans = [f["properties"] for f in feats if f["properties"]["dans_cadre"] and f["geometry"]["type"] == "Point"]
        pts = []
        if s["publiable"] == "oui":
            for p in dedans:
                pts.append({"i": p.get("i"), "j": p.get("j"), "x": p["x"], "y": p["y"], "lon": p["lon"], "lat": p["lat"],
                            "type": p["type"], "nom": str(p.get("OAA") or p.get("NomAgglo") or p.get("NOM") or "")})
        existe = s.get("zone_couverte_par_le_service", True)
        arr[theme] = {"existe": bool(existe), "publiable": s["publiable"], "licence": s["licence"],
                      "source": s["fiche"], "date": jour, "points": pts, "n_dans_le_cadre": len(dedans),
                      "note": {"fr": "Aucune arrivée dans les données publiques pour ce cadre ; cela ne prouve pas qu'il n'y en a pas."
                               if not dedans else "Points non envoyés : licence pas clairement ouverte." if not pts else "",
                               "en": "No outlet in the public data for this area; that does not prove there is none."
                               if not dedans else "Points withheld: the licence is not clearly open." if not pts else ""}}
        if theme == "egouts" and not existe:
            arr[theme]["note"] = {"fr": "Pas de données publiques d'égouts trouvées pour ce cadre (hors zone INASEP).",
                                  "en": "No public sewer data found for this area (outside the INASEP area)."}
    with open(os.path.join(a.sortie, "arrivees.json"), "w", encoding="utf-8") as f:
        json.dump(arr, f, ensure_ascii=False, indent=1)
    with open(os.path.join(a.sortie, "sources.json"), "w", encoding="utf-8") as f:
        json.dump(sources, f, ensure_ascii=False, indent=1)
    for t, s in sources["themes"].items():
        print(f"{t:22s} cadre {s['n_cadre']:4d}  marge {s['n_marge']:5d}  publiable {s['publiable']}")


if __name__ == "__main__":
    main()
