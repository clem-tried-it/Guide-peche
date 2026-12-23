"""Toutes les voies relevées, leurs coupures (barrages, écluses, ascenseurs) et leurs biefs -> sortie/reseau.json

Usage : python3 -I reseau.py            axes, coupures, biefs de toutes les voies (cache/voies.json), puis sortie/reseau.json
        python3 -I reseau.py --verifie  refait aussi le contrôle de niveau de chaque coupure sur le MNT laser

Règles
- Voie : axe navigable du SPW (couche 5) dont au moins 40 % de la longueur porte un relevé dans le GeoTIFF.
- Coupure : écluse, barrage, ascenseur ou plan incliné (couche 0), rattaché à la voie relevée la plus proche. Une écluse et
  le barrage du même site (moins de 600 m) ne font qu'une coupure, posée à l'écluse si l'axe la traverse, sinon à l'ouvrage le plus
  proche de l'axe. Une porte de garde, ouverte en temps normal, n'est pas une coupure.
- Une coupure n'est gardée que si le MNT laser montre deux niveaux d'eau de part et d'autre (cache/verif_coupures.json).
- Les numéros vont dans le sens des abscisses (« cumulées ») du SPW : amont -> aval pour les rivières.
"""
import json
import math
import os
import re
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from commun import CACHE, SORTIE, Releve, axes, couche, sans_accent, simplifier  # noqa: E402

COUVERTURE_MIN = 0.40
LIMITES = "https://geoservices.wallonie.be/arcgis/rest/services/LIMITES/LIMITES_QS_STATBEL/MapServer/0/query"

# Identifiant et noms affichés de chaque voie (AXE_ID du SPW -> id, français, anglais). Le français est l'AXE_NOM du SPW,
# remis en minuscules ; l'anglais en est la traduction.
AUTRES = {421: ("Ourthe", "Ourthe")}  # voies non relevées qui touchent une voie relevée
VOIES = {
    41: ("sambre", "Sambre", "Sambre"),
    404: ("meuse-mitoyenne-amont", "Meuse mitoyenne amont", "Upstream border Meuse"),
    40: ("meuse", "Meuse", "Meuse"),
    43: ("basse-meuse", "Basse Meuse", "Lower Meuse"),
    46: ("meuse-mitoyenne-sud", "Meuse mitoyenne sud", "Southern border Meuse"),
    403: ("derivation-meuse", "Dérivation de la Meuse", "Meuse Diversion"),
    20: ("canal-albert", "Canal Albert", "Albert Canal"),
    21: ("canal-lanaye", "Canal de Lanaye", "Lanaye Canal"),
    45: ("canal-monsin", "Canal de Monsin", "Monsin Canal"),
    28: ("haccourt-vise", "Canal de Haccourt à Visé", "Haccourt–Visé Canal"),
    42: ("canal-ourthe", "Canal de l'Ourthe", "Ourthe Canal"),
    30: ("charleroi-bruxelles", "Canal Charleroi-Bruxelles", "Charleroi–Brussels Canal"),
    301: ("branche-bellecourt", "Branche de Bellecourt", "Bellecourt Branch"),
    302: ("branche-seneffe", "Branche de Seneffe", "Seneffe Branch"),
    303: ("branche-ronquieres", "Branche de Ronquières", "Ronquières Branch"),
    60: ("centre-grand-gabarit", "Canal du Centre à grand gabarit", "Canal du Centre (large gauge)"),
    65: ("centre-historique", "Canal du Centre historique", "Historic Canal du Centre"),
    651: ("bras-centre-historique", "Bras du canal du Centre historique", "Arm of the historic Canal du Centre"),
    64: ("embranchement-principal", "Embranchement principal", "Main Branch"),
    641: ("branche-la-louviere", "Branche de La Louvière", "La Louvière Branch"),
    601: ("branche-croyere", "Branche de la Croyère", "La Croyère Branch"),
    63: ("nimy-blaton-peronnes", "Canal Nimy-Blaton-Péronnes", "Nimy–Blaton–Péronnes Canal"),
    633: ("grand-large-mons", "Grand Large de Mons", "Grand Large, Mons"),
    634: ("grand-large-peronnes", "Grand Large de Péronnes", "Grand Large, Péronnes"),
    62: ("pommeroeul-conde", "Canal Pommerœul-Condé", "Pommerœul–Condé Canal"),
    61: ("blaton-ath", "Canal Blaton-Ath", "Blaton–Ath Canal"),
    18: ("dendre", "Dendre", "Dender"),
    50: ("haut-escaut", "Haut-Escaut", "Upper Scheldt"),
    58: ("canal-espierres", "Canal de l'Espierres", "Espierres Canal"),
    85: ("lys-mitoyenne", "Lys mitoyenne à grand gabarit", "Border Lys (large gauge)"),
    851: ("lys-petit-gabarit", "Lys mitoyenne à petit gabarit", "Border Lys (small gauge)"),
    854: ("bras-basse-ville", "Bras de Basse-Ville", "Basse-Ville Arm"),
    855: ("bras-warneton", "Bras de Warneton", "Warneton Arm"),
}
ARTICLE = {"canal": "du ", "bras": "du ", "embranchement": "de l'", "grand": "du ", "haut-escaut": "du "}  # sinon « de la »


