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
FOSSE = (722, 225)   # la première fosse, pour la coupe et la plongée ; ailleurs, une maille au milieu de l'eau
REGARD = (640, 330)  # un point libre de l'écran 1200 x 750, sur la scène
if os.environ.get("POINTS"):  # les points d'essai d'un autre spot : POINTS=points.json (COULOIR, QUAIS, BERGE, POINT_CARTE, FOSSE)
    globals().update(json.load(open(os.environ["POINTS"], encoding="utf-8")))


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
  titre: () => { const c = document.getElementById('titre'); return !c.hidden && +c.children[0].style.opacity > 0.5 ? c.children[0].textContent : ''; }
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
        self._clic = self.pg.click
        self.pg.click = self.clic
        self.ouvrir()

    def clic(self, sel, **k):
        """Clique comme un doigt : si le bouton est rangé dans un tiroir fermé, ouvre d'abord ce tiroir par le bouton du bas (depuis le 22/12/2026)."""
        for _ in range(3):
            chemin = self.js("""s => { const e = document.querySelector(s), P = e && e.closest('.laypanel'); if(!P || !P.hidden) return null; return document.querySelector('[aria-controls="' + P.id + '"]').id; }""", sel)
            if not chemin:
                break
            if chemin != sel.lstrip("#"):
                self.clic("#" + chemin)
        ligne = self.js("""s => { const e = document.querySelector(s), o = e && e.closest('.opt'); return o && o.hidden ? '#' + o.closest('.laypanel').id + ' .simu' : null; }""", sel)
        if ligne:                                # second niveau : « Simulation » d'abord (23/12/2026)
            self._clic(ligne)
        self._clic(sel, **k)

    def eau(self, nom, attendre=3):
        """Un des trois boutons de l'eau : claire, teintée ou vide. La rivière met 2,5 s à descendre ou à remonter."""
        self._clic({"claire": "#bClear", "teintée": "#bTint", "vide": "#bEmpty"}[nom])
        if attendre:
            self.avance(attendre)

    def ouvrir(self):
        if self.pg.url.startswith("http://page.test/"):
            self.pg.reload(wait_until="load")      # même adresse : un goto ne rechargerait pas la page
        else:
            self.pg.goto("http://page.test/index.html" + ("#" + self.vue if self.vue else ""), wait_until="load")
        self.attendre(self.vue)

    def attendre(self, vue):
        """Attend que la vue soit prête ; dans la 3D, ferme la carte d'accueil si elle est affichée."""
        self.pg.wait_for_function(PRET[vue], timeout=240000)
        if vue == "map":
            self.pg.wait_for_function("document.getElementById('dive').hidden", timeout=10000)      # le retour de la 3D dure une demi-seconde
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
    d = p.manette(56, 2)                       # 56 px : au bord de la manette (118 px de large depuis le 23/12/2026), donc à fond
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
            p.manette(56, 4)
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

def meta_page():
    """Les données de la page, lues dans index.html."""
    t = open(os.path.join(SITE, "index.html"), encoding="utf-8").read()
    if "const META = LIEU.meta" in t:      # page commune des biefs : celui que la page ouvre sans adresse, ou LIEU=<id>
        ident = os.environ.get("LIEU") or json.loads(open(os.path.join(SITE, "lieux.js"), encoding="utf-8").read().split("=", 1)[1].rstrip(";"))[0]["id"]
        u = open(os.path.join(SITE, "lieu", ident, "meta.js"), encoding="utf-8").read()
        return json.JSONDecoder().raw_decode(u[u.index("{"):])[0]["meta"]
    return json.JSONDecoder().raw_decode(t[t.index("const META = ") + 13:])[0]


META_PAGE = meta_page()

DEROULE = """async mode => {
  await layLoad(); __scene__.tourStart(mode); const vu = [], P = PIT.list || []; let garde = 1e9, dehors = [];
  for(let n = 0; n < 6000 && TOUR.on; n++){ S.time += 0.05; advance(0.05); if(!TOUR.on) break; const s = TOUR.list[TOUR.k];
    garde = Math.min(garde, S.y - exagY(height(clamp(S.x, -halfX, halfX), clamp(S.z, -halfZ, halfZ))));
    vu.push({ t: n*0.05, k: TOUR.k, chap: s.chap, regle: s.rule || 0, fosse: s.pit || 0, nom: TOUR.a > 0 ? TOUR.name : "", a: TOUR.a, ligne: TOUR.b > 0.5 ? TOUR.line : "", u: TOUR.t - s.go, sit: SITS[LAY.sit], couches: Object.keys(LAY.on).filter(i => LAY.on[i]), teinte: TOUR.tint ? TOUR.tint.cells.length : 0, glow: TOUR.glow,
      niveau: S.level, eau: S.want, bas: P.map(p => surfaceAt(wx(p.i), wz(p.j)) < exagY(height(wx(p.i), wz(p.j))) ? 1 : 0), plein: P.map(p => Math.abs(surfaceAt(wx(p.i), wz(p.j)) + p.lev*S.exag) < 0.01 ? 1 : 0) }); }
  return { vu, garde, on: TOUR.on, fosses: P.map(p => [p.n, p.closed]), sous: P.map(p => p.under.toFixed(1).replace('.', ',') + ' m sous le fond médian'), fin: { want: S.want, level: S.level, lev: LOW.map(q => q.low) } };
}"""


def zones_du_releve():
    """Ce que les images de la page disent des zones, lu ici sans passer par la page : (clé, bouge ou non) dans l'ordre de la visite."""
    import numpy as np
    from PIL import Image
    from scipy import ndimage
    L = META_PAGE["layers"]
    z = np.array(Image.open(os.path.join(SITE, L["courant"]["zones"])).convert("RGB")).astype(int)
    h, w = L["h2"], L["w2"]
    code = {"stagnation": 40, "deviation": 80, "decollement": 120, "vitesse_max": 160, "cisaillement": 200, "recuperation": 240}
    trouvee = {q["cle"]: q["trouvee"] for q in L["courant"]["zones_best"]}

    def masque(cle, sit):
        k = L["situations"].index(sit)
        P = z[k*h:(k + 1)*h]
        if cle == "abri":
            M = (P[..., 0] > 0) & (P[..., 1] > 191)
        elif cle == "retour":
            M = (P[..., 0] > 0) & (P[..., 1] > 63) & (P[..., 1] <= 191)
        else:
            M = (P[..., 2] > 0) & (abs(P[..., 2] - code[cle]) < 20) if trouvee[cle][sit] else np.zeros((h, w), bool)
        if not M.any():
            return M
        lab, n = ndimage.label(ndimage.maximum_filter(M, 4), np.ones((3, 3)))      # 4 pixels au plus entre deux morceaux
        t = [(M & (lab == i)).sum() for i in range(1, n + 1)]
        return M & (lab == 1 + int(np.argmax(t)))
    vues = []
    for cle in ("stagnation", "abri", "deviation", "retour", "vitesse_max", "decollement", "recuperation", "cisaillement"):
        a, b, c = (masque(cle, s) for s in ("normal", "crue", "grosse_crue"))
        if max(a.sum(), b.sum(), c.sum()) >= 8:
            vues.append((cle, min((a & c).sum()/max(1, (a | c).sum()), (a & b).sum()/max(1, (a | b).sum()))))
    return vues


NOMS_ZONES = {"abri": "Zones de calme", "retour": "Contre-courants"}


@essai
def visite_presente_fosses_zones_carnassiers_puis_courant(nav):
    p = Page(nav, locale="fr-BE", taille=(390, 844))
    r = p.js(DEROULE, "")
    p.fermer()
    vu, noms = r["vu"], []
    for v in vu:
        if v["nom"] and (not noms or noms[-1] != v["nom"]):
            noms.append(v["nom"])
    zones = zones_du_releve()
    tous = {q["cle"]: q["nom"]["fr"] for q in META_PAGE["layers"]["courant"]["zones_best"]}
    voulu = [META_PAGE["fr"]["title"]] + ["Fosse %d" % n for n, ferme in r["fosses"] if ferme][:5] + [NOMS_ZONES.get(c) or tous[c] for c, _ in zones] + ["Carnassiers", "Courant"]
    assert noms == voulu, "%s\nattendu %s" % (noms, voulu)
    assert 120 <= vu[-1]["t"] <= 200, "durée %.1f s" % vu[-1]["t"]      # 2 fois plus lente que la première, comme demandé par Clément le 23/12/2026 (90 s avant)
    assert r["garde"] > 1.9, "la caméra passe à %.2f m du fond" % r["garde"]
    assert not r["on"] and r["fin"]["want"] == 0 and r["fin"]["level"] < 0.01, "à la fin, l'eau n'est pas revenue : %s" % r["fin"]
    # le courant est le seul moment où l'eau est là ; les carnassiers passent les trois débits
    sits = lambda nom: list(dict.fromkeys(v["sit"] for v in vu if v["nom"] == nom and v["a"] > 0.9))
    assert sits("Carnassiers") == ["normal", "crue", "grosse_crue"] and sits("Courant") == ["normal", "crue", "grosse_crue"], (sits("Carnassiers"), sits("Courant"))
    assert all(v["niveau"] > 5 for v in vu if v["t"] > 4 and v["nom"] not in ("Courant", "Carnassiers", "")), "la rivière n'est pas vide pendant les fosses et les zones"
    # une zone qui ne bouge pas avec le débit est montrée une fois ; à l'écran, rien d'autre que son nom
    for cle, meme in zones:
        nom = NOMS_ZONES.get(cle) or tous[cle]
        if meme > 0.75:
            assert len(sits(nom)) == 1 and not any(v["ligne"] for v in vu if v["nom"] == nom), "%s : %s, recouvrement mesuré %.2f" % (nom, sits(nom), meme)


@essai
def visite_un_nom_apparait_une_seconde_apres_le_depart_et_s_efface_avant_le_suivant(nav):
    # Clément, 23/12/2026 : le titre doit arriver une seconde après le départ de la caméra, pas à l'arrivée ; et l'ancien nom disparaît avant.
    p = Page(nav, locale="fr-BE", taille=(390, 844))
    vu = p.js(DEROULE, "")["vu"]
    p.fermer()
    departs, noms = [], []
    for k in sorted({v["k"] for v in vu}):
        la = [v for v in vu if v["k"] == k]
        nus = [v for v in la if v["nom"] and v["a"] > 0.02 and v["t"] - la[0]["t"] > 0.5]
        departs.append(round(nus[0]["t"] - la[0]["t"], 2))
        reste = [v for v in la if v["nom"] and v["t"] - la[0]["t"] < 0.5 and v["a"] > 0.3]
        noms.append(len(reste))
    monte = max(b["a"] - a["a"] for a, b in zip(vu, vu[1:]))
    assert len(departs) >= 8 and all(0.95 <= x <= 1.3 for x in departs), "le nom apparaît après : %s s" % departs
    assert not any(noms), "un ancien nom est encore à l'écran quand la caméra repart : %s" % noms
    assert monte < 0.12, "un nom surgit d'un coup (+%.2f en 0,05 s)" % monte


@essai
def visite_chaque_fosse_se_vide_seule_une_fois_la_camera_devant(nav):
    p = Page(nav, locale="fr-BE", taille=(390, 844))
    r = p.js(DEROULE, "")
    p.fermer()
    vu, rang = r["vu"], {n: i for i, (n, _) in enumerate(r["fosses"])}
    for n in [n for n, ferme in r["fosses"] if ferme][:5]:
        i, la = rang[n], [v for v in vu if v["fosse"] == n]
        arrive = [v for v in la if -0.6 <= v["u"] <= -0.2]
        assert arrive and all(v["plein"][i] for v in arrive), "fosse %d : déjà en train de se vider à l'arrivée" % n
        assert la[-1]["bas"][i], "fosse %d : encore de l'eau au départ" % n
        assert [v for v in la if v["u"] > -0.2 and v["bas"][i]][0]["u"] <= 1.05, "fosse %d : pas vide une seconde après l'arrivée" % n
        assert {v["ligne"].replace("\u00a0", " ") for v in la if v["u"] >= 0 and v["ligne"]} == {r["sous"][i]}, "fosse %d : %s, attendu %s" % (n, {v["ligne"] for v in la}, r["sous"][i])      # Clément, 23/12, 1 h 09 : sa profondeur sous le fond médian, rien d'autre
        assert not any(v["teinte"] for v in la), "fosse %d : son fond est teinté" % n      # Clément, 23/12/2026 : plus de bleu sur le fond
        autres = [j for j in range(len(rang)) if j != i]
        fin = la[-1]
        assert all(fin["plein"][j] for j in autres), "fosse %d : d'autres fosses se vident avec elle : %s" % (n, fin["plein"])
    zones = [v for v in vu if not v["fosse"] and v["teinte"] and v["u"] > 0]
    assert zones and all(all(v["plein"]) for v in zones[20:]), "les fosses n'ont pas retrouvé leur eau après leur présentation"


@essai
def visite_toucher_la_scene_rend_la_main_et_les_couches(nav):
    p = Page(nav, locale="fr-BE", taille=(390, 844))
    p.js("() => { LAY.on.carnassiers = true; LAY.sit = 2; LAY.zoneSel = 'cisaillement'; layChanged(); }")
    lit = "JSON.stringify([LAY.on, LAY.sit, LAY.zoneSel, LAY.dessin])"
    avant = p.js(lit)
    p.pg.click("#bTour")
    p.avance(12)
    pendant = p.etat()["tour"]
    p.pg.mouse.click(200, 400)
    p.avance(4)
    apres, e, niveau = p.js(lit), p.etat(), p.js("S.want")
    p.fermer()
    assert pendant and not e["tour"], (pendant, e["tour"])
    assert avant == apres, "couches changées par la visite : %s -> %s" % (avant, apres)
    assert e["water"] == 2 and niveau == 2, "la rivière vidée ne reste pas vide : %s" % e["water"]


@essai
def visite_sans_couches_ni_fosse_se_termine_sans_erreur(nav):
    p = Page(nav, locale="fr-BE", taille=(390, 844))
    r = p.js("""() => { LAY.failed = "essai"; PIT.list = []; META.lieux = null; __scene__.tourStart(""); let n = 0; while(TOUR.on && n < 3000){ S.time += 0.05; advance(0.05); n++; }
      const a = [TOUR.on, n*0.05]; __scene__.tourStart("ana"); n = 0; while(TOUR.on && n < 3000){ S.time += 0.05; advance(0.05); n++; } return a.concat([TOUR.on, n*0.05]); }""")
    erreurs = p.erreurs
    p.fermer()
    assert not r[0] and 3 < r[1] < 20 and not r[2] and 0.5 < r[3] < 20, r
    assert erreurs == [], erreurs


ANALYSE = """async () => {
  await layLoad(); const vus = [], tourne = s => { for(let n = 0; n < s*20 && TOUR.on; n++){ S.time += 0.05; advance(0.05); } };
  __scene__.tourStart("ana"); tourne(2.5); const depart = [TOUR.k, SITS[LAY.sit]]; __scene__.anaTo(0); let garde = 1e9;
  for(let k = 0; k < 60 && TOUR.on; k++){ tourne(4.2); const s = TOUR.list[TOUR.k]; garde = Math.min(garde, S.y - exagY(height(clamp(S.x, -halfX, halfX), clamp(S.z, -halfZ, halfZ))));
    vus.push({k: TOUR.k, sit: SITS[LAY.sit], regle: s.rule || 0, nom: TOUR.name, ligne: TOUR.line, compte: document.getElementById("anCount").textContent, debit: (document.querySelector("#anFlows [aria-checked=true]") || {dataset: {}}).dataset.sit}); __scene__.anaGo(1); }
  return {vus, depart, garde, on: TOUR.on}; }"""


@essai
def analyse_passe_chaque_debit_et_ses_places_les_plus_fortes(nav):
    p = Page(nav, locale="fr-BE", taille=(390, 844))
    r = p.js(ANALYSE)
    jour = p.js("SITS[todaySit()]")
    p.fermer()
    import numpy as np
    from PIL import Image
    L = META_PAGE["layers"]
    car, h = np.array(Image.open(os.path.join(SITE, L["carnassiers"]["png"])).convert("RGB")).astype(int), L["h2"]
    regles = {g["id"]: g for g in L["carnassiers"]["regles"]}
    vus, scen = r["vus"], []
    for v in vus:
        if not scen or scen[-1][0] != v["sit"]:
            scen.append((v["sit"], []))
        if v["regle"]:
            scen[-1][1].append(v["regle"])
    assert not r["on"], "« Suivant » au dernier endroit ne termine pas l'analyse"
    assert [s for s, _ in scen] == L["situations"], scen
    assert r["depart"][1] == jour, "l'analyse commence par %s, débit du jour : %s" % (r["depart"][1], jour)
    recit = META_PAGE.get("recit", {})
    for s, ids in scen:
        P = car[L["situations"].index(s)*h:][:h]
        assert 1 <= len(ids) <= 3 and all(s in regles[i]["situations"] for i in ids), (s, ids)
        fortes = [P[..., 0][P[..., 1] == i].max() for i in ids]
        assert fortes == sorted(fortes, reverse=True) and fortes[0] == P[..., 0].max(), "%s : %s ne commence pas par la place la plus forte" % (s, ids)
    for v in vus:
        voulu = recit.get(v["sit"], {}).get(str(v["regle"]) if v["regle"] else "intro", {}).get("fr") or (regles[v["regle"]]["explique"]["fr"] if v["regle"] else None)
        assert voulu is None or v["ligne"].replace("\u00a0", " ") == voulu, "%s, règle %s : « %s » au lieu de « %s »" % (v["sit"], v["regle"], v["ligne"], voulu)
        assert L["situations"][int(v["debit"])] == v["sit"] and v["compte"] == "%d / %d" % (v["k"] + 1, len(vus)), v
    assert len(set(v["ligne"] for v in vus)) == len(vus), "la même phrase est dite deux fois"
    assert r["garde"] > 1.9, r["garde"]


@essai
def analyse_attend_le_doigt_suivant_precedent_debits_et_croix(nav):
    # Clément, 23/12/2026 : pas de passage automatique, on lit à son rythme.
    p = Page(nav, locale="fr-BE", taille=(390, 844))
    p.js("layLoad()")
    p.pg.wait_for_function("LAY.ready")
    p.pg.click("#bAna")
    p.avance(8)
    ou = lambda: p.js("[TOUR.k, SITS[LAY.sit], TOUR.name]")
    a = ou()
    p.avance(40)
    b = ou()
    suite = []
    for c in ("#anNext", "#anNext", "#anPrev", "#anFlows [data-sit='3']"):
        p.pg.click(c)
        p.avance(4)
        suite.append(ou())
    taille = p.js("[...document.querySelectorAll('#analyse button')].map(b => { const r = b.getBoundingClientRect(); return [b.textContent.trim() || b.id, r.width, r.height]; })")
    phrase = p.js("TOUR.line")
    avant = p.etat()["yaw"]
    p.pg.mouse.move(195, 300); p.pg.mouse.down(); p.pg.mouse.move(205, 300); p.pg.mouse.move(285, 300); p.pg.mouse.up()
    p.avance(1)
    regard = (p.etat()["tour"], p.etat()["yaw"] - avant, p.js("TOUR.line") == phrase, p.js("+TOUR.b.toFixed(1)"))
    p.pg.click("#anStop")
    e, barre, dock = p.etat()["tour"], p.pg.is_visible("#analyse"), p.pg.is_visible("#diveDock")
    p.fermer()
    assert a == b, "l'analyse avance toute seule : %s puis %s" % (a, b)
    assert [q[0] - a[0] for q in suite[:3]] == [1, 2, 1] and suite[3][1] == "grosse_crue", suite
    assert all(w >= 44 and h >= 44 for _, w, h in taille), "boutons trop petits pour le doigt : %s" % taille
    assert regard[0] and abs(regard[1]) > 0.2 and regard[2] and regard[3] == 1, "glisser le doigt pendant l'analyse : %s" % (regard,)
    assert not e and not barre and dock, (e, barre, dock)


@essai
def visite_interrompue_reprend_au_meme_lieu_ou_depuis_le_debut(nav):
    p = Page(nav, locale="fr-BE", taille=(390, 844))
    p.js("layLoad()")
    p.pg.wait_for_function("LAY.ready")
    mots = [p.texte("#bTour")]
    p.pg.click("#bTour")
    for _ in range(30):
        p.avance(1)
    k = p.js("TOUR.k")
    p.pg.mouse.click(200, 400)
    p.avance(1)
    mots.append(p.texte("#bTour"))
    p.pg.click("#bTour")
    reprise = p.js("TOUR.k")
    p.avance(1)
    p.pg.mouse.click(200, 400)
    p.pg.click("#bTour0")
    debut = p.js("[TOUR.on, TOUR.k]")
    p.fermer()
    assert k >= 2 and reprise == k and debut == [True, 0], (k, reprise, debut)
    assert mots == ["Visite", "Reprendre la visite"], mots


@essai
def visite_moins_d_animations_ne_part_pas_seule_et_reste_lisible(nav):
    p = Page(nav, locale="fr-BE", taille=(390, 844))
    p.pg.emulate_media(reduced_motion="reduce")
    p.js("window.__VISITE__ = true")
    p.ouvrir()
    seule = p.js("TOUR.on")
    r = p.js(DEROULE, "")
    p.fermer()
    assert not seule, "la visite part seule alors que l'appareil demande moins d'animations"
    noms = [v["nom"] for v in r["vu"] if v["nom"]]
    voulus = [q["nom"]["fr"] for q in META_PAGE.get("lieux", [])] or ["Fosse 1", "Courant"]      # un spot sans fosse présente ses lieux mesurés
    assert set(voulus) <= set(noms) and not r["on"], sorted(set(noms))


# ---------------------------------------------------------------- tout cacher (bouton « … »)

CACHE_3D = ["#diveHead", "#hud", "#side", "#eau", "#diveDock", "#credit"]            # ce que « Tout cacher » cache dans la 3D (et la légende de la visite, les panneaux)
GARDE_3D = ["#stick", "#bUp", "#bDown"]             # ce qui reste pour continuer à naviguer (et « … », qui ramène tout)
HABILLAGE_CARTE = ["#mapHead", "#mapScale", "#mapLegend", "#mapDock"]   # ce que « Tout cacher » cache sur la carte
A_PORTEE = """sel => [...document.querySelectorAll(sel)].filter(b => { if(!b.offsetParent && getComputedStyle(b).position !== 'fixed') return false; const r = b.getBoundingClientRect(), e = document.elementFromPoint(r.left + r.width/2, r.top + r.height/2);
    return !(e && (e === b || b.contains(e))); }).map(b => b.textContent.trim() || b.id)"""


@essai
def un_oeil_toujours_a_l_ecran_cache_tout_puis_fait_tout_revenir(nav):
    # Demande du 14/12/2026 : pouvoir tout cacher. Un œil barré au-dessus des flèches, à droite,
    # toujours à l'écran (Clément, 22/12/2026, 20 h 52), cache tout, puis ramène tout.
    p = Page(nav, locale="fr-BE", taille=(390, 844))
    avant = p.pg.is_visible("#bHide")
    p.pg.click("#bHide")
    r = p.js("""(() => { const q = id => document.getElementById(id).getBoundingClientRect(), h = q('bHide'), u = q('bUp'), b = document.getElementById('bHide');
        return {texte: b.textContent.trim(), points: b.querySelectorAll('circle').length, nom: b.getAttribute('aria-label'),
                bas: h.bottom, hautFleche: u.top, droite: h.right, gaucheFleche: u.left, droiteFleche: u.right, large: innerWidth, haut: innerHeight}; })()""")
    p.fermer()
    assert avant, "le bouton pour tout cacher n'est pas à l'écran"
    assert (r["texte"], r["points"], r["nom"]) == ("", 1, "Tout afficher"), "bouton : texte %r, %d points, nom %r" % (r["texte"], r["points"], r["nom"])
    assert r["bas"] <= r["hautFleche"] and r["hautFleche"] - r["bas"] < 24, "le bouton finit à %.0f px, la flèche Haut commence à %.0f px" % (r["bas"], r["hautFleche"])
    assert r["gaucheFleche"] - 1 <= r["droite"] <= r["droiteFleche"] + 1 and r["bas"] > r["haut"] / 2, "le bouton n'est pas en bas à droite, dans la colonne des flèches : %s" % r


