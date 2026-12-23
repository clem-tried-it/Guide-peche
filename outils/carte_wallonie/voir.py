"""Prises de vue. Usage : python3 outils/voir.py NOM LARGEURxHAUTEUR[,…] fr|en 'code python (p page, js(), photo(nom), pret())'   (page ouverte en file://)"""
import os, sys, time
from playwright.sync_api import sync_playwright
ICI = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); V = "/home/claude/vendor/fonts"
def polices(route, req):
    u = req.url
    if "fonts.googleapis.com" in u: return route.fulfill(status=200, body=open(V + "/fonts.css", "rb").read(), headers={"content-type": "text/css"})
    f = V + "/" + u.split("/")[-1]
    return route.fulfill(status=200, body=open(f, "rb").read(), headers={"content-type": "font/ttf", "access-control-allow-origin": "*"}) if os.path.isfile(f) else route.abort()
class Page:
    def __init__(s, nav, w, h, lang="fr", dpr=None, hash=""):
        tac = w < 900 or h < 500; s.ctx = nav.new_context(viewport={"width": w, "height": h}, device_scale_factor=dpr or (2 if tac else 1), locale="fr-BE" if lang == "fr" else "en-GB", has_touch=tac, is_mobile=tac)
        s.p = s.ctx.new_page(); s.err = []; s.p.on("console", lambda m: s.err.append(m.type + ": " + m.text) if m.type in ("error", "warning") else None); s.p.on("pageerror", lambda e: s.err.append("pageerror: " + str(e) + str(e.stack)[:300]))
        s.p.route("http*://**", polices); s.p.goto("file://" + ICI + "/site/index.html" + ("#" + hash if hash else ""), wait_until="load"); s.p.wait_for_function("window.__carte__ && document.fonts.status==='loaded'", timeout=20000); s.pret()
    def js(s, c, a=None): return s.p.evaluate(c, a) if a is not None else s.p.evaluate(c)
    def pret(s):
        s.p.wait_for_timeout(120)
        try: s.p.wait_for_function("__carte__.calme", timeout=30000)
        except Exception: s.err.append("jamais calme")
        s.p.wait_for_timeout(330); s.p.wait_for_function("__carte__.calme", timeout=30000)
    def va(s, la, lo, e): s.js("a => { const q = __carte__.versXY(a[0], a[1]), V = __carte__.V; V.x = q.x; V.y = q.y; V.e = a[2]; __carte__.demande(); }", [la, lo, e]); s.pret(); s.js("__carte__.situer(true)"); s.pret()
    def photo(s, n): os.makedirs(ICI + "/vues", exist_ok=True); s.p.screenshot(path=f"{ICI}/vues/{n}.png")
def navigateur(pw): return pw.chromium.launch(args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"])
def planche(noms, sortie, h=800, col=6):
    from PIL import Image
    I = [Image.open(f"{ICI}/vues/{n}.png").convert("RGB") for n in noms]; I = [i.resize((round(i.width * h / i.height), h), Image.LANCZOS) for i in I]; R = [I[k:k + col] for k in range(0, len(I), col)]
    P = Image.new("RGB", (max(sum(i.width + 10 for i in r) for r in R), (h + 10) * len(R)), (90, 90, 90)); y = 0
    for r in R:
        x = 0
        for i in r: P.paste(i, (x, y)); x += i.width + 10
        y += h + 10
    P.save(f"{ICI}/vues/{sortie}.png")
if __name__ == "__main__":
    with sync_playwright() as pw:
        nav = navigateur(pw)
        for t in sys.argv[2].split(","):
            w, h = map(int, t.split("x")); P = Page(nav, w, h, sys.argv[3]); p, js, pret, va = P.p, P.js, P.pret, P.va; photo = lambda n: P.photo(f"{sys.argv[1]}-{t}-{n}")
            try: exec(sys.argv[4])
            except Exception as e: print("ERREUR", str(e)[:900]); photo("erreur")
            print(t, "console :", P.err[:5]); P.ctx.close()
        nav.close()
