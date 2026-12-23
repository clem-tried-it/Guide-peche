"""Essais propres à la page commune des biefs (scene_bief.py), en plus d'essais.py.

Usage : python3 -I essais_biefs.py SITE VENDOR ID [mots…]      PREP=dossier des fiches (défaut : /home/claude/travail/biefs/prep)
Chaque essai compare la page à une source lue à part : le GeoTIFF du SPW, la fiche du bief, pyproj.
"""
import json
import math
import mimetypes
import os
import sys
import traceback

import numpy as np
from playwright.sync_api import sync_playwright

SITE, VENDOR, ID = os.path.abspath(sys.argv[1]), sys.argv[2], sys.argv[3]
MOTS, PREP = sys.argv[4:], os.environ.get("PREP", "/home/claude/travail/biefs/prep")
TIF = "/home/claude/spw/tif/BATHY_50CM_ALTITUDE_DNG.tif"


def bloc(f, a, b):
    t = open(os.path.join(SITE, f), encoding="utf-8").read()
    return json.loads(t[t.index(a):t.rindex(b)])


META = bloc(f"lieu/{ID}/meta.js", "{", ";")["meta"]
LIEUX = bloc("lieux.js", "[", ";")
MOI = next(q for q in LIEUX if q["id"] == ID)
FICHE = json.load(open(f"{PREP}/{ID}.json", encoding="utf-8")) if os.path.isfile(f"{PREP}/{ID}.json") else None
ESSAIS = []


def essai(f):
    ESSAIS.append(f)
    return f


def relu():
    import rasterio
    from rasterio.windows import Window
    with rasterio.open(TIF) as s:
        return s.read(1, window=Window(META["grid"]["col0"], META["grid"]["row0"], META["w"], META["h"]), boundless=True, fill_value=-9999), s.transform


class Vue:
    def __init__(self, nav, adresse, langue="fr-BE", taille=(390, 844), avant="window.__TEST__ = true;", disque=False, manque=()):
        self.manque = manque
        self.ctx = nav.new_context(viewport={"width": taille[0], "height": taille[1]}, device_scale_factor=1, locale=langue, has_touch=True, is_mobile=taille[0] < 900)
        self.p, self.err = self.ctx.new_page(), []
        self.p.on("console", lambda m: self.err.append(m.text) if m.type in ("error", "warning") and "ReadPixels" not in m.text else None)
        self.p.on("pageerror", lambda e: self.err.append("pageerror " + str(e)))
        self.p.route("**/*", self.servir)
        self.p.add_init_script(avant)
        self.p.goto(("file://" + SITE + "/index.html" if disque else "http://page.test/index.html") + adresse, wait_until="load")
        self.js = self.p.evaluate

    def servir(self, route, request):
        u = request.url
        f = None
        if u.startswith("file:"):
            return route.continue_()
        if u.startswith("http://page.test/"):
            f = os.path.join(SITE, u[17:].split("?")[0].split("#")[0].lstrip("/") or "index.html")
            f = None if os.path.basename(f) in self.manque else f
        elif "three.min.js" in u:
            f = VENDOR + "/three.r128.min.js"
        elif "fonts.googleapis.com" in u:
            f = VENDOR + "/fonts/fonts.css"
        elif "fonts.gstatic.com" in u:
            f = VENDOR + "/fonts/" + u.split("/")[-1]
        if not f or not os.path.isfile(f):
            return route.fulfill(status=404, body=b"") if "page.test" in u else route.abort()
        route.fulfill(status=200, body=open(f, "rb").read(), headers={"content-type": mimetypes.guess_type(f)[0] or "application/octet-stream", "access-control-allow-origin": "*"})

    def pret(self, quoi="3d"):
        self.p.wait_for_function({"3d": "typeof S !== 'undefined' && S.ready", "map": "typeof MAP !== 'undefined' && MAP.ready"}[quoi], timeout=240000)
        return self

    def fin(self):
        self.ctx.close()
        assert self.err == [], self.err[:3]