@essai
def trois_points_cache_tout_sauf_la_manette_et_les_fleches(nav):
    p = Page(nav, locale="fr-BE", taille=(390, 844))
    p.pg.click("#bInfo")                       # un panneau ouvert doit disparaître aussi
    p.js("document.getElementById('bHide').click()")
    encore = [s for s in CACHE_3D + ["#caption", "#intro", "#info", "#diveMoreP"] if p.pg.is_visible(s)]
    garde = [s for s in GARDE_3D + ["#bHide"] if not p.pg.is_visible(s)]
    p.pg.click("#bHide")
    revenu = [s for s in CACHE_3D + GARDE_3D if not p.pg.is_visible(s)]
    p.fermer()
    assert encore == [], "encore à l'écran après « Tout cacher » : %s" % encore
    assert garde == [], "disparus alors qu'ils servent à naviguer ou à revenir : %s" % garde
    assert revenu == [], "après « … », manquent : %s" % revenu


@essai
def ecran_nu_on_navigue_toujours(nav):
    # Tout caché, la manette va toujours à 3 fois l'ancienne vitesse à fond (24,6 m en 2 s), la flèche Haut fait monter, le doigt tourne le regard.
    p = Page(nav, locale="fr-BE", taille=(390, 844))
    p.pg.click("#bHide")
    p.pg.wait_for_timeout(400)                 # la manette descend en un quart de seconde
    p.pose(COULOIR["x"], COULOIR["z"], 2.0, COULOIR["yaw"])
    d = p.manette(56, 2)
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
def visite_part_a_l_ouverture_de_la_3d_sauf_endroit_choisi(nav):
    # Clément, 22/12/2026, 21 h 05 : « dès que tu lances la 3D, la visite se met en marche, l'eau commence à descendre ; dès qu'on bouge on sort ».
    p = Page(nav, locale="fr-BE", taille=(390, 844), vue="map")
    p.js("window.__VISITE__ = true")
    p.js("location.hash = '3d'")
    p.pg.wait_for_function("window.__scene__ && __scene__.S.ready", timeout=240000)
    p.pg.wait_for_timeout(300)
    entiere, veut = p.js("__scene__.TOUR.on"), p.js("__scene__.S.want")
    p.pg.mouse.click(200, 400)
    apres = p.js("__scene__.TOUR.on")
    p.pg.click("#bMap")
    p.attendre("map")
    p.pg.click("#mapPits")
    p.pg.click('#mapPitsP [data-n="1"]')
    p.pg.click("#mapDive")
    p.pg.wait_for_timeout(500)
    fosse = p.js("__scene__.TOUR.on")
    p.fermer()
    assert entiere and veut == 2 and not apres and not fosse, (entiere, veut, apres, fosse)


@essai
def visite_plein_ecran_puis_tout_revient(nav):
    # Clément, 22/12/2026, 20 h 59 : « quand tu lances la visite, l'eau diminue et tout disparaît ».
    p = Page(nav, locale="fr-BE", taille=(390, 844))
    vus = "[...document.querySelectorAll('#dive > *')].filter(e => e.id !== 'gl' && e.getBoundingClientRect().height && getComputedStyle(e).visibility === 'visible' && +getComputedStyle(e).opacity > 0.01).map(e => e.id)"
    p.pg.click("#bTour")
    p.avance(5)
    p.pg.wait_for_timeout(700)
    pendant, a, vide = p.js(vus), p.etat(), p.js("S.level >= dryLevel() - 1e-6")
    p.pg.mouse.click(200, 700)
    p.pg.wait_for_timeout(700)
    apres, b = p.js(vus), p.etat()
    p.fermer()
    assert a["tour"] and vide and set(pendant) <= {"titre"}, "pendant la visite, encore à l'écran : %s, eau %s" % (pendant, a["water"])
    assert not b["tour"] and "diveDock" in apres and "stick" in apres, "après un toucher : %s" % apres


@essai
def trois_points_sur_la_carte_qui_prend_alors_tout_l_ecran(nav):
    p = Page(nav, locale="fr-BE", vue="map")
    assert p.js("!!document.getElementById('mapHide')"), "pas de bouton pour tout cacher sur la carte"
    # Les polices arrivent parfois après le premier cadrage de la carte : on recadre une fois qu'elles sont là, pour comparer à mesures égales.
    p.js("document.fonts.ready.then(() => window.dispatchEvent(new Event('resize')))")
    p.pg.wait_for_timeout(200)
    s0 = p.js("__map__.MAP.s")
    avant = p.pg.is_visible("#mapHide")
    p.pg.click("#mapHide")
    p.pg.wait_for_timeout(200)
    cache = [s for s in HABILLAGE_CARTE + ["#mapRead"] if p.pg.is_visible(s)]
    reste, nom, s1 = p.pg.is_visible("#mapHide"), p.js("document.getElementById('mapHide').getAttribute('aria-label')"), p.js("__map__.MAP.s")
    p.pg.click("#mapHide")
    p.pg.wait_for_timeout(200)
    revenu, s2 = [s for s in HABILLAGE_CARTE if not p.pg.is_visible(s)], p.js("__map__.MAP.s")
    p.fermer()
    assert avant, "le bouton pour tout cacher n'est pas à l'écran"
    assert cache == [] and reste and nom == "Tout afficher", "après « … » : encore à l'écran %s, bouton resté = %s, nom %r" % (cache, reste, nom)
    assert s1 > s0 * 1.05, "la carte n'a pas grandi : échelle %.3f avant, %.3f écran nu" % (s0, s1)
    assert revenu == [] and abs(s2 - s0) < 1e-6, "après un second appui : manquent %s, échelle %.3f (%.3f au départ)" % (revenu, s2, s0)


@essai
def petit_telephone_tous_les_boutons_du_cadre_sont_a_portee(nav):
    # 320 x 568 : le plus petit écran courant. En français, le bouton de langue passait sous la mini-carte.
    p = Page(nav, locale="fr-BE", taille=(320, 568))
    caches = p.js(A_PORTEE, "#diveHead button, #diveDock button, #eau button, #lift button")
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
    caches = p.js(A_PORTEE, "#mapTools button, #mapHead button, #mapDock button")
    p.fermer()
    assert caches == [], "boutons de la carte recouverts ou hors de l'écran : %s" % caches


@essai
def telephones_commandes_de_la_3d_ne_se_recouvrent_pas(nav):
    # Sur un petit écran debout et sur un téléphone couché : manette, flèches, eau, bandeau, cadre et mini-carte, tout reste à portée de doigt.
    rate = []
    zones = ["#stick", "#lift", "#eau", "#diveDock", "#hud", "#mini", "#diveHead"]
    for taille in ((320, 568), (390, 844), (844, 390)):
        p = Page(nav, locale="fr-BE", taille=taille)
        caches = p.js(A_PORTEE, "#lift button, #eau button, #diveDock button, #diveHead button")
        dessus = p.js("""Z => { const q = s => document.querySelector(s).getBoundingClientRect(), out = [];
            Z.forEach((a, i) => Z.slice(i + 1).forEach(b => { const A = q(a), B = q(b); if(A.left < B.right - 0.5 && A.right > B.left + 0.5 && A.top < B.bottom - 0.5 && A.bottom > B.top + 0.5) out.push(a + ' sur ' + b); })); return out; }""", zones)
        p.fermer()
        if caches or dessus:
            rate.append("%d x %d : boutons recouverts %s, croisements %s" % (taille[0], taille[1], caches, dessus))
    assert not rate, " ; ".join(rate)


# ---------------------------------------------------------------- langues

RELEVE = r"""() => { const vus = new Set(), racine = document.documentElement;
  const ajoute = t => { t = (t || '').replace(/\s+/g, ' ').trim(); if(t) vus.add(t); };
  const autreLangue = e => { const l = e.closest('[lang]'); return l && l !== racine; };     // un bouton écrit exprès dans l'autre langue
  const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  for(let n = w.nextNode(); n; n = w.nextNode()){ const p = n.parentElement; if(p && !p.closest('script, style') && !autreLangue(p)) ajoute(n.nodeValue); }
  for(const a of ['aria-label', 'alt', 'title']) for(const e of document.querySelectorAll('[' + a + ']')) if(!autreLangue(e)) ajoute(e.getAttribute(a));
  return [...vus]; }"""
BOUTONS = "[...document.querySelectorAll('#diveDock button, #eau button, #tools button')].map(b => (b.querySelector('b') || b).textContent.replace(/\\s+/g, ' ').trim())"
BOUTONS_EN = ["Clear", "Tinted", "Empty", "Tour from the start", "Overview", "On the bed", "Lamp", "Invert X", "Invert Y", "Sources & limits", "How to use this page", "Français", "Pits", "Zones", "Layers", "More"]
BOUTONS_FR = ["Claire", "Teintée", "Vide", "Visite depuis le début", "Vue d'ensemble", "Au fond", "Lampe", "Inverser X", "Inverser Y", "Sources et limites", "Mode d'emploi", "English", "Fosses", "Zones", "Couches", "Plus"]
GRADUATIONS_EN = "≤ −1.5 m−1.0 m−0.5 m0.0 m+0.5 m+1.0 m≥ +1.5 m"
GRADUATIONS_FR = "≤ −1,5 m−1,0 m−0,5 m0,0 m+0,5 m+1,0 m≥ +1,5 m"
# Mots anglais qui n'existent pas en français : aucun ne doit rester quand la page est en français.
ANGLAIS = """the The and of to from with Tour tour Overview bed Bed Water water Lamp Home Map Loading Close below above level Data
Contour lines Whole See deeper shallower metres Move Up Down Stick Take Dive Stay Going Your turn features bank frame off clear murky drained
Invert every usual riverbed Riverbed survey Pick view Fly Drag Tap Views Language is are it at in for under over Hide Show all""".split()      # « spot » : mot du français des pêcheurs, « Demander un spot »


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
    referme(p, "#mapMoreP")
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
    for b in ("#bTint", "#bEmpty", "#bClear", "#bLamp", "#bLamp", "#bInvertX", "#bInvertX", "#bInvert", "#bInvert"):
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
    assert p.js("!!document.querySelector('.hm-top .langues [data-lang=fr]')"), "pas de bouton de langue sur l'accueil"
    p.pg.click(".hm-top .langues [data-lang=fr]")
    accueil = (p.texte("#homeTitle"), p.texte("#goMap b i"))
    p.pg.click("#goMap")
    p.attendre("map")
    carte = (p.texte("#mapTitle"), p.js("document.getElementById('mapFit').getAttribute('aria-label')"), p.texte("#mapTicks"))
    p.pg.click("#mapDive")
    p.attendre("3d")
    boutons = p.js(BOUTONS)
    p.fermer()
    assert accueil == ("Confluence Sambre–Meuse", "Carte"), "accueil : %s" % (accueil,)
    assert carte == ("Confluence Sambre–Meuse", "Carte entière", GRADUATIONS_FR), "carte : %s" % (carte,)
    assert boutons == BOUTONS_FR, "3D : %s" % boutons


@essai
def langue_choisie_retenue_au_rechargement(nav):
    p = Page(nav, locale="en-GB", vue="")
    assert p.js("!!document.querySelector('.hm-top .langues [data-lang=fr]')"), "pas de bouton de langue sur l'accueil"
    p.pg.click(".hm-top .langues [data-lang=fr]")
    p.ouvrir()
    titre = p.texte("#homeTitle")
    p.fermer()
    assert titre == "Confluence Sambre–Meuse", "après rechargement : %r" % titre


@essai
def langue_changee_dans_la_3d_sans_perdre_la_vue(nav):
    p = Page(nav, locale="en-GB")
    assert p.js("!!document.querySelector('#diveMoreP .langues')"), "pas de bouton de langue dans la 3D"
    p.pose(COULOIR["x"], COULOIR["z"], 2.0, COULOIR["yaw"])
    p.eau("teintée")
    a = p.etat()
    p.pg.click("#diveMoreP .langues [aria-pressed=false]")
    fr = (p.js(BOUTONS), p.texte("#hudBed"))
    b = p.etat()
    p.pg.click("#diveMoreP .langues [aria-pressed=false]")
    en = p.js(BOUTONS)
    p.fermer()
    assert fr[0] == BOUTONS_FR, "en français : %s" % fr[0]
    assert re.fullmatch(r"\d,\d m sous la surface", fr[1]), "profondeur affichée en français : %r" % fr[1]
    assert (a["x"], a["z"], a["eyes"], a["water"]) == (b["x"], b["z"], b["eyes"], b["water"]), "la vue a bougé : %s -> %s" % (a, b)
    assert en == BOUTONS_EN, "retour en anglais : %s" % en


@essai
def carte_bouton_de_langue_et_nombres(nav):
    p = Page(nav, locale="en-GB", vue="map")
    assert p.js("!!document.querySelector('#mapMoreP .langues')"), "pas de bouton de langue sur la carte"
    touche_la_carte(p)
    en = (p.texte("#mapTicks"), p.texte("#mapRead"))
    p.pg.click("#mapMoreP .langues [aria-pressed=false]")              # ouvrir un tiroir enlève la lecture : on touche de nouveau, après le délai du double toucher
    referme(p, "#mapMoreP")
    p.pg.wait_for_timeout(400)
    touche_la_carte(p)
    fr = (p.texte("#mapTicks"), p.texte("#mapLines b"), p.texte("#mapRead"))
    p.fermer()
    assert en[0] == GRADUATIONS_EN, "graduations en anglais : %r" % en[0]
    assert re.fullmatch(r"\d\.\d m deep[−+]\d\.\d\d m from the median bedDive hereSection here", en[1]), "lecture en anglais : %r" % en[1]
    assert fr[:2] == (GRADUATIONS_FR, "Lignes de niveau"), "en français : %s" % (fr[:2],)
    assert re.fullmatch(r"\d,\d m de fond[−+]\d,\d\d m par rapport au fond médianPlonger iciCoupe ici", fr[2]), "lecture en français : %r" % fr[2]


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
    for vue, attendu in (("accueil", "Choisissez une vue."), ("carte", "Lignes de niveau"), ("3d", "sous la surface"), ("3d", "Vos yeux")):
        assert any(attendu in t for t in tout[vue]), "%s : texte français attendu absent : %r" % (vue, attendu)


@essai
def langue_changee_pendant_la_visite_sans_l_arreter(nav):
    p = Page(nav, locale="en-GB")
    p.pg.click("#bTour")
    p.js("layLoad()")
    p.avance(10.5)
    p.js("document.querySelector('#diveMoreP .langues [aria-pressed=false]').click()")
    p.avance(1.8)
    e, bouton, titre = p.etat(), p.texte("#bTour"), p.js("__t.titre()")
    p.fermer()
    assert e["tour"], "la visite s'est arrêtée au changement de langue"
    assert (bouton, titre) == ("Visite", "Fosse 1"), "bouton et titre pendant la visite : %r, %r" % (bouton, titre)


@essai
def carte_deja_ouverte_puis_langue_changee_dans_la_3d(nav):
    p = Page(nav, locale="en-GB", vue="map")
    p.pg.click("#mapDive")
    p.attendre("3d")
    p.pg.click("#diveMoreP .langues [aria-pressed=false]")
    p.pg.click("#bMap")
    p.pg.wait_for_timeout(300)
    vu = (p.texte("#mapTicks"), p.texte("#mapTitle"), p.texte("#mapLines b"))
    p.fermer()
    assert vu == (GRADUATIONS_FR, "Confluence Sambre–Meuse", "Lignes de niveau"), "carte après retour : %s" % (vu,)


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
AJOUTS_VOULUS = ["move around; push further to go faster", "Surface", "surface", "Three layers of water, at the surface, mid-depth and near the bottom, on one scale, so the bottom looks slower. Tick one or more. Arrows move faster where the flow is stronger and turn back in return currents; at the surface, boils push them sideways; no figures are shown.", "Language", "Depths multiplied by 3 to make the relief easier to read",
                 "Hide all", "Show all",      # boutons « tout cacher » et « tout afficher », ajoutés le 14/12/2026
                 "How to use this page", "Map, 3D, layers, settings: what each one is for", "?", "not found here", "Fishing rules", "§", "official", "What is allowed and what is not"]   # « ? » : pastille du bouton du mode d'emploi (17/12/2026)      # lien vers le mode d'emploi, ajouté le 17/12/2026 (demande de Clément)



# ================================================================ mode d'emploi (17/12/2026, demande de Clément)

@essai
def accueil_mode_d_emploi_dans_la_langue_choisie_et_retour(nav):
    for locale, code in (("fr-BE", "fr"), ("en-GB", "en")):
        p = Page(nav, locale=locale, vue="")
        assert p.js("!!document.getElementById('goGuide')"), "pas de lien vers le mode d'emploi sur l'accueil (%s)" % locale
        p.pg.click("#goGuide")
        vu = p.js("""(() => { const g = document.getElementById('guide'); const a = [...g.querySelectorAll('article')].filter(x => x.offsetParent !== null);
                    return [!g.hidden, location.hash, a.map(x => x.dataset.lang), a[0] ? a[0].innerText.length : 0,
                            [...g.querySelectorAll('article[data-lang="' + document.documentElement.lang + '"] h2')].length]; })()""")
        p.pg.click("#guideBack")
        retour = p.js("!document.getElementById('home').hidden && document.getElementById('guide').hidden")
        p.fermer()
        assert vu[0] and vu[1] == "#guide" and vu[2] == [code] and vu[3] > 2500 and vu[4] >= 6 and retour, \
            "mode d'emploi en %s : %s ; retour à l'accueil : %s" % (locale, vu, retour)


@essai
def accueil_mode_d_emploi_bien_visible(nav):
    """17/12/2026, Clément : « faut qu'il soit plus visible, là il passe inaperçu ». Grande ligne,
    avec un texte qui dit ce qu'on y trouve, visible sans faire défiler sur téléphone debout (accueil « Rivière vidée », 22/12/2026)."""
    vus = {}
    for locale, taille in (("fr-BE", (390, 844)), ("en-GB", (390, 844)), ("fr-BE", (844, 390)), ("fr-BE", (320, 568))):
        p = Page(nav, locale=locale, taille=taille, vue="")
        vus[(locale, taille)] = p.js("""(() => { const b = document.getElementById('goGuide'), r = b.getBoundingClientRect(), s = getComputedStyle(b);
            const fond = s.backgroundColor.match(/[\\d.]+/g).map(Number), sous = b.querySelector('small');
            return {alpha: fond.length > 3 ? fond[3] : 1, rouge: fond[0], vert: fond[1], h: Math.round(r.height), w: Math.round(r.width),
                    bas: Math.round(r.bottom), vh: innerHeight, vw: innerWidth, titre: (b.querySelector('b') || b).textContent.trim(),
                    sous: sous && sous.offsetParent !== null ? sous.textContent.trim() : ''}; })()""")
        p.fermer()
    for (locale, taille), v in vus.items():
        assert v["h"] >= 44 and v["w"] >= 100, "%s %s : trop petit : %s" % (locale, taille, v)      # 22/12/2026 : style « Rivière vidée », plus de bouton ambre
    debout_fr, debout_en = vus[("fr-BE", (390, 844))], vus[("en-GB", (390, 844))]
    assert debout_fr["titre"] == "Mode d'emploi" and debout_en["titre"] == "How to use this page", (debout_fr, debout_en)
    assert debout_fr["bas"] <= debout_fr["vh"], "debout, le bouton doit se voir sans défiler : %s" % debout_fr


@essai
def mode_d_emploi_bouton_de_langue_dans_sa_barre(nav):
    """17/12/2026, Clément : « pas possibilité de le mettre en anglais ». Le bouton propose l'autre langue, écrite dans cette langue."""
    p = Page(nav, locale="fr-BE", vue="")
    p.pg.click("#goGuide")
    assert p.js("!!document.querySelector('#guide .gbar .langues')"), "pas de bouton de langue dans la barre du mode d'emploi"
    lire = """(() => { const a = [...document.querySelectorAll('#guide article')].filter(x => x.offsetParent !== null);
               const b = document.querySelector('#guide .gbar .langues [aria-pressed=false]'), r = b.getBoundingClientRect();
               return [document.documentElement.lang, a.map(x => x.dataset.lang), b.textContent.trim(), b.lang, r.top < 80 && r.width > 0, location.hash]; })()"""
    avant = p.js(lire)
    p.pg.click("#guide .gbar .langues [aria-pressed=false]")
    apres = p.js(lire)
    garde = p.js("localStorage.getItem('riverbed.lang')")
    p.pg.click("#guide .gbar .langues [aria-pressed=false]")
    retour = p.js(lire)
    p.fermer()
    assert avant == ["fr", ["fr"], "EN", "en", True, "#guide"], "avant : %s" % avant
    assert apres == ["en", ["en"], "FR", "fr", True, "#guide"] and garde == "en", "après un appui : %s, langue gardée %s" % (apres, garde)
    assert retour == avant, "après deux appuis : %s" % retour


@essai
def mode_d_emploi_complet_sommaire_images_et_sections(nav):
    """Le manuel détaillé : sommaire qui mène à chaque partie, captures chargées et dans la langue du texte, parties attendues."""
    for locale, code in (("fr-BE", "fr"), ("en-GB", "en")):
        p = Page(nav, locale=locale, vue="")
        p.pg.click("#goGuide")
        p.js("""Promise.all([...document.querySelectorAll('#guide article[data-lang="%s"] img')].map(i => (i.loading = 'eager', i.decode().catch(() => null))))""" % code)
        vu = p.js("""(code => { const a = document.querySelector('#guide article[data-lang="' + code + '"]');
            const liens = [...a.querySelectorAll('nav.gtoc a')].map(l => l.getAttribute('href'));
            const cibles = liens.map(h => !!(h && h.startsWith('#g') && a.querySelector(h)));
            const imgs = [...a.querySelectorAll('figure img')].map(i => [i.getAttribute('src'), i.naturalWidth, (i.getAttribute('alt') || '').length]);
            return {liens: liens.length, cibles: cibles.every(x => x), h2: a.querySelectorAll('h2').length, ids: [...a.querySelectorAll('h2[id]')].map(h => h.id),
                    imgs, tables: a.querySelectorAll('table').length, mots: a.innerText.split(/\\s+/).length, svg: a.querySelectorAll('svg').length}; })""", code)
        cible = p.js("""(code => { const a = document.querySelector('#guide article[data-lang="' + code + '"]'), l = a.querySelector('nav.gtoc a[href="#g-couches-' + code + '"]');
            if(!l) return null; l.click(); return new Promise(ok => setTimeout(() => ok([location.hash, Math.round(a.querySelector('#g-couches-' + code).getBoundingClientRect().top)]), 400)); })""", code)
        p.fermer()
        assert vu["liens"] >= 10 and vu["cibles"] and vu["h2"] >= 10, "%s : sommaire %s" % (code, {k: vu[k] for k in ("liens", "cibles", "h2", "ids")})
        assert len(vu["imgs"]) >= 5 and all(n > 300 and al > 10 and s.endswith("-" + code + ".jpg") for s, n, al in vu["imgs"]), "%s : captures %s" % (code, vu["imgs"])
        assert vu["tables"] >= 3 and vu["svg"] >= 1 and vu["mots"] > 3500, "%s : tableaux %d, schémas %d, mots %d" % (code, vu["tables"], vu["svg"], vu["mots"])
        assert cible and cible[0] == "#guide" and 0 <= cible[1] < 140, "%s : un lien du sommaire doit amener à sa partie sans quitter le mode d'emploi : %s" % (code, cible)

class Saute(Exception):
    pass


# ================================================================ couches, situations, point GPS (16-17/12/2026)
# Les valeurs attendues viennent des fichiers du site (META.layers et images de couche), lus ici sans passer par la page :
# les essais valent donc pour les données d'essai comme pour les vraies couches. Un essai qui cherche un contre-courant
# est sauté quand les données n'en contiennent aucun.

