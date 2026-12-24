"""voir.py sortie LxH,dpr passes 'js' ['js' …] : ouvre la 3D en mode essai (aucune animation), règle la vue, calcule l'image, photographie.
Dans le js : S (caméra), T (window.__scene__), REL/SOLEIL/LOOK par eval dans la page."""
import sys, time, os
from playwright.sync_api import sync_playwright
out, t = sys.argv[1:3]; (L, H), D = map(int, t.split(",")[0].split("x")), float(t.split(",")[1]); NPA = int(sys.argv[3]); vues = sys.argv[4:]; LANG = os.environ.get("LANGUE", "fr-BE"); PAGE = os.environ.get("PAGE", "page"); HASH = os.environ.get("VUE", "#3d")
with sync_playwright() as pw:
    nav = pw.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox", "--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist", "--disable-gpu-watchdog"])
    c = nav.new_context(viewport={"width": L, "height": H}, device_scale_factor=D, has_touch=L < 700, is_mobile=L < 700, locale=LANG); p = c.new_page(); p.set_default_timeout(0)
    p.route("**/three.min.js", lambda r: r.fulfill(path="vendor/three.min.js", content_type="application/javascript")); p.route("**/fonts.googleapis.com/**", lambda r: r.fulfill(path="vendor/fonts/fonts.css", content_type="text/css")); p.route("**/fonts.gstatic.com/**", lambda r: r.fulfill(path="vendor/fonts/sg.woff2", content_type="font/woff2", headers={"access-control-allow-origin": "*"}))
    p.on("console", lambda m: print("console", m.type, m.text[:900]) if (m.type in ("error", "warning") or "relief" in m.text) and "ReadPixels" not in m.text and "ERR_FAILED" not in m.text else None); p.on("pageerror", lambda e: print("PAGE", str(e)[:900])); p.add_init_script("window.__TEST__=true")
    t0 = time.time(); p.goto(f"http://localhost:8125/{PAGE}/index.html{HASH}")
    while not p.evaluate("()=>!!window.__scene__"): time.sleep(.3)
    print("prêt", round(time.time() - t0, 1), "s", p.evaluate("()=>window.RELIEF&&JSON.stringify([RELIEF.pret,RELIEF.mes,RELIEF.dessin])"), flush=True)
    p.evaluate("()=>{const T=window.__scene__;if(T.TOUR.on)T.tourStop(false);document.getElementById('intro').hidden=true}")
    for k, js in enumerate(vues or [""]):
        t1 = time.time(); r = p.evaluate("async js=>{const T=window.__scene__,S=T.S;const r=await eval('(async()=>{'+js+'})()');T.draw();return r}", js)
        if r is not None: print("->", r)
        for _ in range(20000):
            q = p.evaluate("()=>{const d=RELIEF.dessin;if(d.passes>=%d&&d.propre)return 1;window.__scene__.draw();return 0}" % NPA)
            if q: break
        p.evaluate("()=>{window.__scene__.draw();window.__scene__.hud()}"); time.sleep(.25); p.screenshot(path=f"{out}-{k}.png"); print(k, round(time.time() - t1, 1), "s", p.evaluate("()=>JSON.stringify(RELIEF.dessin)"), flush=True)
