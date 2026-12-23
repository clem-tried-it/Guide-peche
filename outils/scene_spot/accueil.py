"""Les trois images de l'accueil « Rivière vidée », prises dans la page elle-même.

    python3 -I scene_spot/accueil.py SITE VENDOR [--riviere "i,j,yeux,cap,regard"] [--vue3d "i,j,yeux,cap,regard"] [--carte "i,j,px_par_maille"]

Écrit dans SITE : accueil-riviere.jpg (grande image, 3D sans eau), accueil-3d.jpg (3D sans eau), accueil-carte.jpg (carte avec
lignes de niveau). Sans option, la caméra est posée seule : dans l'axe où l'eau relevée est la plus longue ; les deux vues 3D
regardent dans des sens différents. Regarder les images ; si le cadrage ne plaît pas, le reprendre avec les options.
i, j : maille du relevé ; yeux : mètres au-dessus du fond étiré ; cap et regard : radians (cap 0 = nord, positif vers l'ouest ;
regard négatif = vers le bas). VENDOR : voir README.md, section 3. À lancer après scene_spot.py, et avant de publier.
"""
import argparse
import io
import json
import mimetypes
import os

from PIL import Image, ImageEnhance
from playwright.sync_api import sync_playwright

ap = argparse.ArgumentParser()
ap.add_argument("site"), ap.add_argument("vendor")
ap.add_argument("--lieu", default="", help="identifiant d'un bief de la page commune (site/lieu/<id>/) ; sans lui, SITE est la page d'un seul spot")
ap.add_argument("--riviere", default=""), ap.add_argument("--vue3d", default=""), ap.add_argument("--carte", default="")
a = ap.parse_args()
DOSSIER = os.path.join(a.site, "lieu", a.lieu) if a.lieu else a.site
nombres = lambda t: [float(x) for x in t.split(",")] if t else None

CHOIX = r"""() => { const s = __scene__, M = s.META, eau = (i, j) => i >= 0 && j >= 0 && i < M.w && j < M.h && s.alt(Math.round(i), Math.round(j)) !== null;
  const vues = [];
  for(const large of [16, 10, 6]){ if(vues.length) break;      // 8 m d'eau tout autour de la caméra ; dans un canal étroit, 5 m ou 3 m
  for(let j = 10; j < M.h; j += 20) for(let i = 10; i < M.w; i += 20){
    let libre = true; for(let k = 0; k < 12 && libre; k++) libre = eau(i + large*Math.cos(k*Math.PI/6), j + large*Math.sin(k*Math.PI/6));
    if(!libre) continue;
    for(let c = 0; c < 48; c++){ const cap = c*Math.PI/24; let n = 0;
      for(const e of [-0.16, 0, 0.16]) for(let d = 0; d < 700; d += 8){ if(!eau(i - d*Math.sin(cap + e), j - d*Math.cos(cap + e))) break; n += 8; }
      vues.push([n, i, j, cap]); } } }
  vues.sort((p, q) => q[0] - p[0]); if(!vues.length) return null;
  const un = vues[0], deux = vues.find(v => Math.cos(v[3] - un[3]) < 0.5) || un;
  return [un, deux].map(v => [v[1], v[2], 40, v[3], -0.13]); }"""
POSE = r"""([i, j, yeux, cap, regard]) => { const s = __scene__, M = s.META; s.S.want = 2; s.waterRest(); s.setWater();
  s.goTo({x: (i - (M.w - 1)/2)*M.cellX, z: (j - (M.h - 1)/2)*M.cellZ, eyes: yeux, yaw: cap, pitch: regard}, 0); s.S.pitch = regard; s.step(0.05); s.draw(); }"""
NU = """(id) => { const v = document.getElementById(id), g = [...v.querySelectorAll('canvas')].filter(c => c.getBoundingClientRect().width > innerWidth*0.9);
  for(const e of v.querySelectorAll('*')) if(!g.some(c => e === c || e.contains(c))) e.style.setProperty('display', 'none', 'important'); }"""
