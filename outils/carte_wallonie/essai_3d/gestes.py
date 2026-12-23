import time
from playwright.sync_api import sync_playwright
ok = lambda c, t: print("  ok   " if c else "  RATÉ ", t, flush=True)
with sync_playwright() as pw:
    nav = pw.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox", "--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist", "--disable-gpu-watchdog"])
    c = nav.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=.75, has_touch=True, is_mobile=True, locale="fr-BE"); p = c.new_page(); p.set_default_timeout(60000); err = []
    p.on("console", lambda m: err.append(m.text[:200]) if m.type == "error" and "404" not in m.text else None); p.on("pageerror", lambda e: err.append("PAGE " + str(e)[:400])); p.goto("http://localhost:8124/page/index.html"); p.wait_for_function("()=>window.PRET"); time.sleep(1.5); s = c.new_cdp_session(p)
    V = lambda: p.evaluate("()=>({...MOTEUR.vue,el2:MOTEUR.cam.el,eau:MOTEUR.etat.eau})")
    def t(ty, pts): s.send("Input.dispatchTouchEvent", {"type": ty, "touchPoints": [{"x": x, "y": y, "id": i} for i, (x, y) in enumerate(pts)]})
    def geste(A, B, n=8):
        t("touchStart", A)
        for k in range(1, n + 1): t("touchMove", [(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) for a, b in zip(A, B)]); time.sleep(.03)
        t("touchEnd", []); time.sleep(1)
    a = V(); geste([(200, 500)], [(200, 620)]); b = V(); ok(abs(b["x"] - a["x"]) + abs(b["y"] - a["y"]) > 20 and b["d"] == a["d"], f"un doigt : déplacé de {b['x']-a['x']:.0f}, {b['y']-a['y']:.0f} m")
    p.screenshot(path="g-0.png"); a = V(); geste([(150, 450), (250, 450)], [(90, 450), (310, 450)]); b = V(); ok(b["d"] < a["d"] * .7, f"écarter : distance {a['d']:.0f} -> {b['d']:.0f} m")
    a = V(); geste([(150, 500), (250, 500)], [(150, 590), (250, 590)]); b = V(); ok(b["el2"] > a["el2"] + 8 and abs(b["d"] / a["d"] - 1) < .1, f"pencher : {a['el2']:.0f} -> {b['el2']:.0f} degrés")
    a = V(); geste([(140, 450), (260, 450)], [(160, 400), (240, 500)]); b = V(); ok(abs(b["az"] - a["az"]) > 15, f"pivoter : {a['az']:.0f} -> {b['az']:.0f} degrés")
    p.evaluate("()=>{Object.assign(MOTEUR.vue,{x:-150,y:60,d:90,az:307,el:40});MOTEUR.bouger()}"); time.sleep(2); p.screenshot(path="g-1.png"); t("touchStart", [(200, 420)]); t("touchEnd", []); time.sleep(.8); print("  toucher :", p.evaluate("()=>document.getElementById('info').innerText.replace(/\\n/g,' / ')"))
    q = p.evaluate("()=>{const r=MOTEUR.viser(200,420),e=MOTEUR.projeter(r.x,r.y,r.z);return [r,e]}"); ok(abs(q[1][0] - 200) < 2 and abs(q[1][1] - 420) < 3, f"point touché retrouvé à l'écran : {q[1][0]:.0f}, {q[1][1]:.0f}")
    a = V(); time.sleep(.5)
    for _ in range(2): t("touchStart", [(200, 420)]); t("touchEnd", []); time.sleep(.08)
    time.sleep(3); b = V(); ok(b["d"] < a["d"] * .6, f"toucher deux fois : {a['d']:.0f} -> {b['d']:.0f} m")
    for m in ("fond", "courant", "zones", "vue"):
        p.tap(f'[data-m={m}]'); time.sleep(.3); n = p.evaluate("()=>[...document.querySelectorAll('#options button')].map(b=>b.textContent)"); ok(len(n) >= 2, f"menu {m} : {n}"); 
        for k in range(len(n)): p.evaluate("k=>document.querySelectorAll('#options button')[k].click()", k); time.sleep(.4)
    p.tap("#eau"); time.sleep(.5); ok(V()["eau"] == 1, "eau remise : " + p.inner_text("#eau")); p.tap("#langue"); ok(p.inner_text("#eau") == "Empty the river", "anglais"); p.tap("[data-m=aide]"); time.sleep(.3); print("  ", p.inner_text("#mesures")); p.tap("#aide .ferme"); p.tap("#langue")
    larg = p.evaluate("()=>document.documentElement.scrollWidth"); ok(larg <= 390, f"rien ne dépasse : {larg}"); ok(not err, f"aucune erreur {err[:4]}")
