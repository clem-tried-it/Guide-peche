"""Pour chaque page : fosses du détecteur corrigé, de l'ancien, et de la fiche. fosses_pages.py SITE SORTIE.json id…"""
import os, sys, json, re, time, mimetypes
sys.argv, A = [sys.argv[0]], sys.argv[1:]
from playwright.sync_api import sync_playwright
SITE, OUT, IDS = A[0], A[1], A[2:]; VENDOR = "/home/claude/vendor"; PREP = "/home/claude/travail/biefs/prep/"
g = open("/home/claude/travail/biefs/bief3d/cache/patch/gabarit-0857.html", encoding="utf-8").read(); i = g.index("function pitsFind(d){"); OLD = g[i:g.index("\n}\n", i) + 2].replace("function pitsFind(d)", "function(d)", 1)
def servir(route, request):
    u = request.url
    if u.startswith("http://page.test/"):
        f = os.path.join(SITE, u[17:].split("?")[0].split("#")[0] or "index.html")
        return route.fulfill(status=200, body=open(f, "rb").read(), headers={"content-type": mimetypes.guess_type(f)[0] or "application/octet-stream"}) if os.path.isfile(f) else route.fulfill(status=404, body=b"")
    if "three.min.js" in u: return route.fulfill(status=200, body=open(VENDOR + "/three.r128.min.js", "rb").read(), headers={"content-type": "application/javascript"})
    f = VENDOR + "/fonts/" + u.split("/")[-1]
    if "fonts.googleapis.com" in u: f = VENDOR + "/fonts/fonts.css"
    return route.fulfill(status=200, body=open(f, "rb").read(), headers={"content-type": "text/css" if f.endswith("css") else "font/woff2", "access-control-allow-origin": "*"}) if os.path.isfile(f) else route.abort()
R = json.load(open(OUT)) if os.path.exists(OUT) else {}
with sync_playwright() as pw:
    nav = pw.chromium.launch(args=["--use-angle=swiftshader", "--enable-webgl", "--ignore-gpu-blocklist", "--enable-unsafe-swiftshader"])
    for b in IDS:
        ctx = nav.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=1, locale="fr-BE", has_touch=True, is_mobile=True); p = ctx.new_page(); err = []
        p.on("pageerror", lambda e: err.append(str(e)[:200])); p.on("console", lambda m: err.append(m.text[:200]) if m.type == "error" else None); p.route("**/*", servir); p.add_init_script("window.__TEST__ = true;")
        try:
            p.goto("http://page.test/index.html#" + b + "-map", wait_until="load"); p.wait_for_function("typeof MAP !== 'undefined' && MAP.ready", timeout=90000)
            r = p.evaluate("""src => { const old = eval('(' + src + ')'), f = l => l.map(p => [+(META.grid.x0 !== undefined ? 0 : 0), p.closed, +p.deep.toFixed(2), +p.under.toFixed(2), Math.round(p.area), p.i, p.j]); const d = typeof DEP !== 'undefined' ? DEP : null; return null; }""", OLD) if False else None
            d = p.evaluate("""src => { const old = eval('(' + src + ')'), f = l => l.map(p => ({ferme: p.closed, prof: +p.deep.toFixed(2), sous: +p.under.toFixed(2), aire: Math.round(p.area), i: p.i, j: p.j})); const D = %s; return {neuf: f(pitsFind(D).list), ancien: f(old(D).list), coupees: META.coupees, g: META.grid}; }""" % os.environ.get("D", "FIELD"), OLD)
            F = json.load(open(PREP + b + ".json"))["fosses"] or []
            pr = [x["prof"] for x in d["neuf"]]; pf = [x["profondeur"] for x in F]; ok = len(pr) == len(pf) and all(abs(u - v) < .011 for u, v in zip(pr, pf)) and all(x["ferme"] == (y["fermee"] and not any(abs(a - x["i"]) < 6 and abs(b - x["j"]) < 6 for a, b in d["coupees"])) and abs(x["aire"] - y["surface_m2"]) <= 1 for x, y in zip(d["neuf"], F))
            R[b] = dict(ok=ok, neuf=d["neuf"], ancien=d["ancien"], fiche=len(F), change=d["neuf"] != d["ancien"], err=err); print(b, "= fiche" if ok else f"DIFFÉRENT page {pr[:6]} fiche {pf[:6]}", f"{len(d['ancien'])} -> {len(d['neuf'])}" + (" CHANGE" if d["neuf"] != d["ancien"] else ""), err[:2] or "", flush=True)
        except Exception as e: R[b] = dict(ok=False, err=[str(e)[:200]]); print(b, "ECHEC", str(e)[:200], err[:3], flush=True)
        ctx.close(); json.dump(R, open(OUT, "w"))