@essai
def adresses_retour_et_bief_inconnu(nav):
    v = Vue(nav, f"#{ID}")
    assert v.js("[view, META.id]") == ["home", ID]
    v.js("go('map')")
    v.pret("map")
    assert v.js("location.hash") == f"#{ID}-map"
    v.js("location.hash = '#bief-inconnu-3d'")
    v.p.wait_for_timeout(300)
    assert v.js("[view, $('absent').hidden, $('home').hidden]") == ["absent", False, True]
    assert "KSCRcUrtqh6tEjPUVLUvFb" in v.js("$('absent').querySelector('a').href")
    v.js("$('absentGo').click()")
    v.p.wait_for_timeout(200)
    assert v.js("view") == "home"
    v.fin()
    v = Vue(nav, f"#{ID}-3d").pret()
    v.js("$('bHome').click()")
    v.p.wait_for_timeout(200)
    assert v.js("[view, location.hash]") == ["home", f"#{ID}"]
    v.fin()
    v = Vue(nav, "")
    assert v.js("[view, META.id]") == ["home", LIEUX[0]["id"]]
    v.fin()


@essai
def voisins_amont_et_aval(nav):
    v = Vue(nav, f"#{ID}")
    for sens in ("amont", "aval"):
        vus = v.js("s => [...document.querySelectorAll('[data-reach=' + s + ']')].map(b => b.hidden)", sens)
        assert vus == [sens not in MOI] * 3, (sens, vus)
    for sens in ("amont", "aval"):
        if sens in MOI:
            v.js("s => document.querySelector('#home [data-reach=' + s + ']').click()", sens)
            v.p.wait_for_function("i => typeof META !== 'undefined' && META.id === i", arg=MOI[sens], timeout=60000)
            assert ID in v.js("() => { const q = REACHES.find(q => q.id === HERE); return [q.amont, q.aval]; }"), "le voisin ne ramène pas ici"
            v.js("i => { location.hash = i; }", ID)
            v.p.wait_for_function("i => typeof META !== 'undefined' && META.id === i", arg=ID, timeout=60000)
    v.fin()


@essai
def ouverte_depuis_un_disque(nav):
    v = Vue(nav, f"#{ID}-map", disque=True).pret("map")
    v.js("go('3d')")
    v.pret()
    v.p.wait_for_function("U.uPhotoOn.value === 1 && U.uAround.value !== null", timeout=60000)
    assert v.js("[exact, __scene__.audit().worst]") == [True, 0]
    v.fin()


@essai
def fichier_absent_dit_a_l_ecran(nav):
    """Un bief annoncé dont le relief manque : une phrase, pas un chargement sans fin."""
    for vue, zone in (("map", "mapWait"), ("3d", "wait")):
        v = Vue(nav, f"#{ID}-{vue}", manque=("relief.js", "accueil.js"))
        v.p.wait_for_function("i => { const e = document.getElementById(i); return !e.hidden && /relief\\.js/.test(e.textContent); }", arg=zone, timeout=20000)
        assert v.js("$('attend').hidden"), "l'écran d'attente reste devant"
        v.ctx.close()


@essai
def relief_egal_au_releve(nav):
    z, _ = relu()
    v = Vue(nav, f"#{ID}-3d").pret()
    r = v.js("() => { const L = []; for(let n = 0; n < 400000 && L.length < 600; n++){ const i = Math.random()*W | 0, j = Math.random()*HH | 0, a = __scene__.alt(i, j); if(a !== null) L.push([i, j, a, height(wx(i), wz(j)) + META.water]); } return L; }")
    assert len(r) >= 200, len(r)
    assert max(max(abs(z[j, i] - a), abs(z[j, i] - b)) for i, j, a, b in r) < 0.0031
    v.fin()