def du(nom):
    """« de » + nom de voie, avec le bon article."""
    n = nom[0].lower() + nom[1:] if sans_accent(nom).split()[0] in ("canal", "bras", "embranchement", "branche", "derivation") else nom
    return ARTICLE.get(sans_accent(nom).split()[0], "de la ") + n


def nom_de_lieu(brut):
    """Lieu contenu dans un OUVRAGE_NOM du SPW : sans le type d'ouvrage, le numéro ni les dimensions."""
    s = re.sub(r"[_-]\s*\d+([.,]\d+)?\s*(x.*)?$", "", brut)  # dimensions, parfois coupées par le champ du SPW (38 caractères)
    s = s.replace("_", " ")
    s = re.sub(r"^(Eclusen°|Ecluses?\s*n°|Ecluses?|Ascenseur)\s*\d*", "", s)
    s = re.sub(r"^\s*(funiculaire )?(de |d')", "", s)
    s = re.sub(r"^(Passerelle su[re] barrage( gauche| droit)?|Grand barrage|Petit barrage|Barrage|Plan incliné)[\s-]*(n°\s*\d+)?\s*(de l'|de |d')?", "", s)
    s = re.sub(r"\s*&.*$", "", s).strip(" -_")
    s = s.replace("Solré s/", "Solre s/")  # l'accent est une coquille : la localité s'écrit Solre-sur-Sambre (secteurs Statbel servis par le SPW)
    s = re.sub(r"\s+s/\s*[Ss]ambre", "-sur-Sambre", s)
    return s


def genre(brut):
    n = sans_accent(brut)
    if re.search(r"desaffecte|ancienne|remblaye|^mur|^mole|^tete|^batiment|^future|prive", n):
        return None
    if re.match(r"ecluses?\s*(n|_|d|\d)", n) or n.startswith("eclusen"):
        return "ecluse"
    if n.startswith("ascenseur"):
        return "ascenseur"
    if n.startswith("plan incline"):
        return "plan incline"
    if re.match(r"((grand|petit) )?barrage", n) and "moulin" not in n:
        return "barrage"
    if re.match(r"passerelle su[re] (le )?barrage", n):
        return "passerelle de barrage"
    return None


def couverture(axe, R, pas=50.0):
    """Part de l'axe où il y a un relevé (lue dans les aperçus du GeoTIFF), et abscisses extrêmes relevées."""
    pks = np.arange(axe.debut, axe.fin, pas)
    ok = np.zeros(len(pks), bool)
    for k, pk in enumerate(pks):
        c, l = R.maille(*axe.a(pk))
        c0, l0 = int(c) - 64, int(l) - 64
        if 0 <= c0 and 0 <= l0 and c0 + 128 <= R.W and l0 + 128 <= R.H:
            ok[k] = np.isfinite(R.lire_reduit(c0, l0, 128, 128, 8)).mean() > 0.02
    return float(ok.mean()), ok


