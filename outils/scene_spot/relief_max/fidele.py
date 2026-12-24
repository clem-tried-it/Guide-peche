"""Le fond dessiné est-il celui de la page en ligne ? Toutes les mailles d'eau : hauteur du moteur contre bed.png ; puis la profondeur au toucher, et l'ancienne 3D de secours."""
import sys, time
from playwright.sync_api import sync_playwright
with sync_playwright() as pw:
    nav = pw.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox", "--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist", "--disable-gpu-watchdog"])
    for cas, init in (("normal", ""), ("sans terrain.js", "Object.defineProperty(window,'TERRAIN',{get(){return undefined},set(){}});"), ("échec du moteur", "addEventListener('DOMContentLoaded',()=>{});window.__CASSE__=1;")):
        c = nav.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=1, locale="fr-BE"); p = c.new_page(); p.set_default_timeout(120000); p.add_init_script("window.__TEST__=true;window.__FINESSE__=.3;" + init)
        p.route("**/three.min.js", lambda r: r.fulfill(path="vendor/three.min.js", content_type="application/javascript")); p.route("**/fonts.g*/**", lambda r: r.abort())
        if "CASSE" in init: p.route("**/terrain-loin.webp", lambda r: r.fulfill(status=404, body=b""))
        p.on("console", lambda m: print("  console", m.type, m.text[:300]) if (m.type in ("error", "warning") or "relief" in m.text) and "ReadPixels" not in m.text and "ERR_FAILED" not in m.text else None); p.on("pageerror", lambda e: print("  PAGE", str(e)[:500]))
        p.goto("http://localhost:8125/page/index.html#3d"); p.wait_for_function("!!window.__scene__", timeout=120000)
        print(cas, "relief =", p.evaluate("relief"), "| mailles du lit construites :", p.evaluate("bedGroup.userData.cells"), "| bouton Lumière caché :", p.evaluate("document.getElementById('bSun').hidden"))
        if cas == "normal":
            print(p.evaluate("""()=>{let n=0,pire=0,ou=null,s=0;for(let j=0;j<HH;j++)for(let i=0;i<W;i++){const k=j*W+i;if(!DATA.M[k])continue;const e=Math.abs(RELIEF.hauteur(wx(i),wz(j))-DATA.H[k]);n++;s+=e;if(e>pire){pire=e;ou=[i,j,DATA.H[k],RELIEF.hauteur(wx(i),wz(j))]}}
              let m=0;const H=[];for(let j=0;j<HH;j++)for(let i=0;i<W;i++){const k=j*W+i;if(DATA.M[k])H.push(Math.abs(RELIEF.hauteur(wx(i),wz(j))-DATA.H[k]))}H.sort((a,b)=>a-b);return JSON.stringify({mailles:n,moyenne:s/n,mediane:H[H.length>>1],c99:H[Math.floor(H.length*.99)],c999:H[Math.floor(H.length*.999)],pire,ou})}"""))
        p.evaluate("()=>{const T=window.__scene__;if(T.TOUR.on)T.tourStop(false);T.draw();T.hud()}"); p.wait_for_timeout(300); p.screenshot(path="/tmp/f-%s.png" % cas[:4].strip()); c.close()
