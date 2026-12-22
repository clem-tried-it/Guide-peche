"""Essais du rendu du fond : le grain décoratif et la lumière (shader BED_FS de gabarit.html, chargement de la lumière).

Usage : python3 -I essais_rendu.py DOSSIER_PAGE DOSSIER_VENDOR [mot ...]

Ce que le grain doit faire (demande de Clément, 16/12/2026) :
  - uni de loin : rien au-delà de 12 m de la caméra (image identique à 1 % près avec et sans grain) ;
  - visible de près : à 2 m du fond, il se voit ; fondu entre 12 m et 3 m ;
  - le même partout : ni la profondeur, ni la pente, ni la rugosité mesurée ne le changent (sinon on croirait lire
    la nature du fond, que le relevé ne donne pas) ;
  - plus fin que 30 cm ;
  - aucun sommet déplacé : chaque sommet du fond reste une maille du relevé.

Méthode : la vraie page dans Chrome sans écran, boucle d'affichage arrêtée (window.__TEST__). Chaque mesure rend
deux images de la même vue, l'une avec le grain, l'autre sans, et les compare : tout ce qui ne vient pas du grain
(lumière, eau, reflets) s'annule. Le grain se coupe par l'uniforme `uGrainOff` du shader du fond, posé directement
dans le programme WebGL : la page n'a pas de bouton pour cela, et n'en a pas besoin.
Pour « le même partout », la page est rechargée avec des fonds d'essai fabriqués ici (plats ou en pente, jamais
publiés) : même endroit, même vue, seule la profondeur, la pente ou la rugosité change.

Lumière (deuxième passe, 17/12/2026) : lightHD.png (ombres et ciel à 2 pixels par maille, lus comme une texture) et
light2.png (lumière renvoyée par le relief). Les deux sont facultatifs : sans eux la page garde la lumière par sommet.
Les essais les allument et les éteignent par les uniformes `uLightHDOn` et `uLight2On` de la page, sur des fonds d'essai
dont l'ombre est connue (une moitié à l'ombre, ou des rayures).
"""
import base64
import io
import json
import math
import mimetypes
import os
import re
import sys
import traceback

import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright

SITE, VENDOR = sys.argv[1:3]
MOTS = [m.lower() for m in sys.argv[3:]]
TAILLE = (1200, 750)     # à cette taille, un pixel couvre 3 mm de fond à 2 m : le garde-fou anti-scintillement ne joue pas
MOYEN = (219, 631)       # maille d'eau de la confluence : fond plat à 4,8 m, à 25 m des berges (pour un autre spot, la rechoisir)
META = json.loads(re.search(r"const META = (\{.*\});\n", open(os.path.join(SITE, "index.html"), encoding="utf-8").read()).group(1))

OUTILS = r"""window.__g = {
  prog: () => { const r = __scene__.renderer, gl = r.getContext();
    for(const p of r.info.programs){ const loc = gl.getUniformLocation(p.program, "uGrainOff"); if(loc) return {gl, p, loc}; } return null; },
  grain: on => { const a = __g.prog(); if(!a) return false; const avant = a.gl.getParameter(a.gl.CURRENT_PROGRAM);
    a.gl.useProgram(a.p.program); a.gl.uniform1f(a.loc, on ? 0 : 1); a.gl.useProgram(avant); return true; },
  image: () => { __scene__.draw(); const gl = __scene__.renderer.getContext(), w = gl.drawingBufferWidth, h = gl.drawingBufferHeight, px = new Uint8Array(w*h*4);
    gl.readPixels(0, 0, w, h, gl.RGBA, gl.UNSIGNED_BYTE, px); let s = ""; for(let k = 0; k < px.length; k += 32768) s += String.fromCharCode.apply(null, px.subarray(k, k + 32768));
    return {w, h, px: btoa(s)}; },
  pose: (x, z, eyes, pitch, yaw) => { const s = __scene__; if(s.TOUR.on) s.tourStop(false); s.goTo({x, z, eyes, yaw: yaw || 0, pitch}, 0); return s.S.y; },
  paire: () => { if(!__g.grain(true)) return null; const avec = __g.image(); __g.grain(false); const sans = __g.image(); __g.grain(true); return {avec, sans}; },
  eau: n => { const s = __scene__; s.S.want = n; s.waterRest(); s.setWater(); },             // 0 claire, 1 teintée, 2 vide (sans la descente)
  uni: (nom, v) => { const u = __scene__.U[nom]; if(!u) return null; if(v !== undefined) u.value = v; return u.value; }
};"""