def coupures(relevees):
    """Sites d'ouvrages de chaque voie : {AXE_ID: [site, ...]} dans l'ordre des abscisses."""
    pts = {}
    for f in couche(0):
        brut = f["attributes"]["OUVRAGE_NOM"] or ""
        g = genre(brut)
        if not g:
            continue
        x, y = f["geometry"]["x"], f["geometry"]["y"]
        proche = min(((float(a.projeter(x, y)[1]), k) for k, a in relevees.items()))
        if proche[0] > 130:
            continue
        pk = float(relevees[proche[1]].projeter(x, y)[0])
        pts.setdefault(proche[1], []).append({"pk": pk, "d": proche[0], "genre": g, "brut": brut, "x": x, "y": y})
    sites = {}
    for k, liste in pts.items():
        liste.sort(key=lambda p: p["pk"])
        noyaux = []  # écluses, ascenseurs : un site chacun, sauf sas voisins (moins de 120 m)
        for p in liste:
            if p["genre"] in ("ecluse", "ascenseur", "plan incline"):
                if noyaux and p["pk"] - noyaux[-1][-1]["pk"] < 120:
                    noyaux[-1].append(p)
                else:
                    noyaux.append([p])
        seuls = []
        for p in liste:
            if "barrage" in p["genre"]:
                proche = min(noyaux, key=lambda n: min(abs(q["pk"] - p["pk"]) for q in n), default=None)
                if proche and min(abs(q["pk"] - p["pk"]) for q in proche) < 600:
                    proche.append(p)
                elif seuls and abs(seuls[-1][0]["pk"] - p["pk"]) < 120:
                    seuls[-1].append(p)
                else:
                    seuls.append([p])
        s = []
        for n in noyaux + seuls:
            sas = [p for p in n if p["genre"] not in ("barrage", "passerelle de barrage")]
            bar = [p for p in n if p["genre"] in ("barrage", "passerelle de barrage")]
            ref = min(sas or bar, key=lambda p: p["d"])
            if ref["d"] > 15 and bar:  # l'axe ne traverse pas l'écluse : c'est le barrage qu'il franchit
                ref = min(n, key=lambda p: p["d"])
            lieux = [nom_de_lieu(p["brut"]) for p in sas + bar]
            lieu = next((t for t in lieux if t and not re.fullmatch(r"n?°?\s*\d*", t)), "")
            num = next((re.search(r"n°\s*(\d+)|_(\d+)_", p["brut"]) for p in sas), None)
            s.append({"pk": round(ref["pk"], 1), "lieu": lieu, "numero": int(next(g for g in num.groups() if g)) if num else None,
                      "ouvrages": [{"genre": "barrage" if p["genre"] == "passerelle de barrage" else p["genre"], "nom_spw": p["brut"],
                                    "x": round(p["x"], 1), "y": round(p["y"], 1), "pk": round(p["pk"], 1), "axe_m": round(p["d"], 1)} for p in sas + bar]})
        s.sort(key=lambda t: t["pk"])
        for t in s:  # deux sites du même lieu sur une voie : le numéro de l'écluse les distingue
            memes = [u for u in s if sans_accent(u["lieu"]) == sans_accent(t["lieu"])]
            t["nom"] = t["lieu"] + (f" n° {t['numero']}" if len(memes) > 1 and t["numero"] else "")
        sites[k] = s
    return sites


def lire_mnt(x, y):
    """Altitude du MNT laser 2021-2022 en un point (même service et même lecture que scene_spot.sonder_mnt)."""
    import scene_spot as ss
    try:
        d = ss.lire_url(ss.MNT, {"geometry": f"{x},{y}", "geometryType": "esriGeometryPoint", "sr": 31370, "layers": "all", "tolerance": 0,
                                 "mapExtent": f"{x-5},{y-5},{x+5},{y+5}", "imageDisplay": "100,100,96", "returnGeometry": "false", "f": "json"})
        return float(next(v for k, v in d["results"][0]["attributes"].items() if k.endswith("Pixel Value")))
    except Exception:
        return None


def tranche(v, large=0.10):
    """Niveau le plus fréquent : médiane de la tranche de 10 cm la plus fournie (règle de scene_spot.niveau_eau)."""
    v = np.sort(np.asarray([a for a in v if a is not None], float))
    if not len(v):
        return None, 0, 0
    n = [int(((v >= a) & (v < a + large)).sum()) for a in v]
    k = int(np.argmax(n))
    return round(float(np.median(v[(v >= v[k]) & (v < v[k] + large)])), 2), n[k], len(v)