@essai
def fosses_egales_a_celles_de_la_fiche(nav):
    if not FICHE:
        return "pas de fiche"
    v = Vue(nav, f"#{ID}-map").pret("map")
    L = v.js("() => { pitsReady(); return PIT.list.map(p => [p.i, p.j, p.under, p.area, p.closed]); }")
    F, g = FICHE["fosses"] or [], META["grid"]
    assert len(L) == len(F), f"la page en trouve {len(L)}, la fiche {len(F)}"
    for i, j, under, area, closed in L:
        x, y = g["x0"] + (i + 0.5) * META["cellX"], g["y0"] - (j + 0.5) * META["cellZ"]
        q = min(F, key=lambda f: math.hypot(f["x"] - x, f["y"] - y))
        assert math.hypot(q["x"] - x, q["y"] - y) < 3 and abs(q["sous_median"] - under) < 0.03 and abs(q["surface_m2"] - area) < 2 + 0.03 * area, (q["n"], under, area, q["sous_median"], q["surface_m2"])
        coupee = any(abs(a - i) < 6 and abs(b - j) < 6 for a, b in META["coupees"])  # l'eau continue au même niveau : suite du bief ou jonction ; une écluse ou un barrage ferme la fosse
        assert closed == (q["fermee"] and not coupee), (q["n"], "fermée" if closed else "ouverte", "attendu :", q["fermee"], coupee)
    v.fin()


@essai
def l_eau_ne_reste_que_dans_les_fosses_puis_revient(nav):
    v = Vue(nav, f"#{ID}-3d").pret()
    r = v.js("""() => { pitShow(true); __scene__.skip(4); const dans = PIT.list.map(p => [surfaceAt(wx(p.i), wz(p.j)), -p.lev*S.exag, -p.deep*S.exag]); let mouille = 0, vus = 0;
      const eau = new Set(); for(const p of PIT.list) for(const o of p.cells) for(let b = -4; b <= 4; b++) for(let a = -4; a <= 4; a++) eau.add((((o/PW) | 0) + b)*PW + o % PW + a);
      for(let n = 0; n < 200000 && vus < 500; n++){ const i = Math.random()*W | 0, j = Math.random()*HH | 0; if(!Ms[cel(i, j)] || eau.has((j >> 1)*PW + (i >> 1))) continue; vus++; if(surfaceAt(wx(i), wz(j)) > exagY(Hs[cel(i, j)])) mouille++; }
      waterTo(0); __scene__.skip(4); return {dans, mouille, vus, apres: [S.level, S.water, surfaceAt(wx(META.start.i), wz(META.start.j))]}; }""")
    assert all(abs(a - b) < 0.02 and a > c for a, b, c in r["dans"]), r["dans"]
    assert r["mouille"] == 0 and r["vus"] >= 200, r
    assert abs(r["apres"][0]) < 1e-6 and r["apres"][1] == 0 and abs(r["apres"][2]) < 1e-6, r["apres"]
    v.fin()


@essai
def l_eau_des_voisins_n_est_ni_un_fond_ni_une_rive(nav):
    v = Vue(nav, f"#{ID}-3d").pret()
    r = v.js("""() => { let n = 0, fond = 0, mur = 0; for(let j = 0; j < HH; j++) for(let i = 0; i < W; i++) if(DATA.O[cel(i, j)]){ n++; if(inWater(wx(i), wz(j)) || Ms[cel(i, j)]) fond++; }
      for(const m of bedGroup.children){ const p = m.geometry.attributes.position.array; for(let k = 0; k < p.length; k += 3) if(DATA.O[cel(Math.round((p[k] + halfX)/CX), Math.round((p[k+2] + halfZ)/CZ))]) mur++; } return [n, fond, mur]; }""")
    assert r[1] == 0 and r[2] == 0, r
    v.fin()
    return f"{r[0]} mailles d'autre eau à côté"


