"""voir.py sortie LxH,dpr attente 'js' … : ouvre la page d'essai, règle, attend la fin de l'image, photographie."""
import sys, time
from playwright.sync_api import sync_playwright
out, t = sys.argv[1:3]; (L, H), D = map(int, t.split(",")[0].split("x")), float(t.split(",")[1]); np_ = int(sys.argv[3]); vues = sys.argv[4:]
with sync_playwright() as pw:
    nav = pw.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox", "--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist", "--disable-gpu-watchdog"])
    c = nav.new_context(viewport={"width": L, "height": H}, device_scale_factor=D, has_touch=L < 700, is_mobile=L < 700, locale="fr-BE"); p = c.new_page(); p.set_default_timeout(0)
    p.on("console", lambda m: print("console", m.type, m.text[:600]) if m.type in ("error", "warning") and "ReadPixels" not in m.text else None); p.on("pageerror", lambda e: print("PAGE", str(e)[:800])); p.add_init_script("window.ESSAI=true")
    t0 = time.time(); p.goto("http://localhost:8124/page/index.html")
    while not p.evaluate("()=>window.PRET||/pas pu|could not/.test(document.querySelector('#attente p').textContent)"): time.sleep(.3)
    print("prêt", round(time.time() - t0, 1), "s", p.evaluate("()=>document.querySelector('#attente p').textContent"), flush=True)
    if not p.evaluate("()=>window.PRET"): sys.exit()
    for k, js in enumerate(vues or [""]):
        t1 = time.time(); p.evaluate("async js=>{await eval('(async()=>{'+js+'})()')}", js); time.sleep(.4)
        while True:
            d = p.evaluate("()=>{const d=MOTEUR.dessin;return [d.propre,d.passes,d.finPret]}")
            if d[0] and d[1] >= np_ and time.time() - t1 > 1.5: break
            if time.time() - t1 > 400: print("trop long", d); break
            time.sleep(.3)
        p.screenshot(path=f"{out}-{k}.png"); print(k, round(time.time() - t1, 1), "s", p.evaluate("()=>JSON.stringify([MOTEUR.mes,MOTEUR.dessin,MOTEUR.vue])"), flush=True)
