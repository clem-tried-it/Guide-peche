"""Essais de comportement d'une page « carte + 3D » : manette, regard, visite, langues.

Usage : python3 -I essais.py DOSSIER_PAGE DOSSIER_VENDOR [mot ...]
        python3 -I essais.py DOSSIER_PAGE DOSSIER_VENDOR --textes SORTIE.json   (relève tous les textes de la page, en anglais)
Avec REFERENCE_EN=FICHIER.json dans l'environnement, les textes anglais sont comparés à ce relevé fait sur une version précédente.
Chaque essai agit sur la vraie page dans Chrome sans écran, avec de vrais gestes (souris, clavier, clics), boucle
d'affichage arrêtée et horloge avancée à la main (window.__scene__.skip). Il compare le résultat à une valeur écrite
à la main. Avec des mots, seuls les essais dont le nom contient l'un d'eux sont lancés. Code de sortie 1 si un essai échoue.

Les points d'essai ci-dessous sont ceux de la confluence Sambre–Meuse : pour un autre spot, les rechoisir.
"""
import json
import math
import mimetypes
import os
import re
import sys
import traceback

from playwright.sync_api import sync_playwright

SITE, VENDOR = sys.argv[1:3]
RELEVER = sys.argv[4] if len(sys.argv) > 4 and sys.argv[3] == "--textes" else None
MOTS = [] if RELEVER else [m.lower() for m in sys.argv[3:]]

# Couloir d'eau libre : 45 m devant soi, plus de 5,6 m de fond, 6 m de marge de chaque côté (mètres depuis le centre du cadre).
COULOIR = {"x": 110, "z": -120, "yaw": 2.3562}
# Quais : (maille i, maille j, côté du quai en x). Mur d'environ 4 m : fond à -3 m au pied, quai à +0,9 m.
QUAIS = [(92, 680, -1), (79, 692, -1), (105, 668, -1)]
BERGE = (481, 596)   # une maille de berge (hors de l'eau), pour lire ce que le cadre d'infos affiche à terre
POINT_CARTE = [560, 300]   # une maille d'eau, pour toucher la carte et lire le relevé à cet endroit
REGARD = (640, 330)  # un point libre de l'écran 1200 x 750, sur la scène


def servir(route, request):
    u = request.url
    if u.startswith("http://page.test/"):
        f = os.path.join(SITE, u[len("http://page.test/"):].split("?")[0].split("#")[0] or "index.html")
        if os.path.isfile(f):
            route.fulfill(status=200, body=open(f, "rb").read(), headers={"content-type": mimetypes.guess_type(f)[0] or "application/octet-stream", "cache-control": "no-store"})
        else:
            route.fulfill(status=404, body=b"")
    elif "three.js/r128/three.min.js" in u:
        route.fulfill(status=200, body=open(VENDOR + "/three.r128.min.js", "rb").read(), headers={"content-type": "application/javascript"})
    elif "fonts.googleapis.com" in u:
        route.fulfill(status=200, body=open(VENDOR + "/fonts/fonts.css", "rb").read(), headers={"content-type": "text/css"})
    elif "fonts.gstatic.com" in u:
        f = VENDOR + "/fonts/" + u.split("/")[-1]
        if os.path.isfile(f):
            route.fulfill(status=200, body=open(f, "rb").read(), headers={"content-type": "font/woff2", "access-control-allow-origin": "*"})
        else:
            route.abort()
    else:
        route.abort()


OUTILS = r"""window.__t = {
  dims: () => { const M = __scene__.META; return {hx: (M.w - 1)*M.cellX/2, hz: (M.h - 1)*M.cellZ/2, cx: M.cellX, cz: M.cellZ}; },
  wx: i => { const d = __t.dims(); return i*d.cx - d.hx; }, wz: j => { const d = __t.dims(); return j*d.cz - d.hz; },
  pose: (x, z, eyes, yaw) => { const s = __scene__; if(s.TOUR.on) s.tourStop(false); s.goTo({x, z, eyes, yaw, pitch: -0.06}, 0); },
  etat: () => { const S = __scene__.S, d = __t.dims(), i = Math.round((S.x + d.hx)/d.cx), j = Math.round((S.z + d.hz)/d.cz);
    return {x: S.x, z: S.z, y: S.y, eyes: S.eyes, yaw: S.yaw, pitch: S.pitch, water: S.water, time: S.time, tour: __scene__.TOUR.on, i, j, eau: __scene__.alt(i, j) !== null}; },
  titre: () => { const c = document.getElementById('caption'); return c.classList.contains('show') ? c.children[0].textContent : ''; }
};"""


PRET = {"3d": "window.__scene__ !== undefined", "map": "!!(window.__map__ && window.__map__.MAP.ready)", "": "document.readyState === 'complete'"}


class Page:
    """Une page ouverte sur une vue : "3d" (carte d'accueil de la 3D fermée), "map" ou "" (accueil)."""

    def __init__(self, nav, locale="en-GB", taille=(1200, 750), vue="3d"):
        self.erreurs = []
        self.vue = vue
        self.ctx = nav.new_context(viewport={"width": taille[0], "height": taille[1]}, locale=locale)
        self.pg = self.ctx.new_page()
        self.pg.on("console", lambda m: self.erreurs.append(m.type + ": " + m.text) if m.type in ("error", "warning") and "ReadPixels" not in m.text else None)
        self.pg.on("pageerror", lambda e: self.erreurs.append("pageerror: " + str(e)))
        self.pg.route("**/*", servir)
        self.pg.add_init_script("window.__TEST__ = true;")
        self.ouvrir()

    def ouvrir(self):
        if self.pg.url.startswith("http://page.test/"):
            self.pg.reload(wait_until="load")      # même adresse : un goto ne rechargerait pas la page
        else:
            self.pg.goto("http://page.test/index.html" + ("#" + self.vue if self.vue else ""), wait_until="load")
        self.attendre(self.vue)

    def attendre(self, vue):
        """Attend que la vue soit prête ; dans la 3D, ferme la carte d'accueil si elle est affichée."""
        self.pg.wait_for_function(PRET[vue], timeout=240000)
        if vue == "3d":
            self.pg.evaluate(OUTILS)
            if self.pg.is_visible("#bStay"):
                self.pg.click("#bStay")

    def js(self, code, arg=None):
        return self.pg.evaluate(code, arg)

    def etat(self):
        return self.js("__t.etat()")

    def texte(self, selecteur):
        """Texte d'un élément, toutes les espaces (insécables comprises) ramenées à une espace simple."""
        return self.js("s => document.querySelector(s).textContent.replace(/\\s+/g, ' ').trim()", selecteur)

    def avance(self, secondes):
        self.js("s => __scene__.skip(s)", secondes)

    def pose(self, x, z, eyes, yaw):
        self.js("a => __t.pose(a[0], a[1], a[2], a[3])", [x, z, eyes, yaw])

    def manette(self, pixels, secondes):
        """Pousse la manette vers l'avant de `pixels` depuis son centre, la tient `secondes`, la lâche. Renvoie la distance parcourue (m)."""
        r = self.js("(() => { const r = document.getElementById('stick').getBoundingClientRect(); return [r.left + r.width/2, r.top + r.height/2]; })()")
        a = self.etat()
        self.pg.mouse.move(r[0], r[1] - pixels)
        self.pg.mouse.down()
        self.avance(secondes)
        self.pg.mouse.up()
        b = self.etat()
        return math.hypot(b["x"] - a["x"], b["z"] - a["z"])

    def glisse(self, dx, dy):
        """Glisse le doigt sur la scène de (dx, dy) pixels, après les 10 premiers pixels qui lancent le geste. Renvoie (rotation gauche-droite, rotation haut-bas) en radians."""
        x, y = REGARD
        assert self.js("p => document.elementFromPoint(p[0], p[1]).id", [x, y]) == "gl", "le point de regard n'est pas sur la scène"
        ux, uy = (1 if dx > 0 else -1 if dx < 0 else 0), (1 if dy > 0 else -1 if dy < 0 else 0)
        a = self.etat()
        self.pg.mouse.move(x, y)
        self.pg.mouse.down()
        self.pg.mouse.move(x + 10*ux, y + 10*uy)
        self.pg.mouse.move(x + 10*ux + dx, y + 10*uy + dy)
        self.pg.mouse.up()
        b = self.etat()
        return b["yaw"] - a["yaw"], b["pitch"] - a["pitch"]

    def fermer(self):
        self.ctx.close()


ESSAIS = []


def essai(f):
    ESSAIS.append(f)
    return f


def proche(valeur, attendu, marge):
    assert abs(valeur - attendu) <= marge, "obtenu %.4f, attendu %.4f à %.4f près" % (valeur, attendu, marge)


# ---------------------------------------------------------------- manette

@essai
def manette_a_fond_trois_fois_la_vitesse_d_avant(nav):
    # À 2 m du fond, l'ancienne vitesse maximale était 2,4 + 0,85 x 2 = 4,1 m/s : 8,2 m en 2 s. Demandé : 3 fois plus à fond, soit 24,6 m.
    p = Page(nav)
    p.pose(COULOIR["x"], COULOIR["z"], 2.0, COULOIR["yaw"])
    d = p.manette(66, 2)                       # 66 px : au bord de la manette, donc à fond
    p.fermer()
    assert 23.8 <= d <= 25.4, "à fond : %.2f m en 2 s, attendu 24,6 m (3 x 8,2 m)" % d


@essai
def manette_petite_course_pas_plus_vite_qu_avant(nav):
    # 14 px sur 46 = 30 % de la course. Avant : 0,304 x 4,1 m/s = 2,50 m en 2 s. Une petite poussée doit rester douce, et bouger quand même.
    p = Page(nav)
    p.pose(COULOIR["x"], COULOIR["z"], 2.0, COULOIR["yaw"])
    d = p.manette(14, 2)
    p.fermer()
    assert 0.3 <= d <= 2.5, "petite course : %.2f m en 2 s, attendu entre 0,3 et 2,5 m" % d


@essai
def manette_a_fond_ne_traverse_pas_un_quai(nav):
    # Sous le niveau du quai, on ne passe pas à travers le mur en poussant dessus : il faut d'abord monter.
    # Essayé au ras du fond (1,6 m) et à 9 m au-dessus du fond dessiné : au pied du quai, la caméra est alors juste sous la surface.
    p = Page(nav)
    rate = []
    for i, j, cote in QUAIS:
        for yeux in (1.6, 9):
            p.pose(p.js("i => __t.wx(i)", i - 12*cote), p.js("j => __t.wz(j)", j), yeux, -math.pi/2 if cote > 0 else math.pi/2)
            depart = p.etat()
            p.manette(66, 4)
            e = p.etat()
            if depart["y"] > 0.5 or not e["eau"] or abs(e["i"] - i) > 3:
                rate.append("quai (%d, %d) à %.1f m du fond : départ à %.1f m, arrivé en maille %d, dans l'eau = %s, hauteur %.2f m" % (i, j, yeux, depart["y"], e["i"], e["eau"], e["y"]))
    p.fermer()
    assert not rate, " ; ".join(rate)


@essai
def clavier_garde_sa_vitesse(nav):
    # Le clavier n'était pas dans la demande : touche d'avance tenue 2 s à 2 m du fond = 8,2 m, comme avant.
    p = Page(nav)
    p.pose(COULOIR["x"], COULOIR["z"], 2.0, COULOIR["yaw"])
    a = p.etat()
    p.pg.keyboard.down("w")
    p.avance(2)
    p.pg.keyboard.up("w")
    b = p.etat()
    p.fermer()
    proche(math.hypot(b["x"] - a["x"], b["z"] - a["z"]), 8.2, 0.1)


# ---------------------------------------------------------------- regard

@essai
def inverser_y_ne_change_que_le_haut_bas(nav):
    # 100 px de glissé = 0,42 rad (0,0042 rad par pixel). Vers la droite, la vue tourne à droite (yaw diminue), bouton Y éteint ou allumé.
    p = Page(nav)
    p.pose(COULOIR["x"], COULOIR["z"], 2.0, COULOIR["yaw"])
    h0, _ = p.glisse(100, 0)
    _, v0 = p.glisse(0, 100)
    p.pg.click("#bInvert")
    h1, _ = p.glisse(100, 0)
    _, v1 = p.glisse(0, 100)
    p.fermer()
    proche(h0, -0.42, 0.005)
    proche(h1, -0.42, 0.005)
    proche(v0, -0.42, 0.005)
    proche(v1, 0.42, 0.005)


@essai
def inverser_x_ne_change_que_le_gauche_droite(nav):
    p = Page(nav)
    p.pose(COULOIR["x"], COULOIR["z"], 2.0, COULOIR["yaw"])
    assert p.js("!!document.getElementById('bInvertX')"), "pas de bouton pour inverser le gauche-droite"
    p.pg.click("#bInvertX")
    h1, _ = p.glisse(100, 0)
    _, v1 = p.glisse(0, 100)
    p.pg.click("#bInvertX")
    h2, _ = p.glisse(100, 0)
    p.fermer()
    proche(h1, 0.42, 0.005)
    proche(v1, -0.42, 0.005)
    proche(h2, -0.42, 0.005)


@essai
def inverser_x_est_retenu_au_rechargement(nav):
    p = Page(nav)
    assert p.js("!!document.getElementById('bInvertX')"), "pas de bouton pour inverser le gauche-droite"
    p.pg.click("#bInvertX")
    p.ouvrir()
    p.pose(COULOIR["x"], COULOIR["z"], 2.0, COULOIR["yaw"])
    h, _ = p.glisse(100, 0)
    p.fermer()
    proche(h, 0.42, 0.005)


# ---------------------------------------------------------------- visite

@essai
def visite_l_eau_se_retire_sans_arreter_la_visite(nav):
    p = Page(nav)
    p.pg.click("#bTour")
    p.avance(5)
    p.pg.click("#bWater")
    p.pg.click("#bWater")                      # clear -> murky -> drained
    a = p.etat()
    p.avance(20)
    b = p.etat()
    p.fermer()
    assert a["tour"] and a["water"] == 2, "juste après les deux appuis : visite en cours = %s, eau = %s (2 = retirée)" % (a["tour"], a["water"])
    assert b["tour"] and b["water"] == 2, "20 s plus tard : visite en cours = %s, eau = %s" % (b["tour"], b["water"])


@essai
def visite_lancee_a_sec_reste_a_sec(nav):
    p = Page(nav)
    p.pg.click("#bWater")
    p.pg.click("#bWater")
    p.pg.click("#bTour")
    p.avance(3)
    e = p.etat()
    p.fermer()
    assert e["tour"] and e["water"] == 2, "visite en cours = %s, eau = %s (2 = retirée)" % (e["tour"], e["water"])


@essai
def visite_a_sec_n_annonce_pas_une_plongee_sous_l_eau(nav):
    p = Page(nav)
    p.pg.click("#bWater")
    p.pg.click("#bWater")
    p.pg.click("#bTour")
    titres = set()
    for _ in range(60):
        p.avance(0.5)
        titres.add(p.js("__t.titre()"))
    p.fermer()
    assert "Going under" not in titres, "sans eau, la visite affiche « Going under » ; titres vus : %s" % sorted(titres)
    assert "Going down" in titres, "titres vus : %s" % sorted(titres)


@essai
def visite_toucher_la_scene_rend_la_main(nav):
    p = Page(nav)
    p.pg.click("#bTour")
    p.avance(3)
    avant = p.etat()["tour"]
    p.pg.mouse.click(*REGARD)
    apres = p.etat()["tour"]
    p.fermer()
    assert avant and not apres, "visite en cours avant le toucher = %s, après = %s" % (avant, apres)


@essai
def visite_un_peu_plus_rapide_et_complete(nav):
    # Avant : 79 s. Demandé : « un petit peu plus vite ». Elle doit toujours survoler, plonger, passer par les trois arrêts et rendre la main.
    p = Page(nav)
    arrets = p.js("__scene__.META.tour.stops.map(s => s.name)")
    p.pg.click("#bTour")
    t0 = p.etat()["time"]
    titres, bas, yeux = set(), 0.0, []
    for _ in range(400):
        p.avance(0.5)
        e = p.etat()
        titres.add(p.js("__t.titre()"))
        bas = min(bas, e["y"])
        if e["y"] < -3 and e["tour"]:
            yeux.append(e["eyes"])
        if not e["tour"]:
            break
    duree = p.etat()["time"] - t0
    fin = p.js("__t.titre()")
    p.fermer()
    assert 50 <= duree <= 70, "durée %.1f s, attendu entre 50 et 70 s (79 s avant)" % duree
    assert bas < -5, "la visite n'a pas plongé : point le plus bas %.1f m" % bas
    assert all(n in titres for n in arrets), "arrêts non annoncés : %s" % [n for n in arrets if n not in titres]
    assert fin == "Your turn", "titre de fin : %r" % fin
    assert yeux and min(yeux) > 1.2, "sous l'eau, la caméra descend à %.2f m du fond" % min(yeux)


# ---------------------------------------------------------------- tout cacher (bouton « … »)

