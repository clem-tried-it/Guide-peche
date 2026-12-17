"""Lumière du fond cuite par Blender (Cycles, sur processeur) : remplace dans light.png les plans du relief x3.

Usage : python3 lumiere_blender.py CACHE LIGHT_REF.png LIGHT_SORTIE.png [--travail DOSSIER] [options]

  CACHE          cache de scene_spot.py : meta.json (w, h, cellX, cellZ, quay, sun, sunWater) et hauteurs.f32
                 (relief relatif en float32 de h x w, 0 = surface de l'eau, berges = hauteur du plateau)
  LIGHT_REF.png  le light.png de scene_spot.py (calculé par lumiere.c) : 4 panneaux empilés de w x h
  LIGHT_SORTIE   même format, même taille. Seul le canal bleu (relief x3, le seul affiché) des panneaux 1 à 3
                 change, et seulement sur les sommets que la page dessine : ciel visible, ombre mouillée, ombre à sec.
                 Les plans x1 et x2 (rouge, vert) et le 4e panneau sont recopiés tels quels.

Ce que fait l'outil, sans rien inventer dans le relief :
  - maillage = celui de la page : un sommet par maille, relief sous l'eau multiplié par 3, mêmes triangles
    (diagonale du coin nord-est au coin sud-ouest de chaque maille), facettes planes ; les berges sont le plateau du cache ;
  - soleil du jour de vol (`sun`), et le même dévié par la surface (`sunWater`) pour le fond mouillé ;
    disque de 2,2 degrés de rayon, comme lumiere.c ;
  - cuisson dans une image `facteur` fois plus fine que la grille (2 par défaut), le sommet au coin commun de 4 pixels :
    chaque sommet reçoit la moyenne de la maille de 50 cm centrée sur lui, et non la valeur en un seul point ;
  - seules les mailles que la page dessine sont cuites ; le reste (berges, jupe) ne fait que de l'ombre.

Définitions (celles de lumiere.c, pour que la page n'ait rien à changer) :
  ombre  part du soleil qui arrive : éclairement cuit avec les ombres / le même cuit sans les ombres (deux cuissons
         DIFFUSE + DIRECT ; le type SHADOW de Cycles rend 1 partout, ne pas s'en servir). Sans le cosinus de
         l'incidence : la page l'applique elle-même avec sa normale. Un sommet dont toutes les facettes tournent le dos
         au soleil vaut 0.
  ciel   part du ciel visible depuis la maille, pondérée par le cosinus de l'angle au zénith, sans limite de distance
         (nœud Ambient Occlusion tiré autour de la verticale, cuit en émission ; l'entrée Normal doit être reliée,
         sinon Cycles prend la normale de la facette).

Options : --echantillons-ombre N (64)  --echantillons-ciel N (16, fois --rayons-ciel 16 rayons chacun)  --facteur 2|4
          --cone DEGRES (2.2)  --jupe METRES (60 : le profil du bord du cadre est prolongé vers l'extérieur pour que
          la lumière n'entre pas par les côtés ; 0 = rien autour, comme lumiere.c)
          --fenetre I0 J0 I1 J1 (ne cuit que ces mailles : mesure du temps sur un seizième du cadre)
          --indirect LIGHT2.png  --texture LIGHTHD.png (fichiers en plus, voir plus bas)  --albedo 0.45  --rebonds 2
          --echantillons-indirect N (32)  --lissage-ciel PIXELS (1)
          --fils N (2)  --travail DOSSIER (plans par sommet en .npy et temps.json)  --reprise (réutilise les plans déjà
          cuits dans --travail)  --controle (cuit la position de chaque pixel et la compare à celle attendue)

--texture LIGHTHD.png écrit les trois plans à la définition de la cuisson (`facteur` pixels par maille : 2 080 x 1 760 pour la
confluence) : rouge = ciel (lissé sur --lissage-ciel pixels, 1 par défaut ; avec --ciel-par-sommet, le plan par sommet
interpolé, plus léger), vert = ombre mouillée, bleu = ombre à sec. Ici
l'ombre est le rapport pixel par pixel : une facette qui tourne le dos au soleil est noire. Le pixel (c, r) est centré sur la
maille fractionnaire ((c + 0,5 - 1,02) / 2, (r + 0,5 - 1,02) / 2) ; hors des mailles cuites, la valeur cuite la plus proche.
La page le lit comme une texture (uniforme uLightBox du gabarit) là où un pixel d'écran est plus petit qu'une maille ; sans ce
fichier elle garde la lumière par sommet de light.png.

--indirect écrit une image w x h : rouge = lumière du ciel renvoyée par le relief voisin, vert = lumière du soleil
mouillé renvoyée, bleu = soleil à sec renvoyé (255 = 0,5 fois l'éclairement d'une surface plane dégagée ; fond gris
d'albédo 0,45, 2 rebonds). La page la lit aussi comme une texture (light2.png) ; sans ce fichier, pas de lumière renvoyée.

Confluence Sambre-Meuse (1 040 x 880 mailles, 313 282 mailles cuites, 2 fils) : 10 min 40 s pour les trois plans à
192 et 48 x 16 échantillons, 15 min 20 s avec la lumière renvoyée.

Lancer avec `nice -n 15`. Besoins : bpy (pip install bpy), numpy, Pillow.
"""
import argparse
import json
import math
import os
import sys
import time