def fond_d_essai(genre):
    """Fichiers d'un fond fabriqué pour l'essai (jamais publié) : bed.png, light.png, lightHD.png, light2.png. Tout est de l'eau, ciel dégagé.

    profond : plat à 6 m, lisse (rugosité 0,05) ; peu_profond : plat à 1 m, rugueux (0,9) ; pente : rampes de 25 cm par mètre
    entre 1 m et 6 m de fond (37 degrés une fois le relief multiplié par 3), rugosité 0,4. Ces trois-là sont en plein soleil.
    ombre : plat à 2 m ; tout ce qui est à l'ouest du centre (x < 0) est à l'ombre, dans light.png (par sommet) comme dans
            lightHD.png (2 pixels par maille) ; light2.png renvoie 0,2 fois le soleil sur la moitié nord (z < 0), rien au sud.
    rayures : plat à 2 m, en plein soleil par sommet ; seule lightHD.png porte des bandes d'ombre de 1 m tous les 2 m.
    """
    w, h = META["w"], META["h"]
    x = (np.arange(w) - (w - 1) / 2) * META["cellX"]
    xf = ((np.arange(2 * w) + 0.5 - 1.02) / 2 - (w - 1) / 2) * META["cellX"]       # centre des pixels de lightHD.png (voir lumiere_blender.py)
    zf = ((np.arange(2 * h) + 0.5 - 1.02) / 2 - (h - 1) / 2) * META["cellZ"]
    ombre_s, ombre_f, renvoi = np.ones(w), np.ones(2 * w), np.zeros((h, w))
    if genre == "profond":
        rel, rug = np.full((h, w), -6.0), 0.05
    elif genre == "peu_profond":
        rel, rug = np.full((h, w), -1.0), 0.9
    elif genre == "pente":
        rampe = np.abs(((x - 10.0) % 40.0) - 20.0) - 10.0            # de -10 à +10 m, période 40 m ; la caméra (x = 0) est au milieu d'une rampe
        rel, rug = np.tile(-3.5 + 0.25 * rampe, (h, 1)), 0.4
    else:
        rel, rug = np.full((h, w), -2.0), 0.2
        if genre == "ombre":
            ombre_s, ombre_f = (x >= 0).astype(float), (xf >= 0).astype(float)
            renvoi[: h // 2, :] = 0.2
        else:
            ombre_f = ((xf % 2.0) >= 1.0).astype(float)
    v = np.round((rel + META["shift"]) * META["scale"]).astype(np.int64)
    bed = np.zeros((h, w, 3), np.uint8)
    bed[..., 0], bed[..., 1], bed[..., 2] = v >> 8, v & 255, 255
    light = np.full((4 * h, w, 3), 255, np.uint8)
    light[h:3 * h] = np.round(ombre_s * 255).astype(np.uint8)[None, :, None]       # ombre mouillée et ombre à sec, les trois reliefs
    light[3 * h:, :, 1] = int(round(rug * 255))
    fine = np.full((2 * h, 2 * w, 3), 255, np.uint8)
    fine[..., 1] = fine[..., 2] = np.round(ombre_f * 255).astype(np.uint8)[None, :]
    light2 = np.repeat(np.round(renvoi / 0.5 * 255).astype(np.uint8)[..., None], 3, -1)   # 255 = 0,5 fois l'éclairement d'une surface dégagée
    sortie = {}
    for nom, image in (("bed.png", bed), ("light.png", light), ("lightHD.png", fine), ("light2.png", light2)):
        tampon = io.BytesIO()
        Image.fromarray(image).save(tampon, format="PNG")
        sortie[nom] = tampon.getvalue()
    return sortie


class Page:
    """La page ouverte sur la 3D, carte d'accueil fermée ; `fond` remplace le relevé par un fond d'essai."""

    def __init__(self, nav, fond=None, absents=()):
        self.remplace = fond_d_essai(fond) if fond else {}
        self.absents = set(absents)                 # fichiers que le serveur d'essai fait manquer (réponse 404)
        self.erreurs = []
        self.ctx = nav.new_context(viewport={"width": TAILLE[0], "height": TAILLE[1]}, locale="en-GB")
        self.pg = self.ctx.new_page()
        self.pg.on("console", lambda m: self.erreurs.append(m.type + ": " + m.text) if m.type in ("error", "warning") and "ReadPixels" not in m.text
                   and not (self.absents and "Failed to load resource" in m.text) else None)
        self.pg.on("pageerror", lambda e: self.erreurs.append("pageerror: " + str(e)))
        self.pg.route("**/*", self.servir)
        self.pg.add_init_script("window.__TEST__ = true;")
        self.pg.goto("http://page.test/index.html#3d", wait_until="load")
        self.pg.wait_for_function("window.__scene__ !== undefined", timeout=240000)
        self.pg.evaluate(OUTILS)
        if self.pg.is_visible("#bStay"):
            self.pg.click("#bStay")

    def servir(self, route, request):
        u = request.url
        if u.startswith("http://page.test/"):
            nom = u[len("http://page.test/"):].split("?")[0].split("#")[0] or "index.html"
            f = os.path.join(SITE, nom)
            if nom in self.absents:
                route.fulfill(status=404, body=b"")
            elif nom in self.remplace:
                route.fulfill(status=200, body=self.remplace[nom], headers={"content-type": "image/png", "cache-control": "no-store"})
            elif os.path.isfile(f):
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

    def js(self, code, arg=None):
        return self.pg.evaluate(code, arg)

    def pose(self, x, z, yeux, plongee=-math.pi / 2, cap=0.0):
        """Caméra à `yeux` mètres au-dessus du fond dessiné, regard vers le bas (plongee = -pi/2) ou incliné. Renvoie sa hauteur (0 = surface)."""
        return self.js("a => __g.pose(a[0], a[1], a[2], a[3], a[4])", [x, z, yeux, plongee, cap])

    def maille(self, i, j):
        return (i * META["cellX"] - (META["w"] - 1) * META["cellX"] / 2, j * META["cellZ"] - (META["h"] - 1) * META["cellZ"] / 2)

    def grain(self):
        """Ce que le grain change dans la vue posée : (écart maximal en niveaux sur 255, écart relatif de luminance pixel par pixel)."""
        r = self.js("__g.paire()")
        assert r is not None, "la page ne sait pas couper le grain (pas d'uniforme uGrainOff dans le shader du fond)"
        im = [np.frombuffer(base64.b64decode(r[k]["px"]), np.uint8).reshape(r[k]["h"], r[k]["w"], 4)[..., :3].astype(np.float64) for k in ("avec", "sans")]
        lum = [a @ np.array([0.299, 0.587, 0.114]) for a in im]
        return float(np.abs(im[0] - im[1]).max()), (lum[0] - lum[1]) / np.maximum(lum[1], 8.0)

    def luminance(self, grain=False):
        """Luminance de la vue posée (lignes du haut de l'écran vers le bas), sans le grain sauf demande."""
        assert self.js("__g.grain(%s)" % ("true" if grain else "false")), "la page ne sait pas couper le grain (pas d'uniforme uGrainOff dans le shader du fond)"
        r = self.js("__g.image()")
        self.js("__g.grain(true)")
        im = np.frombuffer(base64.b64decode(r["px"]), np.uint8).reshape(r["h"], r["w"], 4)[::-1, :, :3].astype(np.float64)
        return im @ np.array([0.299, 0.587, 0.114])

    def uni(self, nom, valeur=None):
        """Lit (ou pose) un uniforme de la page ; None s'il n'existe pas."""
        return self.js("a => __g.uni(a[0], a[1] === null ? undefined : a[1])", [nom, valeur])

    def fermer(self):
        assert not self.erreurs, "erreurs de console : " + " | ".join(self.erreurs[:3])
        self.ctx.close()


def eff(m):
    return float(np.sqrt(np.mean(m * m)))


def typique(m):
    """Écart type « robuste » (1,4826 x l'écart absolu médian) : celui de la texture elle-même, sans les rares points très clairs des reflets."""
    return float(1.4826 * np.median(np.abs(m - np.median(m))))


ESSAIS = []


def essai(f):
    ESSAIS.append(f)
    return f


@essai
def grain_invisible_a_12_m_et_plus(nav):
    # À 12 m du fond ou plus, regard vers le bas ou incliné : aucun point du fond n'est à moins de 12 m, l'image ne doit pas changer.
    # 1 % de l'échelle = 2,55 niveaux sur 255.
    p = Page(nav)
    x, z = p.maille(*MOYEN)
    vus = []
    for yeux, plongee in ((12.0, -math.pi / 2), (12.0, -0.9), (15.0, -0.6), (40.0, -math.pi / 2)):
        p.pose(x, z, yeux, plongee, 0.7)
        vus.append((yeux, plongee, p.grain()[0]))
    p.fermer()
    trop = ["à %.0f m, regard %.2f rad : écart %.0f niveaux" % v for v in vus if v[2] > 2.55]
    assert not trop, " ; ".join(trop) + " (attendu : 2,55 au plus, soit 1 %)"


@essai
def grain_visible_a_2_m(nav):
    # À 2 m du fond, regard vers le bas : le grain doit changer la luminance d'au moins 3 % en valeur efficace (un œil le voit).
    p = Page(nav)
    x, z = p.maille(*MOYEN)
    p.pose(x, z, 2.0)
    m = eff(p.grain()[1])
    p.fermer()
    assert m >= 0.03, "à 2 m le grain ne change la luminance que de %.2f %% (attendu : 3 %% au moins)" % (100 * m)


@essai
def grain_en_fondu_entre_12_m_et_3_m(nav):
    # Entre les deux, il monte peu à peu : plus fort à 3 m qu'à 6 m, plus fort à 6 m qu'à 9 m, et déjà là à 9 m.
    p = Page(nav)
    x, z = p.maille(*MOYEN)
    forces = []
    for yeux in (3.0, 6.0, 9.0):
        p.pose(x, z, yeux)
        forces.append(eff(p.grain()[1]))
    p.fermer()
    assert forces[0] > 1.2 * forces[1] and forces[1] > 1.2 * forces[2] and forces[2] > 0.002, "force du grain à 3, 6 et 9 m : %s en %% (attendu : chaque fois 1,2 fois moins au moins, et encore 0,2 %% à 9 m)" % [round(100 * f, 2) for f in forces]


@essai
def grain_identique_en_eau_profonde_et_peu_profonde(nav):
    # Même endroit, même vue à 2 m du fond ; seul le fond change : plat à 6 m et lisse, puis plat à 1 m et rugueux.
    # Le grain doit être le même motif (corrélation pixel par pixel) avec la même force (à 10 % près).
    mesures = {}
    for genre in ("profond", "peu_profond"):
        p = Page(nav, fond=genre)
        y = p.pose(0.0, 0.0, 2.0)
        assert y < -0.5, "la caméra d'essai n'est pas sous l'eau (%s : %.1f m)" % (genre, y)
        mesures[genre] = p.grain()[1]
        p.fermer()
    a, b = mesures["profond"], mesures["peu_profond"]
    assert eff(a) > 0.01 and eff(b) > 0.01, "pas de grain à comparer (%.3f, %.3f)" % (eff(a), eff(b))
    rapport, lien = eff(b) / eff(a), float(np.corrcoef(a.ravel(), b.ravel())[0, 1])
    assert abs(rapport - 1) <= 0.10 and lien >= 0.9, "peu profond et rugueux contre profond et lisse : force x %.2f (attendu 1 à 10 %% près), même motif à %.2f (attendu 0,9 au moins)" % (rapport, lien)


@essai
def grain_identique_sur_une_pente(nav):
    # Même vue à 2 m au-dessus d'un fond plat et d'une rampe de 37 degrés (relief x3) : même force du grain, à 15 % près.
    mesures = {}
    for genre in ("profond", "pente"):
        p = Page(nav, fond=genre)
        p.pose(0.0, 0.0, 2.0)
        mesures[genre] = eff(p.grain()[1])
        p.fermer()
    assert mesures["profond"] > 0.01, "pas de grain à comparer"
    rapport = mesures["pente"] / mesures["profond"]
    assert abs(rapport - 1) <= 0.15, "sur la pente le grain est %.2f fois celui du plat (attendu 1 à 15 %% près)" % rapport


@essai
def grain_plus_fin_que_30_cm(nav):
    # Fond plat vu de 2 m : moyenné sur des carrés de 60 cm (deux longueurs d'onde), le grain doit presque disparaître,
    # et deux points distants de 60 cm ne doivent plus se ressembler. Un motif de 1 m ne passerait pas.
    p = Page(nav, fond="profond")
    p.pose(0.0, 0.0, 2.0)
    m = p.grain()[1]
    p.fermer()
    h, w = m.shape
    champ = min(86.0, max(58.0, 2 * math.degrees(math.atan(math.tan(math.pi / 6) / min(1.0, w / h))) * 0.84))   # l'angle de vue de la page (fonction frame)
    pas = 2 * 2.0 * math.tan(math.radians(champ) / 2) / h        # mètres de fond par pixel, à 2 m, regard vers le bas
    n = int(round(0.6 / pas))
    blocs = m[:h // n * n, :w // n * n].reshape(h // n, n, w // n, n).mean(axis=(1, 3))
    lien = float(np.corrcoef(m[:, :-n].ravel(), m[:, n:].ravel())[0, 1])
    assert eff(m) > 0.01, "pas de grain à mesurer"
    assert blocs.std() <= 0.30 * eff(m) and abs(lien) <= 0.15, "carrés de 60 cm : il reste %.0f %% du grain (attendu 30 %% au plus) ; ressemblance à 60 cm : %.2f (attendu 0,15 au plus)" % (100 * blocs.std() / eff(m), lien)


@essai
def grain_ne_deplace_aucun_sommet(nav):
    # Avec le grain, chaque sommet du fond reste exactement une maille du relevé. L'essai prouve d'abord qu'il sait voir un écart :
    # un sommet déplacé de 1 cm à la main doit être relevé, puis il est remis en place.
    p = Page(nav)
    assert p.js("__g.grain(true)"), "la page ne sait pas couper le grain (pas d'uniforme uGrainOff dans le shader du fond)"
    x, z = p.maille(*MOYEN)
    p.pose(x, z, 2.0)
    p.js("__scene__.draw()")
    net = p.js("__scene__.audit()")
    bouge = p.js("""(() => { let geo = null; const r = __scene__.renderer, rendu = r.renderBufferDirect;
      r.renderBufferDirect = function(cam, sc, g, mat, obj, grp){ if(!geo && g.attributes.aL0) geo = g; return rendu.apply(this, arguments); };
      __scene__.draw(); r.renderBufferDirect = rendu;
      const a = geo.attributes.position.array; a[1] += 0.01; const w = __scene__.audit().worst; a[1] -= 0.01; return [w, __scene__.audit().worst]; })()""")
    p.fermer()
    assert net["worst"] == 0 and net["verts"] > 300000, "écart maximal %s m sur %s sommets" % (net["worst"], net["verts"])
    assert abs(bouge[0] - 0.01) < 1e-4 and bouge[1] == 0, "l'essai ne voit pas un sommet déplacé de 1 cm : %s" % bouge


# ---------------------------------------------------------------- deuxième passe : grain plus marqué et plus net, micro-reflets

def metres_par_pixel(hauteur_px, largeur_px, distance):
    champ = min(86.0, max(58.0, 2 * math.degrees(math.atan(math.tan(math.pi / 6) / min(1.0, largeur_px / hauteur_px))) * 0.84))   # l'angle de vue de la page (fonction frame)
    return 2 * distance * math.tan(math.radians(champ) / 2) / hauteur_px


def flou(m, pixels):
    """Moyenne glissante carrée de `pixels` de côté (sans scipy)."""
    c = np.cumsum(np.cumsum(np.pad(m, ((1, 0), (1, 0))), axis=0), axis=1)
    n = pixels
    return (c[n:, n:] - c[:-n, n:] - c[n:, :-n] + c[:-n, :-n]) / (n * n)


@essai
def grain_plus_marque_de_pres(nav):
    # Demande de Clément (17/12) : de près, le fond doit retrouver du caractère. À 1 m du fond, eau retirée, le grain change la
    # luminance d'au moins 14 % (écart typique, reflets non comptés ; la première version du nouveau grain : 11,6 % en valeur efficace).
    p = Page(nav, fond="profond")
    p.js("__g.eau(2)")
    p.pose(0.0, 0.0, 1.0)
    m = typique(p.grain()[1])
    p.fermer()
    assert m >= 0.14, "à 1 m, eau retirée, le grain ne change la luminance que de %.1f %% (attendu : 14 %% au moins)" % (100 * m)


@essai
def grain_plus_net_de_pres(nav):
    # « Meilleure définition » : à 1 m, la part du grain plus fine que 1,5 cm (ce qui reste quand on retire sa moyenne sur 1,5 cm)
    # doit peser au moins 4 % de luminance, reflets non comptés (première version : 1,1 %).
    p = Page(nav, fond="profond")
    p.js("__g.eau(2)")
    p.pose(0.0, 0.0, 1.0)
    m = p.grain()[1]
    p.fermer()
    n = max(3, int(round(0.015 / metres_par_pixel(m.shape[0], m.shape[1], 1.0))) | 1)
    bord = n // 2
    fin = typique(m[bord:m.shape[0] - bord, bord:m.shape[1] - bord] - flou(m, n))
    assert fin >= 0.04, "à 1 m, le détail plus fin que 1,5 cm ne pèse que %.1f %% (attendu : 4 %% au moins)" % (100 * fin)


@essai
def micro_reflets_du_fond_mouille(nav):
    # Eau retirée, à 1 m : de petits points brillent (au moins 1,5 fois le fond autour), entre 1 pixel sur 2 000 et 1 sur 25.
    # Ils font partie du grain : uGrainOff les éteint, et les essais « identique » plus haut les comparent donc aussi.
    p = Page(nav, fond="profond")
    p.js("__g.eau(2)")
    p.pose(0.0, 0.0, 1.0)
    m = p.grain()[1]
    p.fermer()
    part = float((m > 0.5).mean())
    assert 0.0005 <= part <= 0.04, "points au moins 1,5 fois plus clairs que le fond : %.3f %% des pixels (attendu : entre 0,05 %% et 4 %%)" % (100 * part)


# ---------------------------------------------------------------- deuxième passe : lumière renvoyée, texture, contraste

def profil_du_bord(lum, distance):
    """Largeur (m) sur laquelle la luminance passe de 10 % à 90 % entre l'ombre (à gauche) et le soleil (à droite), au milieu de l'image."""
    h, w = lum.shape
    ligne = lum[h // 4:3 * h // 4].mean(axis=0)
    bas, haut = ligne[: w // 8].mean(), ligne[-w // 8:].mean()
    t = (ligne - bas) / (haut - bas)
    a, b = int(np.argmax(t >= 0.1)), int(np.argmax(t >= 0.9))
    return (b - a) * metres_par_pixel(h, w, distance), haut / bas


@essai
def texture_bords_d_ombre_plus_nets(nav):
    # Fond d'essai « ombre », eau retirée, vu de 2 m : par sommet, le bord de l'ombre s'étale sur une maille (0,4 m de 10 à 90 %) ;
    # avec lightHD.png il doit tenir dans 0,26 m au plus, et au plus 0,65 fois la largeur par sommet.
    p = Page(nav, fond="ombre")
    assert p.uni("uLightHDOn") == 1, "la page n'a pas chargé lightHD.png (uniforme uLightHDOn : %s)" % p.uni("uLightHDOn")
    p.js("__g.eau(2)")
    p.pose(0.0, 30.0, 2.0)
    fin, _ = profil_du_bord(p.luminance(), 2.0)
    p.uni("uLightHDOn", 0)
    gros, _ = profil_du_bord(p.luminance(), 2.0)
    p.fermer()
    assert 0.30 <= gros <= 0.50, "par sommet, le bord devrait s'étaler sur 0,4 m : %.2f m" % gros
    assert fin <= 0.26 and fin <= 0.65 * gros, "bord de l'ombre : %.2f m avec la texture, %.2f m par sommet (attendu : 0,26 m au plus et 0,65 fois au plus)" % (fin, gros)


@essai
def texture_rend_la_main_aux_sommets_de_loin(nav):
    # Fond d'essai « rayures » (les bandes d'ombre ne sont que dans la texture). De près on les voit ; quand un pixel couvre plus
    # d'une maille (ici à 400 m), la texture ne compte plus : même image avec ou sans, à 1 % près. Entre les deux, elle s'efface.
    p = Page(nav, fond="rayures")
    assert p.uni("uLightHDOn") == 1, "la page n'a pas chargé lightHD.png (uniforme uLightHDOn : %s)" % p.uni("uLightHDOn")
    p.js("__g.eau(2)")
    ecarts = []
    for yeux in (2.0, 400.0):
        p.pose(0.0, 0.0, yeux)
        p.uni("uLightHDOn", 1)
        avec = p.luminance()
        p.uni("uLightHDOn", 0)
        ecarts.append(float(np.abs(avec - p.luminance()).max()))
    p.fermer()
    assert ecarts[0] > 40 and ecarts[1] <= 2.55, "écart avec / sans texture : %.0f niveaux à 2 m (attendu : plus de 40), %.1f à 400 m (attendu : 2,55 au plus)" % tuple(ecarts)


@essai
def sans_les_textures_la_lumiere_par_sommet_reste(nav):
    # lightHD.png et light2.png manquent (404) : la page s'ouvre quand même, les deux uniformes restent à 0,
    # et l'ombre par sommet est toujours là (le soleil au moins 1,5 fois plus clair que l'ombre, eau retirée).
    p = Page(nav, fond="ombre", absents=("lightHD.png", "light2.png"))
    hd, renvoi = p.uni("uLightHDOn"), p.uni("uLight2On")
    p.js("__g.eau(2)")
    p.pose(0.0, 30.0, 2.0)
    largeur, contraste = profil_du_bord(p.luminance(), 2.0)
    p.fermer()
    assert hd == 0 and renvoi == 0, "uniformes sans les fichiers : uLightHDOn = %s, uLight2On = %s (attendu : 0 et 0)" % (hd, renvoi)
    assert contraste >= 1.5 and 0.30 <= largeur <= 0.50, "ombre par sommet : contraste %.2f, bord de %.2f m" % (contraste, largeur)


@essai
def lumiere_renvoyee_debouche_les_ombres(nav):
    # Fond d'essai « ombre » : light2.png renvoie de la lumière sur la moitié nord seulement. À l'ombre, eau retirée, vu de 2 m :
    # au nord l'image s'éclaire d'au moins 15 % quand on allume uLight2On ; au sud rien ne change (1 % au plus).
    p = Page(nav, fond="ombre")
    assert p.uni("uLight2On") == 1, "la page n'a pas chargé light2.png (uniforme uLight2On : %s)" % p.uni("uLight2On")
    p.js("__g.eau(2)")
    gains = []
    for z in (-30.0, 30.0):
        p.pose(-10.0, z, 2.0)
        p.uni("uLight2On", 1)
        avec = p.luminance().mean()
        p.uni("uLight2On", 0)
        gains.append(avec / p.luminance().mean() - 1)
        p.uni("uLight2On", 1)
    p.fermer()
    assert gains[0] >= 0.15 and abs(gains[1]) <= 0.01, "gain de lumière à l'ombre : %+.1f %% au nord (attendu : +15 %% au moins), %+.1f %% au sud (attendu : 0)" % (100 * gains[0], 100 * gains[1])


@essai
def contraste_soleil_ombre_a_sec(nav):
    # Direction artistique assumée (17/12) : une lumière « qui claque ». Fond d'essai « ombre », eau retirée, sans lumière renvoyée
    # à cet endroit : le sable au soleil est au moins 2,6 fois plus clair que le sable à l'ombre (première version : 2,0).
    p = Page(nav, fond="ombre")
    p.js("__g.eau(2)")
    p.pose(0.0, 30.0, 2.0)
    _, contraste = profil_du_bord(p.luminance(), 2.0)
    p.fermer()
    assert contraste >= 2.6, "soleil / ombre : %.2f (attendu : 2,6 au moins)" % contraste


if __name__ == "__main__":
    choisis = [f for f in ESSAIS if not MOTS or any(m in f.__name__ for m in MOTS)]
    echecs = 0
    with sync_playwright() as pw:
        nav = pw.chromium.launch(executable_path="/usr/bin/google-chrome", headless=True, args=[
            "--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist", "--no-sandbox"])
        for f in choisis:
            try:
                f(nav)
                print("OK     ", f.__name__, flush=True)
            except AssertionError as e:
                echecs += 1
                print("ÉCHEC  ", f.__name__, "->", e, flush=True)
            except Exception:
                echecs += 1
                print("ERREUR ", f.__name__, "->", traceback.format_exc().strip().splitlines()[-1][:300], flush=True)
        nav.close()
    print("%d essais, %d échec(s)" % (len(choisis), echecs))
    sys.exit(1 if echecs else 0)
