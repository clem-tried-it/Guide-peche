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
from essais import Page, allume, situation, appui_long  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402

TEL = (390, 844)
REPERES = r"""(liste => {
  let box = document.getElementById('__reperes'); if(box) box.remove();
  box = document.createElement('div'); box.id = '__reperes'; box.style.cssText = 'position:fixed;inset:0;pointer-events:none;z-index:99999';
  const ambre = '#ffb547', nuit = '#06181c', d = 24, poses = [];
  for(const [sel, n, pos, cadre] of liste){
    const e = document.querySelector(sel); if(!e) { poses.push([n, 'absent']); continue; }
    const r = e.getBoundingClientRect(); if(!r.width || !r.height) { poses.push([n, 'caché']); continue; }
    if(cadre !== false){ const c = document.createElement('i'); c.style.cssText = `position:absolute;left:${r.left - 3}px;top:${r.top - 3}px;width:${r.width + 2}px;height:${r.height + 2}px;border:2px solid ${ambre};border-radius:9px;box-shadow:0 0 0 1px ${nuit}`; box.appendChild(c); }
    let x, y;
    if(pos === 'l'){ x = r.left - d - 5; y = r.top + r.height/2 - d/2; }
    else if(pos === 'r'){ x = r.right + 5; y = r.top + r.height/2 - d/2; }
    else if(pos === 't'){ x = r.left + r.width/2 - d/2; y = r.top - d - 5; }
    else if(pos === 'b'){ x = r.left + r.width/2 - d/2; y = r.bottom + 5; }
    else if(pos === 'c'){ x = r.left + r.width/2 - d/2; y = r.top + r.height/2 - d/2; }
    else if(pos === 'tr'){ x = r.right - d + 8; y = r.top - 10; }
    else { x = r.left - 10; y = r.top - 10; }
    x = Math.max(2, Math.min(innerWidth - d - 2, x)); y = Math.max(2, Math.min(innerHeight - d - 2, y));
    const m = document.createElement('b'); m.textContent = n;
    m.style.cssText = `position:absolute;left:${x}px;top:${y}px;width:${d}px;height:${d}px;border-radius:50%;background:${ambre};color:${nuit};font:800 13px/${d}px system-ui,sans-serif;text-align:center;box-shadow:0 0 0 2px ${nuit},0 2px 8px rgba(0,0,0,.7)`;
    box.appendChild(m); poses.push([n, Math.round(x), Math.round(y)]);
  }
  document.body.appendChild(box); return poses;
})"""


def page(nav, locale, vue, taille=TEL):
    p = Page.__new__(Page)
    p.erreurs, p.vue = [], vue
    p.ctx = nav.new_context(viewport={"width": taille[0], "height": taille[1]}, device_scale_factor=2, locale=locale, has_touch=False)
    p.pg = p.ctx.new_page()
    p.pg.on("console", lambda m: p.erreurs.append(m.type + ": " + m.text) if m.type in ("error", "warning") and "ReadPixels" not in m.text else None)
    p.pg.on("pageerror", lambda e: p.erreurs.append("pageerror: " + str(e)))
    p.pg.route("**/*", essais.servir)
    p.pg.add_init_script("window.__TEST__ = true;")
    p.ouvrir()
    return p