SITUATIONS = ["etiage", "normal", "crue", "grosse_crue"]
SITS_FR = ["Étiage", "Débit normal", "Crue", "Grosse crue"]
SITS_EN = ["Low water", "Normal flow", "Flood", "Major flood"]
NOMS_FR = {"courant": "Courant", "cisaillement": "Ligne de cisaillement", "carnassiers": "Carnassiers", "reglementation": "Réglementation", "egouts": "Arrivées d'égouts", "bassins": "Arrivées de bassins d'orage", "reperes": "Mes repères"}
NOMS_EN = {"courant": "Current", "cisaillement": "Shear line", "carnassiers": "Predators", "reglementation": "Fishing rules", "egouts": "Sewer outlets", "bassins": "Storm basin outlets", "reperes": "My waypoints"}
ORDRE = ["courant", "cisaillement", "carnassiers", "reglementation", "egouts", "bassins", "reperes"]      # « cisaillement » : couche du contrat V2 (17/12), absente des anciennes données
ESPECES = "brochet sandre perche silure aspe black-bass truite chevesne anguille pike zander walleye perch catfish wels asp bass trout chub eel".split()
# Mots français qui n'existent pas en anglais : aucun ne doit rester quand la page est en anglais.
FRANCAIS = """Couches Courant Carnassiers tendance Tendance hypothèse Hypothèse Arrivées arrivée égouts bassins orage repères repère Repère Étiage Débit
Crue crue calme moyen tire contre-courant abritée Copier Copié Garder Gardé Supprimer Fermer Appui Plans le la les des du et une dans pour sur avec aucune
données cadre carte niveau fond rivière berge ici""".split()
PLAFONDS = {"c2": 900, "k2": 900, "c3": 3000, "k3": 1500}    # traits et points sur la carte, particules et points dans la 3D


def meta_du_site(html=None):
    html = html or open(os.path.join(SITE, "index.html"), encoding="utf-8").read()
    m = re.search(r"const META = (\{.*?\});\nconst \$ = ", html, re.S)
    if not m and "const META = LIEU.meta" in html:
        raise Saute("page commune des biefs : META est dans lieu/<id>/meta.js (voir essais_biefs.py)")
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
    return ("#mapLay", "#mapPanel", "#mapPanel .laykey") if vue == "map" else ("#bLay", "#divePanel", "#divePanel .laykey")


def referme(p, panneau):
    """Une ligne de mots se referme par le bouton qui l'a ouverte (23/12/2026 : plus de croix, plus de cadre)."""
    if p.pg.is_visible(panneau):
        p._clic("#" + p.js("s => document.querySelector('[aria-controls=\"' + s.slice(1) + '\"]').id", panneau))


def commande(vue, i):
    """Le mot d'une couche : carnassiers et cisaillement sont dans « Zones », le reste dans « Couches » (23/12/2026)."""
    v = "map" if vue == "map" else "dive"
    return "#%sZonesP [data-zone=cisaillement], #%sZonesP [data-layer=cisaillement]" % (v, v) if i == "cisaillement" else "#%sZonesP [data-layer=carnassiers], #%sPanel [data-layer=carnassiers]" % (v, v) if i == "carnassiers" else "#%sPanel [data-layer=%s]" % (v, i)


def allume(p, vue, *ids, ferme=True):
    """Touche le mot de chaque couche demandée, par de vrais clics, referme, attend les images de couche."""
    bouton, panneau, _ = panneau_de(vue)
    for i in ids:
        p.pg.click(commande(vue, i))
    if ferme:
        for s in p.js("[...document.querySelectorAll('.laypanel:not([hidden])')].map(e => e.id)"):
            referme(p, "#" + s)
    elif not p.pg.is_visible(panneau):
        p.pg.click(bouton)
    p.pg.wait_for_function("__lay__.pret()", timeout=60000)
    if vue != "map":
        p.avance(0.05)


def nappes(p, panneau, voulues):
    """Coche exactement les nappes voulues (cases Surface, Mi-hauteur, Fond depuis le 17/12/2026, 20 h), par de vrais clics."""
    for _ in range(4):
        etat = {b[0]: b[1] == "true" for b in p.js("s => [...document.querySelectorAll(s + ' [data-nappe]')].map(b => [b.dataset.nappe, b.getAttribute('aria-checked')])", panneau)}
        a_cocher = [n for n in voulues if not etat.get(n)]
        a_decocher = [n for n, on in etat.items() if on and n not in voulues]
        if not a_cocher and not a_decocher:
            return
        p.pg.click("%s [data-nappe=%s]" % (panneau, (a_cocher or a_decocher)[0]))
    raise AssertionError("nappes %s impossibles à cocher dans %s" % (voulues, panneau))


def situation(p, vue, sit):
    """Le débit se choisit sous « Simulation », toujours offert depuis le 23/12/2026."""
    bouton, panneau, _ = panneau_de(vue)
    p.pg.click("%s [role=radio][data-sit=%s]" % (panneau, sit))
    referme(p, panneau)
    p.pg.wait_for_function("__lay__.pret()", timeout=60000)


def interrupteurs(p, panneau):
    return p.js("s => [...document.querySelectorAll(s + ' [role=switch]')].map(b => [b.dataset.layer, b.textContent.trim(), b.getAttribute('aria-checked')])", panneau)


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
    carte = (p.texte("#mapLay"), p.pg.is_visible("#mapPanel"), interrupteurs(p, "#mapPanel"), p.js("__lay__.etat()"), p.js("__lay__.encre()"), p.pg.is_visible("#mapPanel .laykey"))
    p.pg.click("#mapDive")
    p.attendre("3d")
    trois = (p.texte("#bLay"), p.pg.is_visible("#divePanel"), interrupteurs(p, "#divePanel"), p.js("__lay__.etat()"), p.js("__lay__.objets3d()"), p.pg.is_visible("#divePanel .laykey"))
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
    attendus = [i for i in ("courant", "reglementation", "reperes", "egouts", "bassins") if i == "reperes" or i in L]      # carnassiers et cisaillement sont dans « Zones » (23/12/2026)
    noms_courts = {"fr-BE": {"egouts": "Égouts", "bassins": "Bassins d'orage"}, "en-GB": {"egouts": "Sewers", "bassins": "Storm basins"}}
    vus = {}
    for locale, noms in (("fr-BE", NOMS_FR), ("en-GB", NOMS_EN)):
        p = Page(nav, locale=locale, vue="map")
        exige(p)
        allume(p, "map", "courant")
        carte = interrupteurs(p, "#mapPanel")
        p.pg.click("#mapDive")
        p.attendre("3d")
        vus[locale] = (carte, interrupteurs(p, "#divePanel"), [[i, noms_courts[locale].get(i, noms[i]), "true" if i == "courant" else "false"] for i in attendus], p.erreurs)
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
    une = ([e[0] for e in interrupteurs(p, "#divePanel")], p.erreurs, p.js("document.querySelectorAll('[data-layer=carnassiers]').length"))
    p.fermer()
    p = PageModifiee(nav, changer_meta(lambda meta: meta.pop("layers")), locale="fr-BE", vue="map")
    exige(p)
    aucune = ([e[0] for e in interrupteurs(p, "#mapPanel")], p.js("document.querySelectorAll('#mapPanel [role=radio]').length"), p.pg.is_visible("#mapLay"), p.erreurs)
    p.fermer()
    assert une[0] == ["courant", "reglementation", "reperes", "egouts", "bassins"] and une[1] == [] and une[2] == 0, "sans la couche Carnassiers dans META : %s" % (une,)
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
    p.pg.click("#diveMoreP .langues [aria-pressed=false]")
    anglais = p.js("[...document.querySelectorAll('#divePanel [role=radio]')].map(b => b.textContent.trim())")
    erreurs = p.erreurs
    p.fermer()
    assert choix == [[s, ["Étiage", "Normal", "Crue", "Grosse crue"][k], "true" if s == "normal" else "false"] for k, s in enumerate(SITUATIONS)], "choix du sélecteur : %s" % choix
    for k, s in enumerate(SITUATIONS):
        assert vus[s] == attendu[k], "situation %s : la page lit %s, les images donnent %s" % (s, vus[s], attendu[k])
    assert len({json.dumps(v) for v in vus.values()}) == 4, "deux situations donnent les mêmes couches : %s" % vus
    assert trois == (["grosse_crue"], "grosse_crue") and anglais == ["Low", "Normal", "Flood", "Major flood"], "dans la 3D : %s ; en anglais : %s" % (trois, anglais)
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
    vu = (p.js("document.querySelectorAll('.laypanel [role=radio]').length"), p.js("__lay__.etat().sit"), p.js("__lay__.signature()"), p.js("__lay__.etat().n2"), p.erreurs)
    p.fermer()
    assert vu[0] == 0 and vu[1] == "normal", "sans le bloc : %d boutons de situation, situation %r" % (vu[0], vu[1])
    assert vu[2] == {"courant": int(couche(L["courant"]["png"])[h2:2*h2, :, 2].sum()), "carnassiers": int(couche(L["carnassiers"]["png"])[h2:2*h2, :, 0].sum())}, "couches lues : %s" % vu[2]
    assert vu[3]["courant"] > 0 and vu[3]["carnassiers"] > 0 and vu[4] == [], "sans le bloc : dessin %s, erreurs %s" % (vu[3], vu[4])


@essai
def trois_points_cache_aussi_le_panneau_et_les_legendes(nav):
    p = Page(nav, locale="fr-BE", taille=(1200, 750))
    exige(p)
    allume(p, "3d", "courant", "carnassiers", ferme=False)
    avant = [s for s in ("#divePanel", "#divePanel .laykey", "#bLay") if not p.pg.is_visible(s)]
    p.js("document.getElementById('bHide').click()")
    cache = [s for s in ("#divePanel", "#divePanel .laykey", "#bLay", "#diveRead") if p.pg.is_visible(s)]
    garde = [s for s in GARDE_3D if not p.pg.is_visible(s)]
    couches = (p.js("__lay__.etat().on"), p.js("__lay__.objets3d()"))
    p.js("document.getElementById('bHide').click()")
    revenu = [s for s in ("#diveHead", "#bLay") if not p.pg.is_visible(s)]      # le tiroir, lui, se ferme (22/12/2026)
    p.pg.click("#bMap")
    p.attendre("map")
    p.pg.click("#mapLay")
    carte_avant = [s for s in ("#mapPanel", "#mapPanel .laykey") if not p.pg.is_visible(s)]
    p.js("document.getElementById('mapHide').click()")
    p.pg.wait_for_timeout(200)
    carte_cache = [s for s in ("#mapPanel", "#mapPanel .laykey", "#mapLay") if p.pg.is_visible(s)]
    encre = p.js("__lay__.encre()")
    erreurs = p.erreurs
    p.fermer()
    assert avant == [] and carte_avant == [], "avant « … », manquent : %s (3D), %s (carte)" % (avant, carte_avant)
    assert cache == [] and garde == [], "3D après « … » : encore à l'écran %s, disparus %s" % (cache, garde)
    assert couches[0]["courant"] and couches[0]["carnassiers"] and "courant" in couches[1], "les couches elles-mêmes doivent rester dessinées : %s" % (couches,)
    assert revenu == [], "après un second appui, manquent : %s" % revenu
    assert carte_cache == [] and encre > 0, "carte après « … » : encore à l'écran %s, couches dessinées sur %d pixels" % (carte_cache, encre)
    assert erreurs == [], erreurs


A_PORTEE_LIGNE = """sel => [...document.querySelectorAll(sel)].filter(b => { if(!b.offsetParent) return false; const r = b.getBoundingClientRect(), f = b.closest('.file'), x = r.left + r.width/2;
    if(f){ const q = f.getBoundingClientRect(); if(x < q.left || x > q.right) return false; }      // un mot plus loin dans la ligne : on la fait glisser
    const e = document.elementFromPoint(x, r.top + r.height/2); return !(e && (e === b || b.contains(e))); }).map(b => b.textContent.trim() || b.id)"""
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
                caches = p.js(A_PORTEE, "#diveDock button, #lift button, #eau button, #diveHead button")
                dessus = p.js("(c => { const f = %s; return f('#divePanel .laykey', '#stick, #lift, #eau, #diveDock, #mini, #diveHead'); })()" % CROISE)
                dehors = [s for s in ("#bLay",) + (("#divePanel .laykey",) if etape != "fermé" else ()) if not p.js(DANS_L_ECRAN, s)]
                if caches or dessus or dehors:
                    rate.append("%s, 3D, %s : recouverts %s, croisements %s, hors écran %s" % (nom, etape, caches, dessus, dehors))
            p.pg.click("#bMap")
            p.attendre("map")
            p.js("document.fonts.ready.then(() => window.dispatchEvent(new Event('resize')))")
            p.pg.wait_for_timeout(250)
            caches = p.js(A_PORTEE, "#mapTools button, #mapHead button, #mapDock button")
            dessus = p.js("(c => { const f = %s; return f('#mapPanel .laykey', '#mapScale, #mapLegend, #mapDock, #mapHead'); })()" % CROISE)
            dehors = [s for s in ("#mapLay", "#mapPanel .laykey") if not p.js(DANS_L_ECRAN, s)]
            if caches or dessus or dehors:
                rate.append("%s, carte : recouverts %s, croisements %s, hors écran %s" % (nom, caches, dessus, dehors))
            if p.erreurs:
                rate.append("%s : %s" % (nom, p.erreurs[:2]))
            p.fermer()
    assert not rate, " ; ".join(rate)