CACHE_3D = ["#hud", "#side", "#credit"]            # ce que le bouton « … » cache dans la 3D (et la légende de la visite, les panneaux)
GARDE_3D = ["#stick", "#bUp", "#bDown", "#bHide"]  # ce qui reste pour continuer à naviguer
HABILLAGE_CARTE = ["#mapHead", "#mapTools", "#mapScale", "#mapLegend"]   # ce que le bouton « … » cache sur la carte
A_PORTEE = """sel => [...document.querySelectorAll(sel)].filter(b => { const r = b.getBoundingClientRect(), e = document.elementFromPoint(r.left + r.width/2, r.top + r.height/2);
    return !(e && (e === b || b.contains(e))); }).map(b => b.textContent.trim() || b.id)"""


@essai
def bouton_trois_points_au_dessus_des_fleches(nav):
    # Demande du 14/12/2026 : le bouton qui cache tout est un « … », au-dessus des flèches, en bas à droite.
    p = Page(nav, locale="fr-BE", taille=(390, 844))
    assert p.js("!!document.getElementById('bHide')"), "pas de bouton pour tout cacher dans la 3D"
    r = p.js("""(() => { const q = id => document.getElementById(id).getBoundingClientRect(), h = q('bHide'), u = q('bUp'), b = document.getElementById('bHide');
        return {texte: b.textContent.trim(), points: b.querySelectorAll('circle').length, nom: b.getAttribute('aria-label'),
                bas: h.bottom, hautFleche: u.top, droite: h.right, droiteFleche: u.right, large: innerWidth, haut: innerHeight}; })()""")
    p.fermer()
    assert (r["texte"], r["points"], r["nom"]) == ("", 3, "Tout cacher"), "bouton : texte %r, %d points, nom %r" % (r["texte"], r["points"], r["nom"])
    assert r["bas"] <= r["hautFleche"] and r["hautFleche"] - r["bas"] < 24, "le bouton finit à %.0f px, la flèche Haut commence à %.0f px" % (r["bas"], r["hautFleche"])
    assert abs(r["droite"] - r["droiteFleche"]) < 1 and r["droite"] > r["large"] - 40 and r["bas"] > r["haut"] / 2, "le bouton n'est pas en bas à droite : %s" % r


@essai
def trois_points_cache_tout_sauf_la_manette_et_les_fleches(nav):
    p = Page(nav, locale="fr-BE", taille=(390, 844))
    assert p.js("!!document.getElementById('bHide')"), "pas de bouton pour tout cacher dans la 3D"
    p.pg.click("#bInfo")                       # un panneau ouvert doit disparaître aussi
    p.js("document.getElementById('bHide').click()")
    encore = [s for s in CACHE_3D + ["#caption", "#intro", "#info"] if p.pg.is_visible(s)]
    garde = [s for s in GARDE_3D if not p.pg.is_visible(s)]
    nom = p.js("document.getElementById('bHide').getAttribute('aria-label')")
    p.pg.click("#bHide")
    revenu = [s for s in CACHE_3D + GARDE_3D if not p.pg.is_visible(s)]
    p.fermer()
    assert encore == [], "encore à l'écran après « … » : %s" % encore
    assert garde == [], "disparus alors qu'ils servent à naviguer : %s" % garde
    assert nom == "Tout afficher", "nom du bouton quand tout est caché : %r" % nom
    assert revenu == [], "après un second appui, manquent : %s" % revenu


@essai
def ecran_nu_on_navigue_toujours(nav):
    # Tout caché, la manette va toujours à 3 fois l'ancienne vitesse à fond (24,6 m en 2 s), la flèche Haut fait monter, le doigt tourne le regard.
    p = Page(nav, locale="fr-BE", taille=(390, 844))
    assert p.js("!!document.getElementById('bHide')"), "pas de bouton pour tout cacher dans la 3D"
    p.pg.click("#bHide")
    p.pose(COULOIR["x"], COULOIR["z"], 2.0, COULOIR["yaw"])
    d = p.manette(66, 2)
    a = p.etat()
    p.pg.mouse.move(195, 300); p.pg.mouse.down(); p.pg.mouse.move(205, 300); p.pg.mouse.move(305, 300); p.pg.mouse.up()
    tourne = p.etat()["yaw"] - a["yaw"]
    r = p.js("(() => { const r = document.getElementById('bUp').getBoundingClientRect(); return [r.left + r.width/2, r.top + r.height/2]; })()")
    p.pg.mouse.move(r[0], r[1]); p.pg.mouse.down(); p.avance(1); p.pg.mouse.up()
    monte = p.etat()["eyes"] - a["eyes"]
    p.fermer()
    assert 23.8 <= d <= 25.4, "manette à fond, écran nu : %.2f m en 2 s, attendu 24,6 m" % d
    proche(tourne, -0.42, 0.005)
    assert monte > 1, "la flèche Haut tenue 1 s fait monter de %.2f m" % monte


@essai
def trois_points_pendant_la_visite_ne_l_arrete_pas(nav):
    p = Page(nav, locale="fr-BE", taille=(390, 844))
    assert p.js("!!document.getElementById('bHide')"), "pas de bouton pour tout cacher dans la 3D"
    p.pg.click("#bTour")
    p.avance(3)
    p.pg.click("#bHide")
    p.avance(2)
    a = p.etat()["tour"]
    p.pg.click("#bHide")
    p.avance(1)
    b = p.etat()["tour"]
    p.fermer()
    assert a and b, "visite en cours après « … » = %s, après un second appui = %s" % (a, b)


@essai
def trois_points_sur_la_carte_qui_prend_alors_tout_l_ecran(nav):
    p = Page(nav, locale="fr-BE", vue="map")
    assert p.js("!!document.getElementById('mapHide')"), "pas de bouton pour tout cacher sur la carte"
    # Les polices arrivent parfois après le premier cadrage de la carte : on recadre une fois qu'elles sont là, pour comparer à mesures égales.
    p.js("document.fonts.ready.then(() => window.dispatchEvent(new Event('resize')))")
    p.pg.wait_for_timeout(200)
    s0 = p.js("__map__.MAP.s")
    avant = p.js("(() => { const b = document.getElementById('mapHide'); return [b.textContent.trim(), b.querySelectorAll('circle').length, b.getAttribute('aria-label')]; })()")
    p.pg.click("#mapHide")
    p.pg.wait_for_timeout(200)
    cache = [s for s in HABILLAGE_CARTE + ["#mapRead"] if p.pg.is_visible(s)]
    reste, nom, s1 = p.pg.is_visible("#mapHide"), p.js("document.getElementById('mapHide').getAttribute('aria-label')"), p.js("__map__.MAP.s")
    p.pg.click("#mapHide")
    p.pg.wait_for_timeout(200)
    revenu, s2 = [s for s in HABILLAGE_CARTE if not p.pg.is_visible(s)], p.js("__map__.MAP.s")
    p.fermer()
    assert avant == ["", 3, "Tout cacher"], "bouton de la carte : %s" % avant
    assert cache == [] and reste and nom == "Tout afficher", "après « … » : encore à l'écran %s, bouton resté = %s, nom %r" % (cache, reste, nom)
    assert s1 > s0 * 1.15, "la carte n'a pas grandi : échelle %.3f avant, %.3f écran nu" % (s0, s1)
    assert revenu == [] and abs(s2 - s0) < 1e-6, "après un second appui : manquent %s, échelle %.3f (%.3f au départ)" % (revenu, s2, s0)


@essai
def petit_telephone_tous_les_boutons_du_cadre_sont_a_portee(nav):
    # 320 x 568 : le plus petit écran courant. En français, le bouton de langue passait sous la mini-carte.
    p = Page(nav, locale="fr-BE", taille=(320, 568))
    caches = p.js(A_PORTEE, "#hud nav button")
    p.fermer()
    assert caches == [], "boutons du cadre recouverts ou hors de l'écran : %s" % caches


@essai
def petit_telephone_le_cadre_ne_passe_pas_sous_la_mini_carte(nav):
    p = Page(nav, locale="fr-BE", taille=(320, 568))
    r = p.js("[document.getElementById('hud').getBoundingClientRect().right, document.getElementById('mini').getBoundingClientRect().left]")
    p.fermer()
    assert r[0] <= r[1], "le cadre d'infos finit à %.0f px, la mini-carte commence à %.0f px" % tuple(r)


@essai
def petit_telephone_carte_aucun_bouton_recouvert(nav):
    # 320 x 568 : la barre d'échelle et la colonne de boutons partagent le bas de l'écran.
    p = Page(nav, locale="fr-BE", taille=(320, 568), vue="map")
    caches = p.js(A_PORTEE, "#mapTools button, #mapHead button, #mapHide")
    p.fermer()
    assert caches == [], "boutons de la carte recouverts ou hors de l'écran : %s" % caches


@essai
def telephones_fleches_et_reglages_ne_se_recouvrent_pas(nav):
    # Le « … » rallonge la colonne des flèches : sur un petit écran debout et sur un téléphone couché, tout doit rester à portée de doigt.
    rate = []
    for taille in ((320, 568), (390, 844), (844, 390)):
        p = Page(nav, locale="fr-BE", taille=taille)
        assert p.js("!!document.getElementById('bHide')"), "pas de bouton pour tout cacher dans la 3D"
        caches = p.js(A_PORTEE, "#lift button, #hud nav button")
        dessus = p.js("""(() => { const l = document.getElementById('lift').getBoundingClientRect(), t = document.getElementById('tools').getBoundingClientRect(), m = document.getElementById('mini').getBoundingClientRect();
            const croise = (a, b) => a.left < b.right && a.right > b.left && a.top < b.bottom && a.bottom > b.top; return [croise(l, t), croise(l, m)]; })()""")
        p.fermer()
        if caches or dessus[0] or dessus[1]:
            rate.append("%d x %d : boutons recouverts %s, flèches sur les réglages = %s, sur la mini-carte = %s" % (taille[0], taille[1], caches, dessus[0], dessus[1]))
    assert not rate, " ; ".join(rate)


# ---------------------------------------------------------------- relevé

@essai
def chaque_sommet_du_fond_est_une_maille_du_releve(nav):
    p = Page(nav)
    a = p.js("__scene__.audit()")
    p.fermer()
    assert a["worst"] == 0 and a["verts"] > 300000, "écart maximal %s m sur %s sommets" % (a["worst"], a["verts"])


# ---------------------------------------------------------------- langues

RELEVE = r"""() => { const vus = new Set(), racine = document.documentElement;
  const ajoute = t => { t = (t || '').replace(/\s+/g, ' ').trim(); if(t) vus.add(t); };
  const autreLangue = e => { const l = e.closest('[lang]'); return l && l !== racine; };     // un bouton écrit exprès dans l'autre langue
  const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  for(let n = w.nextNode(); n; n = w.nextNode()){ const p = n.parentElement; if(p && !p.closest('script, style') && !autreLangue(p)) ajoute(n.nodeValue); }
  for(const a of ['aria-label', 'alt', 'title']) for(const e of document.querySelectorAll('[' + a + ']')) if(!autreLangue(e)) ajoute(e.getAttribute(a));
  return [...vus]; }"""
BOUTONS = "[...document.querySelectorAll('#tools button')].map(b => b.textContent.replace(/\\s+/g, ' ').trim())"
BOUTONS_EN = ["Tour", "Overview", "On the bed", "Water: clear", "Invert X: off", "Invert Y: off", "Lamp: off", "Sources & limits"]
BOUTONS_FR = ["Visite", "Vue d'ensemble", "Au fond", "Eau : claire", "Inverser X : non", "Inverser Y : non", "Lampe : non", "Sources et limites"]
GRADUATIONS_EN = "≤ −1.5 m−1.0 m−0.5 m0.0 m+0.5 m+1.0 m≥ +1.5 m"
GRADUATIONS_FR = "≤ −1,5 m−1,0 m−0,5 m0,0 m+0,5 m+1,0 m≥ +1,5 m"
# Mots anglais qui n'existent pas en français : aucun ne doit rester quand la page est en français.
ANGLAIS = """the The and of to from with Tour tour Overview bed Bed Water water Lamp Home Map Loading Close below above level Data
Contour lines Whole See deeper shallower metres Move Up Down Stick Take Dive Stay Going Your turn features bank frame off clear murky drained
Invert every usual riverbed Riverbed survey Pick view Fly Drag Tap spot Views Language is are it at in for under over Hide Show all""".split()


def textes_accueil(nav, locale):
    p = Page(nav, locale=locale, vue="")
    vus = set(p.js(RELEVE))
    p.fermer()
    return vus


def touche_la_carte(p):
    """Un toucher sur l'eau : la carte affiche ce que le relevé dit à cet endroit."""
    x, y = p.js("(() => { const M = __map__.MAP; return [(POINT_CARTE[0] - M.cx)*M.s + M.vw/2, (POINT_CARTE[1] - M.cy)*M.s + M.vh/2]; })()".replace("POINT_CARTE", json.dumps(POINT_CARTE)))
    p.pg.mouse.click(x, y)


def textes_carte(nav, locale):
    p = Page(nav, locale=locale, vue="map")
    vus = set(p.js(RELEVE))
    p.pg.click("#mapLines")
    vus.update(p.js(RELEVE))
    touche_la_carte(p)
    vus.update(p.js(RELEVE))
    p.pg.click("#mapIn")
    p.pg.wait_for_timeout(200)
    vus.update(p.js(RELEVE))
    p.fermer()
    return vus


def textes_3d(nav, locale):
    p = Page(nav, locale=locale)
    vus = set(p.js(RELEVE))
    p.pg.click("#bInfo")
    vus.update(p.js(RELEVE))
    p.pg.click("#bCloseInfo")
    for b in ("#bWater", "#bWater", "#bWater", "#bLamp", "#bLamp", "#bInvertX", "#bInvertX", "#bInvert", "#bInvert"):
        p.pg.click(b)
        vus.update(p.js(RELEVE))
    p.pose(p.js("i => __t.wx(i)", BERGE[0]), p.js("j => __t.wz(j)", BERGE[1]), 2.0, 0)
    p.js("__scene__.hud()")
    vus.update(p.js(RELEVE))
    p.pg.click("#bTour")
    for _ in range(120):
        p.avance(1)
        vus.update(p.js(RELEVE))
        if not p.etat()["tour"]:
            break
    p.fermer()
    return vus


def tous_les_textes(nav, locale):
    return {"accueil": sorted(textes_accueil(nav, locale)), "carte": sorted(textes_carte(nav, locale)), "3d": sorted(textes_3d(nav, locale))}


@essai
def langue_de_l_appareil_au_premier_lancement(nav):
    for locale, boutons, titre, code in (("fr-BE", BOUTONS_FR, "Confluence Sambre–Meuse", "fr"), ("en-GB", BOUTONS_EN, "Sambre–Meuse confluence", "en"), ("nl-BE", BOUTONS_EN, "Sambre–Meuse confluence", "en")):
        p = Page(nav, locale=locale)
        vu = (p.js(BOUTONS), p.texte("#hudTitle"), p.js("document.documentElement.lang"))
        p.fermer()
        assert vu == (boutons, titre, code), "appareil en %s : %s" % (locale, vu)


@essai
def accueil_le_bouton_de_langue_change_les_trois_vues(nav):
    p = Page(nav, locale="en-GB", vue="")
    assert p.js("!!document.querySelector('#langs button[data-lang=fr]')"), "pas de bouton de langue sur l'accueil"
    p.pg.click("#langs button[data-lang=fr]")
    accueil = (p.texte("#homeTitle"), p.texte("#goMap .cap b"))
    p.pg.click("#goMap")
    p.attendre("map")
    carte = (p.texte("#mapTitle"), p.texte("#mapFit"), p.texte("#mapTicks"))
    p.pg.click("#mapDive")
    p.attendre("3d")
    boutons = p.js(BOUTONS)
    p.fermer()
    assert accueil == ("Confluence Sambre–Meuse", "Carte"), "accueil : %s" % (accueil,)
    assert carte == ("Sambre – Meuse à Namur : écarts de profondeur", "Carte entière", GRADUATIONS_FR), "carte : %s" % (carte,)
    assert boutons == BOUTONS_FR, "3D : %s" % boutons


@essai
def langue_choisie_retenue_au_rechargement(nav):
    p = Page(nav, locale="en-GB", vue="")
    assert p.js("!!document.querySelector('#langs button[data-lang=fr]')"), "pas de bouton de langue sur l'accueil"
    p.pg.click("#langs button[data-lang=fr]")
    p.ouvrir()
    titre = p.texte("#homeTitle")
    p.fermer()
    assert titre == "Confluence Sambre–Meuse", "après rechargement : %r" % titre


