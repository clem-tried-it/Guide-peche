"""Captures du mode d'emploi, en français et en anglais, avec des repères numérotés posés par la page elle-même.

    python3 -I scene_spot/captures_guide.py SITE VENDOR [nom...]

Écrit dans SITE les images guide-<nom>-fr.jpg et guide-<nom>-en.jpg citées par le mode d'emploi du gabarit.
Les numéros des repères doivent correspondre aux listes numérotées du mode d'emploi : changer l'un, c'est changer l'autre.
À relancer après chaque changement visible de la page (le mode d'emploi est tenu à jour avec elle).
"""
import os
import sys

SITE, VENDOR = sys.argv[1:3]
QUELS = sys.argv[3:]
sys.argv = [sys.argv[0], SITE, VENDOR]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import essais  # noqa: E402  (Page, servir, allume, situation, appui_long)
from essais import Page, allume, referme, situation, appui_long  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402

TEL = (390, 844)
VISITE_S = float(os.environ.get("VISITE_S", "16.4"))      # seconde de la visite à photographier : 16,4 pour la première fosse du premier spot
REPERES = r"""(liste => {
  let box = document.getElementById('__reperes'); if(box) box.remove();
  box = document.createElement('div'); box.id = '__reperes'; box.style.cssText = 'position:fixed;inset:0;pointer-events:none;z-index:99999';
  const ambre = '#a9d6e6', nuit = '#15120e', poses = [];      // mêmes carrés que les numéros du texte
  for(const [sel, n, pos, cadre, taille] of liste){
    const d = taille || 24;
    const e = document.querySelector(sel); if(!e) { poses.push([n, 'absent']); continue; }
    const r = e.getBoundingClientRect(); if(!r.width || !r.height) { poses.push([n, 'caché']); continue; }
    if(cadre !== false){ const c = document.createElement('i'); c.style.cssText = `position:absolute;left:${r.left - 3}px;top:${r.top - 3}px;width:${r.width + 2}px;height:${r.height + 2}px;border:2px solid ${ambre};box-shadow:0 0 0 1px ${nuit}`; box.appendChild(c); }
    let x, y;
    if(pos === 'l'){ x = r.left - d - 5; y = r.top + r.height/2 - d/2; }
    else if(pos === 'r'){ x = r.right + 5; y = r.top + r.height/2 - d/2; }
    else if(pos === 't'){ x = r.left + r.width/2 - d/2; y = r.top - d - 5; }
    else if(pos === 'b'){ x = r.left + r.width/2 - d/2; y = r.bottom + 5; }
    else if(pos === 'c'){ x = r.left + r.width/2 - d/2; y = r.top + r.height/2 - d/2; }
    else if(pos === 'tr'){ x = r.right - d + 8; y = r.top - 10; }
    else if(pos === 'br'){ x = r.right - d; y = r.bottom - d; }
    else if(pos === 'bout'){ x = e.lastElementChild.getBoundingClientRect().right + 5; y = r.top + r.height/2 - d/2; }
    else if(pos === 'coin'){ x = r.left + 4; y = r.top + 6; }
    else if(pos === 'angle'){ x = r.left + 28; y = r.top + r.height/2 - d/2; }
    else { x = r.left - 10; y = r.top - 10; }
    x = Math.max(2, Math.min(innerWidth - d - 2, x)); y = Math.max(2, Math.min(innerHeight - d - 2, y));
    const m = document.createElement('b'); m.textContent = n;
    m.style.cssText = `position:absolute;left:${x}px;top:${y}px;width:${d}px;height:${d}px;background:${ambre};color:#15222a;font:800 ${d > 21 ? 13.5 : 12}px/${d}px 'Schibsted Grotesk',system-ui,sans-serif;text-align:center;box-shadow:0 0 0 2px ${nuit},0 2px 8px rgba(0,0,0,.7)`;
    box.appendChild(m); poses.push([n, Math.round(x), Math.round(y)]);
  }
  document.body.appendChild(box); return poses;
})"""


