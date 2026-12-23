"""Lecture du serveur du SPW, tout en cache."""
import hashlib, json, os, time, urllib.parse, urllib.request
ICI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.path.join(ICI, "cache")
B = "https://geoservices.wallonie.be/arcgis/rest/services/"
def octets(url, q, nom=None, essais=4):
    f = os.path.join(CACHE, nom or hashlib.md5((url + json.dumps(q, sort_keys=True)).encode()).hexdigest() + ".json")
    if os.path.isfile(f) and os.path.getsize(f): return open(f, "rb").read()
    d = urllib.parse.urlencode(q).encode()
    for k in range(essais):  # le serveur rend parfois une erreur 500 : on attend et on redemande
        try:
            r = urllib.request.urlopen(B + url, data=d, timeout=300).read(); break
        except Exception as e:
            if k == essais - 1: raise
            time.sleep(4 * 2 ** k)
    os.makedirs(os.path.dirname(f), exist_ok=True)
    open(f + ".tmp", "wb").write(r); os.replace(f + ".tmp", f)
    return r
def js(url, **q):
    q.setdefault("f", "json"); r = json.loads(octets(url, q))
    if "error" in r: raise RuntimeError(r["error"])
    return r
def tout(couche, where="1=1", champs="*", geo=True, pas=1000, **q):
    """Tous les objets d'une couche, page par page."""
    s, k = [], 0
    while True:
        r = js(couche + "/query", where=where, outFields=champs, outSR=31370, returnGeometry=str(geo).lower(), resultOffset=k, resultRecordCount=pas, **q)
        s += r["features"]; k += len(r["features"])
        if not r["features"] or not r.get("exceededTransferLimit"): return s