@essai
def langue_changee_dans_la_3d_sans_perdre_la_vue(nav):
    p = Page(nav, locale="en-GB")
    assert p.js("!!document.getElementById('bLang')"), "pas de bouton de langue dans la 3D"
    p.pose(COULOIR["x"], COULOIR["z"], 2.0, COULOIR["yaw"])
    p.pg.click("#bWater")                       # eau trouble
    a = p.etat()
    p.pg.click("#bLang")
    fr = (p.js(BOUTONS), p.texte("#hudBed"))
    b = p.etat()
    p.pg.click("#bLang")
    en = p.js(BOUTONS)
    p.fermer()
    assert fr[0] == [x.replace("Eau : claire", "Eau : trouble") for x in BOUTONS_FR], "en français : %s" % fr[0]
    assert re.fullmatch(r"\d,\d m sous la surface", fr[1]), "profondeur affichée en français : %r" % fr[1]
    assert (a["x"], a["z"], a["eyes"], a["water"]) == (b["x"], b["z"], b["eyes"], b["water"]), "la vue a bougé : %s -> %s" % (a, b)
    assert en == [x.replace("Water: clear", "Water: murky") for x in BOUTONS_EN], "retour en anglais : %s" % en


@essai
def carte_bouton_de_langue_et_nombres(nav):
    p = Page(nav, locale="en-GB", vue="map")
    assert p.js("!!document.getElementById('mapLang')"), "pas de bouton de langue sur la carte"
    touche_la_carte(p)
    en = (p.texte("#mapTicks"), p.texte("#mapRead"))
    p.pg.click("#mapLang")              # à la souris, quitter la carte pour le bouton efface la lecture : on touche de nouveau
    touche_la_carte(p)
    fr = (p.texte("#mapTicks"), p.texte("#mapLines"), p.texte("#mapRead"))
    p.fermer()
    assert en[0] == GRADUATIONS_EN, "graduations en anglais : %r" % en[0]
    assert re.fullmatch(r"[−+]\d\.\d\d m from the usual level · bed \d\.\d m below the surface", en[1]), "lecture en anglais : %r" % en[1]
    assert fr[:2] == (GRADUATIONS_FR, "Lignes de niveau : non"), "en français : %s" % (fr[:2],)
    assert re.fullmatch(r"[−+]\d,\d\d m par rapport au fond habituel · fond à \d,\d m sous la surface", fr[2]), "lecture en français : %r" % fr[2]


@essai
def carte_sans_etiquette_de_profondeur(nav):
    # Demande du 14/12/2026 : plus de note du genre « −1,7 m » posée sur la carte (ni texte, ni trait, ni boîte).
    p = Page(nav, locale="fr-BE", vue="map")
    notes = p.js("[...document.querySelectorAll('#mapOver text, #mapOver line, #mapOver rect')].map(e => e.tagName + ' ' + e.textContent)")
    p.fermer()
    assert notes == [], "%d éléments d'étiquette sur la carte : %s" % (len(notes), notes)


@essai
def francais_aucun_mot_anglais_ne_reste(nav):
    tout = tous_les_textes(nav, "fr-BE")
    restes = []
    for vue, textes in tout.items():
        for t in textes:
            mots = [m for m in ANGLAIS if re.search(r"(?<![A-Za-zÀ-ÿ])" + re.escape(m) + r"(?![A-Za-zÀ-ÿ])", t)]
            if mots:
                restes.append("%s : %r (%s)" % (vue, t[:70], ", ".join(mots)))
    assert not restes, "%d textes avec de l'anglais : %s" % (len(restes), " | ".join(restes[:12]))
    for vue, attendu in (("accueil", "Choisissez une vue."), ("carte", "Lignes de niveau :"), ("3d", "Fond sous vous"), ("3d", "À vous")):
        assert any(attendu in t for t in tout[vue]), "%s : texte français attendu absent : %r" % (vue, attendu)


@essai
def langue_changee_pendant_la_visite_sans_l_arreter(nav):
    p = Page(nav, locale="en-GB")
    p.pg.click("#bTour")
    p.avance(4)
    p.pg.click("#bLang")
    p.avance(1)
    e, bouton, titre = p.etat(), p.texte("#bTour"), p.js("__t.titre()")
    p.fermer()
    assert e["tour"], "la visite s'est arrêtée au changement de langue"
    assert (bouton, titre) == ("Arrêter la visite", "Confluence Sambre–Meuse"), "bouton et titre pendant la visite : %r, %r" % (bouton, titre)


@essai
def carte_deja_ouverte_puis_langue_changee_dans_la_3d(nav):
    p = Page(nav, locale="en-GB", vue="map")
    p.pg.click("#mapDive")
    p.attendre("3d")
    p.pg.click("#bLang")
    p.pg.click("#bMap")
    p.pg.wait_for_timeout(300)
    vu = (p.texte("#mapTicks"), p.texte("#mapTitle"), p.texte("#mapLines"))
    p.fermer()
    assert vu == (GRADUATIONS_FR, "Sambre – Meuse à Namur : écarts de profondeur", "Lignes de niveau : non"), "carte après retour : %s" % (vu,)


@essai
def francais_telephone_couche_le_cadre_ne_recouvre_aucun_reglage(nav):
    # Le français est plus long : sur une berge, le cadre d'infos affiche son texte le plus large.
    p = Page(nav, locale="fr-BE", taille=(844, 390))
    p.pose(p.js("i => __t.wx(i)", BERGE[0]), p.js("j => __t.wz(j)", BERGE[1]), 2.0, 0)
    p.js("__scene__.hud()")
    r = p.js("""(() => { const h = document.getElementById('hud').getBoundingClientRect();
        return [...document.querySelectorAll('#tools button')].filter(b => { const q = b.getBoundingClientRect(); return q.left < h.right && q.right > h.left && q.top < h.bottom && q.bottom > h.top; }).map(b => b.textContent); })()""")
    p.fermer()
    assert r == [], "réglages recouverts par le cadre d'infos : %s" % r


@essai
def francais_telephone_debout_la_ligne_de_credit_tient_dans_l_ecran(nav):
    p = Page(nav, locale="fr-BE", taille=(390, 844))
    r = p.js("(() => { const c = document.getElementById('credit').getBoundingClientRect(); return [c.left, c.right, innerWidth]; })()")
    p.fermer()
    assert r[0] >= 0 and r[1] <= r[2], "la ligne de crédit va de %.0f à %.0f px sur un écran de %d px" % tuple(r)


@essai
def anglais_memes_textes_que_la_version_precedente(nav):
    ref = os.environ.get("REFERENCE_EN")
    if not ref:
        raise Saute("pas de relevé de référence (REFERENCE_EN)")
    avant, apres = json.load(open(ref, encoding="utf-8")), tous_les_textes(nav, "en-GB")
    ecarts = []
    for vue in avant:
        perdus = sorted(set(avant[vue]) - set(apres[vue]) - set(CHANGES_VOULUS))
        nouveaux = sorted(set(apres[vue]) - set(avant[vue]) - set(AJOUTS_VOULUS))
        if perdus or nouveaux:
            ecarts.append("%s : disparus %s ; nouveaux %s" % (vue, perdus[:8], nouveaux[:8]))
    assert not ecarts, " | ".join(ecarts)


# Seuls changements voulus du texte anglais : la ligne de la manette (elle dit maintenant qu'on va plus vite en poussant), le nom du groupe
# de boutons de langue, et la note du relief x3, écrite dès le chargement (elle reste cachée tant que la 3D n'est pas ouverte).
# Depuis le 14/12/2026, les deux étiquettes de profondeur de la carte sont retirées (demande de Clément).
CHANGES_VOULUS = ["move forward, back and sideways", "−1.7 m", "−1.3 m"]
AJOUTS_VOULUS = ["move around; push further to go faster", "Language", "Depths multiplied by 3 to make the relief easier to read",
                 "Hide all", "Show all"]      # boutons « tout cacher » et « tout afficher », ajoutés le 14/12/2026


class Saute(Exception):
    pass


# ================================================================ couches, situations, point GPS (16-17/12/2026)
# Les valeurs attendues viennent des fichiers du site (META.layers et images de couche), lus ici sans passer par la page :
# les essais valent donc pour les données d'essai comme pour les vraies couches. Un essai qui cherche un contre-courant
# est sauté quand les données n'en contiennent aucun.

SITUATIONS = ["etiage", "normal", "crue", "grosse_crue"]
SITS_FR = ["Étiage", "Débit normal", "Crue", "Grosse crue"]
SITS_EN = ["Low water", "Normal flow", "Flood", "Major flood"]
NOMS_FR = {"courant": "Courant", "carnassiers": "Carnassiers", "egouts": "Arrivées d'égouts", "bassins": "Arrivées de bassins d'orage", "reperes": "Mes repères"}
NOMS_EN = {"courant": "Current", "carnassiers": "Predators", "egouts": "Sewer outlets", "bassins": "Storm basin outlets", "reperes": "My waypoints"}
ORDRE = ["courant", "carnassiers", "egouts", "bassins", "reperes"]
ESPECES = "brochet sandre perche silure aspe black-bass truite chevesne anguille pike zander walleye perch catfish wels asp bass trout chub eel".split()
# Mots français qui n'existent pas en anglais : aucun ne doit rester quand la page est en anglais.
FRANCAIS = """Couches Courant Carnassiers tendance Tendance hypothèse Hypothèse Arrivées arrivée égouts bassins orage repères repère Repère Étiage Débit
Crue crue calme moyen tire contre-courant abritée Copier Copié Garder Gardé Supprimer Fermer Appui Plans le la les des du et une dans pour sur avec aucune
données cadre carte niveau fond rivière berge ici""".split()
PLAFONDS = {"c2": 900, "k2": 900, "c3": 1500, "k3": 1500}    # traits et points sur la carte, particules et points dans la 3D


def meta_du_site(html=None):
    html = html or open(os.path.join(SITE, "index.html"), encoding="utf-8").read()
    m = re.search(r"const META = (\{.*?\});\nconst \$ = ", html, re.S)
    return json.loads(m.group(1)), m


def changer_meta(f):
    """Fabrique un `modifier` pour PageModifiee : la page est servie avec un bloc META retouché par f(meta)."""
    def modifier(html):
        meta, m = meta_du_site(html)
        f(meta)
        return html[:m.start(1)] + json.dumps(meta, ensure_ascii=False, separators=(",", ":")) + html[m.end(1):]
    return modifier


class PageModifiee(Page):
    """Comme Page, mais index.html passe d'abord par `modifier(html)` : autre bloc META, ou page amputée d'un bloc de code."""

    def __init__(self, nav, modifier, **k):
        self.modifier = modifier
        super().__init__(nav, **k)

    def ouvrir(self):
        if not getattr(self, "pose_faite", False):
            self.pose_faite = True          # une route posée plus tard passe avant celle de Page

            def servir_modifie(route, request):
                html = open(os.path.join(SITE, "index.html"), encoding="utf-8").read()
                route.fulfill(status=200, body=self.modifier(html).encode("utf-8"), headers={"content-type": "text/html; charset=utf-8", "cache-control": "no-store"})
            self.pg.route(re.compile(r"^http://page\.test/index\.html"), servir_modifie)
        super().ouvrir()


def exige(p):
    assert p.js("!!window.__lay__"), "la page n'a pas de couches (window.__lay__ absent)"


def couche(nom):
    """Une image de couche du site, en tableau (4 panneaux empilés : une situation par panneau)."""
    import numpy as np
    from PIL import Image
    return np.array(Image.open(os.path.join(SITE, nom)).convert("RGB")).astype(int)


def panneau_de(vue):
    return ("#mapLay", "#mapPanel", "#mapKey") if vue == "map" else ("#bLay", "#divePanel", "#diveKey")


def allume(p, vue, *ids, ferme=True):
    """Ouvre le panneau de la vue par un vrai clic, bascule les interrupteurs demandés, referme, attend les images de couche."""
    bouton, panneau, _ = panneau_de(vue)
    if not p.pg.is_visible(panneau):
        p.pg.click(bouton)
    for i in ids:
        p.pg.click("%s [role=switch][data-layer=%s]" % (panneau, i))
    if ferme:
        p.pg.click(panneau + " .shut")
    p.pg.wait_for_function("__lay__.pret()", timeout=60000)
    if vue != "map":
        p.avance(0.05)


def situation(p, vue, sit):
    bouton, panneau, _ = panneau_de(vue)
    if not p.pg.is_visible(panneau):
        p.pg.click(bouton)
    p.pg.click("%s [role=radio][data-sit=%s]" % (panneau, sit))
    p.pg.click(panneau + " .shut")
    p.pg.wait_for_function("__lay__.pret()", timeout=60000)


def interrupteurs(p, panneau):
    return p.js("s => [...document.querySelectorAll(s + ' [role=switch]')].map(b => [b.dataset.layer, b.querySelector('b').textContent.trim(), b.getAttribute('aria-checked')])", panneau)


def page_calme(nav, **k):
    """Une page ouverte sur un appareil qui demande moins d'animations (prefers-reduced-motion)."""
    p = Page(nav, **k)
    p.pg.emulate_media(reduced_motion="reduce")
    p.ouvrir()
    return p


def appui_long(p, x, y, tenu=900, glisse=0):
    """Pose la souris en (x, y), la tient `tenu` millisecondes (après un glissé éventuel de `glisse` pixels), la lâche."""
    p.pg.mouse.move(x, y)
    p.pg.mouse.down()
    if glisse:
        p.pg.mouse.move(x + glisse, y, steps=3)
    p.pg.wait_for_timeout(tenu)
    p.pg.mouse.up()


def fiche_ouverte(p):
    return p.js("(() => { const g = document.getElementById('gps'); return !!g && !g.hidden; })()")


def distance_m(lat1, lon1, lat2, lon2):
    import pyproj
    return pyproj.Geod(ellps="WGS84").inv(lon1, lat1, lon2, lat2)[2]


def lambert_vers_gps(e, n):
    from pyproj import Transformer
    lon, lat = Transformer.from_crs(31370, 4326, always_xy=True).transform(e, n)
    return lat, lon


def zone_franche(img, canal, valeur, marge=1):
    """Un pixel (I, J) dont tout le voisinage (2 x marge + 1) vaut `valeur` dans le canal donné ; None s'il n'y en a pas."""
    import numpy as np
    from scipy import ndimage
    m = ndimage.minimum_filter((img[..., canal] == valeur).astype(int), 2*marge + 1) > 0
    jj, ii = np.nonzero(m)
    if not len(jj):
        return None
    k = len(jj)//2
    return int(ii[k]), int(jj[k])


# ---------------------------------------------------------------- site et fusion des couches

@essai
def site_les_couches_sont_dans_la_page_au_format_du_contrat(nav):
    import numpy as np
    from PIL import Image
    m, _ = meta_du_site()
    assert "layers" in m, "META.layers absent : la page n'a aucune couche"
    L = m["layers"]
    w2, h2 = math.ceil(m["w"]/4), math.ceil(m["h"]/4)
    assert (L["w2"], L["h2"]) == (w2, h2) and L["situations"] == SITUATIONS, "grille ou situations : %s" % {k: L.get(k) for k in ("w2", "h2", "situations")}
    for cle, images in (("courant", ("png", "zones")), ("carnassiers", ("png",))):
        assert cle in L, "couche absente de META.layers : " + cle
        for k in images:
            im = Image.open(os.path.join(SITE, L[cle][k]))
            assert im.mode == "RGB" and im.size == (w2, 4*h2), "%s : %s %s, attendu RGB %s" % (L[cle][k], im.mode, im.size, (w2, 4*h2))
    c, k = L["courant"], L["carnassiers"]
    assert c["niveau"] in ("A", "B") and c["methode"]["fr"] and c["methode"]["en"] and [s["id"] for s in c["situations"]] == SITUATIONS
    assert k["regles"] and all(r["titre"]["fr"] and r["titre"]["en"] and r["source"] for r in k["regles"]) and k["trous"]["fr"] and k["trous"]["en"]
    vus = set(int(v) for v in np.unique(np.array(Image.open(os.path.join(SITE, k["png"])))[..., 1])) - {0}
    assert vus <= {r["id"] for r in k["regles"]}, "zones sans règle dans carnassiers.json : %s" % sorted(vus - {r["id"] for r in k["regles"]})
    for cle in ("egouts", "bassins"):
        assert cle in L and "publiable" in L[cle], "arrivées absentes de META.layers : " + cle
        assert L[cle]["publiable"] == "oui" or L[cle]["points"] == [], "%s : %d points envoyés alors que publiable = %r" % (cle, len(L[cle]["points"]), L[cle]["publiable"])


@essai
def fusion_donnee_non_publiable_aucun_point_envoye(nav):
    import tempfile
    d = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if d not in sys.path:
        sys.path.insert(0, d)
    import scene_spot
    assert hasattr(scene_spot, "fusionner_arrivees"), "scene_spot.py ne sait pas fusionner les arrivées (option --couches)"
    pt = {"i": 100.0, "j": 200.0, "x": 185451.5, "y": 128059.0, "type": "deversoir", "nom": "essai"}
    with tempfile.TemporaryDirectory() as t:
        json.dump({"egouts": {"existe": True, "publiable": "incertain", "licence": "?", "source": "s", "date": "2026-12-16", "points": [pt, pt]},
                   "bassins": {"existe": True, "publiable": "oui", "licence": "CC BY 4.0", "source": "s", "date": "2026-12-16", "points": [pt]}},
                  open(os.path.join(t, "arrivees.json"), "w"))
        L = scene_spot.fusionner_couches([t], t, 1040, 880)
    assert L["egouts"]["points"] == [] and L["egouts"]["retenus"] == 2, "donnée non publiable : %s" % L["egouts"]
    assert L["bassins"]["points"] == [{"i": 100.0, "j": 200.0, "type": "deversoir", "nom": "essai"}] and L["bassins"]["retenus"] == 0, "donnée publiable : %s" % L["bassins"]
    assert "courant" not in L and "carnassiers" not in L, "couches sans fichier : %s" % sorted(L)