import numpy as np

DECALAGE_UV = 0.02  # en pixels de cuisson : aucun centre de pixel ne tombe pile sur une arête du maillage


def lire_cache(cache):
    meta = json.load(open(os.path.join(cache, "meta.json")))
    w, h = meta["w"], meta["h"]
    rel = np.fromfile(os.path.join(cache, "hauteurs.f32"), dtype="<f4").reshape(h, w)
    return meta, rel


def geometrie(meta, rel, jupe):
    """Sommets (grille entourée d'un rang de jupe) et triangles, dans les axes de Blender : X = est, Y = nord, Z = haut."""
    h, w = rel.shape
    hk = np.where(rel < 0, rel * 3.0, rel).astype(np.float64)  # le relief x3 de la page : seul ce qui est sous l'eau s'étire
    x = (np.arange(w) - (w - 1) / 2) * meta["cellX"]
    z = (np.arange(h) - (h - 1) / 2) * meta["cellZ"]  # vers le sud
    j = max(jupe, 1e-3)
    xp = np.concatenate([[x[0] - j], x, [x[-1] + j]])
    zp = np.concatenate([[z[0] - j], z, [z[-1] + j]])
    hp = np.pad(hk, 1, mode="edge")
    X, Zs = np.meshgrid(xp, zp)
    sommets = np.stack([X, -Zs, hp], axis=-1).reshape(-1, 3).astype(np.float32)
    return sommets, hk


def triangles_des_mailles(qi, qj, wp):
    """Deux triangles par maille (qi, qj) de la grille entourée (wp sommets par ligne), dans l'ordre de la page : a c b, b c e."""
    a = qj * wp + qi
    b, c, e = a + 1, a + wp, a + wp + 1
    return np.stack([np.stack([a, c, b], -1), np.stack([b, c, e], -1)], 1).reshape(-1, 3).astype(np.int32)