def verifier_coupures(relevees, sites, refaire=False):
    """Niveau d'eau de part et d'autre de chaque coupure, sur l'axe : 24 points de MNT de chaque côté."""
    f = os.path.join(CACHE, "verif_coupures.json")
    if os.path.isfile(f) and not refaire:
        return json.load(open(f))
    out = {}
    taches = []
    for k, s in sites.items():
        a = relevees[k]
        bornes = [a.debut] + [t["pk"] for t in s] + [a.fin]
        for i, t in enumerate(s):
            marge = max([abs(o["pk"] - t["pk"]) for o in t["ouvrages"]] + [0]) + 90
            for cote, (lo, hi) in {"amont": (max(bornes[i] + 90, t["pk"] - marge - 500), t["pk"] - marge),
                                   "aval": (t["pk"] + marge, min(bornes[i + 2] - 90, t["pk"] + marge + 500))}.items():
                if hi - lo < 20:
                    continue
                taches += [(f"{k}:{t['pk']}", cote, *a.a(pk)) for pk in np.linspace(lo, hi, 24)]
    with ThreadPoolExecutor(8) as ex:
        z = list(ex.map(lambda t: lire_mnt(t[2], t[3]), taches))
    for t, v in zip(taches, z):
        out.setdefault(t[0], {}).setdefault(t[1], []).append(v)
    res = {}
    for c, d in out.items():
        am, av = tranche(d.get("amont", [])), tranche(d.get("aval", []))
        res[c] = {"amont": am, "aval": av, "ecart": round(am[0] - av[0], 2) if am[0] is not None and av[0] is not None else None}
    json.dump(res, open(f, "w"), indent=1)
    return res


def lieu_statbel(x, y):
    """Localité (ancienne commune) et commune d'un point, d'après les secteurs Statbel servis par le SPW ; gardé en cache."""
    import scene_spot as ss
    f = os.path.join(CACHE, "lieux.json")
    c = json.load(open(f)) if os.path.isfile(f) else {}
    cle = f"{x:.0f},{y:.0f}"
    if cle not in c:
        d = ss.lire_url(LIMITES, {"geometry": f"{x},{y}", "geometryType": "esriGeometryPoint", "inSR": 31370, "spatialRel": "esriSpatialRelIntersects",
                                  "outFields": "T_NIS6_FR,T_MUN_FR", "returnGeometry": "false", "f": "json"})
        c[cle] = [d["features"][0]["attributes"][k] for k in ("T_NIS6_FR", "T_MUN_FR")] if d.get("features") else None
        json.dump(c, open(f, "w"), ensure_ascii=False, indent=0)
    return c[cle]


def bout(axe, relevees, tous, sites, fin):
    """Nom d'une extrémité de voie : l'ouvrage d'une autre voie qui la ferme, la voie qui la touche, la limite de Région notée par le SPW, ou la commune."""
    p = axe.p[-1 if fin else 0]
    for k, s in sites.items():
        for t in s:
            if k != axe.ident and t["lieu"] and min(math.dist(p, (o["x"], o["y"])) for o in t["ouvrages"]) < 110:
                return ouvrage(t)
    autres = sorted((float(a.projeter(*p)[1]), k not in relevees, k) for k, a in tous.items() if k != axe.ident and (k in relevees or k in AUTRES))
    if autres and autres[0][0] < 130:
        fr, en = VOIES[autres[0][2]][1:] if autres[0][2] in VOIES else AUTRES[autres[0][2]]
        d = du(fr)
        au = d.replace("du ", "au ", 1) if d.startswith("du ") else "à " + d[3:] if d.startswith("de ") else d
        return {"nom": {"fr": fr, "en": en}, "du": d, "au": au, "en": ("the " if en not in ("Grand Large, Mons", "Grand Large, Péronnes") else "") + en}
    for q in couche(0):
        n = sans_accent(q["attributes"]["OUVRAGE_NOM"])
        if re.search(r"limite des regions|frontiere|^borne ", n) and math.dist((q["geometry"]["x"], q["geometry"]["y"]), p) < 600:
            return {"nom": {"fr": "Limite de la Région wallonne", "en": "Walloon Region boundary"}, "du": "de la limite de la Région wallonne",
                    "au": "à la limite de la Région wallonne", "en": "the Walloon Region boundary"}
    for r in (0, 50, 150, 300, 600, 1000):  # l'extrémité peut tomber juste hors de Wallonie
        t = lieu_statbel(*axe.a(axe.fin - r if fin else axe.debut + r))
        if t:
            n = t[1].replace("’", "'")
            return {"nom": {"fr": n, "en": n}, "du": elide(n), "au": "à " + n, "en": n}
    raise RuntimeError("extrémité sans nom : " + axe.nom)