@essai
def coupe_lue_dans_le_releve(nav):
    z, _ = relu()
    v = Vue(nav, f"#{ID}-map").pret("map")
    k = len(META["axe"]) // 2
    c = v.js("([i, j]) => { let a = 1e18, h = null; for(let y = 0; y < HH; y++) for(let x = 0; x < W; x++) if(DATA.M[cel(x, y)]){ const d = (x - i)**2 + (y - j)**2; if(d < a){ a = d; h = [x, y]; } } const c = cutBest(DATA, ...h); return c && {a: c.a, b: c.b, z: [...c.z], len: c.len, deep: c.deep}; }", META["axe"][k])
    assert c and 3 < c["len"] < 400 and not c["a"]["edge"] and not c["b"]["edge"], c and c["len"]
    n, pire = len(c["z"]), 0
    for q in range(n):
        t = q / (n - 1)
        i, j = c["a"]["i"] + (c["b"]["i"] - c["a"]["i"]) * t, c["a"]["j"] + (c["b"]["j"] - c["a"]["j"]) * t
        P = z[int(j):int(j) + 2, int(i):int(i) + 2]
        if (P > -1000).all() and c["z"][q] is not None and not math.isnan(c["z"][q]):
            u, w = i - int(i), j - int(j)
            pire = max(pire, abs(META["water"] - (P[0, 0] * (1 - u) * (1 - w) + P[0, 1] * u * (1 - w) + P[1, 0] * (1 - u) * w + P[1, 1] * u * w) - c["z"][q]))
    assert pire < 0.004, pire
    v.fin()
    return f"{c['len']:.0f} m de large, {c['deep']:.1f} m au plus profond, écart {1000 * pire:.1f} mm"