@essai
def couches_petit_telephone_ligne_de_mots_en_bas_utilisable_au_pouce(nav):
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
                  petits: [...P.querySelectorAll('button')].filter(b => { const q = b.getBoundingClientRect(); return b.offsetParent && (q.height < 40 || q.width < 40); }).map(b => b.textContent.trim().slice(0, 18) || b.className),
                  debordent: [...P.querySelectorAll('button')].filter(b => b.scrollWidth > b.clientWidth + 1 || b.scrollHeight > b.clientHeight + 1).map(b => b.textContent.trim().slice(0, 18))}; }""", panneau)
            caches = p.js(A_PORTEE_LIGNE, panneau + " button")
            socle = p.js("document.querySelector('%s').getBoundingClientRect().top" % ("#diveDock" if vue == "3d" else "#mapDock"))      # le tiroir est posé sur le bandeau du bas
            ok = abs(r["bas"] - socle) <= 1 and r["gauche"] >= 0 and r["droite"] <= r["W"] + 0.5 and r["haut"] >= 0 and r["defile"] <= 1
            if not ok or r["petits"] or r["debordent"] or caches:
                rate.append("%s %s : panneau de %.0f à %.0f px sur %d (défilement %d px), trop petits %s, texte qui déborde %s, recouverts %s" % (locale[:2], vue, r["haut"], r["bas"], r["H"], r["defile"], r["petits"], r["debordent"], caches))
            referme(p, panneau)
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
        allume(p, "map", "courant", ferme=False)
        carte = (p.pg.is_visible("#mapPanel .laykey [data-key=courant]"), p.texte("#mapPanel .laykey [data-key=courant]"), p.texte("#mapPanel [role=switch][data-layer=courant]"))
        p.pg.click("#mapDive")
        p.attendre("3d")
        p.pg.click("#bLay")
        vus[locale[:2]] = carte + (p.pg.is_visible("#divePanel .laykey [data-key=courant]"), p.texte("#divePanel .laykey [data-key=courant]"), p.erreurs)
        p.fermer()
    for langue, v in vus.items():
        classes, mot = mots_du_courant(langue)
        for nom, visible, texte in (("carte", v[0], v[1]), ("3D", v[3], v[4])):
            assert visible and mot in texte.lower(), "%s, %s : légende visible = %s, texte %r (mot attendu : %s)" % (langue, nom, visible, texte, mot)
            assert all(c in texte for c in classes) and not re.search(r"\d", texte), "%s, %s : trois classes sans chiffre attendues dans %r" % (langue, nom, texte)
        assert not re.search(r"\d", v[2]), "%s : l'interrupteur dit %r" % (langue, v[2])
        assert v[5] == [], v[5]


@essai
def courant_carte_les_traits_suivent_le_courant_et_la_classe(nav):
    import numpy as np
    L = meta_du_site()[0]["layers"]
    h2 = L["h2"]
    zon = couche(L["courant"]["zones"])[h2:2*h2]      # situation « débit normal »
    nappes = L["courant"].get("nappes") or {}             # contrat V2 : chaque trait est comparé à l'image de sa nappe (mi-hauteur ou fond)
    images = {n: couche(f)[h2:2*h2] for n, f in nappes.items()} or {"": couche(L["courant"]["png"])[h2:2*h2]}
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
    assert len(a) >= 20, "%d traits seulement" % len(a)          # 40 avant le 17/12 à 12 h 30 : moins de flèches depuis (Clément : lisibilité, la confluence d'abord)
    bons, hors, parclasse, avance = 0, 0, {1: [], 2: [], 3: []}, []
    for t, t2 in zip(a, b):
        u, v, du, dv, cls, typ, long_px, alpha = t[:8]
        nappe = t[8] if len(t) > 8 else ""
        cour = images[nappe]
        I, J = int(u), int(v)
        if not (0 <= I < L["w2"] and 0 <= J < h2) or cour[J, I, 2] == 0:
            hors += 1
            continue
        ux, uz = (cour[J, I, 0] - 128)/127, (cour[J, I, 1] - 128)/127
        bons += (du*ux + dv*uz) > 0.8
        if nappe in ("", "mi"):                                           # les classes de courant_zones.png sont celles de la mi-hauteur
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
def zones_contre_courants_et_calmes_s_allument_a_leur_place(nav):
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
        if nom != "principal":
            p.pg.click("#mapZonesP [data-zone=%s]" % nom)
        x, y = p.js("a => __lay__.ecran(4*a[0] + 1.5, 4*a[1] + 1.5)", [I, J])
        vus[nom] = (p.js("a => Array.from(LAY.zoneTint.subarray(4*(a[1]*W2 + a[0]), 4*(a[1]*W2 + a[0]) + 4))", [I, J]), p.js("a => __lay__.pixel(a[0], a[1])", [x, y]), p.texte("#mapZonesP .laykey"))
        if nom != "principal":
            p.pg.click("#mapZonesP [data-zone=%s]" % nom)
    erreurs = p.erreurs
    p.fermer()
    mots = {"retour": "Contre-courants", "abri": "Zones de calme"}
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
    assert len(a) >= 20 and len(pa) >= 20 and encre > 0, "version fixe : %d traits, %d points, %d pixels dessinés" % (len(a), len(pa), encre)      # 40 traits avant le 17/12 à 12 h 30
    assert a == b and pa == pb, "la carte bouge encore"
    assert len(c[0]) > 0 and len(c[1]) > 0 and c == d, "la 3D bouge encore (%d traits, %d points)" % (len(c[0]), len(c[1]))
    assert all(abs(t[2] - pa[0][2]) < 1e-9 for t in pa), "points fixes : opacité constante attendue"
    assert erreurs == [], erreurs


@essai
def courant_3d_particules_pres_du_fond(nav):
    """Nappe « Fond » seule : les traits restent au ras du fond (avec « Les deux », ils montent et descendent : voir v3_bouillons)."""
    p = Page(nav, locale="fr-BE")
    exige(p)
    p.pose(COULOIR["x"], COULOIR["z"], 2.0, COULOIR["yaw"])
    allume(p, "3d", "courant", ferme=False)
    if nappes_du_site():
        nappes(p, "#divePanel", ["fond"])
    referme(p, "#divePanel")
    p.avance(1)
    bas = p.js("__lay__.traits3d().filter(t => t[5] !== 'mi').map(t => { const g = __scene__.height(t[0], t[1 + 1]); return [t[1] - (g < 0 ? g*__scene__.S.exag : g), g, t[3]]; })")      # contrat V2 : la nappe « mi-hauteur » est à mi-hauteur, voir v2_deux_nappes_dans_la_3d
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
        vus[locale[:2]] = (info, info, p.erreurs)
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
        assert propre(court) in notes, "%s : la ligne de méthode manque dans « Sources et limites »" % langue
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
        allume(p, "map", "carnassiers")
        p.pg.click("#mapZones")
        carte = (p.pg.is_visible("#mapZonesP .laykey [data-key=carnassiers]"), p.texte("#mapZonesP .laykey [data-key=carnassiers]"))
        referme(p, "#mapPanel")
        p.pg.click("#mapDive")
        p.attendre("3d")
        p.pg.click("#bZones")
        vus[locale[:2]] = carte + (p.pg.is_visible("#diveZonesP .laykey [data-key=carnassiers]"), p.texte("#diveZonesP .laykey [data-key=carnassiers]"), p.erreurs)
        p.fermer()
    for langue, v in vus.items():
        mot = "hypothèse" if langue == "fr" else "hypothesis"
        assert v[0] and v[2], "%s : légende visible sur la carte = %s, dans la 3D = %s" % (langue, v[0], v[2])
        for nom, texte in (("légende de la carte", v[1]), ("légende de la 3D", v[3])):
            bas = texte.lower()
            assert mot in bas, "%s, %s : le mot « %s » manque dans %r" % (langue, nom, mot, texte)
            assert not re.search(r"\d", texte), "%s, %s : un chiffre dans %r" % (langue, nom, texte)
            assert not [e for e in ESPECES if re.search(r"(?<![a-zà-ÿ])" + e + r"(?![a-zà-ÿ])", bas)], "%s, %s : une espèce nommée dans %r" % (langue, nom, texte)
        assert v[4] == [], v[4]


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
    assert d_plus > 1.15*d_seul and 0.7*attendu < d_plus/d_seul, "points par pixel : %.2f là où les règles se recoupent, %.2f ailleurs (rapport %.2f ; les images donnent %.2f)" % (d_plus, d_seul, d_plus/max(d_seul, 1e-9), attendu)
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
    p.avance(5)                                                          # la plongée finie : le nombre de points suit la hauteur des yeux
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
        p.pg.wait_for_timeout(450)                                       # pas un double toucher
        ou = p.js("a => __lay__.ecran(4*a[0] + 1.5, 4*a[1] + 1.5)", [int(iv), int(jv)])
        assert p.js("a => document.elementFromPoint(a[0], a[1]).id", ou) == "mapGl", "le second point est sous la fiche : %s" % ou
        p.pg.mouse.click(*ou)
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
        p.pg.click("#mapPanel .simu")          # Simulation refermée : la phrase revient
        carte = (p.texte("#mapPanel .laykey [data-key=egouts]"), p.texte("#mapPanel .laykey [data-key=egouts]") if p.pg.is_visible("#mapPanel .laykey [data-key=egouts]") else "", p.js("__lay__.encre()"))
        referme(p, "#mapPanel")
        p.pg.click("#mapDive")
        p.attendre("3d")
        p.pg.click("#bLay")
        vus[locale[:2]] = (boutons,) + carte + (p.texte("#divePanel .laykey [data-key=egouts]") if p.pg.is_visible("#divePanel .laykey [data-key=egouts]") else "", p.js("__lay__.objets3d()"), p.erreurs)
        p.fermer()
    for langue, v in vus.items():
        note = (L["egouts"].get("note") or {}).get(langue)
        attendus = [note] if note else (["Aucune arrivée dans les données publiques pour ce cadre", "cela ne prouve pas qu'il n'y en a pas"] if langue == "fr" else ["No outlet in the public data for this frame", "that does not prove there is none"])
        assert "egouts" in v[0] and "bassins" in v[0], "%s : interrupteurs %s" % (langue, v[0])
        for nom, texte in (("panneau", v[1]), ("légende de la carte", v[2]), ("légende de la 3D", v[4])):
            assert all(a.lower() in texte.lower() for a in attendus), "%s, %s : %r ne dit pas %s" % (langue, nom, texte, attendus)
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
    legende, encre = p.texte("#mapPanel .laykey [data-key=egouts]"), p.js("__lay__.encre()")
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
    assert len(recharge[0]) == 1 and recharge[0][0]["name"] == "Ponton" and recharge[1]["reperes"] and not recharge[1].get("courant") and recharge[2] == [["reperes", "Mes repères", "true"]], "après rechargement : %s" % (recharge,)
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
    referme(p, "#mapPanel")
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
    allume(p, "map", *[c for c in ("courant", "carnassiers", "reglementation", "egouts", "bassins") if c in META_PAGE["layers"]])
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
BOUTONS_3D = "#dive button, #dive [role=button], #dive a[href]"


@essai
def reglages_3d_le_centre_de_chaque_bouton_repond(nav):
    # Relecture du 16/12 : le centre de certains réglages tombait sous un autre bouton. Depuis le 22/12/2026 les réglages rares sont dans « Plus » :
    # à l'écran nu puis dans le menu ouvert, chaque bouton visible répond en son centre, sans rien à faire défiler sur un téléphone courant.
    rate = []
    for taille in ((320, 568), (390, 844), (844, 390)):
        for locale in ("fr-BE", "en-GB"):
            p = Page(nav, locale=locale, taille=taille)
            exige(p)
            nom = "%d x %d %s" % (taille[0], taille[1], locale[:2])
            for etape in ("couches éteintes", "couches allumées", "menu ouvert"):
                if etape == "couches allumées":
                    p.js("['courant', 'carnassiers', 'egouts', 'bassins'].forEach(i => __lay__.set(i, true))")
                    p.pg.wait_for_function("__lay__.pret()", timeout=60000)
                    p.avance(0.05)
                if etape == "menu ouvert":
                    p.pg.click("#bMore")
                    p.avance(0.5)
                v = p.js(REPOND, "#diveMoreP button, #diveDock button" if etape == "menu ouvert" else BOUTONS_3D)
                if v["muets"] or v["sortis"]:
                    rate.append("%s, %s : ne répondent pas en leur centre : %s ; hors de l'écran : %s" % (nom, etape, v["muets"], v["sortis"]))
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
                p.pg.click(panneau_de(vue)[0])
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


def composantes_et_masques(masque, mini=12):
    import numpy as np
    from scipy import ndimage
    lab, n = ndimage.label(masque)
    out = []
    for k, sl in enumerate(ndimage.find_objects(lab), 1):
        m = np.zeros(masque.shape, bool)
        m[sl] = lab[sl] == k
        if m.sum() >= mini:
            out.append((composantes(m, mini)[0], m))
    return out


def composantes(masque, mini=12):
    """Taches d'un masque : pour chacune, longueur (étendue sur l'axe principal) et largeur moyenne (aire / longueur), en pixels."""
    import numpy as np
    from scipy import ndimage
    lab, n = ndimage.label(masque)
    out = []
    for k, sl in enumerate(ndimage.find_objects(lab), 1):
        jj, ii = np.nonzero(lab[sl] == k)
        if len(jj) < mini:
            continue
        xy = np.stack([ii, jj], 1).astype(float)
        xy -= xy.mean(0)
        _, _, vt = np.linalg.svd(xy, full_matrices=False)
        proj = xy @ vt[0]
        L = proj.max() - proj.min() + 1
        out.append((L, len(jj)/L))
    return out


@essai
def v2_traits_du_courant_fins_et_lisibles_sans_exces_sur_iphone(nav):
    # Clément, 17/12 : à 12 h 30 les traits de la page en ligne étaient trop petits ; à 13 h 42 les grosses flèches à halo sont « grotesques ».
    # Cible, mesurée en pixels CSS à 390 x 844 : beaucoup de traits fins qui coulent (façon Windy), environ 1,5 fois plus longs et 2 fois plus épais
    # que la page en ligne (2,5 à 3,5 px d'épaisseur, 18 à 30 px de long), traînée qui s'estompe, foncés sur la carte claire, ni halo ni bulle ;
    # même taille à l'écran à tout zoom ; dans la 3D, des traits fins dans l'eau (pas de flèches collées à l'écran). Nuages de points assez gros.
    import io
    import numpy as np
    from PIL import Image
    rate = []
    p = Page(nav, locale="fr-BE", taille=(390, 844), vue="map")
    exige(p)
    allume(p, "map", "courant")
    for _ in range(6):
        p.js("__lay__.pas2d(0.25)")
    tailles = {}
    for zoom in (1.0, 3.0):
        if zoom != 1.0:
            p.js("z => { const M = __map__.MAP; M.cx = 560; M.cy = 320; M.s = M.fit*z; __map__.draw(); }", zoom)
            for _ in range(6):
                p.js("__lay__.pas2d(0.25)")
        # les teintes (contre-courants, zones abritées) sont retirées le temps de la mesure : seuls les traits restent
        d = np.array(p.js("(() => { const L = __lay__.LAY, t = L.tinted; L.tinted = false; __lay__.pas2d(0); L.tinted = t; const c = document.getElementById('mapLayCv'), x = c.getContext('2d'); const out = Array.from(x.getImageData(0, 0, c.width, c.height).data); __lay__.pas2d(0); return out; })()"), np.uint8)
        w, h = p.js("[document.getElementById('mapLayCv').width, document.getElementById('mapLayCv').height]")
        img = d.reshape(h, w, 4).astype(int)
        masque = img[..., 3] > 50
        c = composantes(masque, mini=8)
        lum = (img[..., 0] + img[..., 1] + img[..., 2])/3
        halo = float(((lum > 170) & masque).sum())/max(1, masque.sum())
        Ls, ls = [x[0] for x in c], [x[1] for x in c]
        tailles[zoom] = (np.median(Ls) if c else 0, np.median(ls) if c else 0, len(c), halo, np.percentile(Ls, 90) if c else 0, np.percentile(ls, 90) if c else 0)
    p.js("(() => { __lay__.set('courant', false); __lay__.set('carnassiers', true); __lay__.set('cisaillement', true); return 0; })()")
    p.pg.wait_for_function("__lay__.pret()", timeout=60000)
    p.js("__map__.fit()")
    p.js("__lay__.pas2d(1.0)")
    carn = [2*q[3] for q in p.js("__lay__.points2d()")]
    cis = p.js("__lay__.cis2d ? __lay__.cis2d() : []")
    p.pg.click("#mapDive")
    p.attendre("3d")
    p.js("['carnassiers', 'cisaillement'].forEach(i => __lay__.set(i, false))")
    p.js("document.querySelectorAll('#dive > :not(#gl)').forEach(e => e.style.visibility = 'hidden')")      # seule la scène est comparée (la légende apparaît avec la couche)
    vues = {}
    for nom, pose in (("ensemble", None), ("au fond", (COULOIR["x"], COULOIR["z"], 1.6, COULOIR["yaw"]))):
        if pose:
            p.pose(*pose)
        else:
            p.js("__scene__.goTo(__scene__.PLACES.top(), 0)")
        p.js("__lay__.set('courant', false)")
        p.avance(0.3)
        a = np.array(Image.open(io.BytesIO(p.pg.locator("#gl").screenshot())).convert("RGB")).astype(int)
        p.js("__lay__.set('courant', true)")
        p.pg.wait_for_function("__lay__.pret()", timeout=60000)
        p.js("__scene__.draw()")
        b = np.array(Image.open(io.BytesIO(p.pg.locator("#gl").screenshot())).convert("RGB")).astype(int)
        lum = b.mean(2)
        c = [x for x, m in composantes_et_masques(np.abs(b - a).sum(2) > 60, mini=6) if np.percentile(lum[m], 90) >= 120]      # les traits sont clairs dans l'eau verte ; les teintes posées sur le fond ne comptent pas
        Ls, ls = [x[0] for x in c], [x[1] for x in c]
        vues[nom] = (np.median(Ls) if c else 0, np.median(ls) if c else 0, len(c), np.percentile(Ls, 90) if c else 0)
    points3d = p.js("__lay__.tailles3d ? __lay__.tailles3d() : null")
    erreurs = p.erreurs
    p.fermer()
    for zoom, (L, l, n, halo, L90, l90) in tailles.items():
        if not (16 <= L <= 34) or not (2.2 <= l <= 4.3) or n < 40 or halo > 0.03 or L90 > 55 or l90 > 5.0:      # au 90e centile, deux traits qui se touchent comptent pour un
            rate.append("carte x%g : %d traits, longueur médiane %.1f px (90e centile %.1f), épaisseur %.1f px (90e centile %.1f), pixels clairs %.0f %%" % (zoom, n, L, L90, l, l90, 100*halo))
    if tailles[1.0][0] and abs(tailles[3.0][0]/tailles[1.0][0] - 1) > 0.25:
        rate.append("carte : la taille change avec le zoom (%.1f puis %.1f px)" % (tailles[1.0][0], tailles[3.0][0]))
    for nom, (L, l, n, L90) in vues.items():
        if not (8 <= L <= 34) or not (1.6 <= l <= 5.0) or n < 15 or L90 > 50:
            rate.append("3D %s : %d traits, longueur médiane %.1f px (90e centile %.1f), épaisseur %.1f px" % (nom, n, L, L90, l))
    if not carn or np.median(carn) < 9:
        rate.append("carte : points carnassiers de %.1f px" % (np.median(carn) if carn else 0))
    lents, autres = [2*q[4] for q in cis if q[3]], [2*q[4] for q in cis if not q[3]]
    if not lents or np.median(lents) < 8 or not autres or np.median(autres) < 5:
        rate.append("carte : points du cisaillement de %s px (côté lent) et %s px" % (np.median(lents) if lents else None, np.median(autres) if autres else None))
    if not points3d or points3d["carnassiers"][0] < 8 or points3d["cisaillement"][0] < 7:
        rate.append("3D : taille minimale des points %s (px CSS)" % points3d)
    assert not rate, " ; ".join(rate)
    assert erreurs == [], erreurs


@essai
def v2_traits_ou_lignes_choix_retenu_sur_la_carte_et_dans_la_3d(nav):
    # Clément, 17/12, 14 h 06 : les traits fins restent par défaut, avec un choix sous la couche Courant, même choix sur la carte et dans la 3D,
    # retenu dans l'appareil. 17/12, 22 h 59 : « Lignes de courant » s'ajoute. 18/12, vers 4 h 40 : « Flèches » est retiré (Clément).
    # Un ancien choix « fleches » retenu dans l'appareil revient aux traits.
    vus = {}
    for locale in ("fr-BE", "en-GB"):
        p = Page(nav, locale=locale, taille=(390, 844), vue="map")
        exige(p)
        allume(p, "map", "courant", ferme=False)
        p.pg.click("#mapPanel .simu")
        lire = lambda sel: p.js("s => [...document.querySelectorAll(s + ' [data-dessin]')].map(b => [b.dataset.dessin, b.textContent.trim(), b.getAttribute('aria-checked')])", sel)
        sous = p.js("(() => { const c = document.querySelector('#mapPanel [data-layer=courant]'), g = document.querySelector('#mapPanel [data-dessin]'); return !!(c && g) && !!(c.compareDocumentPosition(g) & Node.DOCUMENT_POSITION_FOLLOWING) && g.closest('.laypanel') === c.closest('.laypanel') && g.offsetParent !== null; })()")
        depart = (lire("#mapPanel"), p.js("__lay__.etat().dessin"))
        p.pg.click("#mapPanel [data-dessin=lignes]")
        apres = (lire("#mapPanel"), p.js("__lay__.etat().dessin"))
        referme(p, "#mapPanel")
        p.pg.click("#mapDive")
        p.attendre("3d")
        p.pg.wait_for_function("typeof LIG !== 'undefined' && LIG.ready && !!LIG.lines", timeout=120000)
        p.avance(0.3)
        trois = (lire("#divePanel"), p.js("__lay__.etat().dessin"), p.js("!!(LIG.group && LIG.group.visible)"))
        p.pg.goto("about:blank")
        p.ouvrir()                                                     # nouvelle ouverture : le choix est retenu
        exige(p)
        retenu = p.js("__lay__.etat().dessin")
        p.js("localStorage.setItem('riverbed.dessin', 'fleches')")
        p.pg.goto("about:blank")
        p.ouvrir()
        ancien = p.js("__lay__.etat().dessin")
        vus[locale[:2]] = (sous, depart, apres, trois, retenu, ancien, p.erreurs)
        p.fermer()
    mots = {"fr": ["Traits", "Lignes de courant"], "en": ["Streaks", "Streamlines"]}
    for langue, (sous, depart, apres, trois, retenu, ancien, erreurs) in vus.items():
        t, l = mots[langue]
        assert sous, "%s : le choix n'est pas affiché sous les interrupteurs, Courant allumé" % langue
        assert depart == ([["traits", t, "true"], ["lignes", l, "false"]], "traits"), "%s : au départ %s" % (langue, depart)
        assert apres == ([["traits", t, "false"], ["lignes", l, "true"]], "lignes"), "%s : après le choix %s" % (langue, apres)
        assert trois == ([["traits", t, "false"], ["lignes", l, "true"]], "lignes", True), "%s : 3D %s" % (langue, trois)
        assert retenu == "lignes" and ancien == "traits", "%s : après rechargement %s, ancien choix flèches -> %s" % (langue, retenu, ancien)
        assert erreurs == [], erreurs




@essai
def aucun_cadre_a_l_ecran_et_le_courant_passe_partout(nav):
    # Clément, 23/12/2026 : « il y a beaucoup d'encadrés qui font que c'est lourd visuellement ». Ni fond, ni bordure, ni ombre de boîte ; et plus de rectangle vide dans le courant (22/12).
    rate = []
    for taille in ((390, 844), (1280, 800)):
        for vue in ("map", "3d"):
            p = Page(nav, locale="fr-BE", taille=taille, vue=vue)
            exige(p)
            if "courant" in META_PAGE["layers"]:
                allume(p, vue, "courant", "cisaillement", ferme=False)
                p.pg.click(panneau_de(vue)[1] + " .simu")
            else:                                        # un canal : la seule couche posée sur l'eau
                allume(p, vue, "reglementation", ferme=False)
            r = p.js("""v => [...document.querySelectorAll('#' + v + ' *')].filter(e => { if(!e.getClientRects().length || e.closest('svg, input, .card, #gps, #stick, .voile, .lig, .laykey') || e.matches('canvas, i, #mapScale i, #mapLegend .bar *')) return false;
                const c = getComputedStyle(e), nu = c.backgroundColor === 'rgba(0, 0, 0, 0)' && c.backgroundImage === 'none' && parseFloat(c.borderTopWidth) === 0 && c.boxShadow === 'none' && (c.backdropFilter || 'none') === 'none'; return !nu && !e.closest('#mapLegend, #eau.x'); }).map(e => e.id || e.className || e.tagName)""", "map" if vue == "map" else "dive")
            if r:
                rate.append("%s %s : %s" % (taille, vue, r[:8]))
            masques = p.js("document.querySelectorAll(UI_SEL).length + [...document.querySelectorAll(UI_SEL)].filter(e => e.id !== 'gps').length")
            if masques != 1:
                rate.append("%s %s : %s masques dans le courant" % (taille, vue, masques))
            rate += p.erreurs[:2]
            p.fermer()
    assert not rate, " ; ".join(rate)


AJOUTS_COUCHES = ["Layers", "River flow", "Low water", "Normal flow", "Flood", "Major flood", "Current", "Predators", "Sewer outlets", "Storm basin outlets", "My waypoints",
                  "trend", "hypothesis", "Press and hold the map or the 3D view: GPS position.",
                  "GPS position", "Coordinates to select", "Name", "Copy", "Keep as waypoint", "Delete waypoint", "Waze", "Google Maps", "Apple Maps",
                  "Current: computed trend", "Predators: hypothesis", "What the sources do not say:", "Sewer and storm basin outlets: public data", "Source:", "Licence:",
                  "GPS position: computed", "Computation level: A.", "Computation level: B.",      # dit par la page quand les données ne décrivent pas leur niveau
                  "No outlet in the public data for this frame; that does not prove there is none.",   # idem, quand les données n'apportent pas leur propre phrase
                  "Outlets are listed in a dataset whose licence does not clearly allow publishing them: they are not shown.",
                  "Coordinates are converted from the Belgian Lambert 72 grid of the survey to GPS (WGS 84) with the official seven-parameter formula, stated accurate to about 1 m. Waypoints stay on this device; nothing is sent."]
# Textes anglais ajoutés par le contrat V2 (17/12/2026) : bouton et feuille « Zones », choix de la nappe, ligne de cisaillement. Aucun texte d'avant n'a changé.
AJOUTS_V2 = ["Zones", "Zones of interest", "Water layer", "No zone", "Zone", "Zones after Best’s confluence model (1987).", "Pick a zone to highlight it on the map and in 3D.",
             "Mid-depth", "Bottom", "Both", "mid-depth", "bottom", "Shear line", "denser where the waters rub", "slow side",
             "Streaks", "Arrows", "Current drawing",
             "Two layers of water, mid-depth and near the bottom, on one scale, so the bottom looks slower. Arrows move faster where the flow is stronger and turn back in return currents; no figures are shown."]
try:
    AJOUTS_VOULUS += AJOUTS_COUCHES + AJOUTS_V2 + feuilles(meta_du_site()[0].get("layers", {}))      # et les textes fournis par les données
except Exception:
    pass


# ---------------------------------------------------------------- contrat V2 (17/12/2026) : deux nappes, flèches qualitatives, contre-courants, cisaillement, zones de Best

def nappes_du_site():
    return (meta_du_site()[0]["layers"].get("courant") or {}).get("nappes") or {}


def spearman(a, b):
    import numpy as np
    ra, rb = np.argsort(np.argsort(a)), np.argsort(np.argsort(b))
    return float(np.corrcoef(ra, rb)[0, 1])


@essai
def v2_fusion_lit_nappes_zones_cisaillement_et_l_ancien_format(nav):
    import tempfile
    from PIL import Image
    d = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if d not in sys.path:
        sys.path.insert(0, d)
    import scene_spot
    T = lambda t: {"fr": t + " (fr)", "en": t + " (en)"}
    zones = [{"id": n + 1, "cle": c, "nom": T(c), "explique": T("ligne " + c), "trouvee": {s: s != "etiage" for s in scene_spot.SITUATIONS}}
             for n, c in enumerate(["stagnation", "deviation", "decollement", "vitesse_max", "cisaillement", "recuperation"])]
    base = {"niveau": "B", "situations": [{"id": i} for i in scene_spot.SITUATIONS], "methode": T("m"), "pour_aller_plus_loin": T("p")}
    with tempfile.TemporaryDirectory() as t, tempfile.TemporaryDirectory() as vieux, tempfile.TemporaryDirectory() as site:
        for nom in ("courant.png", "courant_mi.png", "courant_fond.png", "courant_zones.png", "cisaillement.png"):
            Image.new("RGB", (2, 8)).save(os.path.join(t, nom))
        for nom in ("courant.png", "courant_zones.png"):
            Image.new("RGB", (2, 8)).save(os.path.join(vieux, nom))
        json.dump(dict(base, nappes=["mi", "fond"], turbulence={"modele": T("k"), "pourquoi": T("w")}, zones_best=zones, cisaillement={"note": T("c")},
                       contre_courants={"trouves": False, "note": T("n"), "pixels": 3}, source_scientifique=T("s")), open(os.path.join(t, "courant.json"), "w"))
        json.dump(base, open(os.path.join(vieux, "courant.json"), "w"))
        L = scene_spot.fusionner_couches([t], site, 8, 8)
        copies = sorted(os.listdir(site))
        A = scene_spot.fusionner_couches([vieux], vieux, 8, 8)
    c = L["courant"]
    assert c.get("nappes") == {"mi": "courant_mi.png", "fond": "courant_fond.png"}, "nappes : %s" % c.get("nappes")
    assert [z["cle"] for z in c.get("zones_best", [])] == [z["cle"] for z in zones] and all(set(z) == {"id", "cle", "nom", "explique", "trouvee"} for z in c["zones_best"]), "zones : %s" % c.get("zones_best")
    assert c.get("turbulence") == {"modele": T("k"), "pourquoi": T("w")} and c.get("source_scientifique") == T("s"), "turbulence, source : %s" % {k: c.get(k) for k in ("turbulence", "source_scientifique")}
    assert c.get("contre_courants") == {"note": T("n")}, "contre-courants (la note seule, comme courant_note_sur_les_contre_courants) : %s" % c.get("contre_courants")
    assert L.get("cisaillement") == {"png": "cisaillement.png", "note": T("c")}, "couche cisaillement : %s" % L.get("cisaillement")
    assert {"courant_mi.png", "courant_fond.png", "cisaillement.png", "courant.png", "courant_zones.png"} <= set(copies), "images copiées : %s" % copies
    a = A["courant"]
    assert "cisaillement" not in A and not any(k in a for k in ("nappes", "zones_best", "turbulence", "source_scientifique")), "ancien format : %s" % sorted(a)
    assert a["png"] == "courant.png" and a["zones"] == "courant_zones.png", "ancien format, images : %s" % a


@essai
def v2_fleches_vont_plus_vite_ou_le_courant_est_plus_fort(nav):
    # Qualitatif : la vitesse des flèches suit l'intensité, sur UNE échelle pour les deux nappes et les quatre situations (Clément, 12 h 51 :
    # le rapport réel entre étiage et grosse crue est gardé) ; une vitesse minimale garde le calme en mouvement ; aucun chiffre.
    import numpy as np
    p = Page(nav, locale="fr-BE", vue="map")
    exige(p)
    allume(p, "map", "courant")
    s, par = p.js("__map__.MAP.s"), {}
    for sit in ("etiage", "normal", "grosse_crue"):
        situation(p, "map", sit)
        p.js("__lay__.pas2d(0.3)")
        v = []
        for _ in range(3):                                            # moins de flèches depuis 12 h 30 (lisibilité) : trois relevés successifs
            v += p.js("__lay__.vitesses2d(0.1)")
            p.js("__lay__.pas2d(0.4)")
        par[sit] = [(x[4], math.hypot(x[2] - x[0], x[3] - x[1])*4*s/0.1, x[5]) for x in v]        # intensité, pixels de l'écran par seconde, nappe
    erreurs = p.erreurs
    p.fermer()
    rate = []
    for sit, v in par.items():
        for nappe in sorted({x[2] for x in v}):
            w = np.array([x[:2] for x in v if x[2] == nappe], float)
            if len(w) < 25:
                continue
            b, px = w[:, 0], w[:, 1]
            libre = px > 1.05*px.min()                                # au-dessus de la vitesse minimale, la vitesse suit l'intensité
            r = spearman(b[libre], px[libre]) if libre.sum() >= 25 else 1.0
            if r < 0.9 or px.min() < 5:
                rate.append("%s, nappe %r : corrélation intensité-vitesse %.2f, la plus lente %.1f px/s" % (sit, nappe, r, px.min()))
    mi = lambda sit: np.array([x[:2] for x in par[sit] if x[2] in ("", "mi")], float)
    n = mi("normal")
    lent, vite = n[n[:, 0] <= np.quantile(n[:, 0], 0.1), 1], n[n[:, 0] >= np.quantile(n[:, 0], 0.9), 1]
    if np.median(vite) < 1.3*np.median(lent):
        rate.append("débit normal : calme %.1f px/s, fort %.1f px/s" % (np.median(lent), np.median(vite)))
    for sit in ("etiage", "grosse_crue"):                             # à intensité égale, même vitesse qu'en débit normal
        e = mi(sit)
        for lo, hi in zip(np.arange(1, 255, 4), np.arange(5, 259, 4)):
            a_, b_ = n[(n[:, 0] >= lo) & (n[:, 0] < hi), 1], e[(e[:, 0] >= lo) & (e[:, 0] < hi), 1]
            if len(a_) >= 3 and len(b_) >= 3 and abs(np.median(b_)/np.median(a_) - 1) > 0.1:
                rate.append("intensité %d à %d : %.1f px/s en %s, %.1f en débit normal" % (lo, hi, np.median(b_), sit, np.median(a_)))
    if np.median(mi("grosse_crue")[:, 1]) < 1.8*np.median(mi("etiage")[:, 1]):
        rate.append("grosse crue %.1f px/s contre étiage %.1f px/s : pas nettement plus rapide" % (np.median(mi("grosse_crue")[:, 1]), np.median(mi("etiage")[:, 1])))
    assert not rate, " ; ".join(rate[:8])
    assert erreurs == [], erreurs


@essai
def v3_nappes_cases_surface_mi_hauteur_fond_sur_la_carte(nav):
    """17/12/2026, 19 h 46, Clément : nappe « Surface » en plus, « qu'on peut cocher et décocher », sur la carte aussi.
    Trois cases (Surface, Mi-hauteur, Fond), combinables ; au départ Mi-hauteur et Fond ; une case reste toujours cochée."""
    import numpy as np
    if not nappes_du_site():
        raise Saute("pas de nappes dans ces données (ancien format)")
    if "surface" not in meta_du_site()[0]["layers"]["courant"].get("nappes", {}):
        raise Saute("pas de nappe surface dans ces données")
    vus = {}
    for locale in ("fr-BE", "en-GB"):
        p = Page(nav, locale=locale, vue="map")
        exige(p)
        allume(p, "map", "courant", ferme=False)
        choix = p.js("[...document.querySelectorAll('#mapPanel [data-nappe]')].map(b => [b.dataset.nappe, b.textContent.trim(), b.getAttribute('aria-checked'), b.getAttribute('role')])")
        p.js("__lay__.pas2d(0.3)")
        depart, cle_depart = p.js("__lay__.traits2d().map(t => t[8])"), p.texte("#mapPanel .laykey [data-key=courant]")
        nappes(p, "#mapPanel", ["surface", "mi", "fond"])
        p.js("__lay__.pas2d(0.3)")
        trois, vit, cle_trois = p.js("__lay__.traits2d().map(t => t[8])"), p.js("__lay__.vitesses2d(0.1)"), p.texte("#mapPanel .laykey [data-key=courant]")
        nappes(p, "#mapPanel", ["surface"])
        p.pg.click("#mapPanel [data-nappe=surface]")          # la dernière case cochée ne se décoche pas
        p.js("__lay__.pas2d(0.3)")
        seule = (p.js("__lay__.traits2d().map(t => t[8])"), p.js("[...document.querySelectorAll('#mapPanel [data-nappe]')].filter(b => b.getAttribute('aria-checked') === 'true').map(b => b.dataset.nappe)"))
        nappes(p, "#mapPanel", ["mi"])
        couleurs = p.js("__lay__.couleurs()")
        referme(p, "#mapPanel")
        p.pg.click("#mapDive")
        p.attendre("3d")
        trois3d = p.js("[...document.querySelectorAll('#divePanel [data-nappe]')].filter(b => b.getAttribute('aria-checked') === 'true').map(b => b.dataset.nappe)")
        vus[locale[:2]] = (choix, depart, cle_depart, trois, vit, cle_trois, seule, couleurs, trois3d, p.erreurs)
        p.fermer()
    mots = {"fr": ["Surface", "Milieu", "Fond"], "en": ["Surface", "Middle", "Bottom"]}
    for langue, (choix, depart, cle_depart, trois, vit, cle_trois, seule, couleurs, trois3d, erreurs) in vus.items():
        assert choix == [[n, mots[langue][k], "false" if n == "surface" else "true", "menuitemcheckbox"] for k, n in enumerate(["surface", "mi", "fond"])], "%s : choix %s" % (langue, choix)
        assert set(depart) == {"mi", "fond"} and set(trois) == {"surface", "mi", "fond"}, "%s : nappes dessinées %s / %s" % (langue, set(depart), set(trois))
        assert seule == (seule[0], ["surface"]) and set(seule[0]) == {"surface"}, "%s : une case doit rester cochée : %s" % (langue, (set(seule[0]), seule[1]))
        assert len({tuple(couleurs[n]) for n in ("surface", "mi", "fond")}) == 3, "%s : trois teintes attendues" % langue
        m = {n: np.median([math.hypot(x[2] - x[0], x[3] - x[1]) for x in vit if x[5] == n]) for n in ("surface", "mi", "fond")}
        assert m["fond"] < 0.85*m["mi"] and m["surface"] > m["mi"], "%s : fond plus lent, surface plus rapide que la mi-hauteur : %s" % (langue, m)
        k = [w.lower() for w in mots[langue]]
        assert all(w in cle_trois.lower() for w in k) and "surface" not in cle_depart.lower() and not re.search(r"\d", cle_trois), "%s : légende %r puis %r" % (langue, cle_depart, cle_trois)
        assert trois3d == ["mi"], "%s : la 3D doit garder le choix fait sur la carte : %s" % (langue, trois3d)
        assert erreurs == [], erreurs


@essai
def v2_deux_nappes_dans_la_3d_chacune_a_sa_hauteur_le_fond_plus_lent(nav):
    """Chaque trait a sa hauteur relative dans la colonne d'eau (sg : 0 au fond, 1 en surface), dessinée là où elle est ;
    près du fond, plus lent. Avec « Mi-hauteur » ou « Fond » seuls, chaque trait reste dans sa nappe."""
    import numpy as np
    if not nappes_du_site():
        raise Saute("pas de nappes dans ces données (ancien format)")
    vus = {}
    for choix in ("deux", "mi", "fond"):
        p = Page(nav, locale="fr-BE")
        exige(p)
        p.pose(COULOIR["x"], COULOIR["z"], 2.0, COULOIR["yaw"])
        allume(p, "3d", "courant", ferme=False)
        if choix != "deux":
            nappes(p, "#divePanel", [choix])
        referme(p, "#divePanel")
        p.avance(1)
        a = p.js("__lay__.traits3d().map(t => t.concat([__scene__.height(t[0], t[2]), __scene__.S.exag]))")
        p.avance(0.2)
        b = {t[6]: t for t in p.js("__lay__.traits3d()")}
        vus[choix] = (a, b, p.erreurs)
        p.fermer()
    for choix, (a, b, erreurs) in vus.items():
        rate, vit = [], {"bas": [], "haut": []}
        for t in a:
            x, y, z, cls, typ, nappe, k, age, sg, lat, g, ex = t
            lit = g*ex if g < 0 else g
            if not 0.0 <= sg <= 1.0 or abs(y - lit*(1 - sg)) > 0.05*abs(lit) + 0.05:
                rate.append("trait à %.2f, hauteur relative %.2f, attendu %.2f" % (y, sg, lit*(1 - sg)))
            if choix == "mi" and abs(sg - 0.5) > 0.1:
                rate.append("« Mi-hauteur » seul : trait à la hauteur relative %.2f" % sg)
            if choix == "fond" and not 0.05 <= y - lit <= 1.5:
                rate.append("« Fond » seul : trait à %.2f au-dessus du lit" % (y - lit))
            u = b.get(k)
            if u and abs(u[7] - age - 0.2) < 0.02:
                (vit["bas"] if sg < 0.2 else vit["haut"] if sg > 0.35 else []).append(math.hypot(u[0] - x, u[2] - z))
        assert len(a) >= 30 and len(rate) <= 0.03*len(a), "%s : %d traits mal placés sur %d : %s" % (choix, len(rate), len(a), rate[:6])
        if choix == "deux":
            assert len(vit["bas"]) >= 10 and len(vit["haut"]) >= 10 and np.median(vit["bas"]) < 0.85*np.median(vit["haut"]), \
                "près du fond, plus lent : %s" % {k: (len(v), np.median(v) if v else None) for k, v in vit.items()}
        assert erreurs == [], erreurs


@essai
def v3_bouillons_les_traits_montent_et_descendent_selon_le_calcul(nav):
    """17/12/2026, Clément : « faire passer les flèches du fond à la surface et vice versa, c'est des bouillons » ;
    « mêmes mouvements que dans le modèle ». Agitation tirée de k-epsilon : forte en grosse crue, presque nulle en étiage ;
    avec « Mi-hauteur » seul, rien ne bouge en hauteur."""
    import numpy as np
    L = meta_du_site()[0]["layers"]
    if not L.get("courant", {}).get("vertical"):
        raise Saute("pas de mouvement vertical dans ces données")
    vus = {}
    for sit, choix in (("grosse_crue", "deux"), ("etiage", "deux"), ("grosse_crue", "mi")):
        p = Page(nav, locale="fr-BE")
        exige(p)
        p.pose(COULOIR["x"], COULOIR["z"], 3.0, COULOIR["yaw"])
        situation(p, "3d", sit)
        allume(p, "3d", "courant", ferme=False)
        if choix != "deux":
            nappes(p, "#divePanel", [choix])
        referme(p, "#divePanel")
        p.avance(0.6)
        a = {t[6]: t for t in p.js("__lay__.traits3d()")}
        p.avance(1.5)
        b = p.js("__lay__.traits3d()")
        d = [abs(t[8] - a[t[6]][8]) for t in b if t[6] in a and abs(t[7] - a[t[6]][7] - 1.5) < 0.03]
        bornes = all(0.0 < t[8] < 1.0 for t in b)
        vus[(sit, choix)] = (d, bornes, p.erreurs)
        p.fermer()
    fort, calme, mi = (np.median(vus[k][0]) if vus[k][0] else None for k in (("grosse_crue", "deux"), ("etiage", "deux"), ("grosse_crue", "mi")))
    assert all(len(v[0]) >= 20 for v in vus.values()), {k: len(v[0]) for k, v in vus.items()}
    assert fort > 0.04, "grosse crue : les traits ne montent ni ne descendent (écart médian %.3f)" % fort
    assert calme < 0.3*fort, "étiage : trop d'agitation (%.3f contre %.3f en grosse crue)" % (calme, fort)
    assert mi == 0.0, "« Mi-hauteur » seul : les traits doivent rester dans leur nappe (%.3f)" % mi
    assert all(v[1] for v in vus.values()) and all(v[2] == [] for v in vus.values()), {k: (v[1], v[2]) for k, v in vus.items()}


@essai
def v3_bouillons_plus_forts_sur_la_ligne_de_cisaillement_regle_supposee(nav):
    """17/12/2026 : le calcul met l'agitation partout en proportion de la vitesse ; règle supposée (littérature des confluences
    à fonds discordants : Best et Roy 1991, De Serres et al. 1999, intensité de turbulence jusqu'à 50 % dans la couche de mélange) :
    sur la ligne de cisaillement, les traits montent et descendent nettement plus qu'à côté."""
    import numpy as np
    L = meta_du_site()[0]["layers"]
    if not L.get("courant", {}).get("vertical") or not L.get("cisaillement"):
        raise Saute("pas de mouvement vertical ou pas de ligne de cisaillement")
    p = Page(nav, locale="fr-BE")
    exige(p)
    situation(p, "3d", "grosse_crue")
    allume(p, "3d", "courant")
    st = p.js("META.tour.stops[1]")
    p.js("([i, j]) => __t.pose(__t.wx(i), __t.wz(j), 3, 1.5708)", [st["i"], st["j"]])
    dedans, dehors = [], []
    for _ in range(3):
        p.avance(0.6)
        a = {t[6]: t for t in p.js("__lay__.traits3d().map(t => t.concat([__lay__.cisAt(t[0], t[2])]))")}
        p.avance(1.0)
        for t in p.js("__lay__.traits3d()"):
            u = a.get(t[6])
            if u and abs(t[7] - u[7] - 1.0) < 0.03:
                (dedans if u[10] > 0.5 else dehors if u[10] == 0 else []).append(abs(t[8] - u[8]))
    erreurs = p.erreurs
    p.fermer()
    assert len(dedans) >= 20 and len(dehors) >= 20, (len(dedans), len(dehors))
    assert np.median(dedans) > 1.5*np.median(dehors), "sur la ligne de cisaillement %.3f, à côté %.3f" % (np.median(dedans), np.median(dehors))
    assert erreurs == [], erreurs


