"""Briques communes au chantier « données » : relevé (toujours lu par fenêtres), axes du SPW, projection sur un axe.

Tout est en Lambert 72 (EPSG:31370), en mètres. Les noms, longueurs et abscisses (« cumulées ») viennent du service
VOIESNAVIGABLES du SPW, dont les réponses brutes sont gardées dans cache/.
"""
import json
import math
import os
import re
import sys
import unicodedata

import numpy as np

ICI = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(ICI, "cache")
SORTIE = os.path.join(ICI, "sortie")
CONTROLE = os.path.join(ICI, "controle")
DOSSIER_TIF = "/home/claude/spw/tif"
TIF = os.path.join(DOSSIER_TIF, "BATHY_50CM_ALTITUDE_DNG.tif")
OUTILS = "/home/claude/guide-peche/outils"
SERVICE = "https://geoservices.wallonie.be/arcgis/rest/services/MOBILITE/VOIESNAVIGABLES/MapServer"
sys.dont_write_bytecode = True  # le dépôt est en lecture seule : pas de __pycache__ chez lui
sys.path.insert(0, OUTILS)


def sans_accent(s):
    return unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()


# ---------------------------------------------------------------- relevé
class Releve:
    """GeoTIFF ouvert une fois, lu par fenêtres ; altitude en m DNG, NaN hors de l'eau sondée."""

    def __init__(self):
        import rasterio
        self.src = rasterio.open(TIF)
        t = self.src.transform
        self.gx, self.gy, self.px, self.py = t.c, t.f, t.a, -t.e
        self.W, self.H = self.src.width, self.src.height

    def lire(self, col0, lig0, w, h):
        from rasterio.windows import Window
        a = self.src.read(1, window=Window(col0, lig0, w, h), boundless=True, fill_value=-9999).astype(np.float32)
        a[~np.isfinite(a) | (a < -1000)] = np.nan
        return a

    def lire_reduit(self, col0, lig0, w, h, r):
        """Même fenêtre, réduite r fois par les aperçus du fichier (.ovr) : seulement pour savoir où il y a un relevé."""
        from rasterio.windows import Window
        a = self.src.read(1, window=Window(col0, lig0, w, h), out_shape=(max(1, h // r), max(1, w // r)), boundless=False).astype(np.float32)
        a[~np.isfinite(a) | (a < -1000)] = np.nan
        return a

    def maille(self, x, y):
        """Maille (colonne, ligne) du fichier qui contient le point."""
        return np.floor((np.asarray(x) - self.gx) / self.px).astype(np.int64), np.floor((self.gy - np.asarray(y)) / self.py).astype(np.int64)

    def centre(self, col, lig):
        return self.gx + (np.asarray(col) + 0.5) * self.px, self.gy - (np.asarray(lig) + 0.5) * self.py


# ---------------------------------------------------------------- service du SPW
def couche(n):
    """Réponse brute d'une couche du service (tous les objets, tous les champs), gardée dans cache/."""
    f = os.path.join(CACHE, f"donnees{n}.json")
    if not os.path.isfile(f):
        import scene_spot as ss
        d = ss.lire_url(f"{SERVICE}/{n}/query", {"where": "1=1", "outFields": "*", "outSR": 31370, "returnGeometry": "true", "f": "json"})
        json.dump(d, open(f, "w"))
    d = json.load(open(f, encoding="utf-8"))
    assert d.get("features") and not d.get("exceededTransferLimit"), f"couche {n} incomplète"
    return d["features"]


class Axe:
    """Axe d'une voie : ligne complète du SPW, et l'abscisse (cumulée du SPW, en m) de chaque sommet."""

    def __init__(self, ident, nom, troncons):
        self.ident, self.nom = ident, nom
        pts, pk = [], []
        for a0, a1, p in sorted(troncons, key=lambda t: t[0]):
            p = np.asarray(p, float)[:, :2]
            if pts:
                bout = pts[-1][-1]
                if np.hypot(*(p[-1] - bout)) < np.hypot(*(p[0] - bout)):
                    p = p[::-1]
            s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))])
            pts.append(p), pk.append(a0 + s * (a1 - a0) / s[-1])
        if len(pts) > 1:  # le premier tronçon s'oriente sur le deuxième
            p, q = pts[0], pts[1]
            if min(np.hypot(*(p[0] - q[0])), np.hypot(*(p[0] - q[-1]))) < min(np.hypot(*(p[-1] - q[0])), np.hypot(*(p[-1] - q[-1]))):
                raise ValueError("premier tronçon à l'envers : " + nom)
        self.trous = [float(np.hypot(*(b[0] - a[-1]))) for a, b in zip(pts[:-1], pts[1:])]
        self.p, self.pk = np.vstack(pts), np.concatenate(pk)
        self.debut, self.fin = float(self.pk[0]), float(self.pk[-1])
        self.arbre = None

    @property
    def longueur(self):
        return self.fin - self.debut

    def a(self, pk):
        """Point(s) de l'axe à l'abscisse pk."""
        return np.stack([np.interp(pk, self.pk, self.p[:, 0]), np.interp(pk, self.pk, self.p[:, 1])], -1)

    def portion(self, pk0, pk1, pas=None):
        """Ligne de l'axe entre deux abscisses : ses vrais sommets, ou un point tous les `pas` mètres."""
        if pas:
            return self.a(np.linspace(pk0, pk1, max(2, int(math.ceil((pk1 - pk0) / pas)) + 1)))
        k = (self.pk > pk0) & (self.pk < pk1)
        return np.vstack([self.a(pk0), self.p[k], self.a(pk1)])

    def projeter(self, x, y):
        """Abscisse du point de l'axe le plus proche, et distance à l'axe (axe repris tous les 50 cm)."""
        from scipy.spatial import cKDTree
        if self.arbre is None:
            self.fpk = np.arange(self.debut, self.fin + 0.25, 0.5)
            self.arbre = cKDTree(self.a(self.fpk))
        d, k = self.arbre.query(np.stack([np.ravel(x), np.ravel(y)], -1), workers=1)
        return self.fpk[k].reshape(np.shape(x)), d.reshape(np.shape(x))


def axes(navigables=True):
    """Toutes les voies de la couche 5, regroupées par AXE_ID : {AXE_ID: Axe}."""
    par = {}
    for f in couche(5):
        a = f["attributes"]
        if navigables and a["NAVIGATION"] != "OUI":
            continue
        assert len(f["geometry"]["paths"]) == 1
        par.setdefault((a["AXE_ID"], a["AXE_NOM"]), []).append((a["CUMULEE_AMONT"], a["CUMULEE_AVAL"], f["geometry"]["paths"][0]))
    return {k[0]: Axe(k[0], k[1], v) for k, v in par.items()}


def simplifier(p, tol):
    """Douglas-Peucker : la ligne simplifiée reste à moins de tol mètres de la vraie."""
    p = np.asarray(p, float)
    garde = np.zeros(len(p), bool)
    garde[[0, -1]] = True
    pile = [(0, len(p) - 1)]
    while pile:
        a, b = pile.pop()
        if b <= a + 1:
            continue
        ab = p[b] - p[a]
        q = p[a + 1:b] - p[a]
        L2 = float(ab @ ab)
        t = np.clip((q @ ab) / L2, 0, 1) if L2 else np.zeros(len(q))
        d = np.hypot(*(q - t[:, None] * ab).T)
        k = int(np.argmax(d))
        if d[k] > tol:
            garde[a + 1 + k] = True
            pile += [(a, a + 1 + k), (a + 1 + k, b)]
    return p[garde]