# ---------------------------------------------------------------- panneau « Couches » et situations

@essai
def couches_tout_eteint_au_premier_lancement(nav):
    p = Page(nav, locale="fr-BE", vue="map")
    exige(p)
    carte = (p.texte("#mapLay"), p.pg.is_visible("#mapPanel"), interrupteurs(p, "#mapPanel"), p.js("__lay__.etat()"), p.js("__lay__.encre()"), p.pg.is_visible("#mapKey"))
    p.pg.click("#mapDive")
    p.attendre("3d")
    trois = (p.texte("#bLay"), p.pg.is_visible("#divePanel"), interrupteurs(p, "#divePanel"), p.js("__lay__.etat()"), p.js("__lay__.objets3d()"), p.pg.is_visible("#diveKey"))
    erreurs = p.erreurs
    p.fermer()
    for nom, v in (("carte", carte), ("3D", trois)):
        assert v[0] == "Couches" and not v[1], "%s : bouton %r, panneau ouvert = %s" % (nom, v[0], v[1])
        assert len(v[2]) >= 3 and all(e[2] == "false" for e in v[2]), "%s : interrupteurs %s" % (nom, v[2])
        assert not any(v[3]["on"].values()) and not v[3]["anim2d"] and not v[3]["anim3d"] and not v[5], "%s : état %s, légende visible = %s" % (nom, v[3], v[5])
    assert carte[4] == 0 and trois[4] == [], "dessiné sans couche allumée : %s pixels sur la carte, objets 3D %s" % (carte[4], trois[4])
    assert erreurs == [], erreurs


@essai
def couches_meme_liste_et_meme_etat_sur_la_carte_et_dans_la_3d(nav):
    L = meta_du_site()[0].get("layers", {})
    attendus = [i for i in ORDRE if i == "reperes" or i in L]
    vus = {}
    for locale, noms in (("fr-BE", NOMS_FR), ("en-GB", NOMS_EN)):
        p = Page(nav, locale=locale, vue="map")
        exige(p)
        allume(p, "map", "courant")
        carte = interrupteurs(p, "#mapPanel")
        p.pg.click("#mapDive")
        p.attendre("3d")
        vus[locale] = (carte, interrupteurs(p, "#divePanel"), [[i, noms[i], "true" if i == "courant" else "false"] for i in attendus], p.erreurs)
        p.fermer()
    for locale, (carte, trois, attendu, erreurs) in vus.items():
        assert carte == attendu, "%s, carte : %s, attendu %s" % (locale, carte, attendu)
        assert trois == attendu, "%s, 3D : %s, attendu %s" % (locale, trois, attendu)
        assert erreurs == [], erreurs


@essai
def couches_absente_de_meta_pas_de_bouton(nav):
    def sans_carnassiers(meta):
        meta["layers"].pop("carnassiers")
    p = PageModifiee(nav, changer_meta(sans_carnassiers), locale="fr-BE")
    exige(p)
    une = ([e[0] for e in interrupteurs(p, "#divePanel")], p.erreurs)
    p.fermer()
    p = PageModifiee(nav, changer_meta(lambda meta: meta.pop("layers")), locale="fr-BE", vue="map")
    exige(p)
    aucune = ([e[0] for e in interrupteurs(p, "#mapPanel")], p.js("document.querySelectorAll('#mapPanel [role=radio]').length"), p.pg.is_visible("#mapLay"), p.erreurs)
    p.fermer()
    assert une[0] == [i for i in ORDRE if i != "carnassiers"] and une[1] == [], "sans la couche Carnassiers dans META : %s" % (une,)
    assert aucune[:3] == (["reperes"], 0, True) and aucune[3] == [], "sans META.layers : %s" % (aucune,)


@essai
def situation_quatre_choix_et_change_courant_et_carnassiers(nav):
    L = meta_du_site()[0]["layers"]
    h2 = L["h2"]
    cour, carn = couche(L["courant"]["png"]), couche(L["carnassiers"]["png"])
    attendu = [{"courant": int(cour[k*h2:(k+1)*h2, :, 2].sum()), "carnassiers": int(carn[k*h2:(k+1)*h2, :, 0].sum())} for k in range(4)]
    p = Page(nav, locale="fr-BE", vue="map")
    exige(p)
    allume(p, "map", "courant", "carnassiers", ferme=False)
    choix = p.js("[...document.querySelectorAll('#mapPanel [role=radio]')].map(b => [b.dataset.sit, b.textContent.trim(), b.getAttribute('aria-checked')])")
    vus = {"normal": p.js("__lay__.signature()")}
    for s in ("crue", "etiage", "grosse_crue"):
        situation(p, "map", s)
        vus[s] = p.js("__lay__.signature()")
    p.pg.click("#mapDive")
    p.attendre("3d")
    trois = (p.js("[...document.querySelectorAll('#divePanel [role=radio]')].filter(b => b.getAttribute('aria-checked') === 'true').map(b => b.dataset.sit)"), p.js("__lay__.etat().sit"))
    p.pg.click("#bLang")
    anglais = p.js("[...document.querySelectorAll('#divePanel [role=radio]')].map(b => b.textContent.trim())")
    erreurs = p.erreurs
    p.fermer()
    assert choix == [[s, SITS_FR[k], "true" if s == "normal" else "false"] for k, s in enumerate(SITUATIONS)], "choix du sélecteur : %s" % choix
    for k, s in enumerate(SITUATIONS):
        assert vus[s] == attendu[k], "situation %s : la page lit %s, les images donnent %s" % (s, vus[s], attendu[k])
    assert len({json.dumps(v) for v in vus.values()}) == 4, "deux situations donnent les mêmes couches : %s" % vus
    assert trois == (["grosse_crue"], "grosse_crue") and anglais == SITS_EN, "dans la 3D : %s ; en anglais : %s" % (trois, anglais)
    assert erreurs == [], erreurs


@essai
def situation_selecteur_retirable_sans_rien_casser(nav):
    # Clément retirera peut-être le sélecteur : son code tient entre deux balises. Sans lui, les couches restent sur le débit normal.
    L = meta_du_site()[0]["layers"]
    h2 = L["h2"]
    retires = []

    def sans_selecteur(html):
        neuf, n = re.subn(r"/\* >>> SITUATION SELECTOR.*?/\* <<< SITUATION SELECTOR \*/", "", html, flags=re.S)
        retires.append(n)
        return neuf
    p = PageModifiee(nav, sans_selecteur, locale="fr-BE", vue="map")
    assert retires and retires[0] == 1, "le code du sélecteur n'est pas isolé entre ses deux balises (%s bloc trouvé)" % (retires[0] if retires else 0)
    exige(p)
    allume(p, "map", "courant", "carnassiers")
    vu = (p.js("document.querySelectorAll('[role=radio]').length"), p.js("__lay__.etat().sit"), p.js("__lay__.signature()"), p.js("__lay__.etat().n2"), p.erreurs)
    p.fermer()
    assert vu[0] == 0 and vu[1] == "normal", "sans le bloc : %d boutons de situation, situation %r" % (vu[0], vu[1])
    assert vu[2] == {"courant": int(couche(L["courant"]["png"])[h2:2*h2, :, 2].sum()), "carnassiers": int(couche(L["carnassiers"]["png"])[h2:2*h2, :, 0].sum())}, "couches lues : %s" % vu[2]
    assert vu[3]["courant"] > 0 and vu[3]["carnassiers"] > 0 and vu[4] == [], "sans le bloc : dessin %s, erreurs %s" % (vu[3], vu[4])


@essai
def trois_points_cache_aussi_le_panneau_et_les_legendes(nav):
    p = Page(nav, locale="fr-BE", taille=(1200, 750))
    exige(p)
    allume(p, "3d", "courant", "carnassiers", ferme=False)
    avant = [s for s in ("#divePanel", "#diveKey", "#bLay") if not p.pg.is_visible(s)]
    p.js("document.getElementById('bHide').click()")
    cache = [s for s in ("#divePanel", "#diveKey", "#bLay", "#diveRead") if p.pg.is_visible(s)]
    garde = [s for s in GARDE_3D if not p.pg.is_visible(s)]
    couches = (p.js("__lay__.etat().on"), p.js("__lay__.objets3d()"))
    p.js("document.getElementById('bHide').click()")
    revenu = [s for s in ("#divePanel", "#diveKey", "#bLay") if not p.pg.is_visible(s)]
    p.pg.click("#divePanel .shut")
    p.pg.click("#bMap")
    p.attendre("map")
    p.pg.click("#mapLay")
    carte_avant = [s for s in ("#mapPanel", "#mapKey") if not p.pg.is_visible(s)]
    p.js("document.getElementById('mapHide').click()")
    p.pg.wait_for_timeout(200)
    carte_cache = [s for s in ("#mapPanel", "#mapKey", "#mapLay") if p.pg.is_visible(s)]
    encre = p.js("__lay__.encre()")
    erreurs = p.erreurs
    p.fermer()
    assert avant == [] and carte_avant == [], "avant « … », manquent : %s (3D), %s (carte)" % (avant, carte_avant)
    assert cache == [] and garde == [], "3D après « … » : encore à l'écran %s, disparus %s" % (cache, garde)
    assert couches[0]["courant"] and couches[0]["carnassiers"] and "courant" in couches[1], "les couches elles-mêmes doivent rester dessinées : %s" % (couches,)
    assert revenu == [], "après un second appui, manquent : %s" % revenu
    assert carte_cache == [] and encre > 0, "carte après « … » : encore à l'écran %s, couches dessinées sur %d pixels" % (carte_cache, encre)
    assert erreurs == [], erreurs


CROISE = """(a, b) => { const q = s => [...document.querySelectorAll(s)].filter(e => e.offsetParent !== null || getComputedStyle(e).position === 'fixed').map(e => [s, e.getBoundingClientRect()]);
    const out = []; for(const [sa, ra] of q(a)) for(const [sb, rb] of q(b)) if(ra.width && rb.width && ra.left < rb.right - 0.5 && ra.right > rb.left + 0.5 && ra.top < rb.bottom - 0.5 && ra.bottom > rb.top + 0.5) out.push(sa + ' sur ' + sb); return out; }"""
DANS_L_ECRAN = "s => { const r = document.querySelector(s).getBoundingClientRect(); return r.left >= -0.5 && r.top >= -0.5 && r.right <= innerWidth + 0.5 && r.bottom <= innerHeight + 0.5; }"


@essai
def couches_telephones_aucun_bouton_recouvert(nav):
    # Panneau fermé, puis toutes les couches allumées (légendes affichées) : aucun bouton recouvert, aucune légende sur une commande.
    rate = []
    for taille in ((320, 568), (390, 844), (844, 390)):
        for locale in ("fr-BE", "en-GB"):
            p = Page(nav, locale=locale, taille=taille)
            exige(p)
            nom = "%d x %d %s" % (taille[0], taille[1], locale[:2])
            for etape in ("fermé", "couches allumées"):
                if etape == "couches allumées":
                    p.js("['courant', 'carnassiers', 'egouts', 'bassins'].forEach(i => __lay__.set(i, true))")
                    p.pg.wait_for_function("__lay__.pret()", timeout=60000)
                    p.avance(0.05)
                caches = p.js(A_PORTEE, "#bLay, #lift button, #hud nav button")
                dessus = p.js("(c => { const f = %s; return f('#bLay', '#stick, #lift, #tools, #mini, #hud').concat(f('#diveKey', '#stick, #lift, #bLay, #tools, #mini, #hud nav')); })()" % CROISE)
                dehors = [s for s in ("#bLay",) + (("#diveKey",) if etape != "fermé" else ()) if not p.js(DANS_L_ECRAN, s)]
                if caches or dessus or dehors:
                    rate.append("%s, 3D, %s : recouverts %s, croisements %s, hors écran %s" % (nom, etape, caches, dessus, dehors))
            p.pg.click("#bMap")
            p.attendre("map")
            p.js("document.fonts.ready.then(() => window.dispatchEvent(new Event('resize')))")
            p.pg.wait_for_timeout(250)
            caches = p.js(A_PORTEE, "#mapTools button, #mapHead button, #mapHide")
            dessus = p.js("(c => { const f = %s; return f('#mapKey', '#mapTools, #mapHide, #mapScale, #mapLegend, #mapHead .back'); })()" % CROISE)
            dehors = [s for s in ("#mapLay", "#mapKey") if not p.js(DANS_L_ECRAN, s)]
            if caches or dessus or dehors:
                rate.append("%s, carte : recouverts %s, croisements %s, hors écran %s" % (nom, caches, dessus, dehors))
            if p.erreurs:
                rate.append("%s : %s" % (nom, p.erreurs[:2]))
            p.fermer()
    assert not rate, " ; ".join(rate)


@essai
def couches_petit_telephone_panneau_en_bas_utilisable_au_pouce(nav):
    # 320 x 568 : le panneau tient en bas de l'écran ; chaque commande mesure au moins 40 px de haut, son texte tient dedans, rien n'est recouvert.
    rate = []
    for locale in ("fr-BE", "en-GB"):
        p = Page(nav, locale=locale, taille=(320, 568))
        exige(p)
        for vue in ("3d", "map"):
            bouton, panneau, _ = panneau_de(vue)
            if vue == "map":
                p.pg.click("#bMap")
                p.attendre("map")
            p.pg.click(bouton)
            for i in ("courant", "egouts"):
                p.pg.click("%s [role=switch][data-layer=%s]" % (panneau, i))
            p.pg.wait_for_function("__lay__.pret()", timeout=60000)
            r = p.js("""s => { const P = document.querySelector(s), r = P.getBoundingClientRect();
                return {haut: r.top, bas: r.bottom, gauche: r.left, droite: r.right, H: innerHeight, W: innerWidth, defile: P.scrollHeight - P.clientHeight,
                  petits: [...P.querySelectorAll('button')].filter(b => { const q = b.getBoundingClientRect(); return q.height < 40 || q.width < 40; }).map(b => b.textContent.trim().slice(0, 18) || b.className),
                  debordent: [...P.querySelectorAll('button')].filter(b => b.scrollWidth > b.clientWidth + 1 || b.scrollHeight > b.clientHeight + 1).map(b => b.textContent.trim().slice(0, 18))}; }""", panneau)
            caches = p.js(A_PORTEE, panneau + " button")
            ok = r["bas"] >= r["H"] - 16 and r["bas"] <= r["H"] + 0.5 and r["gauche"] >= 0 and r["droite"] <= r["W"] + 0.5 and r["haut"] >= 0 and r["defile"] <= 1
            if not ok or r["petits"] or r["debordent"] or caches:
                rate.append("%s %s : panneau de %.0f à %.0f px sur %d (défilement %d px), trop petits %s, texte qui déborde %s, recouverts %s" % (locale[:2], vue, r["haut"], r["bas"], r["H"], r["defile"], r["petits"], r["debordent"], caches))
            p.pg.click(panneau + " .shut")
            for i in ("courant", "egouts"):
                p.js("i => __lay__.set(i, false)", i)
        if p.erreurs:
            rate.append("%s : %s" % (locale, p.erreurs[:2]))
        p.fermer()
    assert not rate, " ; ".join(rate)


# ---------------------------------------------------------------- couche Courant

def mots_du_courant(langue):
    c = meta_du_site()[0]["layers"]["courant"]
    classes = (c.get("classes") or {}).get(langue) or (["calme", "moyen", "ça tire"] if langue == "fr" else ["calm", "medium", "strong pull"])
    return classes, "tendance" if langue == "fr" else "trend"


@essai
def courant_tendance_legende_trois_classes_sans_chiffre(nav):
    vus = {}
    for locale in ("fr-BE", "en-GB"):
        p = Page(nav, locale=locale, vue="map")
        exige(p)
        allume(p, "map", "courant")
        carte = (p.pg.is_visible("#mapKey [data-key=courant]"), p.texte("#mapKey [data-key=courant]"), p.texte("#mapPanel [role=switch][data-layer=courant]"))
        p.pg.click("#mapDive")
        p.attendre("3d")
        vus[locale[:2]] = carte + (p.pg.is_visible("#diveKey [data-key=courant]"), p.texte("#diveKey [data-key=courant]"), p.erreurs)
        p.fermer()
    for langue, v in vus.items():
        classes, mot = mots_du_courant(langue)
        for nom, visible, texte in (("carte", v[0], v[1]), ("3D", v[3], v[4])):
            assert visible and mot in texte.lower(), "%s, %s : légende visible = %s, texte %r (mot attendu : %s)" % (langue, nom, visible, texte, mot)
            assert all(c in texte for c in classes) and not re.search(r"\d", texte), "%s, %s : trois classes sans chiffre attendues dans %r" % (langue, nom, texte)
        assert mot in v[2].lower() and not re.search(r"\d", v[2]), "%s : l'interrupteur dit %r" % (langue, v[2])
        assert v[5] == [], v[5]