@essai
def v3_bouillons_s_etalent_en_surface_3d_et_carte(nav):
    """17/12/2026, 19 h 41, Clément : « arrivé en surface, ça part vers les côtés », et sur la carte « on verra les
    déplacements latéraux indiquant les bouillons ». 3D : l'eau qui touche la surface repart de côté ; nappe seule
    « Mi-hauteur » : aucun départ de côté. Carte, nappe Surface : poussée de côté plus forte sur la ligne de cisaillement."""
    import numpy as np
    L = meta_du_site()[0]["layers"]
    if not L.get("courant", {}).get("vertical") or "surface" not in L["courant"].get("nappes", {}):
        raise Saute("pas de mouvement vertical ou pas de nappe surface")
    vus = {}
    for choix in (["surface", "mi", "fond"], ["mi"]):
        p = Page(nav, locale="fr-BE")
        exige(p)
        situation(p, "3d", "grosse_crue")
        allume(p, "3d", "courant", ferme=False)
        nappes(p, "#divePanel", choix)
        referme(p, "#divePanel")
        st = p.js("META.tour.stops[1]")
        p.js("([i, j]) => __t.pose(__t.wx(i), __t.wz(j), 3, 1.5708)", [st["i"], st["j"]])
        p.avance(2.5)
        vus[len(choix)] = (p.js("__lay__.traits3d().map(t => [t[8], t[9]])"), p.erreurs)
        p.fermer()
    tous, mi = np.array(vus[3][0]), np.array(vus[1][0])
    haut = tous[tous[:, 0] > 0.9]
    part = (haut[:, 1] > 0.005).mean() if len(haut) else 0
    assert len(haut) >= 20 and part > 0.15 and np.percentile(haut[:, 1], 90) > 0.02, "3D : les traits arrivés en surface ne partent pas de côté (%d traits, part %.2f, %s)" % (len(haut), part, np.percentile(haut[:, 1], [50, 90]) if len(haut) else None)
    assert (mi[:, 1] == 0).all(), "3D, « Mi-hauteur » seule : rien ne doit partir de côté"
    from PIL import Image
    h2 = L["h2"]
    cis = np.asarray(Image.open(os.path.join(SITE, L["cisaillement"]["png"])).convert("RGB"))
    p = Page(nav, locale="fr-BE", vue="map")
    exige(p)
    allume(p, "map", "courant", ferme=False)
    situation(p, "map", "grosse_crue")
    allume(p, "map", ferme=False)
    nappes(p, "#mapPanel", ["surface", "mi"])
    referme(p, "#mapPanel")
    dedans, dehors, mi2 = [], [], []
    for _ in range(8):
        p.js("__lay__.pas2d(0.4)")
        for lat, nap, u, v in p.js("__lay__.lateral()"):
            if u < 0 or v < 0 or u >= cis.shape[1] or v >= h2:
                continue
            if nap == "mi":
                mi2.append(lat)
                continue
            r = cis[3*h2 + min(int(v), h2 - 1), int(u), 0]
            (dedans if r > 140 else dehors if r == 0 else []).append(lat)
    erreurs = vus[3][1] + vus[1][1] + p.erreurs
    p.fermer()
    assert len(dedans) >= 20 and len(dehors) >= 20 and max(mi2, default=0) == 0, (len(dedans), len(dehors), max(mi2, default=0))
    assert np.median(dedans) > 1.5*np.median(dehors), "carte : poussée de côté sur la ligne %.3f, à côté %.3f" % (np.median(dedans), np.median(dehors))
    assert erreurs == [], erreurs


@essai
def v2_contre_courant_les_traits_repartent_vers_l_amont_en_violet(nav):
    import numpy as np
    L = meta_du_site()[0]["layers"]
    h2, c = L["h2"], L["courant"]
    zon = couche(c["zones"])
    cible = None
    for k, s in enumerate(SITUATIONS):
        z = zone_franche(zon[k*h2:(k+1)*h2], 1, 128, 1)
        if z:
            cible = (k, s, z)
            break
    if not cible:
        if (c.get("contre_courants") or {}).get("trouves") is False:
            raise Saute("aucun contre-courant dans ces données ; la note est vérifiée par courant_note_sur_les_contre_courants")
        raise Saute("aucun contre-courant dans ces données")
    k, s, (I, J) = cible
    pan = zon[k*h2:(k+1)*h2]
    choix = []                                                        # la nappe dont les directions repartent vers l'amont dans le contre-courant (au fond, dans les vraies données)
    for nom, f in ((c.get("nappes") or {"": c["png"]}).items()):
        img = couche(f)[k*h2:(k+1)*h2]
        m = (pan[..., 1] == 0) & (pan[..., 0] == 255) & (img[..., 2] > 0)
        pr = np.array([((img[..., 0][m] - 128)/127).mean(), ((img[..., 1][m] - 128)/127).mean()])
        pr /= np.linalg.norm(pr)
        r = (pan[..., 1] == 128) & (img[..., 2] > 0)
        choix.append((float(((((img[..., 0][r] - 128)/127)*pr[0] + ((img[..., 1][r] - 128)/127)*pr[1]) < -0.3).mean()), nom, pr))
    part, nappe, principal = max(choix, key=lambda x: x[0])
    assert part >= 0.5, "aucune nappe ne repart vers l'amont dans les pixels marqués contre-courant (%s)" % [(round(x[0], 2), x[1]) for x in choix]
    p = Page(nav, locale="fr-BE", vue="map")
    exige(p)
    allume(p, "map", "courant")
    situation(p, "map", s)
    if nappe:
        p.js("n => __lay__.nappe(n)", nappe)
    p.js("a => __map__.MAP.cx = a[0]", [4*I + 2])
    p.js("a => { __map__.MAP.cy = a[0]; __map__.MAP.s = 5; __map__.draw(); }", [4*J + 2])
    t, vus = [], set()
    for _ in range(12):                                               # moins de flèches depuis 12 h 30 : relevées sur plusieurs pas, chacune une fois
        p.js("__lay__.pas2d(0.25)")
        for x in p.js("__lay__.traits2d()"):
            if (x[10], round(x[11], 1)) not in vus:
                vus.add((x[10], round(x[11], 1)))
                t.append(x)
    teinte, legende, erreurs = p.js("a => __lay__.teinte(a[0], a[1])", [I, J]), p.texte("#mapPanel .laykey [data-key=courant]"), p.erreurs
    p.fermer()
    dedans = [x for x in t if 0 <= int(x[1]) < h2 and 0 <= int(x[0]) < pan.shape[1] and pan[int(x[1]), int(x[0]), 1] == 128]
    assert len(dedans) >= 4, "%d flèches dans le contre-courant (zoomé dessus)" % len(dedans)
    amont = [x for x in dedans if x[2]*principal[0] + x[3]*principal[1] < -0.3]
    assert len(amont) >= 0.7*len(dedans), "%d flèches sur %d repartent vers l'amont" % (len(amont), len(dedans))
    assert all(x[5] == 128 for x in dedans), "flèches du contre-courant pas teintées : %s" % [x[5] for x in dedans][:10]
    assert teinte[3] == 0 and "contre-courant" in legende, "zone teintée %s, légende %r" % (teinte, legende)
    assert erreurs == [], erreurs


@essai
def v2_cisaillement_nuage_de_points_plus_dense_ou_ca_frotte_cote_lent_en_evidence(nav):
    import numpy as np
    L = meta_du_site()[0]["layers"]
    if "cisaillement" not in L:
        raise Saute("pas de ligne de cisaillement dans ces données")
    h2 = L["h2"]
    cis = couche(L["cisaillement"]["png"])[h2:2*h2]
    vus = {}
    for locale in ("fr-BE", "en-GB"):
        p = Page(nav, locale=locale, vue="map")
        exige(p)
        inter = p.js("[...document.querySelectorAll('#mapZonesP .file button')].map(b => b.textContent.trim())")
        allume(p, "map", "cisaillement")
        p.js("__lay__.pas2d(1.0)")
        pts, cle, couleurs, encre = p.js("__lay__.cis2d()"), p.texte("#mapZonesP .laykey"), p.js("__lay__.couleurs()"), p.js("__lay__.encre()")
        p.pg.click("#mapDive")
        p.attendre("3d")
        p.js("__scene__.goTo(__scene__.PLACES.top(), 0)")
        p.avance(1)
        trois = p.js("__lay__.cis3d().map(t => t.concat([__scene__.height(t[0], t[2]), __scene__.S.exag]))")
        vus[locale[:2]] = (inter, pts, cle, couleurs, encre, trois, p.js("__lay__.objets3d()"), p.erreurs)
        p.fermer()
    for langue, (inter, pts, cle, couleurs, encre, trois, objets, erreurs) in vus.items():
        mot = "tendance" if langue == "fr" else "trend"
        assert inter[1] == ("Cisaillement" if langue == "fr" else "Shear layer"), "%s : mots de Zones %s" % (langue, inter)
        assert len(pts) >= 60 and encre > 0, "%s : %d points, %d pixels" % (langue, len(pts), encre)
        R = np.array([cis[int(q[1]), int(q[0]), 0] if 0 <= int(q[1]) < h2 and 0 <= int(q[0]) < cis.shape[1] else 0 for q in pts])
        assert (R > 0).mean() >= 0.97, "%s : %d points hors de la ligne" % (langue, (R == 0).sum())
        nz = cis[..., 0][cis[..., 0] > 0]
        lo, hi = np.quantile(nz, 1/3), np.quantile(nz, 2/3)
        dens = lambda a, b: ((R > a) & (R <= b)).sum()/max(1, ((nz > a) & (nz <= b)).sum())
        assert dens(hi, 255) > 1.5*dens(0, lo), "%s : densité forte %.2f, faible %.2f" % (langue, dens(hi, 255), dens(0, lo))
        G = np.array([cis[int(q[1]), int(q[0]), 1] for q in pts if 0 <= int(q[1]) < h2 and 0 <= int(q[0]) < cis.shape[1]])
        lent = np.array([q[3] for q in pts if 0 <= int(q[1]) < h2 and 0 <= int(q[0]) < cis.shape[1]])
        assert ((G > 127) == (lent > 0)).mean() >= 0.95, "%s : côté lent mal marqué" % langue
        rl, rr = [q[4] for q in pts if q[3]], [q[4] for q in pts if not q[3]]
        assert rl and rr and np.mean(rl) > 1.25*np.mean(rr), "%s : côté lent pas mis en évidence (rayons %s / %s)" % (langue, np.mean(rl) if rl else None, np.mean(rr) if rr else None)
        assert couleurs["cisaillement"] not in (couleurs.get("carnassiers"), couleurs["retour"], couleurs["zone"]), "%s : couleurs %s" % (langue, couleurs)
        assert mot in cle.lower() and ("côté lent" if langue == "fr" else "slow side") in cle and not re.search(r"\d", cle), "%s : légende %r" % (langue, cle)
        assert len(trois) >= 30 and "cisaillement" in objets, "%s : 3D, %d points, objets %s" % (langue, len(trois), objets)
        mal = [t for t in trois if not (t[4]*t[5] if t[4] < 0 else t[4]) < t[1] < 0]
        assert len(mal) <= 0.03*len(trois), "%s : %d points hors de la colonne d'eau" % (langue, len(mal))
        assert erreurs == [], erreurs


@essai
def accueil_onglet_reglementation_ou_la_peche_est_interdite(nav):
    """17/12/2026, Clément : « un onglet réglementation dans l'artefact. Mais juste l'onglet, on le développera ensemble ».
    Rempli le 17/12/2026 vers 23 h (Clément) : seulement les endroits où la pêche est interdite, d'après la Maison wallonne de la pêche,
    pour expliquer en mots ce qui est rouge ; ni espèces, ni périodes, ni types d'eau."""
    vus = {}
    for locale, titre, h1 in (("fr-BE", "Réglementation", "Où la pêche est interdite"), ("en-GB", "Fishing rules", "Where fishing is banned")):
        p = Page(nav, locale=locale, vue="")
        lien = (p.pg.is_visible("#goRegl"), p.texte("#goRegl") if p.js("!!document.getElementById('goRegl')") else "")
        if not lien[0]:
            vus[locale] = (lien,)
            p.fermer()
            continue
        p.pg.click("#goRegl")
        vu = p.js("""(() => { const v = document.getElementById('regl'), a = [...v.querySelectorAll('article')].filter(x => x.offsetParent !== null);
                    return [!v.hidden, location.hash, a.map(x => x.dataset.lang), a[0] ? a[0].querySelector('h1').textContent.trim() : '', a[0] ? a[0].innerText.length : 0,
                      a[0] ? a[0].innerText : '', a[0] ? [...a[0].querySelectorAll('a[href]')].map(l => l.href) : []]; })()""")
        p.pg.click("#regl .gbar .langues [aria-pressed=false]")
        autre = p.js("[document.documentElement.lang, [...document.querySelectorAll('#regl article')].filter(x => x.offsetParent !== null).map(x => x.dataset.lang)]")
        p.pg.click("#reglBack")
        retour = p.js("!document.getElementById('home').hidden && document.getElementById('regl').hidden")
        vus[locale] = (lien, vu, autre, retour, titre, h1, p.erreurs)
        p.fermer()
    for locale, v in vus.items():
        assert len(v) > 1, "%s : pas de lien vers l'onglet Réglementation sur l'accueil (%s)" % (locale, v[0])
        lien, vu, autre, retour, titre, h1, erreurs = v
        code = locale[:2]
        assert titre in lien[1], "%s : lien %r" % (locale, lien)
        assert vu[0] and vu[1] == "#regl" and vu[2] == [code] and vu[3] == h1 and vu[4] > 600, "%s : onglet %s" % (locale, vu[:5])
        assert any("maisondelapeche.be" in l for l in vu[6]), "%s : source absente %s" % (locale, vu[6])
        assert "Ardennes" not in vu[5] and "namur" not in vu[5].lower(), "%s : l'onglet doit rester général (18/12, Clément : « ce sera une map entière »)" % locale
        interdits = ("espèce", "fermeture", "eaux vives", "eaux mixtes") if code == "fr" else ("species", "closed season", "fast water", "mixed water")
        assert not any(m in vu[5].lower() for m in interdits), "%s : l'onglet parle d'autre chose que des endroits interdits" % locale
        assert autre[0] != code and autre[1] == [autre[0]] and retour and erreurs == [], "%s : langue %s, retour %s, erreurs %s" % (locale, autre, retour, erreurs)


