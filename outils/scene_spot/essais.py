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
