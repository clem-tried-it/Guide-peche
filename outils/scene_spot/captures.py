"""Captures d'une page « carte + 3D » dans Chrome sans écran (rendu logiciel), boucle d'affichage arrêtée.

Usage : python3 -I captures.py DOSSIER_PAGE PLAN.json DOSSIER_SORTIE [DOSSIER_VENDOR]
PLAN.json : {"viewport":[w,h], "dpr":1, "hash":"#3d", "locale":"fr-BE", "essai":false, "init":["window.__TEST__ = true;"],
             "ready":"window.__scene__ !== undefined", "shots":[{"name":"x","js":"...","wait":0}]}
Les fichiers de DOSSIER_PAGE sont servis sur http://page.test/ ; three.js et les polices viennent de DOSSIER_VENDOR
(three.r128.min.js et fonts/fonts.css + .woff2, voir README.md) : aucune requête ne sort de la machine.
Avec window.__TEST__, la page n'anime rien : window.__scene__ (3D) et window.__map__ (carte) servent à poser la vue,
puis une seule image est rendue par capture. Machine sans carte graphique : une image prend de 0,3 à 2 s.
"""
import json
import mimetypes
import os
import sys
import time

from playwright.sync_api import sync_playwright

dossier, plan_f, sortie = sys.argv[1:4]
VENDOR = sys.argv[4] if len(sys.argv) > 4 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor")
plan = json.load(open(plan_f))
os.makedirs(sortie, exist_ok=True)
erreurs = []


def servir(route, request):
    url = request.url
    if url.startswith("http://page.test/"):
        chemin = url[len("http://page.test/"):].split("?")[0].split("#")[0] or "index.html"
        f = os.path.join(dossier, chemin)
        if os.path.isfile(f):
            typ = mimetypes.guess_type(f)[0] or "application/octet-stream"
            route.fulfill(status=200, body=open(f, "rb").read(), headers={"content-type": typ, "cache-control": "no-store"})
        else:
            route.fulfill(status=404, body=b"absent")
        return
    if "three.js/r128/three.min.js" in url:
        route.fulfill(status=200, body=open(VENDOR + "/three.r128.min.js", "rb").read(), headers={"content-type": "application/javascript"})
        return
    if "fonts.googleapis.com" in url or "fonts.gstatic.com" in url:
        nom = "fonts.css" if "googleapis" in url else url.split("/")[-1]
        f = os.path.join(VENDOR, "fonts", nom)
        if os.path.isfile(f):
            route.fulfill(status=200, body=open(f, "rb").read(), headers={"content-type": "text/css" if nom.endswith(".css") else "font/woff2", "access-control-allow-origin": "*"})
        else:
            route.abort()
        return
    route.abort()


with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/usr/bin/google-chrome", headless=True, args=[
        "--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist",
        "--disable-gpu-vsync", "--no-sandbox", "--hide-scrollbars"])
    vw, vh = plan.get("viewport", [1440, 900])
    ctx = b.new_context(viewport={"width": vw, "height": vh}, device_scale_factor=plan.get("dpr", 1),
                        has_touch=plan.get("touch", False), is_mobile=plan.get("mobile", False), locale=plan.get("locale", "en-GB"))
    page = ctx.new_page()
    page.on("console", lambda m: erreurs.append(m.type + ": " + m.text) if m.type in ("error", "warning") and "GPU stall due to ReadPixels" not in m.text else None)
    page.on("pageerror", lambda e: erreurs.append("pageerror: " + str(e)))
    page.route("**/*", servir)
    if plan.get("essai", True):
        page.add_init_script("window.__ESSAI__ = true;")
    for s in plan.get("init", []):
        page.add_init_script(s)
    t0 = time.time()
    page.goto("http://page.test/index.html" + plan.get("hash", ""), wait_until="load", timeout=120000)
    if plan.get("ready"):
        page.wait_for_function(plan["ready"], timeout=plan.get("ready_timeout", 180000))
    print("page prête en", round(time.time() - t0, 1), "s")
    for sh in plan["shots"]:
        t1 = time.time()
        if sh.get("js"):
            r = page.evaluate(sh["js"])
            if r is not None:
                print(sh.get("name", "(sans nom)"), "->", json.dumps(r)[:1500])
        if sh.get("wait"):
            page.wait_for_timeout(int(sh["wait"] * 1000))
        if sh.get("name") and not sh.get("noshot"):
            f = os.path.join(sortie, sh["name"] + (".jpg" if sh.get("jpg") else ".png"))
            if sh.get("jpg"):
                page.screenshot(path=f, type="jpeg", quality=sh.get("q", 90))
            else:
                page.screenshot(path=f)
            print("capture", f, round(time.time() - t1, 1), "s")
    b.close()
print("erreurs console:", len(erreurs))
for e in erreurs[:30]:
    print("  ", e[:400])