@essai
def accueil_onglet_reglementation_meme_style_que_le_mode_d_emploi(nav):
    """17/12/2026, Clément : « juste pas en rouge, on garde le style du reste »."""
    vus = {}
    for locale, taille in (("fr-BE", (390, 844)), ("fr-BE", (844, 390)), ("fr-BE", (320, 568))):
        p = Page(nav, locale=locale, taille=taille, vue="")
        vus[taille] = p.js("""(() => { const st = (s, q) => { const e = document.querySelector(s); if(!e) return null; const c = getComputedStyle(q ? e.querySelector(q) : e);
                return [c.backgroundColor, c.color, c.borderRadius, c.fontFamily]; };
            const r = id => { const b = document.getElementById(id).getBoundingClientRect(); return [Math.round(b.left), Math.round(b.top), Math.round(b.width), Math.round(b.height), Math.round(b.bottom)]; };
            return {guide: st('#goGuide'), regl: st('#goRegl'), gi: st('#goGuide', 'span'), ri: st('#goRegl', 'span'), rg: r('goGuide'), rr: r('goRegl'), vh: innerHeight}; })()""")
        p.fermer()
    for taille, v in vus.items():
        assert v["regl"] == v["guide"] and v["ri"] == v["gi"], "%s : style différent du mode d'emploi : %s / %s, pastille %s / %s" % (taille, v["regl"], v["guide"], v["ri"], v["gi"])
        assert v["rr"][3] >= 44 and (taille != (390, 844) or max(v["rr"][4], v["rg"][4]) <= v["vh"]), "%s : bouton trop petit ou hors de l'écran : %s" % (taille, v)


