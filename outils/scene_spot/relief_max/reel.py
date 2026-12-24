"""La page comme un visiteur la voit : accueil, 3D, visite, toucher, manette, lumière, retour à la carte."""
import sys, time
from playwright.sync_api import sync_playwright
L, H, D = 390, 844, 1
with sync_playwright() as pw:
    nav = pw.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox", "--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist", "--disable-gpu-watchdog"])
    c = nav.new_context(viewport={"width": L, "height": H}, device_scale_factor=D, has_touch=True, is_mobile=True, locale="fr-BE"); p = c.new_page(); p.set_default_timeout(120000)
    p.route("**/three.min.js", lambda r: r.fulfill(path="vendor/three.min.js", content_type="application/javascript")); p.route("**/fonts.googleapis.com/**", lambda r: r.fulfill(path="vendor/fonts/fonts.css", content_type="text/css")); p.route("**/fonts.gstatic.com/**", lambda r: r.fulfill(path="vendor/fonts/sg.woff2", content_type="font/woff2", headers={"access-control-allow-origin": "*"}))
    p.on("console", lambda m: print("console", m.type, m.text[:500]) if (m.type in ("error", "warning") or "relief" in m.text) and "ReadPixels" not in m.text else None); p.on("pageerror", lambda e: print("PAGE", str(e)[:900]))
    etat = lambda t: print(t, p.evaluate("()=>JSON.stringify([RELIEF.pret,S.ready,TOUR.on,TOUR.k,RELIEF.dessin,RELIEF.mes.vite,RELIEF.mes.echelle,RELIEF.mes.passe,RELIEF.mes.net])"), flush=True)
    p.goto("http://localhost:8125/page/index.html"); p.wait_for_timeout(1500); p.screenshot(path="/tmp/r-0.png")
    p.click("#go3d"); t = time.time(); p.wait_for_function("S.ready", timeout=120000); etat("prêt en %.1f s" % (time.time() - t)); p.wait_for_timeout(14000); etat("visite"); p.screenshot(path="/tmp/r-1.png")
    p.touchscreen.tap(200, 420); p.wait_for_timeout(9000); etat("touché"); p.screenshot(path="/tmp/r-2.png")
    p.click("#bSun"); p.wait_for_timeout(600); b = p.evaluate("()=>{const r=document.getElementById('sunR').getBoundingClientRect();return [r.left,r.top,r.width,r.height]}"); p.evaluate("()=>{const r=document.getElementById('sunR');r.value=300;r.dispatchEvent(new Event('input'))}"); p.wait_for_timeout(9000); etat("lumière " + p.evaluate("()=>document.getElementById('sunH').textContent+' '+document.getElementById('sunD').textContent")); p.screenshot(path="/tmp/r-3.png")
    p.click("#bSun"); p.click("#bClear"); p.wait_for_timeout(6000); s0 = p.evaluate("()=>[S.x,S.z,S.yaw,S.eyes]"); p.touchscreen.tap(180, 520); p.wait_for_timeout(120); p.touchscreen.tap(180, 520); p.wait_for_timeout(7000); print("double toucher", s0, p.evaluate("()=>[S.x,S.z,S.yaw,S.eyes]")); etat("arrivé"); p.screenshot(path="/tmp/r-4.png")
    p.click("#bMap"); p.wait_for_timeout(3500); print("vue", p.evaluate("()=>view")); p.screenshot(path="/tmp/r-5.png"); p.click("#go3d", force=True) if False else p.evaluate("()=>go('3d')"); p.wait_for_timeout(12000); etat("retour en 3D"); p.screenshot(path="/tmp/r-6.png")
    print("erreur graphique", p.evaluate("()=>renderer.getContext().getError()"))
