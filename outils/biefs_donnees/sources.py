"""Ce que prepare.py lit : relevé du SPW, bief de chaque maille, axes, services du SPW (tout en cache, 2 demandes à la fois)."""
import hashlib, json, math, os, sys, threading, time, urllib.parse, urllib.request
import numpy as np
sys.dont_write_bytecode = True
ICI = os.path.dirname(os.path.abspath(__file__)); CACHE = ICI + "/cache"; CARTE = "/home/claude/travail/biefs/carte/cache"
sys.path[:0] = ["/home/claude/travail/biefs/donnees"]
import commun, reseau                      # noqa: E402  (relevé, axes du SPW, noms des voies)
B = "https://geoservices.wallonie.be/arcgis/rest/services/"
X0, Y0, C = 46079.243730912975 - 8151, 225572.0, 128          # grille à 1 m de la carte de Wallonie (base.py, relief.py)
PORTE = threading.Semaphore(2)
def octets(url, q, dossier=CACHE):
    n = hashlib.md5((url + json.dumps(q, sort_keys=True)).encode()).hexdigest() + ".json"
    for d in (dossier, CARTE):
        if os.path.isfile(f"{d}/{n}") and os.path.getsize(f"{d}/{n}"): return open(f"{d}/{n}", "rb").read()
    for k in range(5):
        try:
            with PORTE: r = urllib.request.urlopen(B + url, data=urllib.parse.urlencode(q).encode(), timeout=180).read()
            assert b'"error"' not in r[:60]; break
        except Exception:
            if k == 4: raise
            time.sleep(3 * 2 ** k)
    os.makedirs(dossier, exist_ok=True); f = f"{dossier}/{n}"; open(f + ".tmp", "wb").write(r); os.replace(f + ".tmp", f); return r
def tout(couche, where="1=1", champs="*", pas=1000, geo=True, **q):
    s, k = [], 0
    while True:
        r = json.loads(octets(couche + "/query", dict(q, f="json", where=where, outFields=champs, outSR=31370, returnGeometry=str(geo).lower(), resultOffset=k, resultRecordCount=pas)))
        s += r["features"]; k += len(r["features"])
        if not r["features"] or not r.get("exceededTransferLimit"): return s
RES = json.load(open("/home/claude/travail/biefs/donnees/sortie/reseau.json", encoding="utf-8")); VOIES = {v["id"]: v for v in RES["voies"]}
_noms = {i: k for k, (i, _, _) in reseau.VOIES.items()}; _axes = commun.axes()
def axe(voie): return _axes[_noms[voie]]
FONDS = {v["id"]: dict(v, num=int(k)) for k, v in json.load(open(CARTE + "/fonds.json")).items()}
def biefs(voie): return VOIES[voie]["biefs"]
def trouver(ident):
    for v in RES["voies"]:
        for k, b in enumerate(v["biefs"]):
            if b["id"] == ident: return v, k, b
    sys.exit("bief inconnu : " + ident)
class Mailles:
    """Mailles de 50 cm du relevé, avec le numéro de bief de la maille de 1 m qui contient leur centre."""
    def __init__(self):
        self.r = commun.Releve(); self.px, self.py = self.r.px, self.r.py
        self.D = np.load(CARTE + "/id1.npy", mmap_mode="r"); self.K = [tuple(k) for k in json.load(open(CARTE + "/z1.json"))]; self.ou = {k: n for n, k in enumerate(self.K)}
    def emprise(self, num, pres=None):
        a = [1e12, -1e12, 1e12, -1e12]
        for n, (i, j) in enumerate(self.K):
            if pres is not None and (X0 + i * C < pres[0] - 700 or X0 + i * C > pres[2] + 700 or Y0 - j * C < pres[1] - 700 or Y0 - j * C > pres[3] + 700): continue
            l, c = np.nonzero(self.D[n] == num)
            if len(l): a = [min(a[0], i * C + c.min()), max(a[1], i * C + c.max() + 1), min(a[2], j * C + l.min()), max(a[3], j * C + l.max() + 1)]
        return X0 + a[0], Y0 - a[3], X0 + a[1], Y0 - a[2]
    def fenetre(self, e, marge=0):
        """Emprise (xmin, ymin, xmax, ymax) -> col0, lig0, largeur, hauteur, en mailles du fichier."""
        c0, l1 = self.r.maille(e[0], e[1]); c1, l0 = self.r.maille(e[2], e[3]); return int(c0) - marge, int(l0) - marge, int(c1 - c0) + 1 + 2 * marge, int(l1 - l0) + 1 + 2 * marge
    def lire(self, c0, l0, w, h):
        z = self.r.lire(c0, l0, w, h); xs, ys = self.r.centre(c0 + np.arange(w), l0 + np.arange(h)); u, v = np.floor(xs - X0).astype(int), np.floor(Y0 - ys).astype(int); I = np.zeros((h, w), np.uint8)
        for i in np.unique(u // C):
            su = np.nonzero(u // C == i)[0]
            for j in np.unique(v // C):
                k = self.ou.get((int(i), int(j)))
                if k is not None: sv = np.nonzero(v // C == j)[0]; I[np.ix_(sv, su)] = self.D[k][np.ix_(v[sv] % C, u[su] % C)]
        return z, I, xs, ys
def masque(anneaux, e, w, h, px, py):
    """Polygone(s) en Lambert 72 -> mailles dont le centre est dedans (règle pair-impair). e : coin haut gauche (x, y) de la fenêtre."""
    import cv2
    m = np.zeros((h, w), np.uint8)
    for r in anneaux:
        a = np.asarray(r, float); t = np.zeros((h, w), np.uint8); cv2.fillPoly(t, [np.round(np.c_[(a[:, 0] - e[0]) / px - .5, (e[1] - a[:, 1]) / py - .5] * 16).astype(np.int32).reshape(-1, 1, 2)], 1, shift=4); m ^= t
    return m > 0
MNT = "RELIEF/WALLONIE_MNT_2021_2022/MapServer/identify"
def _mnt(pts):
    """Altitudes du MNT laser en ces points (une seule demande). Le service rend une valeur par point, dans l'ordre ; sinon on lit point par point."""
    x, y = pts[0]; g = json.dumps({"points": [[round(float(a), 2), round(float(b), 2)] for a, b in pts], "spatialReference": {"wkid": 31370}})
    r = json.loads(octets(MNT, {"geometry": g, "geometryType": "esriGeometryMultipoint", "sr": 31370, "layers": "all", "tolerance": 0, "mapExtent": f"{x-5:.2f},{y-5:.2f},{x+5:.2f},{y+5:.2f}", "imageDisplay": "100,100,96", "returnGeometry": "false", "f": "json"}, CACHE + "/mnt"))
    v = []
    for q in r.get("results", []):
        s = next((b for a, b in q["attributes"].items() if a.endswith("Pixel Value")), None)
        try: v.append(float(s))
        except (TypeError, ValueError): v.append(math.nan)
    if len(v) == len(pts): return v
    return [math.nan] if len(pts) == 1 else [w for p in pts for w in _mnt([p])]
def mnt(pts, lot=40):
    from concurrent.futures import ThreadPoolExecutor
    L = [pts[k:k + lot] for k in range(0, len(pts), lot)]
    with ThreadPoolExecutor(2) as ex: return np.array([v for r in ex.map(_mnt, L) for v in r])