erreurs = []


def servir(route, request):
    u = request.url
    if u.startswith("http://page.test/"):
        f = os.path.join(a.site, u[len("http://page.test/"):].split("?")[0].split("#")[0] or "index.html")
    elif "three.min.js" in u:
        f = os.path.join(a.vendor, "three.r128.min.js")
    else:
        return route.abort()                     # les polices ne servent pas : aucun texte dans ces images
    if not os.path.isfile(f):
        return route.fulfill(status=404, body=b"")
    route.fulfill(status=200, body=open(f, "rb").read(), headers={"content-type": mimetypes.guess_type(f)[0] or "application/octet-stream"})


def ouvrir(nav, vue, larg, haut, dpr, pret):
    pg = nav.new_context(viewport={"width": larg, "height": haut}, device_scale_factor=dpr).new_page()
    pg.on("pageerror", lambda e: erreurs.append(str(e)))
    pg.route("**/*", servir)
    pg.add_init_script("window.__TEST__ = true;")
    pg.goto("http://page.test/index.html#" + (a.lieu + "-" if a.lieu else "") + vue, timeout=120000)
    pg.wait_for_function(pret, timeout=180000)
    pg.wait_for_timeout(4000)                    # la photo des berges arrive après le reste
    return pg


def ciel(im):
    """Le haut du ciel rejoint le bleu nuit de l'accueil (#15222a) pour que le titre se lise ; teintes du fond un peu moins jaunes."""
    im = ImageEnhance.Contrast(ImageEnhance.Color(im).enhance(0.78)).enhance(1.18)
    h = im.height
    voile = Image.new("L", (1, h))
    voile.putdata([round(255 * max(0.0, 1 - y / (0.36 * h)) ** 0.8) for y in range(h)])
    return Image.composite(Image.new("RGB", im.size, "#15222a"), im, voile.resize(im.size))


def garder(pg, nom, retouche=lambda im: im):
    retouche(Image.open(io.BytesIO(pg.screenshot(timeout=120000))).convert("RGB")).save(os.path.join(DOSSIER, nom), quality=84, progressive=True)
    print(nom, os.path.getsize(os.path.join(DOSSIER, nom)) // 1024, "Ko")


with sync_playwright() as p:
    nav = p.chromium.launch(executable_path="/usr/bin/google-chrome", headless=True, args=[
        "--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist", "--no-sandbox", "--hide-scrollbars"])
    poses = None
    for nom, voulu, rang, larg, haut, dpr in (("accueil-riviere.jpg", nombres(a.riviere), 0, 1288, 582, 2), ("accueil-3d.jpg", nombres(a.vue3d), 1, 1000, 750, 1)):
        pg = ouvrir(nav, "3d", larg, haut, dpr, "window.__scene__ !== undefined")
        poses = poses or pg.evaluate(CHOIX)
        pose = voulu or (poses and poses[rang])
        assert pose, "aucune vue trouvée seule : donner --riviere et --vue3d"
        print(nom, "vue", json.dumps([round(x, 3) for x in pose]))
        pg.evaluate(NU, "dive")
        pg.evaluate(POSE, pose)
        garder(pg, nom, ciel)
        pg.context.close()
    pg = ouvrir(nav, "map", 1000, 750, 1, "!!(window.__map__ && window.__map__.MAP.ready)")
    c = nombres(a.carte) or pg.evaluate("() => [META.start.i, META.start.j, 2]")
    pg.evaluate("([i, j, s]) => { __map__.lines(true); Object.assign(__map__.MAP, {cx: i, cy: j, s}); __map__.draw(); }", c)
    pg.evaluate(NU, "map")
    pg.evaluate("() => __map__.draw()")
    garder(pg, "accueil-carte.jpg")
    nav.close()
assert not erreurs, erreurs