def photo(p, nom, code, reperes=(), clip=None, q=74):
    poses = p.js(REPERES, [list(r) for r in reperes]) if reperes else []
    f = os.path.join(SITE, "guide-%s-%s.jpg" % (nom, code))
    if clip:
        p.pg.screenshot(path=f, type="jpeg", quality=q, clip=clip)
    else:
        p.pg.screenshot(path=f, type="jpeg", quality=q)
    p.js("(() => { const b = document.getElementById('__reperes'); if(b) b.remove(); })()")
    manque = [x for x in poses if isinstance(x[1], str)]
    print("%-28s %4d Ko%s" % (os.path.basename(f), os.path.getsize(f) // 1024, ("  repères manquants : %s" % manque) if manque else ""))


def vers_confluence(p, k=2.4):
    """Carte centrée sur la pointe de la confluence (arrêt « Devant la pointe » de la visite)."""
    p.js("""k => { const s = __map__.MAP, st = META.tour.stops[1]; s.cx = st.i; s.cy = st.j; s.s = s.fit*k; __map__.zoom(s.vw/2, s.vh/2, 1); }""", k)
    p.pg.wait_for_timeout(300)


def carte(nav, locale, code):
    p = page(nav, locale, "map")
    p.pg.wait_for_timeout(500)
    photo(p, "carte", code, [("#mapHome", 1, "tl"), ("#mapLines", 2, "l"), ("#mapTools .zoom", 3, "l"), ("#mapFit", 4, "l"),
                             ("#mapDive", 5, "l"), ("#mapLay", 6, "tl"), ("#mapZones", 7, "tl"), ("#mapLang", 8, "tl"),
                             ("#mapHide", 9, "l"), ("#mapScale", 10, "t"), ("#mapLegend", 11, "tl")])
    erreurs = p.erreurs
    p.fermer()
    return erreurs


def couches(nav, locale, code):
    p = page(nav, locale, "map", (390, 1100))
    essais.exige(p)
    allume(p, "map", "courant", ferme=False)
    r = p.js("(() => { const r = document.getElementById('mapPanel').getBoundingClientRect(); return [r.left, r.top, r.width, r.height]; })()")
    photo(p, "couches", code, [("#mapPanel [role=radio][data-sit]", 1, "tl", False), ("#mapPanel [data-nappe]", 2, "tl", False),
                               ("#mapPanel [role=switch][data-layer=courant]", 3, "tl"), ("#mapPanel [role=switch][data-layer=cisaillement]", 4, "tl"),
                               ("#mapPanel [data-dessin]", 5, "tl", False), ("#mapPanel [role=switch][data-layer=carnassiers]", 6, "tl"),
                               ("#mapPanel [role=switch][data-layer=reglementation]", 7, "tl"),
                               ("#mapPanel [role=switch][data-layer=egouts]", 8, "tl"), ("#mapPanel [role=switch][data-layer=bassins]", 8, "tl"),
                               ("#mapPanel [role=switch][data-layer=reperes]", 9, "tl")],
          clip={"x": max(0, r[0] - 34), "y": max(0, r[1] - 8), "width": min(390 - max(0, r[0] - 34), r[2] + 42), "height": r[3] + 16})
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
    p.pg.wait_for_timeout(200)
    photo(p, "zones-liste", code, [("#mapZonesP [role=radio][data-sit], #mapZonesP [data-sit]", 1, "tl", False), ("#mapZonesP [data-zone=cisaillement]", 2, "tl")])
    p.pg.click("#mapZonesP .shut")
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
    p.js("LIG.q = {sambre: 90, meuse: 500, today: false}; ligEnsure(); ligPanel();")
    p.pg.click("#mapPanel .shut")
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
    photo(p, "3d", code, [("#hud dl", 1, "r"), ("#hud nav", 2, "r"), ("#mini", 3, "c"), ("#bTour", 4, "l"), ("#bTop", 5, "l"), ("#bBed", 5, "l"),
                          ("#bWater", 6, "l"), ("#bInvertX", 7, "l"), ("#bInvert", 7, "l"), ("#bLamp", 8, "l"), ("#bInfo", 9, "l"),
                          ("#bZones", 10, "l"), ("#bLay", 11, "l"), ("#stick", 12, "tr"), ("#bHide", 13, "l"), ("#bUp", 14, "l"), ("#bDown", 14, "l")])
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
    p.pg.click("#divePanel .shut")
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
    st = p.js("META.tour.stops[1]")
    p.js("([i, j, dx, e, pt]) => { __t.pose(__t.wx(i) + dx, __t.wz(j), e, 1.5708); __scene__.S.pitch = pt; }", [st["i"], st["j"], dx, eyes, pitch])


def trois_d_panneau(nav, locale, code):
    p = page(nav, locale, "3d", (390, 1100))
    essais.exige(p)
    allume(p, "3d", "courant", ferme=False)
    r = p.js("(() => { const r = document.getElementById('divePanel').getBoundingClientRect(); return [r.left, r.top, r.width, r.height]; })()")
    photo(p, "3d-panneau", code, [("#divePanel [role=radio][data-sit]", 1, "tl", False), ("#divePanel [data-nappe]", 2, "tl", False),
                                  ("#divePanel [role=switch][data-layer=courant]", 3, "tl"), ("#divePanel [role=switch][data-layer=cisaillement]", 4, "tl"),
                                  ("#divePanel [data-dessin]", 5, "tl", False), ("#divePanel [role=switch][data-layer=carnassiers]", 6, "tl"),
                                  ("#divePanel [role=switch][data-layer=reglementation]", 7, "tl"),
                                  ("#divePanel [role=switch][data-layer=egouts]", 8, "tl"), ("#divePanel [role=switch][data-layer=bassins]", 8, "tl"),
                                  ("#divePanel [role=switch][data-layer=reperes]", 9, "tl")],
          clip={"x": max(0, r[0] - 34), "y": max(0, r[1] - 8), "width": min(390 - max(0, r[0] - 34), r[2] + 42), "height": min(1100 - max(0, r[1] - 8), r[3] + 16)})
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
    p.js("LIG.q = {sambre: 90, meuse: 500, today: false}; ligEnsure(); ligPanel();")
    p.pg.click("#divePanel .shut")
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
    p.pg.wait_for_timeout(300)
    photo(p, "3d-zones-liste", code, [("#diveZonesP [role=radio][data-sit], #diveZonesP [data-sit]", 1, "tl", False), ("#diveZonesP [data-zone=cisaillement]", 2, "tl")])
    p.pg.click("#diveZonesP .shut")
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
    p = page(nav, locale, vue, (390, 1100))
    essais.exige(p)
    allume(p, vue, "courant", ferme=False)
    P = "#mapPanel" if vue == "map" else "#divePanel"
    p.pg.click(P + " [data-dessin=lignes]")
    p.pg.wait_for_function("typeof LIG !== 'undefined' && LIG.ready && !!LIG.lines", timeout=120000)
    p.js("LIG.q = {sambre: 140.5, meuse: 750, today: false}; ligEnsure(); ligPanel();")
    p.pg.wait_for_timeout(800)
    r = p.js("""s => { const a = document.querySelector(s).getBoundingClientRect(), b = document.querySelector(s + ' .lig .lkey').getBoundingClientRect();
        return [a.left, a.top, a.width, b.bottom - a.top]; }""", P)
    # repères à droite ou au milieu : à gauche, ils cacheraient le début des textes (« Meuse », « Force du courant »…)
    photo(p, nom, code, [(P + " [role=radio][data-sit]", 1, "tl", False), (P + " [data-dessin=lignes]", 2, "tl"), (P + " .lig .lq", 3, "tr"),
                         (P + " .lig label:nth-of-type(1)", 4, "tr"), (P + " .lig label:nth-of-type(2)", 5, "tr"), (P + " .lig .ltoday", 6, "r"),
                         (P + " .lig .lgauge", 7, "tl"), (P + " .lig .lgl", 8, "tr"), (P + " .lig .lkey", 9, "c")],
          clip={"x": max(0, r[0] - 34), "y": max(0, r[1] - 8), "width": min(390 - max(0, r[0] - 34), r[2] + 42), "height": min(1100 - max(0, r[1] - 8), r[3] + 12)})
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


PLAN = {"carte": carte, "couches": couches, "crue": crue, "zones": zones, "gps": gps, "3d": trois_d, "3d-couches": trois_d_couches, "3d-intro": trois_d_intro, "3d-bouillons": trois_d_bouillons,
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