def maillage(bpy, nom, sommets, tri, uv=None):
    me = bpy.data.meshes.new(nom)
    n = len(tri)
    me.vertices.add(len(sommets))
    me.vertices.foreach_set("co", sommets.ravel())
    me.loops.add(3 * n)
    me.loops.foreach_set("vertex_index", tri.ravel())
    me.polygons.add(n)
    me.polygons.foreach_set("loop_start", np.arange(0, 3 * n, 3, dtype=np.int32))
    try:
        me.polygons.foreach_set("loop_total", np.full(n, 3, dtype=np.int32))
    except Exception:  # depuis Blender 4.1, le nombre de coins se déduit de loop_start
        pass
    if uv is not None:
        couche = me.uv_layers.new(name="cuisson")
        couche.data.foreach_set("uv", uv.ravel().astype(np.float32))
    me.update(calc_edges=True)
    if hasattr(me, "shade_flat"):
        me.shade_flat()  # facettes : la visibilité se calcule sur la géométrie exacte que la page dessine
    ob = bpy.data.objects.new(nom, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def prise(noeud, identifiant, sorties=False):
    for s in (noeud.outputs if sorties else noeud.inputs):
        if s.identifier == identifiant or s.name == identifiant:
            return s
    raise KeyError(identifiant + " : " + ", ".join(s.identifier for s in (noeud.outputs if sorties else noeud.inputs)))


def materiaux(bpy, image, albedo, rayons_ciel):
    """Deux matières pour le fond : diffuse (ombres, lumière renvoyée) et « ciel visible » (rayons tirés autour de la verticale)."""
    def base(nom):
        m = bpy.data.materials.new(nom)
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = image
        return m, nt, out, tex

    diff, nt, out, tex = base("diffus")
    d = nt.nodes.new("ShaderNodeBsdfDiffuse")
    prise(d, "Color").default_value = (albedo, albedo, albedo, 1.0)
    nt.links.new(prise(d, "BSDF", True), prise(out, "Surface"))
    nt.nodes.active = tex

    ciel, nt, out, tex = base("ciel")
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = rayons_ciel
    ao.inside = False
    ao.only_local = False
    prise(ao, "Distance").default_value = 1.0e4
    haut = nt.nodes.new("ShaderNodeCombineXYZ")  # autour de la verticale, comme lumiere.c ; à RELIER : une entrée
    haut.inputs[0].default_value, haut.inputs[1].default_value, haut.inputs[2].default_value = 0.0, 0.0, 1.0  # Normal libre prend la facette
    nt.links.new(haut.outputs[0], prise(ao, "Normal"))
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(prise(ao, "AO", True), prise(em, "Color"))
    nt.links.new(prise(em, "Emission", True), prise(out, "Surface"))
    nt.nodes.active = tex
    return diff, ciel


def monde(bpy, force):
    """Ciel doux : demi-sphère uniforme au-dessus de l'horizon, noir en dessous (rien ne doit éclairer par en dessous)."""
    sc = bpy.context.scene
    if sc.world is None:
        sc.world = bpy.data.worlds.new("ciel")
    wd = sc.world
    wd.use_nodes = True
    nt = wd.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    prise(bg, "Color").default_value = (1.0, 1.0, 1.0, 1.0)
    if force > 0:
        co = nt.nodes.new("ShaderNodeTexCoord")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        sup = nt.nodes.new("ShaderNodeMath")
        sup.operation = "GREATER_THAN"
        sup.inputs[1].default_value = 0.0
        mul = nt.nodes.new("ShaderNodeMath")
        mul.operation = "MULTIPLY"
        mul.inputs[1].default_value = force
        nt.links.new(prise(co, "Generated", True), sep.inputs[0])
        nt.links.new(prise(sep, "Z", True), sup.inputs[0])
        nt.links.new(sup.outputs[0], mul.inputs[0])
        nt.links.new(mul.outputs[0], prise(bg, "Strength"))
    else:
        prise(bg, "Strength").default_value = 0.0
    nt.links.new(prise(bg, "Background", True), prise(out, "Surface"))


def soleil(bpy, ob, direction, cone_deg, force):
    """Oriente le soleil : `direction` pointe vers le soleil, dans les axes de la page (x est, y haut, z sud)."""
    from mathutils import Vector
    if direction is None:
        ob.hide_render = True
        return
    ob.hide_render = False
    vers = Vector((direction[0], -direction[2], direction[1])).normalized()
    ob.rotation_euler = vers.to_track_quat("Z", "Y").to_euler()
    ob.data.angle = math.radians(2.0 * cone_deg)  # Blender attend le diamètre du disque
    ob.data.energy = force


def cuire(bpy, image, fond, matiere, genre, filtre, echantillons, rebonds, graine):
    """Une cuisson dans l'image ; renvoie le plan (lignes du nord au sud), en flottants."""
    sc = bpy.context.scene
    fond.data.materials.clear()
    fond.data.materials.append(matiere)
    cy = sc.cycles
    cy.samples = echantillons
    cy.seed = graine
    cy.max_bounces = rebonds
    cy.diffuse_bounces = rebonds
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    fond.select_set(True)
    bpy.context.view_layer.objects.active = fond
    t0 = time.time()
    bpy.ops.object.bake(type=genre, pass_filter=filtre, margin=0, use_clear=True, target="IMAGE_TEXTURES", save_mode="INTERNAL")
    duree = time.time() - t0
    w, h = image.size
    px = np.empty(w * h * 4, dtype=np.float32)
    image.pixels.foreach_get(px)
    return px.reshape(h, w, 4)[::-1, :, :3].copy(), duree


def sommes(plan, valide, f, w, h):
    """Somme des pixels cuits de la maille centrée sur chaque sommet, et nombre de ces pixels."""
    return (plan * valide).reshape(h, f, w, f).sum(axis=(1, 3)), valide.reshape(h, f, w, f).sum(axis=(1, 3))


def main():
    ap = argparse.ArgumentParser(description="Lumière du fond cuite par Blender (relief x3)")
    ap.add_argument("cache"), ap.add_argument("light_ref"), ap.add_argument("light_sortie")
    ap.add_argument("--travail", default="", help="dossier des plans intermédiaires (.npy) et du relevé des temps")
    ap.add_argument("--echantillons-ombre", type=int, default=64)
    ap.add_argument("--echantillons-ciel", type=int, default=16)
    ap.add_argument("--rayons-ciel", type=int, default=16)
    ap.add_argument("--echantillons-indirect", type=int, default=32)
    ap.add_argument("--facteur", type=int, default=2, choices=(2, 4))
    ap.add_argument("--cone", type=float, default=2.2)
    ap.add_argument("--jupe", type=float, default=60.0)
    ap.add_argument("--fenetre", type=int, nargs=4, metavar=("I0", "J0", "I1", "J1"))
    ap.add_argument("--indirect", default="", help="écrit aussi le plan de lumière renvoyée (light2.png)")
    ap.add_argument("--texture", default="", help="écrit aussi les trois plans à la définition de la cuisson (lightHD.png, `facteur` pixels par maille)")
    ap.add_argument("--lissage-ciel", type=float, default=1.0, help="lissage du ciel de la texture, en pixels (enlève le bruit de calcul ; 0 = aucun)")
    ap.add_argument("--ciel-par-sommet", action="store_true", help="dans la texture, le ciel vient du plan par sommet, interpolé (fichier plus léger ; seules les ombres sont fines)")
    ap.add_argument("--albedo", type=float, default=0.45)
    ap.add_argument("--rebonds", type=int, default=2)
    ap.add_argument("--fils", type=int, default=2)
    ap.add_argument("--reprise", action="store_true")
    ap.add_argument("--controle", action="store_true")
    a = ap.parse_args()

    from PIL import Image
    Image.MAX_IMAGE_PIXELS = None
    t_debut = time.time()
    meta, rel = lire_cache(a.cache)
    h, w = rel.shape
    f = a.facteur
    travail = a.travail or os.path.dirname(os.path.abspath(a.light_sortie))
    os.makedirs(travail, exist_ok=True)
    ref = np.asarray(Image.open(a.light_ref).convert("RGB"))
    assert ref.shape == (4 * h, w, 3), f"light.png de référence : {ref.shape}, attendu {(4 * h, w, 3)}"

    eau = rel < meta["quay"] - 1e-3  # mailles sondées (le plateau des berges vaut exactement `quay`)
    dessinee = eau[:-1, :-1] | eau[:-1, 1:] | eau[1:, :-1] | eau[1:, 1:]  # mailles que la page dessine
    if a.fenetre:
        i0, j0, i1, j1 = a.fenetre
        garde = np.zeros_like(dessinee)
        garde[j0:j1, i0:i1] = True
        dessinee &= garde
    n_cuites = int(dessinee.sum())
    print(f"grille {w} x {h}, mailles à cuire : {n_cuites} ({100 * n_cuites / dessinee.size:.1f} %), image {f * w} x {f * h}", flush=True)

    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    cy = sc.cycles
    cy.device = "CPU"
    sc.render.threads_mode = "FIXED"
    sc.render.threads = a.fils
    cy.use_adaptive_sampling = False
    cy.use_denoising = False
    cy.use_light_tree = False
    cy.light_sampling_threshold = 0.0
    cy.sample_clamp_direct = 0.0
    cy.sample_clamp_indirect = 0.0
    cy.caustics_reflective = cy.caustics_refractive = False
    cy.glossy_bounces = cy.transmission_bounces = cy.volume_bounces = 0
    sc.render.bake.margin = 0
    sc.render.bake.use_clear = True
    sc.render.bake.target = "IMAGE_TEXTURES"

    # Maillage : le fond à cuire (mailles dessinées) et le reste (berges, jupe), qui ne fait que de l'ombre.
    sommets, hk = geometrie(meta, rel, a.jupe)
    wp = w + 2
    qj, qi = np.nonzero(dessinee)
    tri_fond = triangles_des_mailles(qi + 1, qj + 1, wp)
    reste = np.ones((h + 1, w + 1), bool)
    reste[1:h, 1:w] = ~dessinee
    if a.jupe <= 0:
        reste[0, :] = reste[-1, :] = False
        reste[:, 0] = reste[:, -1] = False
    rj, ri = np.nonzero(reste)
    tri_reste = triangles_des_mailles(ri, rj, wp)
    # Coordonnées de cuisson : le sommet (i, j) est au coin commun de 4 pixels (facteur 2), au pixel (f i + f/2, f j + f/2).
    vi, vj = (tri_fond % wp) - 1, (tri_fond // wp) - 1
    uv = np.stack([(f * vi + f / 2 + DECALAGE_UV) / (f * w), 1.0 - (f * vj + f / 2 + DECALAGE_UV) / (f * h)], -1)
    fond = maillage(bpy, "fond", sommets, tri_fond, uv)
    autre = maillage(bpy, "reste", sommets, tri_reste)
    image = bpy.data.images.new("cuisson", f * w, f * h, alpha=False, float_buffer=True, is_data=True)
    diff, ciel_m = materiaux(bpy, image, a.albedo, a.rayons_ciel)
    autre.data.materials.append(diff)
    lampe = bpy.data.objects.new("soleil", bpy.data.lights.new("soleil", "SUN"))
    sc.collection.objects.link(lampe)
    for o in (fond, autre):  # facettes planes : le départ des rayons d'ombre n'a pas à être décalé
        if hasattr(o.cycles, "shadow_terminator_geometry_offset"):
            o.cycles.shadow_terminator_geometry_offset = 0.0
    print(f"scène prête en {time.time() - t_debut:.1f} s : {len(tri_fond)} triangles cuits, {len(tri_reste)} autres", flush=True)

    # Pixels valides : ceux dont le centre tombe dans une maille cuite.
    c = np.arange(f * w)
    r = np.arange(f * h)
    pq_i = np.floor((c + 0.5 - f / 2 - DECALAGE_UV) / f).astype(int)
    pq_j = np.floor((r + 0.5 - f / 2 - DECALAGE_UV) / f).astype(int)
    ok_i, ok_j = (pq_i >= 0) & (pq_i < w - 1), (pq_j >= 0) & (pq_j < h - 1)
    valide = np.zeros((f * h, f * w), bool)
    valide[np.ix_(ok_j, ok_i)] = dessinee[np.ix_(pq_j[ok_j], pq_i[ok_i])]

    temps = {}
    if a.controle:  # la position cuite de chaque pixel doit être celle que le calcul attend (ni décalage ni miroir)
        soleil(bpy, lampe, None, a.cone, 0)
        monde(bpy, 0.0)
        pos, d = cuire(bpy, image, fond, diff, "POSITION", set(), 1, 0, 1)
        xa = ((c + 0.5 - f / 2 - DECALAGE_UV) / f - (w - 1) / 2) * meta["cellX"]
        ya = -((r + 0.5 - f / 2 - DECALAGE_UV) / f - (h - 1) / 2) * meta["cellZ"]
        ex = np.abs(pos[..., 0] - xa[None, :])[valide].max()
        ey = np.abs(pos[..., 1] - ya[:, None])[valide].max()
        vides = int((valide & (np.abs(pos).sum(-1) == 0)).sum())
        hors = int((~valide & (np.abs(pos).sum(-1) != 0)).sum())
        print(f"contrôle du calage : écart max {ex * 100:.2f} cm en x, {ey * 100:.2f} cm en y ; pixels attendus et vides : {vides} ; "
              f"pixels cuits hors des mailles : {hors} (Blender déborde d'un pixel à droite et en bas : ils sont écartés) ({d:.1f} s)", flush=True)
        assert ex < 0.02 and ey < 0.02 and vides == 0, "les pixels cuits ne sont pas là où on les attend"

    hd = {}  # plans à la définition de la cuisson (pour --texture) : NaN là où rien n'est cuit

    def plan(nom, fabrique):
        """Un plan par sommet (NaN là où rien n'est cuit), gardé dans le dossier de travail pour pouvoir reprendre."""
        fichier, fichier_hd = os.path.join(travail, nom + ".npy"), os.path.join(travail, nom + "_hd.npy")
        if a.reprise and os.path.isfile(fichier) and (not a.texture or nom.startswith("renvoye") or os.path.isfile(fichier_hd) or (a.ciel_par_sommet and nom == "ciel_x3")):
            print(f"{nom} : repris de {fichier}", flush=True)
            if a.texture and os.path.isfile(fichier_hd):
                hd[nom] = np.load(fichier_hd).astype(np.float32)
            return np.load(fichier)
        t0 = time.time()
        s, fin = fabrique()
        temps[nom] = time.time() - t0
        np.save(fichier, s.astype(np.float32))
        if a.texture and fin is not None:
            np.save(fichier_hd, fin.astype(np.float16))
            hd[nom] = fin.astype(np.float16).astype(np.float32)  # les mêmes valeurs qu'à la reprise : le fichier écrit ne dépend pas du chemin
        print(f"{nom} : {temps[nom]:.1f} s ; sommets cuits {int(np.isfinite(s).sum())} ; min {np.nanmin(s):.3f} moyenne {np.nanmean(s):.3f} max {np.nanmax(s):.3f}", flush=True)
        return s

    def moyenne(v):
        s, n = sommes(v[..., 0].astype(np.float64), valide, f, w, h)
        return np.where(n > 0, s / np.maximum(n, 1), np.nan)

    def ombre(direction, graine):
        """Part du disque solaire visible = éclairement cuit avec les ombres / le même sans les ombres (le type SHADOW de Cycles rend 1 partout).

        Le rapport se fait sur la maille entière : les facettes qui tournent le dos au soleil n'y pèsent rien ;
        un sommet dont toutes les facettes lui tournent le dos est à l'ombre (0), comme dans lumiere.c.
        """
        soleil(bpy, lampe, direction, a.cone, math.pi)
        monde(bpy, 0.0)
        lampe.data.use_shadow = True
        avec, _ = cuire(bpy, image, fond, diff, "DIFFUSE", {"DIRECT"}, a.echantillons_ombre, 0, graine)
        lampe.data.use_shadow = False
        sans, _ = cuire(bpy, image, fond, diff, "DIFFUSE", {"DIRECT"}, a.echantillons_ombre, 0, graine)
        lampe.data.use_shadow = True
        s1, n = sommes(avec[..., 0].astype(np.float64), valide, f, w, h)
        s0, _ = sommes(sans[..., 0].astype(np.float64), valide, f, w, h)
        v = np.where(s0 > 0.02 * n, s1 / np.maximum(s0, 1e-9), 0.0)
        # à pleine définition : le même rapport, pixel par pixel (une facette qui tourne le dos au soleil est à l'ombre)
        fin = np.where(sans[..., 0] > 0.02, avec[..., 0] / np.maximum(sans[..., 0], 1e-9), 0.0)
        return np.where(n > 0, np.clip(v, 0, 1), np.nan), np.where(valide, np.clip(fin, 0, 1), np.nan)

    def ciel():
        soleil(bpy, lampe, None, a.cone, 0)
        monde(bpy, 0.0)
        v = cuire(bpy, image, fond, ciel_m, "EMIT", set(), a.echantillons_ciel, 0, 3)[0]
        return moyenne(v), np.where(valide, v[..., 0], np.nan)

    p_mouille = plan("ombre_mouillee_x3", lambda: ombre(meta["sunWater"], 1))
    p_sec = plan("ombre_sec_x3", lambda: ombre(meta["sun"], 2))
    p_ciel = plan("ciel_x3", ciel)

    sortie = ref.copy()
    for k, p in enumerate((p_ciel, p_mouille, p_sec)):
        ok = np.isfinite(p)
        v = np.round(np.clip(np.where(ok, p, 0), 0, 1) * 255).astype(np.uint8)
        bloc = sortie[k * h:(k + 1) * h, :, 2]
        bloc[ok] = v[ok]
    Image.fromarray(sortie).save(a.light_sortie)
    print("écrit", a.light_sortie, flush=True)

    if a.texture:
        # Rouge = ciel, vert = ombre mouillée, bleu = ombre à sec, `facteur` pixels par maille. Le pixel (c, r) est centré sur la maille
        # fractionnaire ((c + 0,5 - f/2 - DECALAGE_UV) / f, idem en r). Hors des mailles cuites : la valeur cuite la plus proche,
        # pour que le filtrage de la texture ne ramène ni noir ni blanc au bord.
        from scipy import ndimage
        if a.ciel_par_sommet or "ciel_x3" not in hd:  # le ciel varie doucement : le plan par sommet, interpolé au centre de chaque pixel, suffit
            ok = np.isfinite(p_ciel)
            plein = np.where(ok, p_ciel, 0)[tuple(ndimage.distance_transform_edt(~ok, return_distances=False, return_indices=True))]
            ciel_fin = ndimage.map_coordinates(plein, np.meshgrid((r + 0.5 - f / 2 - DECALAGE_UV) / f, (c + 0.5 - f / 2 - DECALAGE_UV) / f, indexing="ij"), order=1, mode="nearest")
            ciel_fin = np.where(valide, ciel_fin, np.nan)
        else:  # ciel cuit à pleine définition, lissé : moyenne pondérée par les pixels cuits, le bruit de calcul s'en va, les bords ne bavent pas
            ciel_fin = hd["ciel_x3"]
            if a.lissage_ciel > 0:
                poids = ndimage.gaussian_filter(valide.astype(np.float32), a.lissage_ciel)
                lisse = ndimage.gaussian_filter(np.where(valide, ciel_fin, 0).astype(np.float32), a.lissage_ciel)
                ciel_fin = np.where(valide, lisse / np.maximum(poids, 1e-6), np.nan)
        plans_hd = [ciel_fin, hd["ombre_mouillee_x3"], hd["ombre_sec_x3"]]
        proche = ndimage.distance_transform_edt(~valide, return_distances=False, return_indices=True)
        tex = np.zeros((f * h, f * w, 3), np.uint8)
        for k, p in enumerate(plans_hd):
            plein = np.where(valide, p, 0)[tuple(proche)]
            tex[..., k] = np.round(np.clip(plein, 0, 1) * 255)
        Image.fromarray(tex).save(a.texture, optimize=True)
        print("écrit", a.texture, tex.shape, f"{os.path.getsize(a.texture) / 1e6:.2f} Mo", flush=True)

    if a.indirect:
        def renvoye(direction, graine):
            def f_():
                soleil(bpy, lampe, direction, a.cone, math.pi)
                monde(bpy, 0.0 if direction else 1.0)
                return moyenne(cuire(bpy, image, fond, diff, "DIFFUSE", {"INDIRECT"}, a.echantillons_indirect, a.rebonds, graine)[0]), None
            return f_
        plans = [plan("renvoye_ciel_x3", renvoye(None, 4)), plan("renvoye_mouille_x3", renvoye(meta["sunWater"], 5)), plan("renvoye_sec_x3", renvoye(meta["sun"], 6))]
        img2 = np.zeros((h, w, 3), np.uint8)
        for k, p in enumerate(plans):
            img2[..., k] = np.round(np.clip(np.where(np.isfinite(p), p, 0) / 0.5, 0, 1) * 255)
        Image.fromarray(img2).save(a.indirect)
        print("écrit", a.indirect, flush=True)

    temps["total"] = time.time() - t_debut
    json.dump({"temps_s": {k: round(v, 1) for k, v in temps.items()}, "mailles_cuites": n_cuites, "facteur": f,
               "echantillons": {"ombre": a.echantillons_ombre, "ciel": a.echantillons_ciel, "rayons_ciel": a.rayons_ciel, "indirect": a.echantillons_indirect if a.indirect else 0},
               "fenetre": a.fenetre, "blender": bpy.app.version_string, "fils": a.fils},
              open(os.path.join(travail, "temps.json"), "w"), indent=1)
    print("temps :", {k: round(v, 1) for k, v in temps.items()}, flush=True)


if __name__ == "__main__":
    main()