def page(nav, locale, vue, taille=TEL):
    p = Page.__new__(Page)
    p.erreurs, p.vue = [], vue
    p.ctx = nav.new_context(viewport={"width": taille[0], "height": taille[1]}, device_scale_factor=2, locale=locale, has_touch=True, is_mobile=True)
    p.pg = p.ctx.new_page()
    p.pg.on("console", lambda m: p.erreurs.append(m.type + ": " + m.text) if m.type in ("error", "warning") and "ReadPixels" not in m.text else None)
    p.pg.on("pageerror", lambda e: p.erreurs.append("pageerror: " + str(e)))
    p.pg.route("**/*", essais.servir)
    p.pg.add_init_script("window.__TEST__ = true;")
    p._clic = p.pg.click
    p.pg.click = p.clic                      # un bouton rangé dans un tiroir fermé : le tiroir s'ouvre d'abord
    p.ouvrir()
    return p


def photo(p, nom, code, reperes=(), clip=None, q=74, points=()):
    """`points` : repères posés à un endroit calculé par la page, [(numéro, expression JavaScript qui rend [x, y])]."""
    poses = p.js(REPERES, [list(r) for r in reperes]) if reperes or points else []
    for n, ou in points:
        x, y = p.js(ou)
        p.js("""a => { const m = document.createElement('b'); m.textContent = a[0]; m.style.cssText = `position:absolute;left:${a[1]}px;top:${a[2]}px;width:24px;height:24px;background:#a9d6e6;color:#15222a;font:800 13.5px/24px 'Schibsted Grotesk',system-ui,sans-serif;text-align:center;box-shadow:0 0 0 2px #15120e`;
            document.getElementById('__reperes').appendChild(m); }""", [n, max(2, min(TEL[0] - 26, x)), max(2, y)])
    f = os.path.join(SITE, "guide-%s-%s.jpg" % (nom, code))
    if clip:
        p.pg.screenshot(path=f, type="jpeg", quality=q, clip=clip)
    else:
        p.pg.screenshot(path=f, type="jpeg", quality=q)
    p.js("(() => { const b = document.getElementById('__reperes'); if(b) b.remove(); })()")
    manque = [x for x in poses if isinstance(x[1], str)]
    print("%-28s %4d Ko%s" % (os.path.basename(f), os.path.getsize(f) // 1024, ("  repères manquants : %s" % manque) if manque else ""))


def presents(p, liste):
    """Les repères des commandes que ce spot affiche, renumérotés sans trou (sans zones ni courant : pas de bouton Zones)."""
    la = [r for r in liste if p.js("s => { const e = document.querySelector(s); return !!e && e.getBoundingClientRect().width > 0; }", r[0])]
    return [(r[0], n + 1, *r[2:]) for n, r in enumerate(la)]


def vers_confluence(p, k=2.4):
    """Carte centrée sur la pointe de la confluence (arrêt « Devant la pointe » de la visite)."""
    p.js("""k => { const s = __map__.MAP, st = META.eau ? META.start : META.tour.stops[1]; s.cx = st.i; s.cy = st.j; s.s = META.tiles ? k/2 : s.fit*k; __map__.zoom(s.vw/2, s.vh/2, 1); }""", k)
    p.pg.wait_for_timeout(300)


def carte(nav, locale, code):
    p = page(nav, locale, "map")
    p.pg.wait_for_timeout(500)
    photo(p, "carte", code, presents(p, [("#mapHome", 1, "angle", False, 20), ("#mapHead .bascule", 2, "tr", False, 18), ("#mapScale", 3, "t", False), ("#mapLegend", 4, "t", False),
                             *bandeau(("#mapPits", 5), ("#mapZones", 6), ("#mapLay", 7), ("#mapCut", 8), ("#mapMes", 9)), ("#mapHead .sp-points", 10, "tr", False, 18), ("#mapHide", 11, "l", False), ("#mapHead .traque", 12, "b", False)]))
    erreurs = p.erreurs
    p.fermer()
    return erreurs


def bandeau(*boutons):
    """Les boutons du bandeau du bas : le numéro dans leur coin, à côté du dessin, jamais sur la ligne du dessus."""
    return [(s, n, "coin", False) for s, n in boutons]


def reperes_panneau(P):
    """Les huit repères de la ligne « Couches » et de « Simulation », dans l'ordre de la liste du mode d'emploi (23/12/2026)."""
    L = P + " .file [data-layer=%s]"
    return [(L % "courant", 1, "t", False, 20), (L % "reglementation", 2, "t", False, 20), (L % "reperes", 3, "t", False, 20), (P + " .simu", 4, "t", False, 20),
            (P + " .sit", 5, "bout", False, 20), (P + " .dessin", 6, "bout", False, 20), (P + " .nap", 7, "bout", False, 20), (P + " .arr", 8, "bout", False, 20)]


def fosses(nav, locale, code):
    """La liste des fosses ouverte sur la carte, puis la fiche de la première (22/12/2026)."""
    p = page(nav, locale, "map")
    essais.exige(p)
    p.pg.click("#mapPits")
    p.pg.wait_for_timeout(300)
    photo(p, "fosses", code)
    p.pg.click('#mapPitsP [data-n="1"]')
    p.pg.wait_for_timeout(300)
    photo(p, "fosse", code)
    erreurs = p.erreurs
    p.fermer()
    return erreurs


def coupe(nav, locale, code):
    """Une coupe d'une rive à l'autre, à travers la première fosse (22/12/2026)."""
    p = page(nav, locale, "map")
    essais.exige(p)
    p.pg.click("#mapCut")
    p.js("(() => { const q = pitsFind(DATA).list[0] || META.start; cutShow(true, {i: q.i, j: q.j}); })()")
    p.pg.wait_for_timeout(300)
    photo(p, "coupe", code, [],
          points=[(1, "(() => { const e = cutEnds()[0], r = document.getElementById('mapGl').getBoundingClientRect(); return [r.left + e.x - 46, r.top + e.y - 12]; })()"),
                  (3, "(() => { const b = document.querySelector('#mapCutP .profil').getBoundingClientRect(); return [b.left + b.width / 2 - 12, b.top - 7]; })()"),
                  (2, "(() => { const g = document.createRange(); g.selectNodeContents(document.querySelector('#mapCutP .lecture')); const T = [...g.getClientRects()], y0 = Math.min(...T.map(b => b.top)), L = T.filter(b => b.top < y0 + 6), b = {right: Math.max(...L.map(b => b.right)), top: y0, height: L[0].height}; return [Math.min(b.right + 6, innerWidth - 26), b.top - 26]; })()"),
                  (4, "(() => { const b = document.querySelector('#mapCutP .actes').getBoundingClientRect(); return [b.left + 172, b.top + b.height / 2 - 12]; })()")])
    erreurs = p.erreurs
    p.fermer()
    return erreurs


def trois_d_fosses(nav, locale, code):
    """La rivière vidée, l'eau restée dans la première fosse (22/12/2026)."""
    p = page(nav, locale, "3d")
    essais.exige(p)
    p.pg.click("#bPits")
    p.avance(3)
    p.pg.click('#divePitsP [data-n="1"]')
    p.avance(4)
    photo(p, "3d-fosses", code)
    erreurs = p.erreurs
    p.fermer()
    return erreurs


def couches(nav, locale, code):
    p = page(nav, locale, "map", (480, 1100))
    essais.exige(p)
    allume(p, "map", "courant", ferme=False)
    p.pg.click("#mapPanel .simu")
    p.js("document.querySelector('#mapPanel .file').scrollLeft = 0")
    p.pg.wait_for_timeout(500)
    r = p.js("(() => { const r = document.getElementById('mapPanel').getBoundingClientRect(); return [r.left, r.top, r.width, r.height]; })()")
    photo(p, "couches", code, reperes_panneau("#mapPanel"), clip={"x": 0, "y": max(0, r[1] - 26), "width": 480, "height": r[3] + 26})
    erreurs = p.erreurs
    p.fermer()
    return erreurs


def crue(nav, locale, code):
    p = page(nav, locale, "map")
    essais.exige(p)
    situation(p, "map", "crue")
    allume(p, "map", "courant", "cisaillement", "carnassiers")
    p.pg.click("#mapHide")
    vers_confluence(p, 2.6)
    p.js("__lay__.pas2d(0.4)")
    p.pg.wait_for_timeout(300)
    photo(p, "crue", code)
    erreurs = p.erreurs
    p.fermer()
    return erreurs


def zones(nav, locale, code):
    p = page(nav, locale, "map")
    essais.exige(p)
    p.pg.click("#mapZones")
    p.pg.click("#mapZonesP [data-zone=cisaillement]")
    p.pg.click("#mapZonesP .simu")
    p.js("document.querySelector('#mapZonesP .file').scrollLeft = 0")
    p.pg.wait_for_timeout(200)
    photo(p, "zones-liste", code, [("#mapZonesP [data-zone=cisaillement]", 1, "t", False), ("#mapZonesP .sit", 2, "l", False, 20)])
    referme(p, "#mapZonesP")
    p.pg.click("#mapHide")
    vers_confluence(p, 2.0)
    p.pg.wait_for_timeout(300)
    photo(p, "zones", code)
    erreurs = p.erreurs
    p.fermer()
    return erreurs


def gps(nav, locale, code):
    p = page(nav, locale, "map")
    essais.exige(p)
    vers_confluence(p, 2.2)
    x, y = p.js("""(() => { for(const [x, y] of [[110, 330], [150, 300], [90, 560], [140, 620]]){ const e = document.elementFromPoint(x, y);
        if(e && ['mapGl', 'mapLayCv', 'mapOver'].includes(e.id) && __map__.probe) return [x, y]; } return [110, 330]; })()""")
    appui_long(p, x, y)
    p.pg.wait_for_timeout(400)
    photo(p, "gps", code)
    erreurs = p.erreurs
    p.fermer()
    return erreurs


def lignes(nav, locale, code):
    # 17/12/2026 : lignes de courant sur la carte, en crue (débits fixés pour une image stable).
    p = page(nav, locale, "map")
    essais.exige(p)
    allume(p, "map", "courant", ferme=False)
    p.pg.click("#mapPanel [data-dessin=lignes]")
    p.pg.wait_for_function("typeof LIG !== 'undefined' && LIG.ready && !!LIG.lines", timeout=120000)
    p.js("LIG.q = {sambre: 90, meuse: 500, today: false}; ligEnsure(); LAY.sit = ligClasse(LIG.q, 0); layChanged();")
    referme(p, "#mapPanel")
    p.pg.click("#mapHide")
    vers_confluence(p, 2.4)
    p.pg.wait_for_timeout(300)
    photo(p, "lignes", code)
    erreurs = p.erreurs
    p.fermer()
    return erreurs


def trois_d(nav, locale, code):
    p = page(nav, locale, "3d")
    p.pg.click("#bTop")
    p.avance(6)
    referme(p, "#diveMoreP")
    p.avance(0.5)
    photo(p, "3d", code, presents(p, [("#bHome", 1, "angle", False, 20), ("#diveHead .bascule", 2, "tr", False, 18), ("#hud", 3, "r", False), ("#mini", 4, "l", False), ("#bTour", 5, "l", False), ("#stick", 6, "tr", False), ("#lift", 7, "l", False), ("#bHide", 8, "l", False),
                          ("#bClear", 9, "l", False), *bandeau(("#bPits", 10), ("#bZones", 11), ("#bLay", 12), ("#bMore", 13)), ("#diveHead .sp-points", 14, "tr", False, 18), ("#diveHead .traque", 15, "b", False)]))
    erreurs = p.erreurs
    p.fermer()
    return erreurs


def trois_d_couches(nav, locale, code):
    p = page(nav, locale, "3d")
    essais.exige(p)
    situation(p, "3d", "crue")
    allume(p, "3d", "courant", "carnassiers")
    p.pg.click("#bHide")
    st = p.js("META.tour.stops[1]")      # la pointe, vue depuis l'aval de la Meuse, 40 m au-dessus du fond
    p.js("([i, j]) => { __t.pose(__t.wx(i) + 60, __t.wz(j), 40, 1.5708); __scene__.S.pitch = -0.55; }", [st["i"], st["j"]])
    p.avance(1.5)
    photo(p, "3d-couches", code)
    erreurs = p.erreurs
    p.fermer()
    return erreurs



def _visite(nav, locale, code, mode, nom, secondes):
    """Un moment de la visite ou de l'analyse automatique, comme à l'écran (22/12/2026)."""
    p = page(nav, locale, "3d")
    p.js("layLoad()")
    p.pg.wait_for_function("LAY.ready", timeout=60000)
    p.js("m => __scene__.tourStart(m)", mode)
    if mode == "ana":
        p.avance(0.2)
        p.js("anaGo(1)")                    # du titre du débit normal à son premier endroit
    while secondes > 0:
        p.avance(min(1, secondes))
        secondes -= 1
    photo(p, nom, code)
    erreurs = p.erreurs
    p.fermer()
    return erreurs


def trois_d_visite(nav, locale, code):
    return _visite(nav, locale, code, "", "3d-visite", VISITE_S)


def trois_d_analyse(nav, locale, code):
    return _visite(nav, locale, code, "ana", "3d-analyse", 5)


def trois_d_intro(nav, locale, code):
    """Le cadre d'entrée de la 3D, tel qu'il s'ouvre (mode d'emploi de la 3D, 18/12/2026)."""
    p = page(nav, locale, "3d")
    p.js("(() => { document.getElementById('intro').hidden = false; })()")
    p.avance(0.3)
    photo(p, "3d-intro", code)
    erreurs = p.erreurs
    p.fermer()
    return erreurs


def trois_d_bouillons(nav, locale, code):
    """Grosse crue, Courant allumé avec les trois nappes : les traits montent du fond et redescendent (mode d'emploi de la 3D)."""
    p = page(nav, locale, "3d")
    essais.exige(p)
    situation(p, "3d", "grosse_crue")
    allume(p, "3d", "courant", ferme=False)
    essais.nappes(p, "#divePanel", ["surface", "mi", "fond"])
    referme(p, "#divePanel")
    p.pg.wait_for_function("__lay__.pret()", timeout=60000)
    p.pg.click("#bHide")
    st = p.js("META.tour.stops[1]")      # la pointe, vue de côté depuis l'aval de la Meuse, plus bas que pour « 3d-couches »
    p.js("([i, j]) => { __t.pose(__t.wx(i) + 45, __t.wz(j), 14, 1.5708); __scene__.S.pitch = -0.30; }", [st["i"], st["j"]])
    p.avance(3)
    photo(p, "3d-bouillons", code)
    erreurs = p.erreurs
    p.fermer()
    return erreurs


# 18/12/2026, Clément : « mode d'emploi de la 3D complet, sans renvoi vers la carte ». Les captures de la 3D qui doublent celles de la carte.
def vue_pointe(p, dx=60, eyes=40, pitch=-0.55):
    """La pointe de la confluence vue depuis l'aval de la Meuse, de haut (même cadrage que « 3d-couches »)."""
    st = p.js("META.eau ? META.start : META.tour.stops[1]")
    p.js("([i, j, dx, e, pt]) => { __t.pose(__t.wx(i) + dx, __t.wz(j), e, 1.5708); __scene__.S.pitch = pt; }", [st["i"], st["j"], dx, eyes, pitch])


def trois_d_panneau(nav, locale, code):
    p = page(nav, locale, "3d", (480, 1100))
    essais.exige(p)
    allume(p, "3d", "courant", ferme=False)
    p.pg.click("#divePanel .simu")
    p.js("document.querySelector('#divePanel .file').scrollLeft = 0")
    p.pg.wait_for_timeout(500)
    r = p.js("(() => { const r = document.getElementById('divePanel').getBoundingClientRect(); return [r.left, r.top, r.width, r.height]; })()")
    photo(p, "3d-panneau", code, reperes_panneau("#divePanel"), clip={"x": 0, "y": max(0, r[1] - 26), "width": 480, "height": r[3] + 26})
    erreurs = p.erreurs
    p.fermer()
    return erreurs


def trois_d_cisaillement(nav, locale, code):
    p = page(nav, locale, "3d")
    essais.exige(p)
    situation(p, "3d", "crue")
    allume(p, "3d", "cisaillement")
    p.pg.click("#bHide")
    vue_pointe(p)
    p.avance(1.5)
    photo(p, "3d-cisaillement", code)
    erreurs = p.erreurs
    p.fermer()
    return erreurs


def trois_d_lignes(nav, locale, code):
    p = page(nav, locale, "3d")
    essais.exige(p)
    allume(p, "3d", "courant", ferme=False)
    p.pg.click("#divePanel [data-dessin=lignes]")
    p.pg.wait_for_function("typeof LIG !== 'undefined' && LIG.ready && !!LIG.lines", timeout=120000)
    p.js("LIG.q = {sambre: 90, meuse: 500, today: false}; ligEnsure(); LAY.sit = ligClasse(LIG.q, 0); layChanged();")
    referme(p, "#divePanel")
    p.pg.click("#bHide")
    vue_pointe(p)
    p.avance(2)
    photo(p, "3d-lignes", code)
    erreurs = p.erreurs
    p.fermer()
    return erreurs


def trois_d_zones(nav, locale, code):
    p = page(nav, locale, "3d")
    essais.exige(p)
    p.pg.click("#bZones")
    p.pg.click("#diveZonesP [data-zone=cisaillement]")
    p.pg.click("#diveZonesP .simu")
    p.js("document.querySelector('#diveZonesP .file').scrollLeft = 0")
    p.avance(2.6)
    p.pg.wait_for_timeout(300)
    photo(p, "3d-zones-liste", code, [("#diveZonesP [data-zone=cisaillement]", 1, "t", False), ("#diveZonesP .sit", 2, "l", False, 20)])
    referme(p, "#diveZonesP")
    p.pg.click("#bHide")
    vue_pointe(p)
    p.avance(1)
    photo(p, "3d-zones", code)
    erreurs = p.erreurs
    p.fermer()
    return erreurs


def trois_d_reglementation(nav, locale, code):
    p = page(nav, locale, "3d")
    essais.exige(p)
    allume(p, "3d", "reglementation")
    p.pg.click("#bHide")
    p.js("() => { __t.pose(__t.wx(340) + 70, __t.wz(262), 35, 1.5708); __scene__.S.pitch = -0.5; }")
    p.avance(1)
    photo(p, "3d-reglementation", code)
    erreurs = p.erreurs
    p.fermer()
    return erreurs


def trois_d_gps(nav, locale, code):
    p = page(nav, locale, "3d")
    essais.exige(p)
    vue_pointe(p)
    p.avance(1)
    x, y = p.js("""(() => { for(const [x, y] of [[195, 470], [170, 520], [220, 430], [150, 600]]){ const e = document.elementFromPoint(x, y);
        if(e && e.id === 'gl') return [x, y]; } return [195, 470]; })()""")
    appui_long(p, x, y)
    p.pg.wait_for_timeout(400)
    photo(p, "3d-gps", code)
    erreurs = p.erreurs
    p.fermer()
    return erreurs


# 18/12/2026, Clément : « précisez les réglages dans le manuel afin que mes potes puissent chipoter ». Réglages des lignes de
# courant, curseurs posés sur Meuse 750 / Sambre 140,5 (les tourbillons y ressortent le mieux, d'après Clément).
def _reglages(nav, locale, code, vue, nom):
    p = page(nav, locale, vue, (420, 1100))
    essais.exige(p)
    allume(p, vue, "courant", ferme=False)
    P = "#mapPanel" if vue == "map" else "#divePanel"
    p.pg.click(P + " .simu")
    p.pg.click(P + " [data-dessin=lignes]")
    p.pg.wait_for_function("typeof LIG !== 'undefined' && LIG.ready && !!LIG.lines", timeout=120000)
    p.js("LIG.q = {sambre: 140.5, meuse: 750, today: false}; ligEnsure(); LAY.sit = ligClasse(LIG.q, 0); layChanged();")
    p.pg.wait_for_timeout(800)
    r = p.js("""s => { const a = document.querySelector(s).getBoundingClientRect(), b = document.querySelector(s + ' .lig .lq').getBoundingClientRect();
        return [a.left, a.top, a.width, b.bottom - a.top]; }""", P)
    # repères à droite ou au milieu : à gauche, ils cacheraient le début des textes (« Meuse », « Force du courant »…)
    photo(p, nom, code, [(P + " .sit", 1, "bout", False), (P + " .dessin", 2, "bout", False),
                         (P + " .lig label:nth-of-type(1)", 3, "tr", False), (P + " .lig label:nth-of-type(2)", 4, "tr", False), (P + " .lig .lgl", 5, "br", False),
                         (P + " .lig .lgauge", 6, "tr", False), (P + " .lig .ltoday", 7, "r", False), (P + " .lig .lq", 8, "br", False)],
          clip={"x": 0, "y": max(0, r[1]), "width": 420, "height": r[3] + 14})
    erreurs = p.erreurs
    p.fermer()
    return erreurs


def reglages(nav, locale, code):
    return _reglages(nav, locale, code, "map", "reglages")


def trois_d_reglages(nav, locale, code):
    return _reglages(nav, locale, code, "3d", "3d-reglages")


# 18/12/2026, Clément : « montrer un visuel avec chaque couche ». Une image par couche, seule allumée, commandes cachées ; même cadrage partout.
CLIP_COUCHE = {"x": 0, "y": 150, "width": 390, "height": 470}


def couche_seule(nav, locale, code, nom, ids, sit=None, k=2.4, avant=None):
    p = page(nav, locale, "map")
    essais.exige(p)
    if sit:
        situation(p, "map", sit)
    if ids:
        allume(p, "map", *ids)
    if avant:
        avant(p)
    p.pg.click("#mapHide")
    vers_confluence(p, k)
    p.js("__lay__.pas2d(0.4)")
    p.pg.wait_for_timeout(300)
    photo(p, nom, code, clip=CLIP_COUCHE)
    erreurs = p.erreurs
    p.fermer()
    return erreurs


def couche_courant(nav, locale, code):
    return couche_seule(nav, locale, code, "couche-courant", ["courant"], "crue")


def couche_cisaillement(nav, locale, code):
    return couche_seule(nav, locale, code, "couche-cisaillement", ["cisaillement"], "crue")


def couche_carnassiers(nav, locale, code):
    return couche_seule(nav, locale, code, "couche-carnassiers", ["carnassiers"], "crue")


def couche_reglementation(nav, locale, code):
    return couche_seule(nav, locale, code, "couche-reglementation", ["reglementation"], None, k=1.5)


def couche_reperes(nav, locale, code):
    def garder(p):
        vers_confluence(p, 2.4)
        x, y = p.js("""(() => { for(const [x, y] of [[230, 430], [260, 470], [200, 520], [150, 300], [110, 330]]){ const e = document.elementFromPoint(x, y);
            if(e && ['mapGl', 'mapLayCv', 'mapOver'].includes(e.id) && __map__.probe) return [x, y]; } return [230, 430]; })()""")
        appui_long(p, x, y)
        p.pg.click("#gpsKeep")
        p.pg.fill("#gpsName", "Mon poste" if code == "fr" else "My spot")
        p.pg.click("#gpsShut")
        p.pg.wait_for_function("__lay__.pret()", timeout=60000)
    return couche_seule(nav, locale, code, "couche-reperes", [], None, avant=garder)


PLAN = {"carte": carte, "fosses": fosses, "coupe": coupe, "3d-fosses": trois_d_fosses, "3d-visite": trois_d_visite, "3d-analyse": trois_d_analyse, "couches": couches, "crue": crue, "zones": zones, "gps": gps, "3d": trois_d, "3d-couches": trois_d_couches, "3d-intro": trois_d_intro, "3d-bouillons": trois_d_bouillons,
        "3d-panneau": trois_d_panneau, "3d-cisaillement": trois_d_cisaillement, "3d-lignes": trois_d_lignes, "3d-zones": trois_d_zones,
        "3d-reglementation": trois_d_reglementation, "3d-gps": trois_d_gps, "reglages": reglages, "3d-reglages": trois_d_reglages, "lignes": lignes, "couche-courant": couche_courant, "couche-cisaillement": couche_cisaillement,
        "couche-carnassiers": couche_carnassiers, "couche-reglementation": couche_reglementation, "couche-reperes": couche_reperes}

if __name__ == "__main__":
    total = []
    with sync_playwright() as pw:
        nav = pw.chromium.launch(executable_path="/usr/bin/google-chrome", headless=True, args=[
            "--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist", "--no-sandbox"])
        for nom, f in PLAN.items():
            if QUELS and nom not in QUELS:
                continue
            for locale in ("fr-BE", "en-GB"):
                e = f(nav, locale, locale[:2])
                total += ["%s %s : %s" % (nom, locale, x) for x in e]
        nav.close()
    print("erreurs console :", len(total))
    for x in total[:20]:
        print("  ", x[:300])
    sys.exit(1 if total else 0)
