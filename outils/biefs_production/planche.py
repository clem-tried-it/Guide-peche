"""Planche de contrôle : planche.py SITE SORTIE.png vue(map|3d) id…"""
import os, sys, time
sys.argv, A = [sys.argv[0]], sys.argv[1:]
from playwright.sync_api import sync_playwright
from PIL import Image, ImageDraw
import mimetypes, io
SITE, OUT, VUE, IDS = A[0], A[1], A[2], A[3:]; VENDOR = "/home/claude/vendor"
def servir(route, request):
    u = request.url
    if u.startswith("http://page.test/"):
        f = os.path.join(SITE, u[17:].split("?")[0].split("#")[0] or "index.html")
        if os.path.isfile(f): return route.fulfill(status=200, body=open(f, "rb").read(), headers={"content-type": mimetypes.guess_type(f)[0] or "application/octet-stream"})
        return route.fulfill(status=404, body=b"")
    if "three.min.js" in u: return route.fulfill(status=200, body=open(VENDOR + "/three.r128.min.js", "rb").read(), headers={"content-type": "application/javascript"})
    if "fonts.googleapis.com" in u: return route.fulfill(status=200, body=open(VENDOR + "/fonts/fonts.css", "rb").read(), headers={"content-type": "text/css"})
    f = VENDOR + "/fonts/" + u.split("/")[-1]
    return route.fulfill(status=200, body=open(f, "rb").read(), headers={"content-type": "font/woff2", "access-control-allow-origin": "*"}) if os.path.isfile(f) else route.abort()
I = []
with sync_playwright() as pw:
    nav = pw.chromium.launch(args=["--use-angle=swiftshader", "--enable-webgl", "--ignore-gpu-blocklist", "--enable-unsafe-swiftshader"])
    for i in IDS:
        ctx = nav.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=1, locale=os.environ.get("LOC", "fr-BE"), has_touch=True, is_mobile=True); p = ctx.new_page(); err = []
        p.on("pageerror", lambda e: err.append(str(e)[:200])); p.on("console", lambda m: err.append(m.text[:200]) if m.type == "error" else None); p.route("**/*", servir); p.add_init_script("window.__TEST__ = true;" + (" window.__VISITE__ = true;" if VUE == "3d" else ""))
        p.goto("http://page.test/index.html#" + i + "-" + VUE, wait_until="load")
        try:
            p.wait_for_function("typeof S !== 'undefined' && S.ready" if VUE == "3d" else "typeof MAP !== 'undefined' && MAP.ready", timeout=120000)
            T = [float(x) for x in os.environ.get("T", "1").split(",")]
            for t in T:
                if VUE == "3d": p.evaluate("s => __scene__.skip(s)", t)
                p.wait_for_timeout(200); im = Image.open(io.BytesIO(p.screenshot())).convert("RGB"); d = ImageDraw.Draw(im); d.text((60, 6), i, fill=(255, 230, 90)); I.append(im)
        except Exception as e: err.append("ECHEC " + str(e)[:200])
        if err: print(i, err[:3])
        ctx.close()
k = float(os.environ.get("K", ".5")); w, h = int(390 * k), int(844 * k); n = int(os.environ.get("N", "9")); P = Image.new("RGB", ((w + 6) * n, (h + 6) * ((len(I) + n - 1) // n)), (90, 90, 90))
for q, im in enumerate(I): P.paste(im.resize((w, h), Image.LANCZOS), ((w + 6) * (q % n), (h + 6) * (q // n)))
P.save(OUT); print(len(I), "images")