@essai
def courant_carte_les_traits_suivent_le_courant_et_la_classe(nav):
    import numpy as np
    L = meta_du_site()[0]["layers"]
    h2 = L["h2"]
    cour, zon = couche(L["courant"]["png"])[h2:2*h2], couche(L["courant"]["zones"])[h2:2*h2]      # situation « débit normal »
    p = Page(nav, locale="fr-BE", vue="map")
    exige(p)
    allume(p, "map", "courant")
    for _ in range(4):
        p.js("__lay__.pas2d(0.25)")
    a = p.js("__lay__.traits2d()")
    p.js("__lay__.pas2d(0.1)")
    b = p.js("__lay__.traits2d()")
    erreurs = p.erreurs
    p.fermer()
    assert len(a) >= 40, "%d traits seulement" % len(a)
    bons, hors, parclasse, avance = 0, 0, {1: [], 2: [], 3: []}, []
    for t, t2 in zip(a, b):
        u, v, du, dv, cls, typ, long_px, alpha = t
        I, J = int(u), int(v)
        if not (0 <= I < L["w2"] and 0 <= J < h2) or cour[J, I, 2] == 0:
            hors += 1
            continue
        ux, uz = (cour[J, I, 0] - 128)/127, (cour[J, I, 1] - 128)/127
        bons += (du*ux + dv*uz) > 0.8
        parclasse[zon[J, I, 0]//85].append((long_px, alpha))
        if abs(t2[0] - u) + abs(t2[1] - v) < 2:                          # pas de renaissance entre les deux relevés
            avance.append((t2[0] - u)*ux + (t2[1] - v)*uz)
    assert hors <= 0.03*len(a), "%d traits sur %d hors de l'eau" % (hors, len(a))
    assert bons >= 0.9*(len(a) - hors), "%d traits sur %d suivent le courant de l'image" % (bons, len(a) - hors)
    assert avance and np.mean(np.array(avance) > 0) > 0.95, "les traits n'avancent pas dans le sens du courant (%d mesurés)" % len(avance)
    moy = {c: tuple(np.mean(np.array(v), axis=0)) for c, v in parclasse.items() if len(v) >= 5}
    assert len(moy) >= 2, "une seule classe représentée : %s" % {c: len(v) for c, v in parclasse.items()}
    cs = sorted(moy)
    assert all(moy[x][0] < moy[y][0] and moy[x][1] < moy[y][1] for x, y in zip(cs[:-1], cs[1:])), "longueur et opacité doivent croître avec la classe : %s" % moy
    assert erreurs == [], erreurs


@essai
def courant_contre_courants_et_zones_abritees_teintes(nav):
    L = meta_du_site()[0]["layers"]
    h2 = L["h2"]
    zon = couche(L["courant"]["zones"])
    cibles = {}
    for nom, valeur in (("retour", 128), ("abri", 255), ("principal", 0)):
        for k, s in enumerate(SITUATIONS):
            pan = zon[k*h2:(k+1)*h2].copy()
            if valeur == 0:
                pan[..., 1] = (pan[..., 1] == 0) & (pan[..., 0] > 0)
            z = zone_franche(pan, 1, 1 if valeur == 0 else valeur, 2 if valeur == 0 else 1)
            if z and nom not in cibles:
                cibles[nom] = (s, z)
    if "retour" not in cibles and "abri" not in cibles:
        raise Saute("ni contre-courant ni zone abritée dans ces données")
    p = Page(nav, locale="fr-BE", vue="map")
    exige(p)
    allume(p, "map", "courant")
    couleurs, vus = p.js("__lay__.couleurs()"), {}
    for nom, (s, (I, J)) in cibles.items():
        situation(p, "map", s)
        x, y = p.js("a => __lay__.ecran(4*a[0] + 1.5, 4*a[1] + 1.5)", [I, J])
        vus[nom] = (p.js("a => __lay__.teinte(a[0], a[1])", [I, J]), p.js("a => __lay__.pixel(a[0], a[1])", [x, y]), p.texte("#mapKey [data-key=courant]"))
    erreurs = p.erreurs
    p.fermer()
    mots = (meta_du_site()[0]["layers"]["courant"].get("types") or {}).get("fr") or {"retour": "contre-courant", "abri": "zone abritée"}
    for nom in ("retour", "abri"):
        if nom in vus:
            t, px, legende = vus[nom]
            assert t[3] >= 40 and max(abs(t[c] - couleurs[nom][c]) for c in range(3)) <= 2, "%s : teinte %s, couleur attendue %s" % (nom, t, couleurs[nom])
            assert px[3] > 0 and mots[nom] in legende, "%s : pixel de la carte %s, légende %r" % (nom, px, legende)
    assert vus["principal"][0][3] == 0, "le courant principal ne doit pas être teinté : %s" % (vus["principal"][0],)
    assert couleurs["retour"] != couleurs["abri"] and erreurs == [], "couleurs %s, erreurs %s" % (couleurs, erreurs)
    if "retour" not in vus:
        raise Saute("zones abritées vérifiées ; aucun contre-courant dans ces données")


@essai
def particules_plafonnees_et_arretees_couche_eteinte(nav):
    p = Page(nav, locale="fr-BE", taille=(1440, 900), vue="map")
    exige(p)
    allume(p, "map", "courant", "carnassiers")
    p.js("__lay__.pas2d(0.2)")
    a = p.js("__lay__.etat()")
    allume(p, "map", "courant", "carnassiers")                      # second appui : éteint
    b, encre = p.js("__lay__.etat()"), p.js("__lay__.encre()")
    p.pg.click("#mapDive")
    p.attendre("3d")
    allume(p, "3d", "courant", "carnassiers")
    p.avance(0.5)
    c, objets = p.js("__lay__.etat()"), p.js("__lay__.objets3d()")
    allume(p, "3d", "courant", "carnassiers")
    p.avance(0.2)
    d, objets_apres = p.js("__lay__.etat()"), p.js("__lay__.objets3d()")
    erreurs = p.erreurs
    p.fermer()
    assert a["plafond"] == PLAFONDS, "plafonds : %s" % a["plafond"]
    assert a["anim2d"] and 0 < a["n2"]["courant"] <= PLAFONDS["c2"] and 0 < a["n2"]["carnassiers"] <= PLAFONDS["k2"], "carte, couches allumées : %s" % a
    assert not b["anim2d"] and b["n2"] == {"courant": 0, "carnassiers": 0} and encre == 0, "carte, couches éteintes : %s, %d pixels encore dessinés" % (b, encre)
    assert c["anim3d"] and 0 < c["n3"]["courant"] <= PLAFONDS["c3"] and 0 < c["n3"]["carnassiers"] <= PLAFONDS["k3"] and "courant" in objets and "carnassiers" in objets, "3D, couches allumées : %s %s" % (c, objets)
    assert not d["anim3d"] and d["n3"] == {"courant": 0, "carnassiers": 0} and objets_apres == [], "3D, couches éteintes : %s %s" % (d, objets_apres)
    assert erreurs == [], erreurs


@essai
def version_fixe_si_l_appareil_demande_moins_d_animations(nav):
    p = page_calme(nav, locale="fr-BE", vue="map")
    exige(p)
    allume(p, "map", "courant", "carnassiers")
    e, a, pa, encre = p.js("__lay__.etat()"), p.js("__lay__.traits2d()"), p.js("__lay__.points2d()"), p.js("__lay__.encre()")
    p.js("__lay__.pas2d(1.5)")
    b, pb = p.js("__lay__.traits2d()"), p.js("__lay__.points2d()")
    p.pg.click("#mapDive")
    p.attendre("3d")
    c = p.js("[__lay__.traits3d(), __lay__.points3d()]")
    p.avance(1.5)
    d, e3 = p.js("[__lay__.traits3d(), __lay__.points3d()]"), p.js("__lay__.etat()")
    erreurs = p.erreurs
    p.fermer()
    assert e["reduit"] and not e["anim2d"] and not e3["anim3d"], "animation en marche alors que l'appareil demande moins d'animations : %s" % e
    assert len(a) >= 40 and len(pa) >= 20 and encre > 0, "version fixe : %d traits, %d points, %d pixels dessinés" % (len(a), len(pa), encre)
    assert a == b and pa == pb, "la carte bouge encore"
    assert len(c[0]) > 0 and len(c[1]) > 0 and c == d, "la 3D bouge encore (%d traits, %d points)" % (len(c[0]), len(c[1]))
    assert all(abs(t[2] - pa[0][2]) < 1e-9 for t in pa), "points fixes : opacité constante attendue"
    assert erreurs == [], erreurs


@essai
def courant_3d_particules_pres_du_fond(nav):
    p = Page(nav, locale="fr-BE")
    exige(p)
    p.pose(COULOIR["x"], COULOIR["z"], 2.0, COULOIR["yaw"])
    allume(p, "3d", "courant")
    p.avance(1)
    bas = p.js("__lay__.traits3d().map(t => { const g = __scene__.height(t[0], t[1 + 1]); return [t[1] - (g < 0 ? g*__scene__.S.exag : g), g, t[3]]; })")
    p.js("__scene__.goTo(__scene__.PLACES.top(), 0)")
    p.avance(1)
    haut = p.js("__lay__.traits3d().length")
    etat, erreurs = p.js("__lay__.etat()"), p.erreurs
    p.fermer()
    assert len(bas) >= 20, "%d particules près de la caméra, au fond" % len(bas)
    loin = [round(b[0], 2) for b in bas if not 0.05 <= b[0] <= 1.5]
    assert not loin and all(b[1] < 0 for b in bas), "particules loin du fond ou hors de l'eau : %s" % loin[:8]
    assert len({b[2] for b in bas}) >= 1 and 0 < haut <= PLAFONDS["c3"] and etat["anim3d"], "vue d'ensemble : %d particules, état %s" % (haut, etat)
    assert erreurs == [], erreurs


@essai
def courant_methode_et_niveau_dans_l_info(nav):
    c = meta_du_site()[0]["layers"]["courant"]
    vus = {}
    for locale in ("fr-BE", "en-GB"):
        p = Page(nav, locale=locale)
        exige(p)
        p.pg.click("#bInfo")
        info = p.texte("#info")
        p.pg.click("#bCloseInfo")
        allume(p, "3d", "courant", ferme=False)
        vus[locale[:2]] = (info, p.texte("#divePanel .notes"), p.erreurs)
        p.fermer()
    for langue, (info, notes, erreurs) in vus.items():
        propre = lambda t: re.sub(r"\s+", " ", t).strip()
        for cle in ("methode", "pour_aller_plus_loin"):
            assert propre(c[cle][langue]) in info, "%s : %s absent de l'info" % (langue, cle)
        assert propre(c["niveau_eau"]["note"][langue]) in info, "%s : note du niveau d'eau absente de l'info" % langue
        niveau = (c.get("niveau_dit") or {}).get(langue) or ("Niveau de calcul : %s" if langue == "fr" else "Computation level: %s") % c["niveau"]
        assert propre(niveau) in info, "%s : le niveau du calcul (%s) n'est pas dit dans l'info" % (langue, c["niveau"])
        for s in c["situations"]:
            for riviere in ("sambre", "meuse"):
                seuil = s[riviere].get("seuil_en" if langue == "en" else "seuil") or s[riviere]["seuil"]
                assert propre(seuil) in info, "%s : seuil %r (%s, %s) absent de l'info" % (langue, seuil, s["id"], riviere)
        court = (c.get("info") or c["methode"])[langue]
        assert propre(court) in notes, "%s : la ligne de méthode manque dans le panneau (%r)" % (langue, notes)
        assert erreurs == [], erreurs


# ---------------------------------------------------------------- couche Carnassiers

def cible_carnassiers(carn, h2, k, marge=2):
    """Dans le panneau de la situation k : le pixel le plus dense dont tout le voisinage porte la même règle. Renvoie (I, J, règle) ou None."""
    import numpy as np
    from scipy import ndimage
    pan = carn[k*h2:(k+1)*h2]
    uni = (ndimage.maximum_filter(pan[..., 1], 2*marge + 1) == ndimage.minimum_filter(pan[..., 1], 2*marge + 1)) & (pan[..., 0] > 0)
    if not uni.any():
        return None
    j, i = np.unravel_index(np.argmax(np.where(uni, pan[..., 0], -1)), uni.shape)
    return int(i), int(j), int(pan[j, i, 1])


@essai
def carnassiers_hypothese_sans_chiffre_ni_espece(nav):
    vus = {}
    for locale in ("fr-BE", "en-GB"):
        p = Page(nav, locale=locale, vue="map")
        exige(p)
        allume(p, "map", "carnassiers", ferme=False)
        carte = (p.pg.is_visible("#mapKey [data-key=carnassiers]"), p.texte("#mapKey [data-key=carnassiers]"), p.texte("#mapPanel [role=switch][data-layer=carnassiers]"), p.texte("#mapPanel .notes [data-note=carnassiers]"))
        p.pg.click("#mapPanel .shut")
        p.pg.click("#mapDive")
        p.attendre("3d")
        vus[locale[:2]] = carte + (p.pg.is_visible("#diveKey [data-key=carnassiers]"), p.texte("#diveKey [data-key=carnassiers]"), p.erreurs)
        p.fermer()
    for langue, v in vus.items():
        mot = "hypothèse" if langue == "fr" else "hypothesis"
        assert v[0] and v[4], "%s : légende visible sur la carte = %s, dans la 3D = %s" % (langue, v[0], v[4])
        for nom, texte in (("légende de la carte", v[1]), ("interrupteur", v[2]), ("panneau", v[3]), ("légende de la 3D", v[5])):
            bas = texte.lower()
            assert mot in bas, "%s, %s : le mot « %s » manque dans %r" % (langue, nom, mot, texte)
            assert not re.search(r"\d", texte), "%s, %s : un chiffre dans %r" % (langue, nom, texte)
            assert not [e for e in ESPECES if re.search(r"(?<![a-zà-ÿ])" + e + r"(?![a-zà-ÿ])", bas)], "%s, %s : une espèce nommée dans %r" % (langue, nom, texte)
        assert v[6] == [], v[6]


@essai
def carnassiers_nuage_plus_dense_ou_les_regles_se_recoupent(nav):
    import numpy as np
    L = meta_du_site()[0]["layers"]
    h2 = L["h2"]
    carn = couche(L["carnassiers"]["png"])
    k = int(np.argmax([(carn[s*h2:(s+1)*h2, :, 2] >= 2).sum() for s in range(4)]))
    pan = carn[k*h2:(k+1)*h2]
    seul, plusieurs = (pan[..., 2] == 1) & (pan[..., 0] > 0), pan[..., 2] >= 2
    if plusieurs.sum() < 30 or seul.sum() < 30:
        raise Saute("pas assez de zones où des règles se recoupent dans ces données")
    p = Page(nav, locale="fr-BE", taille=(1440, 900), vue="map")
    exige(p)
    allume(p, "map", "carnassiers")
    if SITUATIONS[k] != "normal":
        situation(p, "map", SITUATIONS[k])
    pts = []
    for _ in range(36):
        p.js("__lay__.pas2d(0.5)")
        pts += p.js("__lay__.points2d()")
    erreurs = p.erreurs
    p.fermer()
    I, J = np.clip(np.array([q[0] for q in pts]).astype(int), 0, L["w2"] - 1), np.clip(np.array([q[1] for q in pts]).astype(int), 0, h2 - 1)
    dans = (pan[J, I, 0] > 0).mean()
    d_seul, d_plus = seul[J, I].sum()/seul.sum(), plusieurs[J, I].sum()/plusieurs.sum()
    attendu = pan[..., 0][plusieurs].mean()/pan[..., 0][seul].mean()
    assert len(pts) > 2000 and dans > 0.97, "%d points relevés, dont %.1f %% sur une zone" % (len(pts), 100*dans)
    assert d_plus > 1.15*d_seul and 0.7*attendu < d_plus/d_seul < 1.4*attendu, "points par pixel : %.2f là où les règles se recoupent, %.2f ailleurs (rapport %.2f ; les images donnent %.2f)" % (d_plus, d_seul, d_plus/max(d_seul, 1e-9), attendu)
    assert erreurs == [], erreurs


@essai
def carnassiers_les_points_apparaissent_et_s_eteignent(nav):
    p = Page(nav, locale="fr-BE", vue="map")
    exige(p)
    allume(p, "map", "carnassiers")
    p.js("__lay__.pas2d(0.1)")
    a, alphas = p.js("__lay__.points2d()"), []
    for _ in range(40):
        p.js("__lay__.pas2d(0.2)")
        alphas.append([q[2] for q in p.js("__lay__.points2d()")])
    b = p.js("__lay__.points2d()")
    p.pg.click("#mapDive")
    p.attendre("3d")
    p.avance(0.3)
    c = p.js("__lay__.points3d()")
    p.avance(6)
    d, erreurs = p.js("__lay__.points3d()"), p.erreurs
    p.fermer()
    suivi = list(zip(*alphas))
    assert len(a) >= 20 and len(a) == len(b), "%d points, puis %d" % (len(a), len(b))
    assert min(min(s) for s in suivi) < 0.1 and max(max(s) for s in suivi) > 0.75, "les points ne s'allument ni ne s'éteignent"
    assert sum(1 for s in suivi if max(s) - min(s) > 0.5) > 0.8*len(suivi), "trop de points à l'opacité fixe"
    assert sum(1 for q, r in zip(a, b) if abs(q[0] - r[0]) + abs(q[1] - r[1]) > 1e-6) > 0.6*len(a), "après 8 s, les points renaissent au même endroit"
    assert len(c) >= 20 and sum(1 for q, r in zip(c, d) if abs(q[0] - r[0]) + abs(q[2] - r[2]) > 1e-6) > 0.6*len(c), "3D : %d points, qui ne renaissent pas ailleurs" % len(c)
    assert erreurs == [], erreurs


@essai
def carnassiers_toucher_une_zone_donne_la_regle_et_sa_source(nav):
    import numpy as np
    m = meta_du_site()[0]
    L, h2 = m["layers"], m["layers"]["h2"]
    carn = couche(L["carnassiers"]["png"])
    cible = cible_carnassiers(carn, h2, 1)
    assert cible, "aucune zone franche dans la situation « débit normal »"
    I, J, rid = cible
    regle = next(r for r in L["carnassiers"]["regles"] if r["id"] == rid)
    from scipy import ndimage
    loin = ndimage.distance_transform_edt(carn[h2:2*h2, :, 0] == 0) * (couche(L["courant"]["png"])[h2:2*h2, :, 2] > 0)
    jv, iv = np.unravel_index(np.argmax(loin), loin.shape)              # de l'eau, loin de toute zone
    vus = {}
    for locale in ("fr-BE", "en-GB"):
        p = Page(nav, locale=locale, vue="map")
        exige(p)
        allume(p, "map", "carnassiers")
        p.pg.mouse.click(*p.js("a => __lay__.ecran(4*a[0] + 1.5, 4*a[1] + 1.5)", [I, J]))
        carte = (p.pg.is_visible("#mapRead .rule"), p.texte("#mapRead .rule") if p.js("!!document.querySelector('#mapRead .rule')") else "")
        p.pg.mouse.click(*p.js("a => __lay__.ecran(4*a[0] + 1.5, 4*a[1] + 1.5)", [int(iv), int(jv)]))
        ailleurs = p.js("!!document.querySelector('#mapRead .rule')")
        p.pg.click("#mapDive")
        p.attendre("3d")
        x, z = p.js("a => [__t.wx(4*a[0] + 1.5), __t.wz(4*a[1] + 1.5)]", [I, J])
        p.js("a => __scene__.goTo({x: a[0], z: a[1] + 6, eyes: 14, yaw: 0, pitch: -1.15}, 0)", [x, z])
        p.avance(0.05)
        px = p.js("a => __lay__.projette(a[0], (g => g < 0 ? g*__scene__.S.exag : g)(__scene__.height(a[0], a[1])), a[1])", [x, z])
        assert px and p.js("a => document.elementFromPoint(a[0], a[1]).id", px) == "gl", "le point visé n'est pas libre à l'écran : %s" % px
        p.pg.mouse.click(*px)
        vus[locale[:2]] = carte + (ailleurs, p.pg.is_visible("#diveRead"), p.texte("#diveRead"), p.erreurs)
        p.fermer()
    for langue, v in vus.items():
        source = (regle.get("source_en") if langue == "en" else None) or regle["source"]
        attendu = ("Hypothèse" if langue == "fr" else "Hypothesis") + " · " + regle["titre"][langue] + " — " + source
        assert v[0] and v[1] == attendu, "%s, carte : fiche %r, attendu %r" % (langue, v[1], attendu)
        assert not v[2], "%s : une règle affichée loin de toute zone" % langue
        assert v[3] and v[4] == attendu, "%s, 3D : fiche %r, attendu %r" % (langue, v[4], attendu)
        reste = v[1].replace(source, "")
        assert not re.search(r"\d", reste) and not [e for e in ESPECES if re.search(r"(?<![a-zà-ÿ])" + e + r"(?![a-zà-ÿ])", v[1].lower())], "%s : chiffre ou espèce dans la fiche %r" % (langue, v[1])
        assert v[5] == [], v[5]


@essai
def carnassiers_les_trous_sont_listes_dans_l_info(nav):
    k = meta_du_site()[0]["layers"]["carnassiers"]
    vus = {}
    for locale in ("fr-BE", "en-GB"):
        p = Page(nav, locale=locale)
        exige(p)
        p.pg.click("#bInfo")
        vus[locale[:2]] = (p.texte("#info"), p.erreurs)
        p.fermer()
    for langue, (info, erreurs) in vus.items():
        manquent = [t for t in k["trous"][langue] + [k["methode"][langue]] if re.sub(r"\s+", " ", t).strip() not in info]
        assert not manquent, "%s : absents de l'info : %s" % (langue, manquent)
        assert ("hypothèse" if langue == "fr" else "hypothesis") in info.lower() and erreurs == [], erreurs


# ---------------------------------------------------------------- arrivées d'égouts et de bassins d'orage

@essai
def arrivees_boutons_presents_et_message_quand_la_couche_est_vide(nav):
    L = meta_du_site()[0]["layers"]
    if L["egouts"]["points"] or L["egouts"].get("retenus"):
        raise Saute("ce cadre contient des arrivées d'égouts")
    vus = {}
    for locale in ("fr-BE", "en-GB"):
        p = Page(nav, locale=locale, vue="map")
        exige(p)
        boutons = [e[0] for e in interrupteurs(p, "#mapPanel")]
        allume(p, "map", "egouts", ferme=False)
        carte = (p.texte("#mapPanel .notes"), p.texte("#mapKey [data-key=egouts]") if p.pg.is_visible("#mapKey [data-key=egouts]") else "", p.js("__lay__.encre()"))
        p.pg.click("#mapPanel .shut")
        p.pg.click("#mapDive")
        p.attendre("3d")
        vus[locale[:2]] = (boutons,) + carte + (p.texte("#diveKey [data-key=egouts]") if p.pg.is_visible("#diveKey [data-key=egouts]") else "", p.js("__lay__.objets3d()"), p.erreurs)
        p.fermer()
    for langue, v in vus.items():
        note = (L["egouts"].get("note") or {}).get(langue)
        attendus = [note] if note else (["Aucune arrivée dans les données publiques pour ce cadre", "cela ne prouve pas qu'il n'y en a pas"] if langue == "fr" else ["No outlet in the public data for this frame", "that does not prove there is none"])
        assert "egouts" in v[0] and "bassins" in v[0], "%s : interrupteurs %s" % (langue, v[0])
        for nom, texte in (("panneau", v[1]), ("légende de la carte", v[2]), ("légende de la 3D", v[4])):
            assert all(a in texte for a in attendus), "%s, %s : %r ne dit pas %s" % (langue, nom, texte, attendus)
        assert v[3] == 0 and v[5] == [] and v[6] == [], "%s : couche vide, pourtant %d pixels dessinés, objets 3D %s, erreurs %s" % (langue, v[3], v[5], v[6])


@essai
def arrivees_avec_points_tache_douce_sans_cercle_ni_marqueur(nav):
    I, J = POINT_CARTE[0]//4, POINT_CARTE[1]//4

    def avec_points(meta):
        pt = {"i": 4*I + 1.5, "j": 4*J + 1.5, "type": "deversoir", "nom": "essai"}
        base = {"existe": True, "licence": "essai", "source": "essai", "date": "2026-12-16", "retenus": 0}
        meta["layers"]["egouts"] = dict(base, publiable="oui", points=[pt])
        meta["layers"]["bassins"] = dict(base, publiable="non", points=[dict(pt, i=pt["i"] + 80)])      # ne doit jamais être dessiné
    p = PageModifiee(nav, changer_meta(avec_points), locale="fr-BE", vue="map")
    exige(p)
    allume(p, "map", "bassins")
    interdit = (p.js("a => __lay__.teinte(a[0] + 20, a[1])", [I, J]), p.js("__lay__.encre()"))
    allume(p, "map", "egouts")
    profil = p.js("a => [0, 1, 2, 3, 4, 5, 6, 8, 10, 14, 18].map(d => __lay__.teinte(a[0] + d, a[1])[3])", [I, J])
    couleur, attendue = p.js("a => __lay__.teinte(a[0], a[1])", [I, J]), p.js("__lay__.couleurs().egouts")
    formes = p.js("document.querySelectorAll('#mapOver circle, #mapOver ellipse, #mapOver image, #mapOver use').length")
    legende, encre = p.texte("#mapKey [data-key=egouts]"), p.js("__lay__.encre()")
    p.pg.click("#mapDive")
    p.attendre("3d")
    p.avance(0.05)
    objets, erreurs = p.js("__lay__.objets3d()"), p.erreurs
    p.fermer()
    assert interdit[0][3] == 0 and interdit[1] == 0, "une donnée non publiable est dessinée : %s" % (interdit,)
    assert profil[0] >= 60 and all(a >= b for a, b in zip(profil[:-1], profil[1:])) and profil[-1] == 0, "la tache n'est pas un fondu qui décroît depuis le centre : %s" % profil
    assert max(abs(couleur[c] - attendue[c]) for c in range(3)) <= 2 and encre > 0, "teinte %s, attendue %s ; %d pixels dessinés" % (couleur, attendue, encre)
    assert formes == 0 and objets == ["teinte"], "cercles ou marqueurs : %d formes sur la carte, objets 3D %s" % (formes, objets)
    assert "aucune" not in legende.lower() and not re.search(r"\d", legende) and erreurs == [], "légende %r, erreurs %s" % (legende, erreurs)


# ---------------------------------------------------------------- point GPS par appui long, repères

@essai
def gps_vingt_points_contre_pyproj_sur_la_carte_et_dans_la_3d(nav):
    m = meta_du_site()[0]
    g, hx, hz = m["grid"], (m["w"] - 1)*m["cellX"]/2, (m["h"] - 1)*m["cellZ"]/2
    p = Page(nav, locale="fr-BE", vue="map")
    exige(p)
    M = p.js("(() => { const M = __map__.MAP; return {cx: M.cx, cy: M.cy, s: M.s, vw: M.vw, vh: M.vh}; })()")
    pires = {"carte": 0.0, "3d": 0.0}
    for k in range(20):
        sx, sy = 40 + (k % 5)*(M["vw"] - 80)/4, 60 + (k//5)*(M["vh"] - 120)/3
        r = p.js("a => __lay__.pointeCarte(a[0], a[1])", [sx, sy])
        e = g["x0"] + (M["cx"] + (sx - M["vw"]/2)/M["s"] + 0.5)*m["cellX"]
        n = g["y0"] - (M["cy"] + (sy - M["vh"]/2)/M["s"] + 0.5)*m["cellZ"]
        assert abs(r["e"] - e) < 0.01 and abs(r["n"] - n) < 0.01, "carte, point %d : Lambert %.2f, %.2f au lieu de %.2f, %.2f" % (k, r["e"], r["n"], e, n)
        pires["carte"] = max(pires["carte"], distance_m(r["lat"], r["lon"], *lambert_vers_gps(e, n)))
    p.pg.click("#mapDive")
    p.attendre("3d")
    touches = []
    for pose in ("__scene__.PLACES.top()", "{x: %s, z: %s, eyes: 9, yaw: %s, pitch: -0.5}" % (COULOIR["x"], COULOIR["z"], COULOIR["yaw"])):
        p.js("__scene__.goTo(%s, 0)" % pose)
        p.avance(0.05)
        for k in range(20):
            sx, sy = 60 + (k % 5)*270, 90 + (k//5)*190
            r = p.js("a => __lay__.pointe3d(a[0], a[1])", [sx, sy])
            if r:
                touches.append(((sx, sy), r, p.js("a => [__lay__.projette(a[0], a[1], a[2]), (g => g < 0 ? g*__scene__.S.exag : g)(__scene__.height(a[0], a[2]))]", [r["x"], r["y"], r["z"]])))
    erreurs = p.erreurs
    p.fermer()
    assert len(touches) >= 20, "%d points seulement touchent le relief dans la 3D" % len(touches)
    for (sx, sy), r, (ecran, sol) in touches:
        assert ecran and abs(ecran[0] - sx) < 1.5 and abs(ecran[1] - sy) < 1.5, "3D : le point trouvé se projette en %s, pas sous le doigt (%d, %d)" % (ecran, sx, sy)
        assert abs(r["y"] - sol) < 0.05, "3D : le point trouvé est à %.2f m, le relief à %.2f m" % (r["y"], sol)
        e, n = g["x0"] + ((r["x"] + hx)/m["cellX"] + 0.5)*m["cellX"], g["y0"] - ((r["z"] + hz)/m["cellZ"] + 0.5)*m["cellZ"]
        pires["3d"] = max(pires["3d"], distance_m(r["lat"], r["lon"], *lambert_vers_gps(e, n)))
    assert pires["carte"] <= 1.0 and pires["3d"] <= 1.0, "écart maximal avec pyproj : %.3f m sur la carte, %.3f m dans la 3D" % (pires["carte"], pires["3d"])
    assert erreurs == [], erreurs


@essai
def appui_long_six_dixiemes_de_seconde_sur_la_carte_et_dans_la_3d(nav):
    p = Page(nav, locale="fr-BE", vue="map")
    exige(p)
    vus = {}
    for vue, (x, y) in (("carte", (520, 420)), ("3d", REGARD)):
        if vue == "3d":
            p.pg.click("#mapDive")
            p.attendre("3d")
        attendu = p.js("a => __lay__.%s(a[0], a[1])" % ("pointeCarte" if vue == "carte" else "pointe3d"), [x, y])
        p.pg.mouse.move(x, y)
        p.pg.mouse.down()
        p.pg.wait_for_timeout(420)
        tot = fiche_ouverte(p)
        p.pg.wait_for_function("!document.getElementById('gps').hidden", timeout=3000)
        p.pg.mouse.up()
        vus[vue] = (tot, p.js("__lay__.appui()"), attendu, p.texte("#gpsCoord"), p.js("document.getElementById('gpsText').value"),
                    [s for s in ("#gpsCopy", "#gpsKeep", "#gpsWaze", "#gpsGoogle", "#gpsApple") if not p.pg.is_visible(s)], [p.texte(s) for s in ("#gpsCopy", "#gpsKeep", "#gpsWaze", "#gpsGoogle", "#gpsApple")])
        p.pg.click("#gpsShut")
    erreurs = p.erreurs
    p.fermer()
    for vue, (tot, appui, attendu, coord, texte, manquent, noms) in vus.items():
        assert not tot, "%s : la fiche s'ouvre avant 0,6 s" % vue
        assert appui and 590 <= appui["dt"] <= 900, "%s : déclenché après %s ms" % (vue, appui and round(appui["dt"]))
        assert attendu and abs(appui["lat"] - attendu["lat"]) < 1e-7 and abs(appui["lon"] - attendu["lon"]) < 1e-7, "%s : point %s, attendu %s" % (vue, appui, attendu)
        assert texte == "%.6f, %.6f" % (attendu["lat"], attendu["lon"]), "%s : texte à copier %r" % (vue, texte)
        assert coord == ("%.6f° N · %.6f° E" % (attendu["lat"], attendu["lon"])).replace(".", ","), "%s : coordonnées affichées %r" % (vue, coord)
        assert manquent == [] and noms == ["Copier", "Garder comme repère", "Waze", "Google Maps", "Plans"], "%s : boutons %s, absents %s" % (vue, noms, manquent)
    assert erreurs == [], erreurs


@essai
def appui_long_pas_en_glissant_ni_au_double_tap(nav):
    p = Page(nav, locale="fr-BE", vue="map")
    exige(p)
    c0 = p.js("__map__.MAP.cx")
    appui_long(p, 520, 420, glisse=14)
    glisse = (fiche_ouverte(p), p.js("__map__.MAP.cx") - c0)
    appui_long(p, 520, 420, glisse=6)
    petit = fiche_ouverte(p)
    p.pg.click("#gpsShut")
    s0 = p.js("__map__.MAP.s")
    p.pg.mouse.dblclick(520, 420)                 # les deux touchers partent d'un seul trait : l'écart entre eux ne dépend pas de la charge de la machine
    p.pg.wait_for_timeout(900)
    double = (fiche_ouverte(p), p.js("__map__.MAP.s")/s0)
    p.pg.click("#mapDive")
    p.attendre("3d")
    a = p.etat()
    appui_long(p, *REGARD, glisse=14)
    glisse3 = (fiche_ouverte(p), p.etat()["yaw"] - a["yaw"])
    p.pose(COULOIR["x"], COULOIR["z"], 30, COULOIR["yaw"])
    p.js("__scene__.S.pitch = -0.9; __scene__.draw()")
    a = p.etat()
    p.pg.mouse.dblclick(*REGARD)
    p.pg.wait_for_timeout(900)
    p.avance(3)
    b = p.etat()
    double3, erreurs = (fiche_ouverte(p), math.hypot(b["x"] - a["x"], b["z"] - a["z"])), p.erreurs
    p.fermer()
    assert not glisse[0] and abs(glisse[1]) > 1, "carte : en glissant de 14 px, fiche ouverte = %s, carte déplacée de %.1f mailles" % glisse
    assert petit, "carte : un tremblement de 6 px empêche l'appui long"
    assert not double[0] and abs(double[1] - 2) < 0.01, "carte : au double-tap, fiche ouverte = %s, zoom x %.2f (attendu x 2)" % double
    assert not glisse3[0] and abs(glisse3[1]) > 0.01, "3D : en glissant, fiche ouverte = %s, regard tourné de %.3f rad" % glisse3
    assert not double3[0] and double3[1] > 1, "3D : au double-tap, fiche ouverte = %s, déplacement %.1f m" % double3
    assert erreurs == [], erreurs


@essai
def appui_long_pas_sur_la_manette_ni_pendant_la_visite(nav):
    p = Page(nav, locale="fr-BE")
    exige(p)
    c = p.js("(() => { const r = document.getElementById('stick').getBoundingClientRect(); return [r.left + r.width/2, r.top + r.height/2]; })()")
    appui_long(p, c[0], c[1] - 30)
    manette = fiche_ouverte(p)
    u = p.js("(() => { const r = document.getElementById('bUp').getBoundingClientRect(); return [r.left + r.width/2, r.top + r.height/2]; })()")
    appui_long(p, *u)
    fleche = fiche_ouverte(p)
    # un pouce tient la manette pendant qu'un autre doigt repose sur la scène : la caméra bouge, pas de point GPS
    p.js("a => document.getElementById('stick').dispatchEvent(new PointerEvent('pointerdown', {pointerId: 77, clientX: a[0], clientY: a[1] - 40, bubbles: true}))", c)
    appui_long(p, *REGARD)
    p.js("a => document.getElementById('stick').dispatchEvent(new PointerEvent('pointerup', {pointerId: 77, clientX: a[0], clientY: a[1] - 40, bubbles: true}))", c)
    deux_doigts = fiche_ouverte(p)
    p.pg.click("#bTour")
    p.avance(3)
    en_cours = p.etat()["tour"]
    appui_long(p, *REGARD)
    visite = (fiche_ouverte(p), p.etat()["tour"])
    appui_long(p, *REGARD)
    ensuite, erreurs = fiche_ouverte(p), p.erreurs
    p.fermer()
    assert not manette and not fleche and not deux_doigts, "fiche ouverte sur la manette = %s, sur une flèche = %s, manette tenue = %s" % (manette, fleche, deux_doigts)
    assert en_cours and visite == (False, False), "pendant la visite : fiche ouverte = %s, visite encore en cours = %s (le toucher doit seulement rendre la main)" % visite
    assert ensuite, "après la visite, l'appui long ne marche plus"
    assert erreurs == [], erreurs


@essai
def fiche_gps_copier_et_repli_si_la_copie_est_bloquee(nav):
    p = Page(nav, locale="fr-BE", vue="map")
    exige(p)
    p.pg.add_init_script("Object.defineProperty(navigator, 'clipboard', {configurable: true, value: {writeText: t => window.__refus ? Promise.reject(new Error('refus')) : (window.__copie = t, Promise.resolve())}});")
    p.ouvrir()
    appui_long(p, 520, 420)
    texte = p.js("document.getElementById('gpsText').value")
    p.pg.click("#gpsCopy")
    p.pg.wait_for_timeout(150)
    copie = (p.js("window.__copie"), p.texte("#gpsMsg"))
    p.js("window.__refus = true; document.execCommand = () => false;")
    p.pg.click("#gpsCopy")
    p.pg.wait_for_timeout(150)
    repli = (p.texte("#gpsMsg"), p.js("(() => { const t = document.getElementById('gpsText'); return [document.activeElement === t, t.selectionEnd - t.selectionStart, t.value, getComputedStyle(t).userSelect]; })()"))
    erreurs = p.erreurs
    p.fermer()
    assert re.fullmatch(r"\d+\.\d{6}, \d+\.\d{6}", texte) and copie == (texte, "Copié"), "copie : presse-papiers %r, message %r, texte %r" % (copie[0], copie[1], texte)
    assert "sélectionnez" in repli[0] and repli[1][0] and repli[1][1] == len(texte) and repli[1][2] == texte and repli[1][3] != "none", "copie bloquée : message %r, champ %s" % repli
    assert erreurs == [], erreurs


@essai
def fiche_gps_les_trois_liens_portent_les_coordonnees(nav):
    from urllib.parse import parse_qs, urlparse
    p = Page(nav, locale="fr-BE", vue="map")
    exige(p)
    attendu = p.js("__lay__.pointeCarte(520, 420)")
    appui_long(p, 520, 420)
    liens = p.js("['gpsWaze', 'gpsGoogle', 'gpsApple'].map(i => { const a = document.getElementById(i); return [a.tagName, a.href, a.target, a.rel]; })")
    p.ctx.route(re.compile(r"^https?://(?!page\.test/)"), lambda route: route.abort())      # la page ouverte par le lien ne sort pas de la machine
    with p.ctx.expect_page() as nouvelle:
        p.pg.click("#gpsGoogle")
    nouvelle.value.close()
    p.pg.wait_for_timeout(1300)
    repli = (p.texte("#gpsMsg"), p.js("document.getElementById('gpsText').value"))
    erreurs = [e for e in p.erreurs if "ERR_" not in e]
    p.fermer()
    ll = "%.6f,%.6f" % (attendu["lat"], attendu["lon"])
    w, g, a = (urlparse(l[1]) for l in liens)
    assert (w.scheme, w.netloc, w.path) == ("https", "waze.com", "/ul") and parse_qs(w.query) == {"ll": [ll], "navigate": ["yes"]}, "Waze : %s" % liens[0][1]
    assert (g.netloc, g.path) == ("www.google.com", "/maps/search/") and parse_qs(g.query) == {"api": ["1"], "query": [ll]}, "Google Maps : %s" % liens[1][1]
    assert a.netloc == "maps.apple.com" and parse_qs(a.query)["ll"] == [ll] and parse_qs(a.query)["q"], "Plans : %s" % liens[2][1]
    assert all(l[0] == "A" and l[2] == "_blank" and "noopener" in l[3] for l in liens), "liens : %s" % liens
    assert distance_m(float(ll.split(",")[0]), float(ll.split(",")[1]), *lambert_vers_gps(attendu["e"], attendu["n"])) <= 1.0, "les liens s'écartent de pyproj de plus de 1 m"
    assert "copiez cette adresse" in repli[0] and repli[1] == liens[1][1], "repli si le lien est bloqué : message %r, champ %r" % repli
    assert erreurs == [], erreurs


@essai
def repere_garde_present_apres_rechargement_et_supprimable(nav):
    p = Page(nav, locale="fr-BE", vue="map")
    exige(p)
    avant = (p.js("__lay__.reperes().length"), p.js("__lay__.etat().on.reperes"))
    appui_long(p, 520, 420)
    point = p.js("__lay__.appui()")
    p.pg.click("#gpsKeep")
    garde = (p.js("__lay__.reperes()"), p.js("__lay__.etat().on.reperes"), p.pg.is_visible("#gpsDrop"), p.pg.is_visible("#gpsKeep"), p.texte("#gpsMsg"))
    p.pg.fill("#gpsName", "Ponton")
    p.pg.click("#gpsShut")
    encre = p.js("a => [-7, -3, 3, 7].map(d => __lay__.pixel(a[0] + d, a[1])[3])", [520, 420])
    p.ouvrir()
    recharge = (p.js("__lay__.reperes()"), p.js("__lay__.etat().on"), [e for e in interrupteurs(p, "#mapPanel") if e[0] == "reperes"])
    p.pg.wait_for_function("__lay__.pret()", timeout=60000)
    x, y = p.js("a => __lay__.ecran(a[0], a[1])", [recharge[0][0]["i"], recharge[0][0]["j"]]) if recharge[0] else (520, 420)
    encre2 = p.js("a => [-7, -3, 3, 7].map(d => __lay__.pixel(a[0] + d, a[1])[3])", [x, y])
    p.pg.click("#mapDive")
    p.attendre("3d")
    p.avance(0.05)
    objets = p.js("__lay__.objets3d()")
    p.pg.click("#bMap")
    p.attendre("map")
    p.pg.mouse.click(x, y)                               # toucher le repère rouvre sa fiche
    rouvert = (fiche_ouverte(p), p.pg.is_visible("#gpsDrop"), p.js("document.getElementById('gpsName').value"), [l for l in p.js("['gpsWaze', 'gpsGoogle', 'gpsApple'].map(i => document.getElementById(i).href)")])
    p.pg.click("#gpsDrop")
    supprime = (p.js("__lay__.reperes().length"), fiche_ouverte(p))
    p.ouvrir()
    apres, erreurs = p.js("__lay__.reperes().length"), p.erreurs
    p.fermer()
    assert avant == (0, False), "au premier lancement : %s repères, couche allumée = %s" % avant
    assert len(garde[0]) == 1 and abs(garde[0][0]["lat"] - point["lat"]) < 1e-9 and garde[1] and garde[2] and not garde[3] and "cet appareil" in garde[4], "après « Garder » : %s" % (garde,)
    assert all(a > 0 for a in encre), "pas de croix dessinée sur la carte à l'endroit du repère : opacités %s" % encre
    assert len(recharge[0]) == 1 and recharge[0][0]["name"] == "Ponton" and recharge[1]["reperes"] and not recharge[1]["courant"] and recharge[2] == [["reperes", "Mes repères", "true"]], "après rechargement : %s" % (recharge,)
    assert all(a > 0 for a in encre2) and objets == ["reperes"], "après rechargement : croix %s, objets 3D %s" % (encre2, objets)
    ll = "%.6f,%.6f" % (point["lat"], point["lon"])
    assert rouvert[:3] == (True, True, "Ponton") and all(ll in l.replace("%2C", ",") for l in rouvert[3]), "fiche du repère : %s (coordonnées attendues %s)" % (rouvert, ll)
    assert supprime == (0, False) and apres == 0, "après suppression : %s repères, fiche ouverte = %s ; après rechargement : %s" % (supprime[0], supprime[1], apres)
    assert erreurs == [], erreurs


@essai
def reperes_si_le_stockage_est_bloque_rien_ne_casse(nav):
    p = Page(nav, locale="fr-BE", vue="map")
    exige(p)
    p.pg.add_init_script("Storage.prototype.setItem = function(){ throw new Error('stockage bloqué'); }; Storage.prototype.getItem = function(){ throw new Error('stockage bloqué'); };")
    p.ouvrir()
    appui_long(p, 520, 420)
    p.pg.click("#gpsKeep")
    garde = (p.js("__lay__.reperes().length"), p.js("__lay__.etat().on.reperes"), p.texte("#gpsMsg"))
    p.pg.click("#gpsShut")
    p.pg.click("#mapDive")
    p.attendre("3d")
    p.avance(0.05)
    objets = p.js("__lay__.objets3d()")
    p.pg.click("#bMap")
    p.attendre("map")
    p.ouvrir()
    apres, erreurs = p.js("__lay__.reperes().length"), p.erreurs
    p.fermer()
    assert garde[:2] == (1, True) and "fermeture" in garde[2] and objets == ["reperes"], "stockage bloqué : %s, objets 3D %s" % (garde, objets)
    assert apres == 0 and erreurs == [], "après rechargement : %s repère, erreurs %s" % (apres, erreurs)


# ---------------------------------------------------------------- textes des couches, formes interdites

def feuilles(v, en=False):
    """Toutes les chaînes d'un bloc de données ; avec en=True, seulement celles qui ne sont pas écrites pour l'anglais."""
    if isinstance(v, dict):
        return [s for k, x in v.items() if not (en and (k == "en" or k.endswith("_en"))) for s in feuilles(x, en)]
    if isinstance(v, list):
        return [s for x in v for s in feuilles(x, en)]
    return [re.sub(r"\s+", " ", v).strip()] if isinstance(v, str) else []


def textes_des_couches(nav, locale):
    """Tout ce que la page écrit, couches allumées, panneau, légendes, info, fiche au toucher et fiche GPS ouverts."""
    m = meta_du_site()[0]
    L, h2 = m["layers"], m["layers"]["h2"]
    I, J, _ = cible_carnassiers(couche(L["carnassiers"]["png"]), h2, 1)
    p = Page(nav, locale=locale, vue="map")
    exige(p)
    allume(p, "map", "courant", "carnassiers", "egouts", "bassins", ferme=False)
    vus = set(p.js(RELEVE))
    p.pg.click("#mapPanel .shut")
    p.pg.mouse.click(*p.js("a => __lay__.ecran(4*a[0] + 1.5, 4*a[1] + 1.5)", [I, J]))
    vus.update(p.js(RELEVE))
    appui_long(p, 520, 300)
    vus.update(p.js(RELEVE))
    p.pg.click("#gpsKeep")
    vus.update(p.js(RELEVE))
    p.pg.click("#gpsShut")
    p.pg.click("#mapDive")
    p.attendre("3d")
    p.pg.click("#bInfo")
    vus.update(p.js(RELEVE))
    p.pg.click("#bCloseInfo")
    p.pg.click("#bLay")
    vus.update(p.js(RELEVE))
    erreurs = p.erreurs
    p.fermer()
    return sorted(vus), erreurs


@essai
def couches_textes_dans_les_deux_langues_sans_melange(nav):
    L = meta_du_site()[0]["layers"]
    p = Page(nav, locale="fr-BE", vue="")
    exige(p)
    cles = p.js("(() => { const T = __lay__.TEXT, f = o => Object.keys(o).sort().map(k => k + ':' + (Array.isArray(o[k]) ? 'liste' + o[k].length : typeof o[k] === 'object' ? 'objet' + Object.keys(o[k]).sort() : typeof o[k])); return [f(T.en), f(T.fr)]; })()")
    p.fermer()
    assert cles[0] == cles[1], "textes sans équivalent dans l'autre langue : %s" % sorted(set(cles[0]) ^ set(cles[1]))
    fr, erreurs_fr = textes_des_couches(nav, "fr-BE")
    en, erreurs_en = textes_des_couches(nav, "en-GB")
    restes = ["%r (%s)" % (t[:70], ", ".join(mots)) for t in fr for mots in [[m for m in ANGLAIS if re.search(r"(?<![A-Za-zÀ-ÿ])" + re.escape(m) + r"(?![A-Za-zÀ-ÿ])", t)]] if mots]
    assert not restes, "en français, %d textes avec de l'anglais : %s" % (len(restes), " | ".join(restes[:10]))
    donnees = [d for d in feuilles(L, en=True) if len(d) >= 6]                  # noms de documents, stations, licences : écrits une seule fois, en français
    restes = ["%r (%s)" % (t[:70], ", ".join(mots)) for t in en if not any(d in t for d in donnees)
              for mots in [[m for m in FRANCAIS if re.search(r"(?<![A-Za-zÀ-ÿ'’])" + re.escape(m) + r"(?![A-Za-zÀ-ÿ])", t)]] if mots]
    assert not restes, "en anglais, %d textes avec du français : %s" % (len(restes), " | ".join(restes[:10]))
    for attendu, textes in (("Couches", fr), ("tendance", fr), ("Layers", en), ("trend", en)):
        assert any(attendu in t for t in textes), "texte attendu absent : %r" % attendu
    assert erreurs_fr == [] and erreurs_en == [], erreurs_fr + erreurs_en


@essai
def aucun_cercle_ni_marqueur_pose_sur_le_relief(nav):
    p = Page(nav, locale="fr-BE", vue="map")
    exige(p)
    allume(p, "map", "courant", "carnassiers", "egouts", "bassins")
    formes = p.js("document.querySelectorAll('#mapOver circle, #mapOver ellipse, #mapOver image, #mapOver use, #mapOver text').length")
    p.pg.click("#mapDive")
    p.attendre("3d")
    p.avance(0.2)
    objets, audit, erreurs = p.js("__lay__.objets3d(true)"), p.js("__scene__.audit()"), p.erreurs
    p.fermer()
    assert formes == 0, "%d formes posées sur la carte" % formes
    assert audit["markerParts"] == 0 and audit["worst"] == 0, "marqueurs dans la 3D : %s ; écart des sommets : %s" % (audit["markerParts"], audit["worst"])
    assert all(o.split(":")[1] in ("Mesh", "Points") for o in objets) and not [o for o in objets if o.startswith("reperes")], "objets des couches dans la 3D : %s" % objets
    assert erreurs == [], erreurs


# ---------------------------------------------------------------- après la relecture indépendante (17/12/2026)

REPOND = r"""sel => { const muets = [], sortis = [];          // le centre de chaque bouton affiché répond-il à ce bouton ? Un bouton sorti de sa colonne à défilement est rendu à part
    for(const b of document.querySelectorAll(sel)){
        const r = b.getBoundingClientRect(); if(!r.width || !r.height || getComputedStyle(b).visibility === 'hidden') continue;
        const x = r.left + r.width/2, y = r.top + r.height/2, nom = b.id || b.textContent.trim().slice(0, 24);
        let boite = null; for(let e = b.parentElement; e && e !== document.body; e = e.parentElement){ const o = getComputedStyle(e).overflowY; if((o === 'auto' || o === 'scroll') && e.scrollHeight > e.clientHeight + 1){ boite = e; break; } }
        if(boite){ const c = boite.getBoundingClientRect(); if(y <= c.top || y >= c.bottom){ sortis.push([nom, boite.id, y >= c.bottom ? 'bas' : 'haut']); continue; } }
        const e = document.elementFromPoint(x, y);
        if(!e || !(e === b || b.contains(e))) muets.push(nom + ' -> ' + (e ? (e.id || e.tagName.toLowerCase()) : 'rien'));
    }
    return {muets, sortis}; }"""
COLONNE = """() => { const t = document.getElementById('tools'), s = getComputedStyle(t), m = s.maskImage && s.maskImage !== 'none' ? s.maskImage : (s.webkitMaskImage || 'none'), c = getComputedStyle(document.getElementById('side'), '::after');
    return {fondu: m !== 'none', bas: t.classList.contains('below'), haut: t.classList.contains('above'), chevron: c.content !== 'none' && c.display !== 'none', top: t.scrollTop, max: t.scrollHeight - t.clientHeight}; }"""
BOUTONS_3D = "#dive button, #dive [role=button], #dive a[href]"


@essai
def reglages_3d_le_centre_de_chaque_bouton_repond_et_une_colonne_coupee_le_dit(nav):
    # Relecture : à 320 x 568 la colonne des réglages est coupée au-dessus de « Couches » ; rien ne disait qu'elle défile, et le centre
    # de « Inverser Y », « Lampe » et « Sources et limites » tombait sur « Couches », « … » et « Haut ».
    rate = []
    for taille in ((320, 568), (390, 844), (844, 390)):
        for locale in ("fr-BE", "en-GB"):
            p = Page(nav, locale=locale, taille=taille)
            exige(p)
            nom = "%d x %d %s" % (taille[0], taille[1], locale[:2])
            for etape in ("couches éteintes", "couches allumées"):
                if etape == "couches allumées":
                    p.js("['courant', 'carnassiers', 'egouts', 'bassins'].forEach(i => __lay__.set(i, true))")
                    p.pg.wait_for_function("__lay__.pret()", timeout=60000)
                    p.avance(0.05)
                p.js("document.getElementById('tools').scrollTop = 0")
                p.pg.wait_for_timeout(80)
                v, c = p.js(REPOND, BOUTONS_3D), p.js(COLONNE)
                if v["muets"]:
                    rate.append("%s, %s : le centre de ces boutons ne leur répond pas : %s" % (nom, etape, v["muets"]))
                if not v["sortis"]:
                    if c["bas"] or c["haut"] or c["chevron"]:
                        rate.append("%s, %s : la colonne n'est pas coupée, pourtant elle annonce une suite %s" % (nom, etape, c))
                    continue
                if any(b[1] != "tools" for b in v["sortis"]):
                    rate.append("%s, %s : boutons coupés hors de la colonne des réglages : %s" % (nom, etape, v["sortis"]))
                if not (c["bas"] and c["fondu"] and c["chevron"]) or c["haut"]:
                    rate.append("%s, %s : %d réglages sont sous le bord de la colonne (%s) et rien ne le dit (fondu %s, chevron %s, marque bas %s, haut %s)"
                                % (nom, etape, len(v["sortis"]), ", ".join(b[0] for b in v["sortis"]), c["fondu"], c["chevron"], c["bas"], c["haut"]))
                    continue
                boite = p.js("(() => { const r = document.getElementById('tools').getBoundingClientRect(); return [r.left + r.width/2, r.top + r.height/2]; })()")
                p.pg.mouse.move(*boite)
                p.pg.mouse.wheel(0, 900)                          # un vrai geste de défilement, pointeur sur la colonne
                p.pg.wait_for_timeout(350)
                fin = p.js(COLONNE)
                if not (fin["top"] > 0 and fin["top"] >= fin["max"] - 1.5 and fin["haut"] and not fin["bas"]):
                    rate.append("%s, %s : la colonne ne défile pas jusqu'au bout au geste, ou ses marques ne suivent pas : %s" % (nom, etape, fin))
                for b in v["sortis"]:
                    p.js("i => document.getElementById(i).scrollIntoView({block: 'nearest'})", b[0])
                    p.pg.wait_for_timeout(60)
                    w = p.js(REPOND, "#" + b[0])
                    if w["muets"] or w["sortis"]:
                        rate.append("%s, %s : après défilement, %s ne répond toujours pas (%s)" % (nom, etape, b[0], w))
                croise = p.js("(c => { const f = %s; return f('#tools', '#bLay, #lift, #stick'); })()" % CROISE)
                if croise:
                    rate.append("%s, %s : la colonne passe sur une autre commande : %s" % (nom, etape, croise))
            if p.erreurs:
                rate.append("%s : %s" % (nom, p.erreurs[:2]))
            p.fermer()
    assert not rate, " ; ".join(rate)


BRUT = ("licenseInfo", "…", "http", "CPU Type", "L’Utilisateur", "L'Utilisateur")


@essai
def fusion_licence_dite_en_une_phrase_propre(nav):
    d = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if d not in sys.path:
        sys.path.insert(0, d)
    import scene_spot
    jeux = {"egouts": {"existe": True, "publiable": "incertain", "licence": "Aucune licence affichée : service PASH et élément du portail INASEP (licenseInfo vide).",
                       "source": "https://geoportail.inasep.be/portal/home/item.html?id=4045", "date": "2026-12-16", "points": []},
            "bassins": {"existe": True, "publiable": "incertain", "licence": "CPU Type A SPW : L’Utilisateur ne peut pas redistribuer la donnée à un …",
                        "source": "https://geoportail.wallonie.be/catalogue/92e1.html", "date": "2026-12-16", "points": []}}
    L = scene_spot.fusionner_arrivees(jeux)
    for cle, qui, fr, en in (("egouts", "INASEP", "aucune licence affichée", "no licence shown"),
                             ("bassins", "SPW", "sans redistribution de la donnée", "do not allow redistributing the data")):
        dit = L[cle].get("dit") or {}
        assert "licence" not in L[cle], "%s : le texte brut de la licence part encore vers la page : %r" % (cle, L[cle].get("licence"))
        assert qui in dit.get("fr", "") and fr in dit["fr"].lower() and "ne sont pas reprises dans la page" in dit["fr"], "%s, français : %r" % (cle, dit.get("fr"))
        assert qui in dit.get("en", "") and en in dit["en"].lower() and "not shown on the page" in dit["en"], "%s, anglais : %r" % (cle, dit.get("en"))
        assert not [b for b in BRUT for t in dit.values() if b in t], "%s : citation brute dans %s" % (cle, dit)
    libre = scene_spot.fusionner_arrivees({"egouts": dict(jeux["egouts"], publiable="oui", licence="CC BY 4.0")})["egouts"]["dit"]
    assert "CC BY 4.0" in libre["fr"] and "CC BY 4.0" in libre["en"] and "reprises" not in libre["fr"] and "not shown" not in libre["en"], "licence ouverte : %s" % libre
    autre = scene_spot.fusionner_arrivees({"egouts": dict(jeux["egouts"], licence="Texte de licence jamais vu, long et particulier.", source="portail du fournisseur")})["egouts"]["dit"]
    assert "jamais vu" not in autre["fr"] and "jamais vu" not in autre["en"] and "à lire à la source" in autre["fr"] and "read at the source" in autre["en"], "licence inconnue : %s" % autre


@essai
def info_arrivees_une_phrase_propre_par_jeu_de_donnees_dans_les_deux_langues(nav):
    # Relecture : la licence s'affichait en texte brut, en français dans la version anglaise, avec « licenseInfo » et une phrase coupée par « … ».
    L = meta_du_site()[0]["layers"]
    propre = lambda t: re.sub(r"\s+", " ", t).strip()
    for cle in ("egouts", "bassins"):
        assert "licence" not in L[cle], "%s : le texte brut de la licence est dans la page" % cle
        assert (L[cle].get("dit") or {}).get("fr") and L[cle]["dit"].get("en"), "%s : pas de phrase propre sur la source et la licence, en français et en anglais" % cle
    for locale in ("fr-BE", "en-GB"):
        p = Page(nav, locale=locale)
        exige(p)
        p.pg.click("#bInfo")
        texte, erreurs = propre(p.texte("#infoOut")), p.erreurs
        p.fermer()
        langue = locale[:2]
        for cle in ("egouts", "bassins"):
            assert propre(L[cle]["dit"][langue]) in texte, "%s, %s : la phrase %r n'est pas dans l'info : %r" % (langue, cle, L[cle]["dit"][langue], texte)
        assert not [b for b in BRUT if b in texte], "%s : citation brute dans l'info des arrivées : %r" % (langue, texte)
        if langue == "en":
            mots = [m for m in FRANCAIS if re.search(r"(?<![A-Za-zÀ-ÿ'’])" + re.escape(m) + r"(?![A-Za-zÀ-ÿ])", texte)] + [m for m in ("Aucune", "donnée", "licence affichée") if m in texte]
            assert not mots, "anglais : du français dans l'info des arrivées (%s) : %r" % (", ".join(mots), texte)
        assert erreurs == [], erreurs


@essai
def courant_legende_autant_de_mots_que_de_traits_sur_tous_les_ecrans(nav):
    # Relecture : sur téléphone, trois traits mais deux mots seulement (« moyen » caché).
    rate = []
    for taille in ((320, 568), (390, 844), (844, 390), (1200, 750)):
        for locale in ("fr-BE", "en-GB"):
            classes = mots_du_courant(locale[:2])[0]
            for vue in ("map", "3d"):
                p = Page(nav, locale=locale, taille=taille, vue=vue)
                exige(p)
                p.js("__lay__.set('courant', true)")
                p.pg.wait_for_function("__lay__.pret()", timeout=60000)
                p.js("document.fonts.ready.then(() => window.dispatchEvent(new Event('resize')))")
                p.pg.wait_for_timeout(250)
                v = p.js("""s => { const k = document.querySelector(s + ' [data-key=courant] .cl'); if(!k) return null; const r = k.getBoundingClientRect();
                    const dans = e => { const q = e.getBoundingClientRect(); return q.width > 0 && q.height > 0 && q.left >= -0.5 && q.right <= innerWidth + 0.5 && q.bottom <= innerHeight + 0.5; };
                    return {traits: [...k.querySelectorAll('i')].filter(dans).length, texte: k.innerText, dans: dans(k)}; }""", panneau_de(vue)[2])
                p.fermer()
                nom = "%d x %d %s %s" % (taille[0], taille[1], locale[:2], vue)
                if not v or not v["dans"]:
                    rate.append("%s : pas de légende du courant à l'écran" % nom)
                    continue
                manque = [m for m in classes if m not in v["texte"]]
                if manque or v["traits"] != len(classes):
                    rate.append("%s : %d traits, mots lisibles %r, manque %s" % (nom, v["traits"], re.sub(r"\s+", " ", v["texte"]).strip(), manque))
    assert not rate, " ; ".join(rate)


@essai
def courant_note_sur_les_contre_courants_dite_dans_l_info(nav):
    # Niveau B : le calcul ne trouve aucun contre-courant dans ce cadre. C'est une limite à dire, là où la méthode est décrite.
    import tempfile
    from PIL import Image
    d = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if d not in sys.path:
        sys.path.insert(0, d)
    import scene_spot
    NOTE = {"fr": "Le calcul ne trouve aucun contre-courant dans ce cadre (phrase d'essai).", "en": "The calculation finds no return current in this frame (test sentence)."}
    with tempfile.TemporaryDirectory() as t:                      # l'outil : la note passe, pas les comptes de pixels qui l'accompagnent
        for nom in ("courant.png", "courant_zones.png"):
            Image.new("RGB", (2, 8)).save(os.path.join(t, nom))
        json.dump({"niveau": "B", "situations": [{"id": i} for i in scene_spot.SITUATIONS], "methode": {"fr": "m", "en": "m"}, "pour_aller_plus_loin": {"fr": "p", "en": "p"},
                   "contre_courants": {"pixels_bruts_par_situation": {"etiage": 7}, "trouves": False, "note": dict(NOTE)}}, open(os.path.join(t, "courant.json"), "w"))
        c = scene_spot.fusionner_couches([t], t, 8, 8)["courant"]
    assert c.get("contre_courants") == {"note": NOTE}, "l'outil ne transmet pas la note sur les contre-courants (ou transmet autre chose) : %s" % c.get("contre_courants")
    propre = lambda t: re.sub(r"\s+", " ", t).strip()

    def avec(m):
        m["layers"]["courant"]["contre_courants"] = {"note": dict(NOTE)}

    def sans(m):
        m["layers"]["courant"].pop("contre_courants", None)
    for locale in ("fr-BE", "en-GB"):
        vus = []
        for modif in (avec, sans):
            p = PageModifiee(nav, changer_meta(modif), locale=locale)
            exige(p)
            p.pg.click("#bInfo")
            vus.append((propre(p.texte("#infoFlow")), p.erreurs))
            p.fermer()
        langue = locale[:2]
        assert NOTE[langue] in vus[0][0], "%s : la note sur les contre-courants n'est pas dans l'info du courant : %r" % (langue, vus[0][0][:300])
        assert NOTE[langue] not in vus[1][0] and "undefined" not in vus[1][0], "%s : sans note dans les données, l'info dit %r" % (langue, vus[1][0][:300])
        assert vus[0][1] == [] and vus[1][1] == [], vus[0][1] + vus[1][1]
    reel = (meta_du_site()[0]["layers"]["courant"].get("contre_courants") or {}).get("note")
    if reel:                                                      # et sur ce site, avec ses propres données
        for locale in ("fr-BE", "en-GB"):
            p = Page(nav, locale=locale)
            p.pg.click("#bInfo")
            texte = propre(p.texte("#infoFlow"))
            p.fermer()
            assert propre(reel[locale[:2]]) in texte, "%s : la note du site (%r) n'est pas dans l'info" % (locale[:2], reel[locale[:2]])


# Textes anglais ajoutés par les couches et le point GPS (17/12/2026) : relus un par un. Aucun texte d'avant n'a changé.
AJOUTS_COUCHES = ["Layers", "River flow", "Low water", "Normal flow", "Flood", "Major flood", "Current", "Predators", "Sewer outlets", "Storm basin outlets", "My waypoints",
                  "trend", "hypothesis", "Press and hold the map or the 3D view: GPS position.",
                  "GPS position", "Coordinates to select", "Name", "Copy", "Keep as waypoint", "Delete waypoint", "Waze", "Google Maps", "Apple Maps",
                  "Current: computed trend", "Predators: hypothesis", "What the sources do not say:", "Sewer and storm basin outlets: public data", "Source:", "Licence:",
                  "GPS position: computed", "Computation level: A.", "Computation level: B.",      # dit par la page quand les données ne décrivent pas leur niveau
                  "No outlet in the public data for this frame; that does not prove there is none.",   # idem, quand les données n'apportent pas leur propre phrase
                  "Outlets are listed in a dataset whose licence does not clearly allow publishing them: they are not shown.",
                  "Coordinates are converted from the Belgian Lambert 72 grid of the survey to GPS (WGS 84) with the official seven-parameter formula, stated accurate to about 1 m. Waypoints stay on this device; nothing is sent."]
try:
    AJOUTS_VOULUS += AJOUTS_COUCHES + feuilles(meta_du_site()[0].get("layers", {}))      # et les textes fournis par les données
except Exception:
    pass


if __name__ == "__main__":
    choisis = [f for f in ESSAIS if not MOTS or any(m in f.__name__ for m in MOTS)]
    echecs = 0
    with sync_playwright() as pw:
        nav = pw.chromium.launch(executable_path="/usr/bin/google-chrome", headless=True, args=[
            "--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist", "--no-sandbox"])
        if RELEVER:
            json.dump(tous_les_textes(nav, "en-GB"), open(RELEVER, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            nav.close()
            sys.exit(0)
        for f in choisis:
            try:
                f(nav)
                print("OK     ", f.__name__)
            except Saute as e:
                print("SAUTÉ  ", f.__name__, "->", e)
            except AssertionError as e:
                echecs += 1
                print("ÉCHEC  ", f.__name__, "->", e)
            except Exception:
                echecs += 1
                print("ERREUR ", f.__name__, "->", traceback.format_exc().strip().splitlines()[-1][:300])
        nav.close()
    print("%d essais, %d échec(s)" % (len(choisis), echecs))
    sys.exit(1 if echecs else 0)