@essai
def reglementation_filtre_rouge_sans_explication_sur_la_carte(nav):
    """17/12/2026, Clément : « un filtre rouge sur les zones où c'est interdit, comme sur la carte de WalOnMap » ;
    « ne pas préciser les autres endroits » ; les seules explications sont dans l'onglet de la page de garde."""
    import numpy as np
    L = meta_du_site()[0].get("layers", {})
    R = L.get("reglementation")
    if not R:
        raise Saute("pas de couche Réglementation dans ces données")
    img = couche(R["png"])
    rouges = np.argwhere(img[..., 0] == 255)
    assert len(rouges), "aucune zone interdite dans reglementation.png"
    v, u = map(int, rouges[len(rouges) // 2])
    ci, cj = 4 * u + 1.5, 4 * v + 1.5
    vus = {}
    for locale, mots in (("fr-BE", ("Réglementation", "officiel", "interdite")), ("en-GB", ("Fishing rules", "official", "no fishing"))):
        p = Page(nav, locale=locale, vue="map")
        exige(p)
        allume(p, "map", "reglementation", ferme=False)
        inter = [x for x in interrupteurs(p, "#mapPanel") if x[0] == "reglementation"]
        etiquette = p.texte("#mapPanel .laykey [data-key=reglementation] em")
        note = p.js("(() => { const n = document.querySelector('#mapPanel [data-note=reglementation]'); return n ? n.textContent.trim() : ''; })()")
        referme(p, "#mapPanel")
        p.pg.wait_for_function("__lay__.pret()", timeout=60000)
        teinte = p.js("o => { const t = __lay__.LAY.tint; return [t[4*o], t[4*o+1], t[4*o+2], t[4*o+3]]; }", v * L["w2"] + u)
        filtre = p.js("() => { const t = __lay__.LAY.tint; let n = 0; for(let q = 0; q < t.length; q += 4) if(t[q+3] > 60 && t[q] > 180 && t[q+1] < 90) n++; return n; }")
        cle = p.texte("#mapPanel .laykey [data-key=reglementation]")
        p.js("([i, j]) => { const M = __map__.MAP; M.cx = i; M.cy = j; M.s = M.fit*4; __map__.zoom(M.vw/2, M.vh/2, 1); }", [ci, cj])
        p.js("() => __map__.probe(__map__.MAP.vw/2, __map__.MAP.vh/2)")
        lecture = p.texte("#mapRead")
        p.pg.click("#mapDive")
        p.attendre("3d")
        p.avance(0.1)
        objets = p.js("__lay__.objets3d()")
        vus[locale] = (inter, etiquette, note, teinte, filtre, cle, lecture, objets, mots, p.erreurs)
        p.fermer()
    n_rouge = int((img[..., 0] == 255).sum())
    for locale, (inter, etiquette, note, teinte, filtre, cle, lecture, objets, mots, erreurs) in vus.items():
        assert inter and inter[0][1] == mots[0] and inter[0][2] == "true" and etiquette == mots[1], "%s : interrupteur %s / %r" % (locale, inter, etiquette)
        assert teinte[0] > 180 and teinte[1] < 90 and 70 <= teinte[3] <= 170, "%s : il faut un filtre rouge (translucide) : %s" % (locale, teinte)
        assert abs(filtre - n_rouge) <= 0.1 * n_rouge + 4, "%s : %d pixels de filtre, %d attendus" % (locale, filtre, n_rouge)
        assert mots[2] in cle.lower() and "km" not in cle, "%s : légende %r" % (locale, cle)
        assert "km" not in note and len(note) < 60, "%s : aucune explication ni autre endroit dans le panneau : %r" % (locale, note)
        assert not any(w in lecture.lower() for w in ("pont", "passerelle", "bridge", "interdit", "no fishing", "autoris", "allowed")), "%s : aucune explication au toucher : %r" % (locale, lecture)
        assert "teinte" in objets, "%s : rien dans la 3D : %s" % (locale, objets)
        assert erreurs == [], erreurs


@essai
def v3_zones_absentes_pas_proposees_petite_zone_centree_sur_la_carte(nav):
    """17/12/2026, Clément : « y a des zones qui ne mettent rien en évidence, normal ? ». Une zone absente pour la situation
    est signalée dans la liste ; une très petite zone (stagnation) amène la carte sur elle, zoomée."""
    import numpy as np
    L = meta_du_site()[0]["layers"]
    Z = L["courant"].get("zones_best")
    if not Z:
        raise Saute("pas de zones de Best dans ces données")
    h2, w2 = L["h2"], L["w2"]
    zon = couche(L["courant"]["zones"])[h2:2*h2, :, 2]          # débit normal
    code = {"stagnation": 40, "deviation": 80, "decollement": 120, "vitesse_max": 160, "cisaillement": 200, "recuperation": 240}
    tailles = {z["cle"]: int((np.abs(zon - code[z["cle"]]) < 20).sum()) for z in Z}
    absentes = [k for k, n in tailles.items() if n == 0 or not next(z for z in Z if z["cle"] == k)["trouvee"].get("normal")]
    petite = min((k for k in tailles if tailles[k] > 0 and k not in absentes), key=lambda k: tailles[k])
    vv, uu = np.nonzero(np.abs(zon - code[petite]) < 20)
    ci, cj = 4 * (uu.mean() + 0.5) - 0.5, 4 * (vv.mean() + 0.5) - 0.5          # centre de la zone, en mailles de 50 cm
    vus = {}
    for locale, mot in (("fr-BE", "pas trouvée ici"), ("en-GB", "not found here")):
        p = Page(nav, locale=locale, taille=(390, 844), vue="map")
        exige(p)
        p.pg.click("#mapZones")
        p.pg.wait_for_function("__lay__.pret()", timeout=60000)
        etats = p.js("[...document.querySelectorAll('#mapZonesP .file [data-zone]')].map(b => [b.dataset.zone, b.offsetParent === null])")
        avant = p.js("__map__.MAP.s / __map__.MAP.fit")
        p.pg.click("#mapZonesP [data-zone=%s]" % petite)
        p.pg.wait_for_function("__lay__.pret()", timeout=60000)
        p.pg.wait_for_timeout(300)
        apres = p.js("""([i, j]) => { const M = __map__.MAP, P = document.getElementById('mapZonesP').getBoundingClientRect(), r = document.getElementById('mapGl').getBoundingClientRect();
                        const y = (j - M.cy)*M.s + M.vh/2, haut = document.getElementById('mapHead').getBoundingClientRect().bottom - r.top, bas = P.top - r.top;
                        return [M.s / M.fit, ((i - M.cx)*M.s + M.vw/2)/M.vw, (y - haut)/(bas - haut)]; }""", [ci, cj])           # place dans la partie de la carte que le tiroir laisse libre
        vus[locale] = (etats, avant, apres, mot, p.erreurs)
        p.fermer()
    for locale, (etats, avant, apres, mot, erreurs) in vus.items():
        assert absentes and [c for c, cachee in etats if cachee] == [c for c, _ in etats if c in absentes], "%s : une zone absente ne doit pas être proposée, les autres si : %s (absentes : %s)" % (locale, etats, absentes)
        assert apres[0] >= 1.5 * avant and 0.25 <= apres[1] <= 0.75 and 0.2 <= apres[2] <= 0.8, \
            "%s : la petite zone %s doit être centrée et zoomée : zoom %.2f -> %.2f, position %.2f, %.2f" % (locale, petite, avant, apres[0], apres[1], apres[2])
        assert erreurs == [], erreurs


@essai
def v3_plus_de_traits_dans_la_3d(nav):
    """17/12/2026, Clément : plus de traits dans la 3D, pour mieux décrire turbulences et contre-courants."""
    p = Page(nav, locale="fr-BE", vue="3d")
    exige(p)
    allume(p, "3d", "courant")
    p.avance(0.5)
    a = p.js("__lay__.etat()")
    p.fermer()
    assert a["plafond"]["c3"] >= 3000 and a["n3"]["courant"] >= 2000, "traits dans la 3D : %s (plafond %s)" % (a["n3"], a["plafond"])


@essai
def v2_zones_bouton_liste_des_six_zones_choix_mis_en_evidence(nav):
    import numpy as np
    L = meta_du_site()[0]["layers"]
    Z = L["courant"].get("zones_best")
    if not Z:
        raise Saute("pas de zones de Best dans ces données")
    h2 = L["h2"]
    zon = couche(L["courant"]["zones"])
    code = {"stagnation": 40, "deviation": 80, "decollement": 120, "vitesse_max": 160, "cisaillement": 200, "recuperation": 240}
    compte = lambda k, cle: int((np.abs(zon[k*h2:(k+1)*h2, :, 2] - code[cle]) < 20).sum())
    present = next(z for z in Z if z["trouvee"].get("normal") and compte(1, z["cle"]))
    absente = next(((z, s) for z in Z for k, s in enumerate(SITUATIONS) if not z["trouvee"].get(s)), None)
    vus = {}
    for locale in ("fr-BE", "en-GB"):
        langue = locale[:2]
        p = Page(nav, locale=locale, vue="map")
        exige(p)
        bouton = (p.pg.is_visible("#mapZones"), p.texte("#mapZones"))
        p.pg.click("#mapZones")
        liste = p.js("[...document.querySelectorAll('#mapZonesP .file [data-zone]')].map(b => [b.dataset.zone, b.textContent.trim()])")
        source = p.texte("#infoFlow")
        p.pg.click("#mapZonesP [data-zone=%s]" % present["cle"])
        p.pg.wait_for_function("__lay__.pret()", timeout=60000)
        z1 = p.js("__lay__.zone()")
        p.js("__lay__.pas2d(0.4)")
        z2 = p.js("__lay__.zone()")
        etat, encre, cle = p.texte("#mapZonesP .laykey"), p.js("__lay__.encre()"), p.texte("#mapZonesP .laykey")
        referme(p, "#mapZonesP")
        p.pg.click("#mapDive")
        p.attendre("3d")
        p.avance(0.1)
        objets = p.js("__lay__.objets3d()")
        p.pg.click("#bZones")
        trois = p.js("[...document.querySelectorAll('#diveZonesP [data-zone]')].filter(b => b.getAttribute('aria-checked') === 'true').map(b => b.dataset.zone)")
        manque = None
        if absente:
            z, s = absente
            p.pg.click("#diveZonesP [role=radio][data-sit=%s]" % s)
            offerte = p.pg.is_visible("#diveZonesP [data-zone=%s]" % z["cle"])
            p.js("c => __lay__.choisirZone(c)", z["cle"])
            p.pg.wait_for_function("__lay__.pret()", timeout=60000)
            p.avance(0.1)
            manque = (offerte, p.js("__lay__.zone()"), p.js("__lay__.objets3d()"))
        p.js("__lay__.choisirZone(null)")
        p.pg.click("#diveZonesP [data-zone=%s]" % present["cle"])
        p.pg.click("#diveZonesP [data-zone=%s]" % present["cle"])          # touchée une seconde fois : éteinte
        p.avance(0.1)
        rien = (p.js("__lay__.zone()"), p.js("__lay__.objets3d()"))
        vus[langue] = (bouton, liste, source, z1, z2, etat, encre, cle, objets, trois, manque, rien, p.erreurs)
        p.fermer()
    for langue, (bouton, liste, source, z1, z2, etat, encre, cle, objets, trois, manque, rien, erreurs) in vus.items():
        assert bouton == (True, "Zones"), "%s : bouton %s" % (langue, bouton)
        assert set(x[0] for x in liste) == set(z["cle"] for z in Z) | {"abri", "retour"} and liste[0][0] == "cisaillement", "%s : liste %s" % (langue, [x[0] for x in liste])
        assert all(dict(liste)[z["cle"]] == z["nom"][langue] for z in Z), "%s : noms : %s" % (langue, liste)
        assert present["explique"][langue][1:] in etat, "%s : la phrase de la zone manque : %r" % (langue, etat)
        assert "Best" in source and "1987" in source, "%s : ligne de source %r" % (langue, source)
        assert z1 and z1["cle"] == present["cle"] and z1["pixels"] == compte(1, present["cle"]) and not z1["absente"], "%s : zone choisie %s, attendu %d pixels" % (langue, z1, compte(1, present["cle"]))
        assert abs(z1["alpha"] - z2["alpha"]) >= 0.05 and encre > 0, "%s : pas de pulsation (%s puis %s) ou rien de dessiné (%d)" % (langue, z1["alpha"], z2["alpha"], encre)
        assert present["nom"][langue] in cle and present["nom"][langue] in etat, "%s : la zone choisie n'est pas nommée (légende %r, panneau %r)" % (langue, cle, etat)
        assert "zone" in objets and trois == [present["cle"]], "%s : 3D, objets %s, choix %s" % (langue, objets, trois)
        if manque:
            assert not manque[0] and manque[1]["pixels"] == 0 and manque[1]["absente"] and "zone" not in manque[2], "%s : zone absente : %s" % (langue, manque)
        assert rien[0] is None and "zone" not in rien[1], "%s : après « aucune » : %s" % (langue, rien)
        assert erreurs == [], erreurs


@essai
def v2_carnassiers_nuages_plus_gros_plus_denses_et_visibles_dans_la_3d(nav):
    import io
    import numpy as np
    from PIL import Image
    p = Page(nav, locale="fr-BE", taille=(1200, 750), vue="map")
    exige(p)
    allume(p, "map", "carnassiers")
    p.js("__lay__.pas2d(1.0)")
    pts = p.js("__lay__.points2d()")
    p.pg.click("#mapDive")
    p.attendre("3d")
    p.js("__lay__.set('carnassiers', false)")                       # allumée sur la carte : on l'éteint pour la mesure « sans »
    p.js("__scene__.goTo(__scene__.PLACES.top(), 0)")
    p.avance(0.5)
    rouge = lambda: (lambda a: int(((a[..., 0] > 150) & (a[..., 1] < 90) & (a[..., 2] < 90)).sum()))(np.array(Image.open(io.BytesIO(p.pg.locator("#gl").screenshot())).convert("RGB")).astype(int))
    sans = rouge()
    p.js("__lay__.set('carnassiers', true)")
    p.pg.wait_for_function("__lay__.pret()", timeout=60000)
    p.avance(1.0)
    haut = rouge()
    car = couche(meta_du_site()[0]["layers"]["carnassiers"]["png"])
    h2 = car.shape[0]//4
    J, I = np.unravel_index(np.argmax(car[h2:2*h2, :, 0]), car[h2:2*h2, :, 0].shape)    # au fond, là où la densité est la plus forte (depuis 12 h 49, les zones faibles sont petites et pâles)
    p.pose(p.js("i => __t.wx(i)", 4*int(I) + 2), p.js("j => __t.wz(j)", 4*int(J) + 2), 1.2, COULOIR["yaw"])
    p.avance(1.0)
    bas = rouge()
    erreurs = p.erreurs
    p.fermer()
    fort = [q for q in pts if q[4] >= 0.6]                          # depuis 12 h 49 : gros et opaques là où la densité est forte, petits et pâles ailleurs
    faible = [q for q in pts if q[4] < 0.3]
    assert len(fort) >= 30, "%d points dans les zones fortes (sur %d)" % (len(fort), len(pts))
    assert np.median([q[3] for q in fort]) >= 4.5, "rayon médian %.1f px dans les zones fortes" % np.median([q[3] for q in fort])
    if len(faible) >= 5:
        assert np.median([q[3] for q in faible]) < 0.75*np.median([q[3] for q in fort]), "les points des zones faibles ne sont pas plus petits"
    assert haut - sans >= 400, "vue d'ensemble : %d pixels rouges en plus seulement" % (haut - sans)
    assert bas >= 150, "au fond : %d pixels rouges" % bas
    assert erreurs == [], erreurs


POINTE = (465, 335)     # maille de la pointe de la confluence Sambre–Meuse (relevée sur l'aperçu du courant)


@essai
def v2_la_confluence_d_abord_au_zoom_de_depart(nav):
    # Clément, 12 h 49 : « trop d'info tue l'info ; le point le plus intéressant, et de loin, c'est la confluence ». À 390 x 844, zoom de départ :
    # la majorité des points carnassiers dessinés sont à moins de 100 m de la pointe ; les flèches y sont plus serrées qu'ailleurs.
    import numpy as np
    L = meta_du_site()[0]["layers"]
    h2 = L["h2"]
    pi, pj = (POINTE[0] + 0.5)/4, (POINTE[1] + 0.5)/4
    d = lambda u, v: math.hypot(u - pi, v - pj)*4*0.5                  # mètres
    p = Page(nav, locale="fr-BE", taille=(390, 844), vue="map")
    exige(p)
    allume(p, "map", "carnassiers", "courant")
    p.js("__lay__.pas2d(1.0)")
    pts, fl = p.js("__lay__.points2d()"), []
    for _ in range(4):
        fl += p.js("__lay__.traits2d()")
        p.js("__lay__.pas2d(1.0)")
    erreurs = p.erreurs
    p.fermer()
    cour = couche(L["courant"]["png"])[h2:2*h2]
    eau = np.argwhere(cour[..., 2] > 0)
    part_eau = np.mean([d(i + 0.5, j + 0.5) < 100 for j, i in eau])
    pres = np.mean([d(q[0], q[1]) < 100 for q in pts]) if pts else 0
    fpres = np.mean([d(q[0], q[1]) < 100 for q in fl]) if fl else 0
    assert len(pts) >= 20 and pres > 0.5, "%d points carnassiers, %.0f %% à moins de 100 m de la pointe" % (len(pts), 100*pres)
    assert fpres >= 1.3*part_eau, "flèches : %.0f %% à moins de 100 m de la pointe, pour %.0f %% de l'eau" % (100*fpres, 100*part_eau)
    assert erreurs == [], erreurs


@essai
def v2_textes_nouveaux_dans_les_deux_langues_sans_chiffre(nav):
    L = meta_du_site()[0]["layers"]
    if not L.get("courant", {}).get("zones_best") or "cisaillement" not in L:
        raise Saute("ni zones ni cisaillement dans ces données")
    vus = {}
    for locale in ("fr-BE", "en-GB"):
        p = Page(nav, locale=locale, vue="map")
        exige(p)
        allume(p, "map", "courant", "cisaillement", ferme=False)
        textes = set(p.js(RELEVE))
        cles = p.texte("#mapPanel .laykey") + " " + p.texte("#mapZonesP .laykey")
        panneau = p.texte("#mapPanel .file") + " " + p.texte("#mapPanel .nap")
        referme(p, "#mapPanel")
        p.pg.click("#mapZones")
        p.pg.click("#mapZonesP [data-zone=abri]")
        textes.update(p.js(RELEVE))
        zones = p.texte("#mapZonesP .file") + " " + p.texte("#mapZonesP .laykey")
        referme(p, "#mapZonesP")
        p.pg.click("#mapDive")
        p.attendre("3d")
        p.pg.click("#bInfo")
        textes.update(p.js(RELEVE))
        info = p.texte("#infoFlow")
        vus[locale[:2]] = (sorted(textes), cles, panneau, zones, info, p.erreurs)
        p.fermer()
    donnees = [d for d in feuilles(L, en=True) if len(d) >= 6]
    for langue, (textes, cles, panneau, zones, info, erreurs) in vus.items():
        for t in (cles, panneau, zones):
            assert not re.search(r"\d", t), "%s : chiffre dans %r" % (langue, t)
        mot = "tendance" if langue == "fr" else "trend"
        assert cles.lower().count(mot) >= 2, "%s : le mot %r doit rester sur le courant et le cisaillement : %r" % (langue, mot, cles)
        c = L["courant"]
        for v in (c["turbulence"]["modele"], c["turbulence"]["pourquoi"], c["source_scientifique"], L["cisaillement"]["note"]):
            assert re.sub(r"\s+", " ", v[langue]).strip() in info, "%s : %r absent de l'info" % (langue, v[langue])
        if langue == "fr":
            restes = [t for t in textes for m in ANGLAIS if re.search(r"(?<![A-Za-zÀ-ÿ])" + re.escape(m) + r"(?![A-Za-zÀ-ÿ])", t)]
        else:
            restes = [t for t in textes if not any(d in t for d in donnees) for m in FRANCAIS if re.search(r"(?<![A-Za-zÀ-ÿ'’])" + re.escape(m) + r"(?![A-Za-zÀ-ÿ])", t)]
        assert not restes, "%s : textes de l'autre langue : %s" % (langue, restes[:8])
        assert erreurs == [], erreurs


@essai
def v2_petits_ecrans_bouton_zones_et_panneaux_utilisables(nav):
    if not (meta_du_site()[0]["layers"].get("courant") or {}).get("zones_best"):
        raise Saute("pas de zones de Best dans ces données")
    rate = []
    for taille in ((320, 568), (390, 844), (844, 390)):
        for locale in ("fr-BE", "en-GB"):
            p = Page(nav, locale=locale, taille=taille)
            exige(p)
            nom = "%d x %d %s" % (taille[0], taille[1], locale[:2])
            p.js("['courant', 'cisaillement', 'carnassiers'].forEach(i => __lay__.set(i, true))")
            p.pg.wait_for_function("__lay__.pret()", timeout=60000)
            p.js("__lay__.choisirZone(__lay__.zones()[0].cle)")
            p.avance(0.05)
            p.js("document.fonts.ready.then(() => window.dispatchEvent(new Event('resize')))")
            p.pg.wait_for_timeout(250)
            caches = p.js(A_PORTEE, "#diveDock button, #lift button, #eau button, #diveHead button")
            dessus = p.js("(c => { const f = %s; return f('#hud, #side', '#stick, #lift, #eau, #diveDock, #diveHead'); })()" % CROISE)
            em = 0
            if caches or dessus or em > 0:
                rate.append("%s, 3D : recouverts %s, croisements %s, légende sur « Bouger » de %.0f px" % (nom, caches, dessus, em))
            for vue in ("3d", "map"):
                if vue == "map":
                    p.pg.click("#bMap")
                    p.attendre("map")
                    p.pg.wait_for_timeout(250)
                    caches = p.js(A_PORTEE, "#mapTools button, #mapHead button, #mapDock button")
                    dessus = p.js("(c => { const f = %s; return f('#mapHide', '#mapScale, #mapLegend, #mapDock, #mapHead'); })()" % CROISE)
                    if caches or dessus:
                        rate.append("%s, carte : recouverts %s, croisements %s" % (nom, caches, dessus))
                b, P = ("#bZones", "#diveZonesP") if vue == "3d" else ("#mapZones", "#mapZonesP")
                p.pg.click(b)
                p.pg.click(P + " .simu")
                r = p.js("""s => { const P = document.querySelector(s), r = P.getBoundingClientRect();
                    return {haut: r.top, bas: r.bottom, H: innerHeight, W: innerWidth, gauche: r.left, droite: r.right, defile: P.scrollHeight - P.clientHeight,
                      petits: [...P.querySelectorAll('button')].filter(b => { const q = b.getBoundingClientRect(); return b.offsetParent && (q.height < 40 || q.width < 40); }).map(b => b.textContent.trim().slice(0, 18))}; }""", P)
                ok = r["haut"] >= 0 and r["bas"] <= r["H"] + 0.5 and r["gauche"] >= 0 and r["droite"] <= r["W"] + 0.5 and (r["defile"] <= 40 or taille[1] < 620)
                if not ok or r["petits"]:
                    rate.append("%s %s : panneau des zones de %.0f à %.0f px sur %d, défilement %d px, trop petits %s" % (nom, vue, r["haut"], r["bas"], r["H"], r["defile"], r["petits"]))
                referme(p, P)
            if p.erreurs:
                rate.append("%s : %s" % (nom, p.erreurs[:2]))
            p.fermer()
    assert not rate, " ; ".join(rate)


@essai
def v2_ancien_format_sans_nappes_ni_zones_rien_ne_casse(nav):
    def ancien(m):
        c = m["layers"]["courant"]
        for k in ("nappes", "zones_best", "turbulence", "source_scientifique"):
            c.pop(k, None)
        m["layers"].pop("cisaillement", None)
    p = PageModifiee(nav, changer_meta(ancien), locale="fr-BE", vue="map")
    exige(p)
    carte = (p.pg.is_visible("#mapZones"), p.js("document.querySelectorAll('[data-nappe], [data-layer=cisaillement]').length"))
    allume(p, "map", "courant")
    p.js("__lay__.pas2d(0.3)")
    t = p.js("__lay__.traits2d()")
    p.pg.click("#mapDive")
    p.attendre("3d")
    p.pose(COULOIR["x"], COULOIR["z"], 2.0, COULOIR["yaw"])
    p.avance(1)
    trois = (p.pg.is_visible("#bZones"), p.js("__lay__.traits3d().map(t => { const g = __scene__.height(t[0], t[2]); return t[1] - (g < 0 ? g*__scene__.S.exag : g); })"))
    erreurs = p.erreurs
    p.fermer()
    assert carte == (True, 0) and trois[0], "ancien format : bouton Zones %s / %s, nappes ou cisaillement %d" % (carte[0], trois[0], carte[1])
    assert len(t) >= 20 and all(x[8] == "" for x in t), "ancien format, carte : %d flèches, nappes %s" % (len(t), {x[8] for x in t})
    assert len(trois[1]) >= 20 and all(0.05 <= h <= 1.5 for h in trois[1]), "ancien format, 3D : flèches près du fond attendues : %s" % [round(h, 2) for h in trois[1][:8]]
    assert erreurs == [], erreurs


# ---------------------------------------------------------------- lignes de courant (oracle du 17/12/2026, 22 h 59)

def lignes_pretes(p):
    p.pg.wait_for_function("typeof LIG !== 'undefined' && LIG.ready && !!LIG.lines", timeout=120000)


@essai
def lignes_choix_sur_la_carte_et_dans_la_3d_sans_couche_nouvelle(nav):
    # Examen 2 et 3 : « Lignes de courant » est un dessin de la couche Courant, pas une couche ; carte 2D et 3D.
    p = Page(nav, locale="fr-BE", taille=(390, 844), vue="map")
    exige(p)
    avant = p.js("[...document.querySelectorAll('#mapPanel [data-layer]')].map(b => b.dataset.layer)")
    allume(p, "map", "courant", ferme=False)
    p.pg.click("#mapPanel [data-dessin=lignes]")
    lignes_pretes(p)
    apres = p.js("[...document.querySelectorAll('#mapPanel [data-layer]')].map(b => b.dataset.layer)")
    boite = p.js("(() => { const b = document.querySelector('#mapPanel .lig'); return b && !b.hidden && b.offsetHeight > 40; })()")
    encre = p.js("__lay__.encre()")
    referme(p, "#mapPanel"); p.pg.click("#mapDive"); p.attendre("3d"); p.avance(0.2)
    vu3d = p.js("!!(LIG.group && LIG.group.visible && LIG.group.children.length >= 3)")
    trois = p.js("[...document.querySelectorAll('#divePanel [data-dessin]')].map(b => [b.dataset.dessin, b.getAttribute('aria-checked')])")
    p.js("__lay__.dessin && __lay__.dessin('traits')")
    err = p.erreurs; p.fermer()
    assert avant == apres, "liste des couches changée : %s -> %s" % (avant, apres)
    assert boite, "le bloc des débits n'apparaît pas sous le choix"
    assert encre > 2000, "rien n'est dessiné sur la carte (%d pixels)" % encre
    assert vu3d, "les lignes ne sont pas dans la 3D"
    assert ["lignes", "true"] in trois, "3D : choix %s" % trois
    assert err == [], err


@essai
def lignes_couleur_etiree_sur_les_debits_affiches(nav):
    # Examen 4 et 5 : la couleur ne suit que la vitesse ; la plus vive va au plus rapide des débits affichés, en étiage comme en crue ; légende sans chiffre.
    p = Page(nav, locale="fr-BE", taille=(390, 844), vue="map")
    exige(p); allume(p, "map", "courant", ferme=False); p.pg.click("#mapPanel [data-dessin=lignes]"); lignes_pretes(p)
    res = {}
    for nom, q in (("etiage", [6, 25]), ("crue", [140, 700])):
        p.js("q => { LIG.q = {sambre: q[0], meuse: q[1], today: false}; ligEnsure(); }", q)
        res[nom] = p.js("(() => { const v = []; for(const L of LIG.lines) for(let k = 3; k < L.length; k += 4) v.push(L[k]); v.sort((a, b) => a - b); return [v[Math.floor(0.995*v.length)], LIG.vref, v[Math.floor(0.5*v.length)]]; })()")
    cle = p.texte("#mapPanel .laykey [data-key=courant]") if p.pg.is_visible("#mapPanel .laykey") else ""
    p.fermer()
    import re
    for nom, (v995, vref, v50) in res.items():
        assert abs(v995 - vref) <= 0.02*vref + 1e-6, "%s : référence de couleur %.4f, plus rapide %.4f" % (nom, vref, v995)
    assert res["crue"][2] > 8*res["etiage"][2], "vitesses médianes étiage %.3f, crue %.3f" % (res["etiage"][2], res["crue"][2])
    assert not re.search(r"\d", cle), "chiffre dans la légende du courant : %r" % cle


@essai
def lignes_debit_double_vitesses_a_peu_pres_doublees(nav):
    # Examen 7 : doubler les deux débits double à peu près les vitesses (même dessin, autre force).
    p = Page(nav, locale="fr-BE", taille=(390, 844), vue="map")
    exige(p); allume(p, "map", "courant", ferme=False); p.pg.click("#mapPanel [data-dessin=lignes]"); lignes_pretes(p)
    m = []
    for q in ([15, 100], [30, 200]):
        p.js("q => { LIG.q = {sambre: q[0], meuse: q[1], today: false}; ligEnsure(); }", q)
        m.append(p.js("(() => { let s = 0, n = 0; const F = LIG.F; for(let o = 0; o < F.v.length; o++) if(F.eau[o]){ s += F.v[o]; n++; } return s/n; })()"))
    p.fermer()
    assert 1.6 <= m[1]/m[0] <= 2.4, "rapport des vitesses moyennes %.2f" % (m[1]/m[0])


@essai
def lignes_jauge_a_gauche_en_etiage_a_droite_en_grosse_crue(nav):
    # Examen 6 : la jauge vient de l'historique mesuré.
    p = Page(nav, locale="fr-BE", taille=(390, 844), vue="map")
    exige(p); allume(p, "map", "courant", ferme=False); p.pg.click("#mapPanel [data-dessin=lignes]"); lignes_pretes(p)
    pos = []
    for q in ([5, 20], [150, 800]):
        p.js("q => { LIG.q = {sambre: q[0], meuse: q[1], today: false}; ligEnsure(); ligPanel(); }", q)
        pos.append(p.js("parseFloat(document.querySelector('#mapPanel .lgauge i').style.left)"))
    p.fermer()
    assert pos[0] < 15 and pos[1] > 95, "positions de la jauge %s" % pos


@essai
def lignes_crue_plus_de_champignons_et_de_kolks_qu_en_etiage(nav):
    # Examen 8, revu : à ces vitesses la forme des lignes dépend du lit, pas du débit (même allure en étiage et en crue, écrit dans le mode d'emploi).
    # Ce qui change avec le débit : l'eau monte assez vite pour ouvrir la surface (champignons, kolks) surtout en crue.
    p = Page(nav, locale="fr-BE", taille=(390, 844), vue="map")
    exige(p); allume(p, "map", "courant", ferme=False); p.pg.click("#mapPanel [data-dessin=lignes]"); lignes_pretes(p)
    r = {}
    for nom, q in (("etiage", [6, 25]), ("crue", [140, 700])):
        p.js("q => { LIG.q = {sambre: q[0], meuse: q[1], today: false}; ligEnsure(); }", q)
        r[nom] = p.js("""(() => { let s = 0, n = 0; for(const L of LIG.lines){ let a = 1, b = 0; for(let k = 1; k < L.length; k += 4){ a = Math.min(a, L[k]); b = Math.max(b, L[k]); } s += b - a; n++; }
          return {champignons: LIG.lines.caps.length/2, kolks: LIG.kolks.at.length, etendue: s/n}; })()""")
    p.fermer()
    assert r["crue"]["champignons"] >= 3*max(1, r["etiage"]["champignons"]), r
    assert r["crue"]["kolks"] >= 2 and r["etiage"]["kolks"] < r["crue"]["kolks"], r
    assert r["crue"]["etendue"] > 0.35 and r["etiage"]["etendue"] > 0.35, r


@essai
def lignes_champignons_serres_sur_la_ligne_de_cisaillement(nav):
    # Examen 9 : en crue, les champignons sont au moins deux fois plus serrés sur la ligne de cisaillement (cisaillement >= 0,3 du plus fort) qu'ailleurs.
    p = Page(nav, locale="fr-BE", taille=(390, 844), vue="map")
    exige(p); allume(p, "map", "courant", ferme=False); p.pg.click("#mapPanel [data-dessin=lignes]"); lignes_pretes(p)
    p.js("LIG.q = {sambre: 140, meuse: 700, today: false}; ligEnsure();")
    r = p.js("""(() => { const F = LIG.F, C = LIG.lines.caps; let aS = 0, aA = 0, nS = 0, nA = 0;
      for(let o = 0; o < F.s.length; o++) if(F.eau[o]){ if(F.s[o] >= 0.3) aS++; else aA++; }
      for(let k = 0; k < C.length; k += 2){ if(ligBil(F.s, C[k], C[k + 1]) >= 0.3) nS++; else nA++; }
      return [nS, aS, nA, aA]; })()""")
    p.fermer()
    nS, aS, nA, aA = r
    assert aS > 0 and nS + nA >= 8, r
    assert nS/aS >= 2*nA/max(aA, 1), "champignons : %d sur %d mailles de cisaillement, %d sur %d ailleurs" % tuple(r)


@essai
def lignes_kolks_sur_le_cisaillement_et_sans_cercle_sur_la_carte(nav):
    # Examen 9, 11 et 12 : kolks à des endroits calculés (cisaillement fort) ; éclatements de traits, aucun cercle.
    p = Page(nav, locale="fr-BE", taille=(390, 844), vue="map")
    exige(p); allume(p, "map", "courant", ferme=False); p.pg.click("#mapPanel [data-dessin=lignes]"); lignes_pretes(p)
    p.js("LIG.q = {sambre: 140, meuse: 700, today: false}; ligEnsure();")
    k = p.js("(() => { const F = LIG.F; return LIG.kolks.at.map(([x, z]) => ligBil(F.s, x, z)); })()")
    moy = p.js("(() => { const F = LIG.F; let s = 0, n = 0; for(let o = 0; o < F.s.length; o++) if(F.eau[o]){ s += F.s[o]; n++; } return s/n; })()")
    arcs = p.js("(() => { let n = 0; const c = document.createElement('canvas').getContext('2d'), o = c.arc; CanvasRenderingContext2D.prototype.arc = function(){ n++; return o.apply(this, arguments); }; layMapDraw(); CanvasRenderingContext2D.prototype.arc = o; return n; })()")
    p.fermer()
    assert len(k) >= 2 and min(k) > 2*moy, "cisaillement aux kolks %s, moyenne %.3f" % (k, moy)
    assert arcs == 0, "%d arcs (cercles) tracés sur la carte" % arcs


@essai
def lignes_debits_du_jour_affiches_avec_leur_heure(nav):
    # Examen 13 : la page s'ouvre sur les débits du jour (today.js), heure du relevé affichée ; « Aujourd'hui » y revient.
    p = Page(nav, locale="fr-BE", taille=(390, 844), vue="map")
    exige(p); allume(p, "map", "courant", ferme=False); p.pg.click("#mapPanel [data-dessin=lignes]"); lignes_pretes(p)
    T = p.js("window.TODAY"); q = p.js("ligFlows()"); txt = p.texte("#mapPanel .lig .lq")
    p.js("LIG.q = {sambre: 40, meuse: 300, today: false}; ligEnsure(); ligPanel();")
    vis = p.js("!document.querySelector('#mapPanel .ltoday').hidden")
    p.pg.click("#mapPanel .ltoday"); q2 = p.js("ligFlows()")
    p.fermer()
    assert T and T.get("quand"), "today.js absent ou vide : %s" % T
    assert q["today"] and abs(q["meuse"] - T["meuse"]) < 1e-6 and abs(q["sambre"] - T["sambre"]) < 1e-6, q
    assert T["quand"] in txt, "heure du relevé absente : %r" % txt
    assert vis and q2["today"], "bouton Aujourd'hui : %s %s" % (vis, q2)


@essai
def lignes_au_dela_de_la_grille_la_page_le_dit(nav):
    # Examen 16 (piège) : Meuse à 1 200 m³/s, au-delà de la grille calculée.
    p = Page(nav, locale="fr-BE", taille=(390, 844), vue="map")
    exige(p); allume(p, "map", "courant", ferme=False); p.pg.click("#mapPanel [data-dessin=lignes]"); lignes_pretes(p)
    p.js("LIG.q = {sambre: 15, meuse: 1200, today: false}; ligEnsure(); ligPanel();")
    note = p.texte("#mapPanel .lig .lnote"); p.fermer()
    assert "Au-delà des débits calculés" in note, note


@essai
def lignes_cas_mixte_la_ligne_de_rencontre_se_deplace(nav):
    # Examen 18 (piège) : Sambre en crue, Meuse basse : la part de l'eau qui vient de la Sambre et la vitesse dans la Sambre changent le dessin.
    p = Page(nav, locale="fr-BE", taille=(390, 844), vue="map")
    exige(p); allume(p, "map", "courant", ferme=False); p.pg.click("#mapPanel [data-dessin=lignes]"); lignes_pretes(p)
    d = []
    for q in ([140, 25], [6, 700]):
        p.js("q => { LIG.q = {sambre: q[0], meuse: q[1], today: false}; ligEnsure(); }", q)
        d.append(p.js("(() => { const F = LIG.F, o = []; for(let k = 0; k < F.dx.length; k += 37) if(F.eau[k]) o.push(Math.atan2(F.dz[k], F.dx[k])); return o; })()"))
    p.fermer()
    import math
    diff = [abs(math.atan2(math.sin(a - b), math.cos(a - b))) for a, b in zip(*d)]
    assert max(diff) > 0.15, "le dessin du courant ne change pas entre les deux cas mixtes (écart max %.3f rad)" % max(diff)



@essai
def lignes_vitesses_coherentes_avec_le_debit(nav):
    # Examen 7 bis : la vitesse moyenne colle au débit. Ce qui entre et sort par les bords du cadre (vitesse moyennée sur la hauteur × profondeur)
    # vaut Sambre + Meuse à 15 % près, sur un couple calculé et sur un couple mélangé.
    p = Page(nav, locale="fr-BE", taille=(390, 844), vue="map")
    exige(p); allume(p, "map", "courant", ferme=False); p.pg.click("#mapPanel [data-dessin=lignes]"); lignes_pretes(p)
    res = []
    for q in ([15, 180], [30, 300]):
        p.js("q => { LIG.q = {sambre: q[0], meuse: q[1], today: false}; ligEnsure(); }", q)
        res.append(p.js("""(() => { const F = LIG.F, h = LIG.h, dl = [4*CZ, 4*CX]; let ent = 0, sor = 0;
          const bord = (o, nx, nz, d) => { if(!F.eau[o]) return; const U = F.v[o]/Math.max(fProf(Math.max(h[o], 0.5), 0.5), 1e-3), un = -(F.dx[o]*nx + F.dz[o]*nz)*U*h[o]*d; if(un > 0) ent += un; else sor -= un; };
          for(let j = 0; j < H2; j++){ bord(j*W2, -1, 0, dl[0]); bord(j*W2 + W2 - 1, 1, 0, dl[0]); }
          for(let i = 0; i < W2; i++){ bord(i, 0, -1, dl[1]); bord((H2 - 1)*W2 + i, 0, 1, dl[1]); }
          return [ent, sor]; })()"""))
    p.fermer()
    for q, (ent, sor) in zip(([15, 180], [30, 300]), res):
        Q = sum(q)
        assert abs(ent - Q) <= 0.15*Q and abs(sor - Q) <= 0.15*Q, "débits %s : entre %.0f, sort %.0f m³/s (attendu %d)" % (q, ent, sor, Q)



@essai
def lignes_sans_releve_du_jour_debits_habituels_annonces(nav):
    # Examen 14 (piège) : une station muette ou today.js absent -> débits habituels (médianes mesurées), et la page le dit.
    p = Page(nav, locale="fr-BE", taille=(390, 844), vue="map")
    exige(p); allume(p, "map", "courant", ferme=False); p.pg.click("#mapPanel [data-dessin=lignes]"); lignes_pretes(p)
    p.js("window.TODAY = {sambre: 0, meuse: 92, quand: '?'}; LIG.q = null; ligEnsure(); ligPanel();")
    q = p.js("ligFlows()"); h = p.js("LAYERS.lignes.habituel"); txt = p.texte("#mapPanel .lig .lq"); err = p.erreurs
    p.fermer()
    assert not q["today"] and q["sambre"] == h["sambre"] and q["meuse"] == h["meuse"], q
    assert "Pas de relevé" in txt, txt
    assert err == [], err


@essai
def page_sans_couches_ni_zones_pas_de_mot_vide(nav):
    """Un canal ou un lac sans calcul : ni « Zones », ni « Simulation », ni « Analyse automatique »."""
    p = PageModifiee(nav, changer_meta(lambda m: (m.pop("layers", None), m.pop("zones", None))), locale="fr-BE", taille=(390, 844))
    vus = {s: p.pg.is_visible(s) for s in ("#bZones", "#bAna", "#bTour", "#bPits", "#bLay")}
    p.pg.click("#bLay")
    simu, err = p.js("document.querySelectorAll('.simu').length"), p.erreurs
    p.fermer()
    assert vus == {"#bZones": False, "#bAna": False, "#bTour": True, "#bPits": True, "#bLay": True} and simu == 0 and err == [], (vus, simu, err)


@essai
def lignes_les_curseurs_entrainent_les_zones_et_les_carnassiers(nav):
    """23/12/2026 : un seul débit pour toute la page. Meuse montée au curseur : la situation suit ; « Aujourd'hui » ramène celle du relevé."""
    p = Page(nav, locale="fr-BE", taille=(390, 844), vue="map")
    exige(p); allume(p, "map", "courant", ferme=False); p.pg.click("#mapPanel [data-dessin=lignes]"); lignes_pretes(p)
    lit = "[SITS[LAY.sit], [...document.querySelectorAll('#mapPanel [data-sit]')].filter(b => b.getAttribute('aria-checked') === 'true').map(b => b.dataset.sit)]"
    jour = p.js("SITS[todaySit()]"); depart = p.js(lit)
    p.js("(() => { const i = document.querySelector('#mapPanel .lig input[data-r=meuse]'); i.value = 1000; i.dispatchEvent(new Event('input')); })()"); p.pg.wait_for_timeout(1500)
    monte = p.js(lit)
    p.pg.click("#mapPanel .ltoday"); p.pg.wait_for_timeout(1500)
    retour, err = p.js(lit), p.erreurs; p.fermer()
    assert depart == [jour, [jour]] and monte == ["grosse_crue", ["grosse_crue"]] and retour == depart, (jour, depart, monte, retour)
    assert err == [], err


@essai
def lignes_textes_en_anglais_sans_francais(nav):
    # Examen 17 : panneau en anglais pour une page anglaise.
    p = Page(nav, locale="en-GB", taille=(390, 844), vue="map")
    exige(p); allume(p, "map", "courant", ferme=False); p.pg.click("#mapPanel [data-dessin=lignes]"); lignes_pretes(p)
    t = p.texte("#mapPanel .lig") + " " + p.texte("#mapPanel .laykey") + " " + p.texte("#mapLegend"); b = p.texte("#mapPanel [data-dessin=lignes]"); p.fermer()
    assert b == "Streamlines", b
    for mot in ("Flows", "Strength of the current", "slow", "fast"):
        assert mot in t, "%r absent : %r" % (mot, t)
    for mot in ("Débits", "Force", "étirées", "lent", "rapide", "Relevé"):
        assert mot not in t, "%r en anglais : %r" % (mot, t)


@essai
def lignes_restent_entre_le_fond_et_la_surface(nav):
    # Examen 19 : chaque point des lignes est entre le fond relevé et la surface, à la même exagération que la 3D.
    p = Page(nav, locale="fr-BE", taille=(390, 844), vue="3d")
    p.js("__lay__.set('courant', true); dessinSet('lignes');"); lignes_pretes(p); p.avance(0.2)
    n = p.js("""(() => { let mal = 0, tot = 0; for(const L of LIG.lines) for(let o = 0; o < L.length; o += 40){ const x = L[o], z = L[o + 2], y = ligY(L[o + 1], x, z), f = exagY(height(x, z)); tot++;
      if(y < f - 0.05 || y > 0.05) mal++; } return [mal, tot]; })()""")
    p.fermer()
    assert n[1] > 500 and n[0] <= 0.01*n[1], "%d points hors de l'eau sur %d" % tuple(n)


@essai
def lignes_plafond_pour_le_telephone(nav):
    # Examen 15 : nombre de lignes et de sommets plafonné (fluidité sur téléphone).
    p = Page(nav, locale="fr-BE", taille=(390, 844), vue="3d")
    p.js("__lay__.set('courant', true); dessinSet('lignes');"); lignes_pretes(p); p.avance(0.2)
    n = p.js("(() => { let v = 0; LIG.group.traverse(o => { if(o.geometry) v += o.geometry.attributes.position.count; }); return [LIG.lines.length, v]; })()")
    p.fermer()
    assert n[0] <= 400 and n[1] <= 900000, "lignes %d, sommets %d" % tuple(n)


# ================================================================ eau, passage carte ↔ 3D, fosses, coupe (22/12/2026, demandes de Clément)

def releve_du_site():
    """Le relevé lu dans bed.png sans passer par la page : profondeur sous la surface (m, positive), maille relevée ou non, META."""
    import numpy as np
    from PIL import Image
    M, _ = meta_du_site()
    a = np.asarray(Image.open(os.path.join(SITE, "bed.png")).convert("RGB")).astype(int)
    return -((a[..., 0]*256 + a[..., 1])/M["scale"] - M["shift"]), a[..., 2] > 127, M


def fosses_attendues():
    """Les fosses refaites à part, avec scipy et scikit-image, sur des carrés de 1 m : mêmes trois règles, autre code."""
    import numpy as np
    from scipy import ndimage as nd
    from skimage.morphology import reconstruction
    Z, R, M = releve_du_site()
    h, w = Z.shape[0] // 2, Z.shape[1] // 2
    somme = lambda x: x[:2*h, :2*w].reshape(h, 2, w, 2).sum((1, 3))
    n = somme(R.astype(float)); K = n >= 2
    z = np.where(K, somme(np.where(R, Z, 0.0))/np.maximum(n, 1), 0.0)
    poids = nd.uniform_filter(K.astype(float), 3, mode="constant")
    L = np.where(K, nd.uniform_filter(np.where(K, z, 0.0), 3, mode="constant")/np.maximum(poids, 1e-9), 0.0)
    usuel = M["water"] - M["usual"]
    seuil = usuel + max(0.5, 0.2*usuel)
    E = np.where(K, -L, 99.0)
    depart = np.full_like(E, 99.0); bord = np.zeros_like(K); bord[0] = bord[-1] = bord[:, 0] = bord[:, -1] = True
    depart[bord] = E[bord]
    F = reconstruction(depart, E, method="erosion")          # niveau du plus bas passage par où l'eau s'en va
    aire = 4*M["cellX"]*M["cellZ"]
    lab, nb = nd.label(K & (L >= seuil))
    out = []
    for k in range(1, nb + 1):
        q = lab == k
        fermees = []
        sous, m = nd.label(q & (F - E > 0.02))
        for g in range(1, m + 1):
            s = sous == g
            if (F - E)[s].max() >= 0.5 and s.sum()*aire >= 50:
                fermees.append(s)
        for s, ferme in [(x, True) for x in fermees] or [(q, False)]:
            if s.sum()*aire < 50:
                continue
            j, i = np.unravel_index(np.argmax(np.where(s, L, -9)), L.shape)
            out.append({"i": 2*i, "j": 2*j, "fond": float(L[j, i]), "aire": float(s.sum()*aire), "ferme": ferme, "marche": float((F - E)[s].max())})
    return sorted(out, key=lambda o: -o["fond"]), seuil, usuel


@essai
def eau_descend_puis_remonte_en_deux_a_trois_secondes_sans_toucher_au_fond(nav):
    """Clément, 22/12 : « tu cliques sur eau vide, et l'eau descend et disparaît ; quand c'est vide tu cliques sur teintée ou claire, et il remonte ! 2-3 s »."""
    p = Page(nav, locale="fr-BE", taille=(390, 844))
    fond0 = p.js("__scene__.audit()")
    p.eau("vide", attendre=0)
    descente = []
    while len(descente) < 80:
        p.avance(0.1)
        descente.append(p.js("[__scene__.S.level, __scene__.S.water]"))
        if descente[-1][1] == 2:
            break
    choisi = p.js("[...document.querySelectorAll('#eau button')].map(b => b.getAttribute('aria-checked'))")
    p.eau("teintée", attendre=0)
    montee = [p.js("[__scene__.S.level, __scene__.S.water]")]
    while len(montee) < 80 and montee[-1][0] > 0:
        p.avance(0.1)
        montee.append(p.js("[__scene__.S.level, __scene__.S.water]"))
    fond1, erreurs = p.js("__scene__.audit()"), p.erreurs
    p.fermer()
    n = [x[0] for x in descente]
    assert 2.0 <= 0.1*len(descente) <= 3.0, "la rivière met %.1f s à se vider, demandé 2 à 3 s" % (0.1*len(descente))
    assert all(b >= a for a, b in zip(n, n[1:])) and n[-1] > META_PAGE["depthMax"], "la surface doit descendre sans à-coup, plus bas que le point le plus creux (6,48 m) : %s" % [round(x, 2) for x in n[::5]]
    assert all(x[1] == 0 for x in descente[:-1]) and choisi == ["false", "false", "true"], "pendant la descente l'eau reste claire ; bouton choisi : %s" % choisi
    m = [x[0] for x in montee]
    assert 2.0 <= 0.1*(len(montee) - 1) <= 3.0 and all(b <= a for a, b in zip(m, m[1:])) and montee[1][1] == 1, "remontée : %.1f s, eau %s" % (0.1*(len(montee) - 1), montee[1][1])
    assert fond0["worst"] < 1e-6 and fond1["worst"] < 1e-6 and fond0["verts"] == fond1["verts"], "le relief a bougé : %s -> %s" % (fond0, fond1)
    assert erreurs == [], erreurs


@essai
def eau_sans_attendre_si_l_appareil_demande_moins_d_animations(nav):
    p = page_calme(nav, locale="fr-BE", taille=(390, 844))
    p.eau("vide", attendre=0)
    vu = p.js("[__scene__.S.water, !!__scene__.S.move]")
    p.fermer()
    assert vu == [2, False], "eau %s, animation en cours = %s" % tuple(vu)


@essai
def carte_vers_3d_meme_cadrage_puis_plongee_au_point_touche(nav):
    """Clément, 22/12 : la surprise. La 3D s'ouvre sur ce que montre la carte (mêmes points aux mêmes endroits de l'écran), puis descend au point choisi."""
    rate = []
    for taille in ((390, 844), (1200, 750)):
        p = Page(nav, locale="fr-BE", taille=taille, vue="map")
        i, j = FOSSE
        p.js("([i, j]) => { const M = __map__.MAP; M.cx = i - 40; M.cy = j + 30; M.s = M.fit*3; __map__.zoom(M.vw/2, M.vh/2, 1); }", [i, j])
        p.pg.wait_for_timeout(200)
        x, y = p.js("a => __lay__.ecran(a[0], a[1])", [i, j])
        p.pg.mouse.click(x, y)
        reperes = [[i - 22, j - 25], [i + 38, j + 35], [i - 82, j + 75], [i - 2, j + 105]]
        carte = [p.js("a => __lay__.ecran(a[0], a[1])", q) for q in reperes]
        p.pg.click("#mapRead .act button")               # « Plonger ici »
        p.attendre("3d")
        p.pg.wait_for_function("!!__scene__.fall", timeout=60000)
        trois = [p.js("a => __lay__.projette(__t.wx(a[0]), 0, __t.wz(a[1]))", q) for q in reperes]      # à la surface de l'eau
        p.avance(4)
        fin = p.etat()
        p.pg.wait_for_timeout(900)
        reste, erreurs = p.pg.is_visible("#map"), p.erreurs
        p.fermer()
        ecart = max(math.hypot(a[0] - b[0], a[1] - b[1]) for a, b in zip(carte, trois))
        if ecart > 3:
            rate.append("%s : au départ, un même point est à %.0f px de sa place sur la carte" % (taille, ecart))
        if not (abs(fin["i"] - i) <= 2 and abs(fin["j"] - j) <= 2 and 2.3 <= fin["eyes"] <= 2.7 and fin["pitch"] > -0.3):
            rate.append("%s : arrivée en maille (%d, %d), à %.1f m du fond, attendu (%d, %d) à 2,5 m" % (taille, fin["i"], fin["j"], fin["eyes"], i, j))
        if reste or erreurs:
            rate.append("%s : carte encore là = %s, erreurs %s" % (taille, reste, erreurs))
    assert not rate, " ; ".join(rate)


@essai
def retour_de_la_3d_carte_centree_ou_l_on_etait(nav):
    p = Page(nav, locale="fr-BE", taille=(390, 844), vue="map")
    p.pg.click("#mapDive")
    p.attendre("3d")
    p.pose(COULOIR["x"], COULOIR["z"], 2.0, COULOIR["yaw"])
    e = p.etat()
    p.pg.click("#bMap")
    p.attendre("map")
    p.pg.wait_for_timeout(700)
    m = p.js("(() => { const M = __map__.MAP; return [M.cx, M.cy, M.s/M.fit, M.here.i, M.here.j, M.here.yaw]; })()")
    trois_d_cachee = not p.pg.is_visible("#dive")
    p.fermer()
    assert abs(m[0] - e["i"]) <= 1 and abs(m[1] - e["j"]) <= 1 and m[2] > 1.5, "carte centrée en (%.0f, %.0f), zoom %.1f, on était en (%d, %d)" % (m[0], m[1], m[2], e["i"], e["j"])
    assert abs(m[3] - e["i"]) <= 1 and abs(m[4] - e["j"]) <= 1 and abs(m[5] - COULOIR["yaw"]) < 1e-6 and trois_d_cachee, "flèche %s, 3D cachée = %s" % (m[3:], trois_d_cachee)


@essai
def fosses_memes_que_celles_refaites_a_part_sur_le_releve(nav):
    """Creuse (20 % sous le fond habituel, jamais moins de 50 cm), 50 m² au moins (Clément, 22/12), fermée (50 cm à remonter) ; ouverte, c'est un creux et il reste."""
    attendues, seuil, usuel = fosses_attendues()
    p = Page(nav, locale="fr-BE", taille=(390, 844), vue="map")
    p.pg.click("#mapPits")
    p.pg.wait_for_timeout(300)
    vues = p.js("__map__.PIT.list.map(q => ({n: q.n, i: q.i, j: q.j, fond: q.deep, aire: q.area, ferme: q.closed, marche: q.rim, rive: q.bank && q.bank.m}))")
    regles, lignes, titre = p.js("[__map__.PIT.thr, __map__.PIT.usual, __map__.PITR.area]"), p.js("document.querySelectorAll('#mapPitsP .file button').length"), p.texte("#mapPitsP h2")
    erreurs = p.erreurs
    p.fermer()
    assert abs(regles[0] - seuil) < 1e-6 and abs(regles[1] - usuel) < 1e-6 and regles[2] == 50, "règles de la page %s, attendu seuil %.3f, habituel %.3f, 50 m²" % (regles, seuil, usuel)
    assert len(vues) == len(attendues) == lignes and len(vues) >= 1, "la page trouve %d fosses et creux (liste : %d), le calcul à part %d" % (len(vues), lignes, len(attendues))
    for v in vues:
        a = min(attendues, key=lambda o: math.hypot(o["i"] - v["i"], o["j"] - v["j"]))
        assert math.hypot(a["i"] - v["i"], a["j"] - v["j"]) <= 8, "fosse %d : rien à moins de 4 m dans le calcul à part" % v["n"]
        assert abs(a["aire"] - v["aire"]) <= 0.02*a["aire"] + 2 and -0.02 <= v["fond"] - a["fond"] <= 0.15, "fosse %d : %s, calcul à part %s" % (v["n"], v, a)
        assert v["ferme"] == a["ferme"] or abs(a["marche"] - 0.5) < 0.02, "fosse %d : fermée = %s, calcul à part %s" % (v["n"], v["ferme"], a)
    assert all(v["aire"] >= 50 for v in vues) and [v["n"] for v in vues] == list(range(1, len(vues) + 1)), "ordre ou surface : %s" % vues
    if any(not v["ferme"] for v in vues):
        assert "creux" in titre, "les creux ouverts doivent rester dans la liste : %r" % titre
    assert erreurs == [], erreurs


@essai
def fosse_distance_a_la_rive_et_position_gps_justes(nav):
    import numpy as np
    Z, R, M = releve_du_site()
    p = Page(nav, locale="fr-BE", taille=(390, 844), vue="map")
    p.pg.click("#mapPits")
    p.pg.click('#mapPitsP [data-n="1"]')
    q = p.js("(() => { const f = __map__.PIT.list[0]; return {i: f.i, j: f.j, m: f.bank.m, deep: f.deep}; })()")
    faits = p.texte("#mapPitsP .faits")
    p.pg.click("#mapPitsP .actes button:nth-of-type(2)")
    gps = p.texte("#gpsText") or p.js("document.getElementById('gpsText').value")
    p.fermer()
    J, I = np.nonzero(~R)
    d = np.hypot((I - q["i"])*M["cellX"], (J - q["j"])*M["cellZ"]).min()           # au plus près, dans le relevé lui-même
    assert abs(d - q["m"]) <= 1.0, "rive à %.1f m d'après la page, %.1f m d'après le relevé" % (q["m"], d)
    autour = Z[q["j"]-1:q["j"]+2, q["i"]-1:q["i"]+2].mean()
    assert abs(autour - q["deep"]) < 0.006, "profondeur %.3f m, moyenne des 9 mailles %.3f m" % (q["deep"], autour)
    assert ("%.1f m" % q["deep"]).replace(".", ",") in faits and "%d m" % round(q["m"]) in faits, "fiche : %r" % faits
    from pyproj import Transformer
    lon, lat = Transformer.from_crs(31370, 4326, always_xy=True).transform(M["grid"]["x0"] + (q["i"] + 0.5)*M["cellX"], M["grid"]["y0"] - (q["j"] + 0.5)*M["cellZ"])
    la, lo = [float(x) for x in gps.split(",")]
    assert distance_m(la, lo, lat, lon) < 1.5, "GPS %s, attendu %.6f, %.6f" % (gps, lat, lon)


@essai
def fosses_3d_l_eau_ne_reste_que_dans_les_fosses(nav):
    p = Page(nav, locale="fr-BE", taille=(390, 844))
    avant = p.js("__scene__.surfaceAt(__t.wx(722), __t.wz(225))")
    p.pg.click("#bPits")
    p.avance(4)
    vus = p.js("""__scene__.PIT.list.map(f => [f.n, __scene__.surfaceAt(__t.wx(f.i), __t.wz(f.j)), -f.lev*__scene__.S.exag, -f.deep*__scene__.S.exag])""")
    ailleurs = p.js("[[560, 300], [600, 420], [300, 640]].map(a => [__scene__.surfaceAt(__t.wx(a[0]), __t.wz(a[1])), __scene__.height(__t.wx(a[0]), __t.wz(a[1]))*__scene__.S.exag])")
    objets = p.js("__scene__.audit().objects")
    referme(p, "#divePitsP")
    p.eau("claire")
    apres = p.js("[__scene__.S.level, __scene__.S.water, __scene__.PIT.on, __scene__.surfaceAt(__t.wx(560), __t.wz(300))]")
    erreurs = p.erreurs
    p.fermer()
    assert avant == 0, "avant : surface à %s" % avant
    for n, surface, bord, fond in vus:
        assert abs(surface - bord) < 0.02 and surface > fond, "fosse %d : eau à %.2f, bord à %.2f, fond à %.2f (dessin)" % (n, surface, bord, fond)
    assert all(fond < 0 and surface < fond - 0.5 for surface, fond in ailleurs), "de l'eau reste hors des fosses (surface, fond) : %s" % ailleurs
    assert "pit water" in objets, objets
    assert apres == [0, 0, False, 0], "« Claire » doit ramener toute la rivière : %s" % apres
    assert erreurs == [], erreurs


@essai
def coupe_d_une_rive_a_l_autre_lit_le_releve(nav):
    """Clément, 22/12 : « mesures ! ». La ligne va d'une rive à l'autre par le plus court ; chaque profondeur est celle du relevé."""
    import numpy as np
    from scipy.ndimage import map_coordinates
    Z, R, M = releve_du_site()
    p = Page(nav, locale="fr-BE", taille=(390, 844), vue="map")
    p.pg.click("#mapCut")
    c = p.js("(() => { __map__.cutShow(true, {i: %d, j: %d}); const c = __map__.CUT.c; return {a: [c.a.i, c.a.j], b: [c.b.i, c.b.j], len: c.len, st: c.st, z: Array.from(c.z), deep: c.deep, at: c.at, drop: c.drop, bouts: [c.a.edge, c.b.edge]}; })()" % tuple(FOSSE))
    p.pg.wait_for_timeout(200)
    titre = lecture = p.texte("#mapCutP .lecture")
    b = p.js("__map__.cutEnds()")
    dans = p.js("(() => { const P = document.getElementById('mapCutP').getBoundingClientRect(); return __map__.cutEnds().every(e => e.sy < P.top && e.sy > 48 && e.sx > 0 && e.sx < innerWidth); })()")
    r = p.js("(() => { const q = document.getElementById('mapGl').getBoundingClientRect(); return [q.left, q.top]; })()")
    p.pg.mouse.move(r[0] + b[1]["x"], r[1] + b[1]["y"]); p.pg.mouse.down(); p.pg.mouse.move(r[0] + b[1]["x"] - 60, r[1] + b[1]["y"] - 10, steps=6); p.pg.mouse.up()
    d = p.js("(() => { const c = __map__.CUT.c; return {a: [c.a.i, c.a.j], b: [c.b.i, c.b.j], len: c.len}; })()")
    erreurs = p.erreurs
    p.fermer()
    dx, dy = c["b"][0] - c["a"][0], c["b"][1] - c["a"][1]
    long = math.hypot(dx*M["cellX"], dy*M["cellZ"])
    assert abs(long - c["len"]) < 0.01 and "%d m" % round(long) in titre and c["bouts"] == [False, False], "largeur %.1f m, titre %r" % (long, titre)
    ux, uy = dx*M["cellX"]/long, dy*M["cellZ"]/long
    terre = lambda q, s: not R[int(round(q[1] + s*uy/M["cellZ"])), int(round(q[0] + s*ux/M["cellX"]))]           # 1 m plus loin : la rive
    assert terre(c["a"], -1) and terre(c["b"], 1), "les bouts ne sont pas sur les rives : %s, %s" % (c["a"], c["b"])
    autres = []
    for a in range(0, 180, 5):                              # aucune traversée nettement plus courte par ce point
        t = math.radians(a); n = 0
        for s in (1, -1):
            k = 0
            while R[int(round(FOSSE[1] + s*k*0.5*math.sin(t)/M["cellZ"])), int(round(FOSSE[0] + s*k*0.5*math.cos(t)/M["cellX"]))]:
                k += 1
                if not (0 <= FOSSE[1] + s*k*math.sin(t) < R.shape[0] - 1 and 0 <= FOSSE[0] + s*k*math.cos(t) < R.shape[1] - 1):
                    k = 9999
                    break
            n += k*0.5
        autres.append(n)
    assert c["len"] <= min(autres) + 2, "largeur %.1f m alors qu'une traversée de %.1f m existe" % (c["len"], min(autres))
    k = np.arange(8, len(c["z"]) - 8)
    t = k/(len(c["z"]) - 1)
    lu = map_coordinates(Z, [c["a"][1] + dy*t, c["a"][0] + dx*t], order=1)
    dedans = map_coordinates(R.astype(float), [c["a"][1] + dy*t, c["a"][0] + dx*t], order=1) > 0.999
    ecart = np.abs(lu - np.array(c["z"], dtype=float)[k])[dedans].max()
    assert dedans.sum() > 100 and ecart < 0.012, "écart le plus grand entre la coupe et le relevé : %.3f m" % ecart
    assert abs(max(x for x in c["z"] if x is not None and x == x) - c["deep"]) < 1e-6 and ("%.1f m" % c["deep"]).replace(".", ",") in lecture, "au plus profond : %r" % lecture
    assert dans, "les deux bouts de la ligne doivent se voir au-dessus du tiroir"
    assert math.hypot(d["a"][0] - c["a"][0], d["a"][1] - c["a"][1]) < 1.5 and math.hypot(d["b"][0] - c["b"][0], d["b"][1] - c["b"][1]) > 4, "tirer un bout doit tourner la ligne autour de l'autre : %s -> %s" % (c["b"], d["b"])
    assert erreurs == [], erreurs


@essai
def fosses_coupe_et_menu_utilisables_sur_tous_les_ecrans(nav):
    rate = []
    for taille in ((320, 568), (390, 844), (430, 884), (844, 390), (1200, 750)):
        for locale in ("fr-BE", "en-GB"):
            p = Page(nav, locale=locale, taille=taille, vue="map")
            nom = "%d x %d %s" % (taille[0], taille[1], locale[:2])
            for bouton, tiroir in (("#mapPits", "#mapPitsP"), ("#mapCut", "#mapCutP"), ("#mapMore", "#mapMoreP")):
                p.pg.click(bouton)
                p.pg.wait_for_timeout(200)
                etapes = ["liste", "fiche"] if tiroir == "#mapPitsP" else [""]
                for e in etapes:
                    if e == "fiche":
                        p.pg.click('#mapPitsP [data-n="1"]')
                        p.pg.wait_for_timeout(200)
                    v = p.js("""s => { const P = document.querySelector(s), r = P.getBoundingClientRect(), d = document.getElementById('mapDock').getBoundingClientRect();
                        return {haut: r.top, bas: r.bottom, gauche: r.left, droite: r.right, socle: d.top, H: innerHeight, W: innerWidth, defile: P.scrollHeight - P.clientHeight,
                          petits: [...P.querySelectorAll('button')].filter(b => b.offsetParent).filter(b => { const q = b.getBoundingClientRect(); return q.height < 40 || q.width < 40; }).map(b => b.textContent.trim().slice(0, 18)),
                          debordent: [...P.querySelectorAll('button, li, h2')].filter(b => b.offsetParent && !b.matches('.lu-seul') && b.scrollWidth > b.clientWidth + 1).map(b => b.textContent.trim().slice(0, 24))}; }""", tiroir)
                    if v["haut"] < 40 or v["bas"] > v["socle"] + 1 or v["gauche"] < -0.5 or v["droite"] > v["W"] + 0.5 or v["petits"] or v["debordent"]:
                        rate.append("%s %s %s : %s" % (nom, tiroir, e, v))
                    if tiroir != "#mapPitsP" and v["defile"] > 1 and taille[1] > 500:
                        rate.append("%s %s : %d px à faire défiler" % (nom, tiroir, v["defile"]))
            if p.erreurs:
                rate.append("%s : %s" % (nom, p.erreurs[:2]))
            p.fermer()
    assert not rate, " ; ".join(rate[:8])


@essai
def deux_fois_moins_de_boutons_a_l_ecran(nav):
    """Clément, 22/12 : « un seul style, moitié moins de boutons : vas-y ». Le 23/12, il ajoute « Zones », « Visite » et « Analyse automatique » à l'écran, sans cadre. Avant, sur un téléphone : 16 boutons dans la 3D (sans la manette ni la mini-carte), 10 sur la carte."""
    compte = "s => [...document.querySelectorAll(s + ' button')].filter(b => { const r = b.getBoundingClientRect(); return b.offsetParent && r.width && r.bottom > 0 && r.top < innerHeight; }).map(b => b.id)"
    p = Page(nav, locale="fr-BE", taille=(390, 844), vue="map")
    p.js("(() => { const s = document.createElement('style'); s.textContent = '#mapTools .zoom{display:none!important}'; document.head.appendChild(s); })()")      # un écran tactile n'a pas − et +
    carte = p.js(compte, "#map")
    p.fermer()
    p = Page(nav, locale="fr-BE", taille=(390, 844))
    trois = p.js(compte, "#dive")
    polices = p.js("[...new Set([...document.querySelectorAll('#map *, #dive *, #guide *, #home *, #gps *')].filter(e => e.childNodes.length && [...e.childNodes].some(n => n.nodeType === 3 && n.data.trim())).map(e => getComputedStyle(e).fontFamily.split(',')[0].replace(/\"/g, '')))]")
    p.fermer()
    eau = {"bClear", "bTint", "bEmpty"}
    assert len(carte) <= 8, "carte : %d boutons %s" % (len(carte), carte)
    assert len(set(trois) - eau) + 1 <= 12, "3D : %d boutons, l'eau comptant pour un réglage : %s" % (len(set(trois) - eau) + 1, trois)
    assert set(polices) <= {"Schibsted Grotesk", "system-ui"}, "plusieurs polices : %s" % polices


@essai
def courant_3d_sans_bande_vide_sous_un_encadre_invisible(nav):
    """Clément, 22/12/2026, 21 h 02 : « une espèce de rectangle fixe par rapport à l'écran où les flèches ne se mettent pas »."""
    p = Page(nav, locale="fr-BE", taille=(390, 844))
    masques = "(() => { __scene__.draw(); return [__lay__.masque(), getComputedStyle(document.getElementById('caption')).opacity]; })()"
    allume(p, "3d", "courant")
    p.js("document.querySelector('#caption b, #caption strong, #caption :first-child').textContent = 'Vous y êtes'")
    p.pg.wait_for_timeout(700)
    p.avance(0.1)
    rects, op = p.js(masques)
    c = p.js("(() => { const r = document.getElementById('caption').getBoundingClientRect(); return [r.left, r.top, r.width, r.height]; })()")
    p.fermer()
    assert float(op) == 0 and c[3] > 4, (op, c)
    y = 844 - (c[1] + c[3] / 2)
    assert not [r for r in rects if r[0] < 195 < r[2] and r[1] < y < r[3]], "le courant s'arrête encore sous l'encadré invisible : %s" % rects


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