def elide(n):
    """« d' » devant une voyelle, et devant les H que le SPW élide lui-même (« barrage d'Hérinnes », mais « barrage de Hensies »)."""
    return ("d'" if sans_accent(n)[0] in "aeiou" or n in ("Havré", "Hérinnes", "Hastière") else "de ") + n


def ouvrage(site):
    """Formes du nom d'un site dans une phrase."""
    n = site["nom"]
    if n.startswith("Abbaye"):
        return {"nom": {"fr": n, "en": n}, "du": "de l'a" + n[1:], "au": "à l'a" + n[1:], "en": n}
    if n in ("Grands-Malades", "Grosses-Battes"):  # « barrage des Grands-Malades »
        return {"nom": {"fr": n, "en": n}, "du": "des " + n, "au": "aux " + n, "en": n}
    if n.startswith("jonction"):  # « Ecluse de jonction_Thieu »
        return {"nom": {"fr": "Écluse de jonction (Thieu)", "en": "Junction lock (Thieu)"}, "du": "de l'écluse de jonction (Thieu)", "au": "à l'écluse de jonction (Thieu)", "en": "the junction lock (Thieu)"}
    return {"nom": {"fr": n, "en": n}, "du": elide(n), "au": "à " + n, "en": n}


def construire(refaire=False):
    """Voies, coupures vérifiées et biefs (sans morceaux ni niveaux) : la base de reseau.json."""
    R, tous = Releve(), axes()
    toutes = axes(navigables=False)
    f = os.path.join(CACHE, "couverture.json")
    couv = json.load(open(f)) if os.path.isfile(f) else {}
    for k, a in tous.items():
        if str(k) not in couv:
            couv[str(k)] = round(couverture(a, R)[0], 3)
    json.dump(couv, open(f, "w"))
    relevees = {k: a for k, a in tous.items() if couv[str(k)] >= COUVERTURE_MIN}
    assert set(relevees) <= set(VOIES), set(relevees) - set(VOIES)
    sites = coupures(relevees)
    verif = verifier_coupures(relevees, sites, refaire)
    voies, ecartes = [], []
    for k in VOIES:
        if k not in relevees:
            print("voie sans relevé suffisant, laissée de côté :", VOIES[k][1], couv.get(str(k)))
            continue
        a, (ident, fr, en) = relevees[k], VOIES[k]
        garde = []
        for t in sites.get(k, []):
            v = verif.get(f"{k}:{t['pk']}", {})
            t["niveaux_mnt"] = {c: v[c][0] for c in ("amont", "aval") if c in v}
            t["ecart_mnt"] = v.get("ecart")
            if v.get("ecart") is not None and abs(v["ecart"]) < 0.15:
                ecartes.append((fr, t["pk"], [o["nom_spw"] for o in t["ouvrages"]], v["ecart"]))
                continue
            if not t["nom"]:  # aucun lieu dans le nom du SPW : celui de la voie
                t["nom"] = re.sub(r"^Canal (de l'|de |d')?", "", fr) + (f" n° {t['numero']}" if t["numero"] else "")
            garde.append(t)
        d, z = {"pk": a.debut, **bout(a, relevees, toutes, sites, False)}, {"pk": a.fin, **bout(a, relevees, toutes, sites, True)}
        if garde and garde[0]["pk"] - a.debut < 150:  # la voie commence à cet ouvrage
            d = {**ouvrage(garde[0]), "pk": garde[0]["pk"], "site": garde[0]}
            garde = garde[1:]
        if garde and a.fin - garde[-1]["pk"] < 150:
            z = {**ouvrage(garde[-1]), "pk": garde[-1]["pk"], "site": garde[-1]}
            garde = garde[:-1]
        b = [d] + [{**ouvrage(t), "pk": t["pk"], "site": t} for t in garde] + [z]
        biefs = []
        for i, (p, q) in enumerate(zip(b[:-1], b[1:])):
            t = f"{p['du']} {q['au']}"
            if p["nom"] == q["nom"]:
                if len(b) == 2:  # la voie touche deux fois la même autre voie : elle porte son propre nom
                    t = fr
                else:
                    q = {**q, "nom": {"fr": "Extrémité de la voie", "en": "End of the waterway"}, "au": "à l'extrémité de la voie", "en": "the end of the waterway"}
                    t = f"{p['du']} {q['au']}"
            biefs.append({"id": f"{ident}-{i + 1:02d}", "nom": {"fr": t[0].upper() + t[1:], "en": en if t == fr else f"{p['en'][0].upper()}{p['en'][1:]} to {q['en']}"},
                          "de": p["nom"], "a": q["nom"], "pk0": round(p["pk"], 1), "pk1": round(q["pk"], 1), "longueur_m": round(q["pk"] - p["pk"]),
                          "eau_m2": None, "niveau_dng": None, "etat": "prevu", "morceaux": [],
                          "site0": p.get("site"), "site1": q.get("site")})
        voies.append({"id": ident, "axe_id": k, "nom": {"fr": fr, "en": en}, "nom_spw": a.nom, "longueur_km": round(a.longueur / 1000, 3),
                      "couverture": couv[str(k)], "axe": [[round(x, 1), round(y, 1)] for x, y in simplifier(a.p, 4.0)], "biefs": biefs})
    return voies, ecartes