@essai
def gps_contre_pyproj(nav):
    from pyproj import Transformer
    T, g = Transformer.from_crs(31370, 4326, always_xy=True), META["grid"]
    v = Vue(nav, f"#{ID}-map").pret("map")
    pire = 0
    for i, j in META["axe"][:: max(1, len(META["axe"]) // 12)]:
        q = v.js("([i, j]) => pointCell(i, j)", [i, j])
        lon, lat = T.transform(g["x0"] + (i + 0.5) * META["cellX"], g["y0"] - (j + 0.5) * META["cellZ"])
        pire = max(pire, math.hypot((q["lat"] - lat) * 111320, (q["lon"] - lon) * 111320 * math.cos(math.radians(lat))))
    assert pire < 1.5, pire
    v.fin()
    return f"{pire:.2f} m au plus"


@essai
def visite_entiere(nav):
    v = Vue(nav, f"#{ID}-3d", avant="window.__TEST__ = true; window.__VISITE__ = true;").pret()
    r = v.js("""() => { if(!TOUR.on) return null; const vus = [], lignes = []; let n = 0, bas = 1e9, prevu = __scene__.tourTime(); while(TOUR.on && n < 6000){ S.time += 0.05; advance(0.05); n++; if(TOUR.name && vus[vus.length - 1] !== TOUR.name) vus.push(TOUR.name); if(TOUR.line && lignes[lignes.length - 1] !== TOUR.line) lignes.push(TOUR.line);
        bas = Math.min(bas, S.y - exagY(height(clamp(S.x, -halfX, halfX), clamp(S.z, -halfZ, halfZ)))); } __scene__.skip(4); return {s: n*0.05, prevu, vus, lignes, bas, eau: S.level}; }""")
    assert r, "la visite ne part pas à l'ouverture"
    assert 30 <= r["s"] <= 170 and r["bas"] > 1 and r["eau"] < 0.01, r
    attendus = min(8, len(META.get("lieux") or [])) or 1
    assert len(r["vus"]) >= attendus + 1 and not any("undefined" in q or "NaN" in q for q in r["vus"] + r["lignes"]), r["vus"]
    v.fin()
    return f"{r['s']:.0f} s, {len(r['vus'])} étapes"


@essai
def mots_dans_les_deux_langues(nav):
    for langue in ("fr-BE", "en-GB"):
        v = Vue(nav, f"#{ID}-map", langue).pret("map")
        v.js("go('3d')")
        v.pret()
        t = v.js("""() => { const L = []; pitsReady(); pitPaint(); layPaint(); for(const e of document.querySelectorAll('#home, #map, #dive, #info, #absent, #guide article[data-lang=' + lang + ']')) L.push(e.textContent); return L.join(' '); }""")
        for faux in ("undefined", "NaN", "[object", "Clément", "onfluence", "Namur"):
            assert faux not in t, (langue, faux, t[max(0, t.find(faux) - 60):t.find(faux) + 40])
        assert ("carte de wallonie" in t.lower() or "map of wallonia" in t.lower()), "lien vers la carte de Wallonie"
        eau = META["eau"] == "canal"
        assert (("Les écluses tiennent" in t) if langue == "fr-BE" else ("Locks hold" in t)) == eau, "mot juste, rivière ou canal"
        v.fin()


@essai
def reglementation_en_rouge(nav):
    if not META.get("layers"):
        return "aucun endroit interdit dans l'eau de cette page"
    v = Vue(nav, f"#{ID}-map").pret("map")
    v.js("laySet('reglementation', true)")
    v.p.wait_for_function("LAY.ready", timeout=60000)
    n = v.js("() => { let n = 0; for(let p = 0; p < W2*H2; p++) if(LAY.reg[4*p] > 127) n++; return [n, LAY.tinted]; }")
    assert n[0] > 0 and n[1], n
    v.js("go('regl')")
    assert v.js("[...document.querySelectorAll('[data-regl]')].every(e => !e.hidden && e.textContent.length > 40)")
    v.fin()
    return f"{n[0]} carrés de 2 m"


@essai
def rien_du_service_des_voies(nav):
    """Les tracés du service VOIESNAVIGABLES du SPW ne peuvent pas être republiés : la ligne de la page est celle tirée du relevé."""
    t = open(f"{SITE}/lieu/{ID}/meta.js", encoding="utf-8").read()
    g, A = META["grid"], META["axe"]
    P = np.array(json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "carte_wallonie", "donnees", "lignes_releve.json")))[META["bief"]], float)
    x, y = g["x0"] + (np.array(A)[:, 0] + 0.5) * META["cellX"], g["y0"] - (np.array(A)[:, 1] + 0.5) * META["cellZ"]
    a, b = P[:-1], P[1:]
    for u, w in zip(x, y):
        k = np.clip(((np.array([u, w]) - a) * (b - a)).sum(1) / np.maximum(1e-9, ((b - a) ** 2).sum(1)), 0, 1)
        assert np.hypot(*(a + k[:, None] * (b - a) - [u, w]).T).min() < 0.6
    if FICHE:
        for q in FICHE["axe"]:
            assert f"{q[0]}" not in t, q


@essai
def images_du_mode_d_emploi(nav):
    import re
    h = open(SITE + "/index.html", encoding="utf-8").read()
    manque = [f for f in sorted(set(re.findall(r'src="(guide-[^"]+)"', h))) if not os.path.isfile(SITE + "/" + f)]
    assert not manque, manque


if __name__ == "__main__":
    rate = 0
    with sync_playwright() as pw:
        nav = pw.chromium.launch(executable_path="/usr/bin/google-chrome", headless=True, args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist", "--no-sandbox", "--allow-file-access-from-files=false"])
        for f in [f for f in ESSAIS if not MOTS or any(m in f.__name__ for m in MOTS)]:
            try:
                print("OK     ", f.__name__, "->", f(nav) or "", flush=True)
            except AssertionError as e:
                rate += 1
                print("ÉCHEC  ", f.__name__, "->", str(e)[:400], flush=True)
            except Exception:
                rate += 1
                print("ERREUR ", f.__name__, "->", traceback.format_exc().strip().splitlines()[-1][:300], flush=True)
        nav.close()
    print(ID, ":", rate, "échec(s)")
    sys.exit(1 if rate else 0)
