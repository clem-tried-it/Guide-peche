"""Refait les images 3D du mode d'emploi avec le nouveau rendu : même outil que la page en ligne, image affinée avant la photo."""
import sys, os, time
O = "/home/claude/repo/outils/scene_spot"; SITE, VENDOR = os.path.abspath("page"), os.path.abspath("vendor"); quels = sys.argv[1:]; NPA = int(os.environ.get("PASSES", "14"))
sys.argv = [O + "/captures_guide.py", SITE, VENDOR]; sys.path.insert(0, O)
import captures_guide as G, essais
from playwright.sync_api import sync_playwright
photo0, page0 = G.photo, G.page
def photo(p, nom, code, reperes=(), clip=None, q=78, points=()):
    if nom == "3d": reperes = [(r[0], 14, *r[2:]) if r[0] == "#bMore" else r for r in reperes]; reperes.insert(-1, ("#bSun", 13, "coin", False))
    if p.js("typeof relief !== 'undefined' && relief && view === '3d'"):
        t = time.time()
        for _ in range(4000):
            if p.js("n => { const d = RELIEF.dessin; if(d.propre && d.passes >= n) return true; __scene__.draw(); return false; }", 3 if clip else NPA): break
        p.js("(() => { __scene__.draw(); __scene__.hud(); })()"); print("   image affinée en %.0f s" % (time.time() - t), flush=True)
    photo0(p, nom, code, reperes, clip, q, points)
    if clip is None and code == "fr":      # même image, seuls les mots changent : pas besoin de la recalculer
        p.js("setLang('en')"); p.pg.wait_for_timeout(250); photo0(p, nom, "en", reperes, clip, q, points); p.js("setLang('fr')"); p.pg.wait_for_timeout(250)
def page(nav, locale, vue, taille=G.TEL):
    p = page0(nav, locale, vue, taille); return p
def lumiere(nav, locale, code):
    p = G.page(nav, locale, "3d"); p.js("(() => { S.want = 2; S.water = 2; S.level = 20; S.pool = 20; SOLEIL.heure = 19.25; paintWater(); __scene__.goTo(__scene__.PLACES.top(), 0); S.pitch = -0.72; })()"); p.pg.click("#bSun"); p.js("sunPaint()"); p.avance(.2); photo(p, "3d-lumiere", code); e = p.erreurs; p.fermer(); return e
G.photo, G.page = photo, page; PLAN = {k: v for k, v in G.PLAN.items() if k.startswith("3d")}; PLAN["3d-lumiere"] = lumiere; tot = []
with sync_playwright() as pw:
    nav = pw.chromium.launch(executable_path="/usr/bin/google-chrome", headless=True, args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist", "--no-sandbox", "--disable-gpu-watchdog"])
    for nom, f in PLAN.items():
        if quels and nom not in quels: continue
        for loc in ("fr-BE", "en-GB") if nom in ("3d-panneau", "3d-reglages") else ("fr-BE",):
            try: tot += [nom + " " + loc + " : " + x for x in f(nav, loc, loc[:2])]
            except Exception as e: tot.append(nom + " " + loc + " : EXCEPTION " + str(e)[:300])
            sys.stdout.flush()
    nav.close()
print("erreurs", len(tot)); [print("  ", x[:300]) for x in tot]; print("FINI")