def ecrire(voies):
    """sortie/reseau.json : le contrat, sans les clés internes (site0, site1) ; les ouvrages de chaque coupure restent."""
    propre = []
    for v in voies:
        biefs = []
        for b in v["biefs"]:
            c = {k: b[k] for k in b if k not in ("site0", "site1")}
            for cle, s in (("ouvrage_amont", b.get("site0")), ("ouvrage_aval", b.get("site1"))):
                if s:
                    c[cle] = {"pk": s["pk"], "ouvrages": [{"genre": o["genre"], "x": o["x"], "y": o["y"]} for o in s["ouvrages"]]}
            biefs.append(c)
        propre.append({**{k: v[k] for k in v if k not in ("biefs", "axe_id", "nom_spw")}, "biefs": biefs})
    os.makedirs(SORTIE, exist_ok=True)
    f = os.path.join(SORTIE, "reseau.json")
    json.dump({"epsg": 31370, "source": {"fr": "Données : Service public de Wallonie (SPW), CC BY 4.0", "en": "Data: Service public de Wallonie (SPW), CC BY 4.0"},
               "voies": propre}, open(f, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    return f


def main():
    voies, ecartes = construire("--verifie" in sys.argv)
    json.dump(voies, open(os.path.join(CACHE, "voies.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for v in voies:
        L = [b["longueur_m"] for b in v["biefs"]]
        print(f"\n{v['nom']['fr']} ({v['id']}) : {v['longueur_km']} km, relevé {100*v['couverture']:.0f} %, {len(L)} biefs de {min(L)} à {max(L)} m, somme {sum(L)} m")
        for b in v["biefs"]:
            s = b["site1"]
            print(f"   {b['id']:28s} {b['pk0']:9.1f} {b['pk1']:9.1f} {b['longueur_m']:6d} m  {b['nom']['fr']}" + (f"   [{s['niveaux_mnt'].get('amont')} -> {s['niveaux_mnt'].get('aval')}]" if s else ""))
    print("\ncoupures écartées (même niveau des deux côtés) :", *ecartes, sep="\n   ")
    f = os.path.join(SORTIE, "reseau.json")
    if not os.path.isfile(f):  # les étapes suivantes (niveaux.py, morceaux, cartes) complètent le fichier ; on ne l'écrase pas ici
        ecrire(voies)
    print("\n", f, os.path.getsize(f), "octets")


if __name__ == "__main__":
    main()
