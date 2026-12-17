"""Essais de la couche « Carnassiers » (carnassiers.py + regles.json).

Lancer :  python3 -I -m pytest essais_carnassiers.py -q

Tout se joue sur une petite scène inventée POUR L'ESSAI (un canal, une confluence en Y, un courant d'essai au
format du contrat) : rien de cette scène ne part vers la page. Écrits avant le code et vus échouer d'abord.
"""
import copy
import json
import os
import re
import sys

import numpy as np
import pytest

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ICI)

import carnassiers as ca  # noqa: E402

REGLES = os.path.join(ICI, "regles.json")
NIVEAU = 78.71
ESPECES = ["sandre", "silure", "perche", "brochet", "aspe", "chevesne", "black-bass", "carnassier",
           "zander", "pikeperch", "catfish", "perch", "pike", "asp", "chub", "wels", "predator"]


def scene_y(h=320, w=480, res=0.5):
    """Confluence en Y inventée : une rivière large d'est en ouest, un affluent qui arrive du sud-est.

    Fond plat à 4,7 m, talus vers les berges, un creux marqué, un haut-fond plat et calme contre la berge nord,
    une pile (trou du relevé entouré d'eau), une bosse isolée au milieu.
    """
    jj, ii = np.mgrid[0:h, 0:w].astype(float)
    # rivière principale : entre j = 60 et j = 200 (70 m de large)
    principale = (jj >= 60) & (jj < 200)
    # affluent : bande de 30 m qui monte du sud-est vers le point (i = 200, j = 200) et sort du cadre en bas
    t = -(ii - 200) * 0.7071 + (jj - 200) * 0.7071  # en travers de l'axe de l'affluent
    affluent = (np.abs(t) < 30) & (jj >= 150)
    eau = principale | affluent
    from scipy import ndimage

    dist = ndimage.distance_transform_edt(eau) * res
    fond = NIVEAU - 4.7
    alt = fond + np.clip(8.0 - dist, 0, 8) * 0.45  # talus : le fond remonte dans les 8 derniers mètres
    alt -= 1.2 * np.exp(-(((ii - 330) ** 2 + (jj - 120) ** 2) / (2 * 14.0 ** 2)))  # creux marqué
    alt += 0.6 * np.exp(-(((ii - 420) ** 2 + (jj - 130) ** 2) / (2 * 2.0 ** 2)))  # bosse isolée
    # haut-fond plat de 1,5 m d'eau contre la berge nord, entre i = 80 et i = 160
    hf = (ii >= 80) & (ii < 160) & (jj >= 60) & (jj < 84)
    alt = np.where(hf, NIVEAU - 1.5, alt)
    # pile : 3 m x 3 m non sondés, entourés d'eau
    pile = (np.abs(ii - 260) < 3) & (np.abs(jj - 130) < 3)
    eau = eau & ~pile
    alt = np.where(eau, alt, np.nan)
    return alt, eau, res


@pytest.fixture(scope="module")
def scene():
    alt, eau, res = scene_y()
    fond = ca.champs_du_fond(alt, eau, res, NIVEAU)
    courant = ca.courant_essai(fond)  # (image courant, image zones), format du contrat
    return {"alt": alt, "eau": eau, "res": res, "fond": fond, "courant": courant}


@pytest.fixture(scope="module")
def regles():
    return json.load(open(REGLES, encoding="utf-8"))


def calcul(scene, regles):
    return ca.calculer(scene["fond"], scene["courant"][0], scene["courant"][1], regles)


def actives(regles):
    return [r for r in regles["regles"] if r.get("situations")]


# ---------- le fichier de règles ----------

def test_regles_une_ligne_complete_par_regle(regles):
    ids = [r["id"] for r in regles["regles"]]
    assert len(ids) == len(set(ids)) and all(isinstance(i, int) and 1 <= i <= 255 for i in ids)
    for r in regles["regles"]:
        for cle in ("titre", "source", "situations", "critere", "poids"):
            assert cle in r, (r["id"], cle)
        assert set(r["titre"]) == {"fr", "en"}
        s = r["source"]
        assert s["docs"] and s["passage"] and s["affichage"]["fr"] and s["affichage"]["en"], r["id"]
        assert set(r["situations"]) <= set(ca.SITUATIONS), r["id"]


def test_titres_sur_une_ligne_sans_chiffre_ni_espece(regles):
    for r in regles["regles"]:
        for langue in ("fr", "en"):
            for texte in (r["titre"][langue], r["source"]["affichage"][langue]):
                assert "\n" not in texte and len(texte) <= 90, texte
                assert not re.search(r"\d", texte), texte
                for e in ESPECES:
                    assert not re.search(r"\b" + re.escape(e) + r"s?\b", texte, re.I), (texte, e)


def test_la_regle_de_decrue_est_notee_mais_inactive(regles):
    decrue = [r for r in regles["regles"] if "decrue" in r.get("situations_notees", [])]
    assert decrue, "la décrue doit être notée dans regles.json"
    assert any(r["situations"] == [] for r in decrue), "au moins une règle propre à la décrue, sans situation active"


def test_aucune_regle_sur_les_bassins_d_orage(regles):
    for r in regles["regles"]:
        assert "bassin" not in json.dumps(r["critere"]), r["id"]


# ---------- le calcul ----------

def test_format_de_l_image(scene, regles):
    res = calcul(scene, regles)
    img = res["image"]
    H2, W2 = scene["fond"]["eau"].shape
    assert img.dtype == np.uint8 and img.shape == (4 * H2, W2, 3)
    eau4 = np.tile(scene["fond"]["eau"], (4, 1))
    assert not img[~eau4].any(), "rien hors de l'eau"
    ids = {r["id"] for r in actives(regles)}
    assert set(np.unique(img[..., 1])) <= ids | {0}
    assert ((img[..., 0] > 0) == (img[..., 1] > 0)).all() and ((img[..., 0] > 0) == (img[..., 2] > 0)).all()


def test_sans_regle_pas_de_zone(scene, regles):
    vide = dict(regles, regles=[])
    assert not calcul(scene, vide)["image"].any()


def test_assez_de_regles_ont_une_zone_dans_la_scene_d_essai(scene, regles):
    res = calcul(scene, regles)
    avec = [i for i, m in res["masques"].items() if m.any()]
    assert len(avec) >= 9, avec  # sinon l'essai suivant ne prouverait rien


def test_retirer_une_regle_retire_ses_zones(scene, regles):
    """Point 13 de l'examen : chaque zone tient à une ligne de regles.json ; sans la ligne, plus de zone."""
    complet = calcul(scene, regles)
    img = complet["image"]
    essayees = 0
    for r in actives(regles):
        k = r["id"]
        masque_k = complet["masques"][k]  # (4, H2, W2)
        if not masque_k.any():
            continue
        essayees += 1
        sans = copy.deepcopy(regles)
        sans["regles"] = [x for x in sans["regles"] if x["id"] != k]
        img2 = calcul(scene, sans)["image"]
        H2 = masque_k.shape[1]
        m = masque_k.reshape(4 * H2, -1)
        assert not (img2[..., 1] == k).any(), f"règle {k} : encore dominante après son retrait"
        # Adapté le 17/12 (hiérarchie de Clément, seuil de dessin « densite_min ») : dans les zones de la règle
        # retirée, un pixel peut désormais disparaître (sa densité passe sous le seuil) au lieu de perdre une règle.
        seule = m & (img[..., 2] == 1)
        assert not img2[seule].any(), f"règle {k} : ses zones propres restent après son retrait"
        assert ((img2[..., 2][m] == img[..., 2][m] - 1) | (img2[..., 2][m] == 0)).all(), \
            f"règle {k} : le compte des règles ne baisse pas"
        assert (img2[~m] == img[~m]).all(), f"règle {k} : son retrait change des zones qui ne sont pas à elle"
    assert essayees >= 9


def test_chaque_zone_renvoie_a_une_regle_et_a_sa_source(scene, regles, tmp_path):
    res = calcul(scene, regles)
    ca.ecrire(res, regles, str(tmp_path), apercus=False)
    meta = json.load(open(tmp_path / "carnassiers.json", encoding="utf-8"))
    par_id = {r["id"]: r for r in meta["regles"]}
    from PIL import Image

    im = Image.open(tmp_path / "carnassiers.png")
    assert im.mode == "RGB"
    a = np.asarray(im)
    assert (a == res["image"]).all()
    for k in np.unique(a[..., 1]):
        if k:
            assert par_id[int(k)]["source"] and par_id[int(k)]["titre"]["fr"] and par_id[int(k)]["titre"]["en"]
    H2 = a.shape[0] // 4
    for n, s in enumerate(ca.SITUATIONS):  # une règle ne sort que dans ses situations
        for k in np.unique(a[n * H2:(n + 1) * H2, :, 1]):
            if k:
                assert s in par_id[int(k)]["situations"], (k, s)


def test_la_situation_change_les_zones(scene, regles):
    """Point 15 de l'examen : changer de situation change la couche (zones, règle dominante ou densité)."""
    img = calcul(scene, regles)["image"]
    H2 = img.shape[0] // 4
    panneaux = [img[n * H2:(n + 1) * H2] for n in range(4)]
    p = [x[..., 0] > 0 for x in panneaux]
    assert (p[0] != p[2]).any(), "l'étiage et la crue n'ont pas les mêmes zones"
    for a in range(4):
        for b in range(a + 1, 4):
            if {a, b} != {0, 1}:  # étiage et débit normal partagent plusieurs règles : pas d'exigence entre eux
                assert (panneaux[a] != panneaux[b]).any(), (ca.SITUATIONS[a], ca.SITUATIONS[b])
    assert all(x.any() for x in p), "chaque situation a au moins une zone dans la scène d'essai"


def test_densite_plus_forte_ou_les_regles_se_recoupent(scene, regles):
    img = calcul(scene, regles)["image"]
    r, b = img[..., 0].astype(int), img[..., 2]
    assert b.max() >= 2
    assert r[b >= 2].mean() > r[b == 1].mean()


def test_textes_affiches_sans_chiffre_ni_espece_et_en_deux_langues(scene, regles, tmp_path):
    """Points 5 et 14 de l'examen : aucun chiffre, aucune espèce, « hypothèse », trous listés."""
    res = calcul(scene, regles)
    ca.ecrire(res, regles, str(tmp_path), apercus=False)
    meta = json.load(open(tmp_path / "carnassiers.json", encoding="utf-8"))
    textes = []
    for r in meta["regles"]:
        textes += [r["titre"]["fr"], r["titre"]["en"], r["source"], r["source_en"]]
    assert len(meta["trous"]["fr"]) == len(meta["trous"]["en"]) >= 6
    textes += meta["trous"]["fr"] + meta["trous"]["en"] + [meta["methode"]["fr"], meta["methode"]["en"]]
    textes += [meta["validation"]["fr"], meta["validation"]["en"]]
    for t in textes:
        assert t and not re.search(r"\d", t), t
        for e in ESPECES:
            assert not re.search(r"\b" + re.escape(e) + r"s?\b", t, re.I), (t, e)
    assert "hypothèse" in meta["methode"]["fr"].lower() and "hypothesis" in meta["methode"]["en"].lower()
    assert "\n" not in meta["methode"]["fr"] and "\n" not in meta["methode"]["en"]
    assert any("orage" in t for t in meta["trous"]["fr"]) and any("storm" in t.lower() for t in meta["trous"]["en"])


# ---------- les champs ----------

def test_grille_deux_metres(scene):
    f = scene["fond"]
    h, w = scene["alt"].shape
    assert f["eau"].shape == (-(-h // 4), -(-w // 4))
    for nom in ("profondeur", "ecart", "pente", "rugosite", "dist_berge", "rupture", "creux"):
        assert f[nom].shape == f["eau"].shape, nom
    # le creux inventé est vu comme un creux, le fond plat non
    assert f["creux"][120 // 4, 330 // 4] > 0.4
    assert abs(f["creux"][130 // 4, 60 // 4]) < 0.15
    assert abs(f["profondeur"][130 // 4, 60 // 4] - 4.7) < 0.05


def test_pile_et_pointe_trouvees_par_la_geometrie(scene):
    f = scene["fond"]
    assert f["dist_pile"][130 // 4, 268 // 4] <= 4.0, "la pile = trou du relevé entouré d'eau"
    assert f["dist_pile"][130 // 4, 60 // 4] > 50
    pj, pi = f["pointe"]  # en pixels de 2 m
    assert abs(pi * 4 - 242) <= 16 and abs(pj * 4 - 200) <= 16, (pi * 4, pj * 4)
    assert np.isfinite(f["dist_aval_pointe"]).any()


def test_courant_au_format_du_contrat(scene):
    c, z = scene["courant"]
    H2, W2 = scene["fond"]["eau"].shape
    assert c.shape == (4 * H2, W2, 3) and z.shape == (4 * H2, W2, 3) and c.dtype == np.uint8
    eau4 = np.tile(scene["fond"]["eau"], (4, 1))
    assert (c[..., 2][~eau4] == 0).all() and (c[..., 2][eau4] >= 1).all()
    assert set(np.unique(z[..., 0])) <= {0, 85, 170, 255} and set(np.unique(z[..., 1])) <= {0, 128, 255}


def test_outil_reglable_autre_cadre(regles):
    """Un autre spot : autre taille de grille, pas de confluence, pas de pont. L'outil tourne et ne plante pas."""
    h, w, res = 130, 218, 0.5  # tailles non multiples de 4
    jj, ii = np.mgrid[0:h, 0:w].astype(float)
    eau = (jj > 30) & (jj < 100)
    alt = np.where(eau, NIVEAU - 3.0 - 0.01 * ii, np.nan)
    fond = ca.champs_du_fond(alt, eau, res, NIVEAU)
    c, z = ca.courant_essai(fond)
    res_ = ca.calculer(fond, c, z, regles)
    assert res_["image"].shape == (4 * 33, 55, 3)
    assert fond["pointe"] is None and not np.isfinite(fond["dist_aval_pointe"]).any()


# ---------- contrat V2 (17/12) : cisaillement, zones de Best, hiérarchie confluence > berges ----------

SOURCE_CLEMENT = "Clément, observation de terrain, 17/12/2026"
SOURCE_CRUES = "Clément, observation de terrain en grosses crues, 17/12/2026"
HYDRO = "/home/claude/livraison/hydro"
SORTIE = "/home/claude/livraison/carnassiers"


def _par_id(regles):
    return {r["id"]: r for r in regles["regles"]}


def test_regle_17_cote_lent_du_cisaillement(regles):
    r = _par_id(regles).get(17)
    assert r is not None
    assert r["situations"] == ca.SITUATIONS and SOURCE_CLEMENT in json.dumps(r["source"], ensure_ascii=False)
    assert "cote_lent" in json.dumps(r["critere"]) and r.get("famille") == "confluence"
    assert "dist_cote_rapide" in json.dumps(r["critere"])       # « collé au bord du courant »


def test_regle_18_remous_de_la_confluence_en_crue(regles):
    r = _par_id(regles).get(18)
    assert r is not None and sorted(r["situations"]) == ["crue", "grosse_crue"]
    assert SOURCE_CRUES in json.dumps(r["source"], ensure_ascii=False)
    for s in ("crue", "grosse_crue"):
        autres = [ca._poids(x, s) for x in regles["regles"] if x["id"] != 18 and s in x["situations"]]
        assert ca._poids(r, s) > max(autres), s


def test_regles_1_et_2_lisent_le_cisaillement_et_la_confluence(regles):
    p = _par_id(regles)
    assert "cisaillement" in json.dumps(p[1]["critere"])
    assert "zone_confluence" in json.dumps(p[2]["critere"]) or "best_decollement" in json.dumps(p[2]["critere"])


def test_hierarchie_confluence_plus_forte_que_berges(regles):
    assert SOURCE_CLEMENT in json.dumps(regles.get("hierarchie", {}), ensure_ascii=False)
    for r in actives(regles):
        assert r.get("famille") in ("confluence", "berge"), r["id"]
        for s in r["situations"]:
            if r["famille"] == "berge":
                assert ca._poids(r, s) <= 1, (r["id"], s)
            else:
                assert ca._poids(r, s) >= 3, (r["id"], s)


def test_champs_du_courant_lit_cisaillement_et_zones(scene):
    fond = scene["fond"]
    H2, W2 = fond["eau"].shape
    c, z = ca.courant_essai(fond)
    ci = np.zeros_like(c)
    ci[2 * H2 + 30, 5:15, 0] = 200
    ci[2 * H2 + 30, 5:10, 1] = 255
    z = z.copy()
    z[2 * H2 + 30, 5:15, 2] = 200
    ch = ca.champs_du_courant(c, z, 2, fond, img_cis=ci)
    assert ch["dist_cote_rapide"][30, 9] == 2.0 and ch["dist_cote_rapide"][30, 5] == 10.0
    for k in ("cisaillement", "cote_lent", "zone_confluence", "best_decollement", "dist_cisaillement"):
        assert k in ch, k
    assert ch["cote_lent"][30, 5:10].min() == 1 and ch["cote_lent"][30, 10:15].max() == 0
    assert ch["zone_confluence"][30, 5:15].min() == 1


def _parts_reelles():
    from PIL import Image
    from scipy import ndimage
    c = np.asarray(Image.open(os.path.join(SORTIE, "carnassiers.png")))
    z = np.asarray(Image.open(os.path.join(HYDRO, "courant_zones.png")))
    m = np.asarray(Image.open(os.path.join(HYDRO, "courant_mi.png")))
    H2 = c.shape[0] // 4
    out = []
    for n in range(4):
        sl = slice(n * H2, (n + 1) * H2)
        eau = m[sl, :, 2] > 0
        conf = ca.zone_confluence(z[sl, :, 2], 2.0) & eau
        R = c[sl, :, 0].astype(float)
        out.append({"part": R[conf].sum() / max(R.sum(), 1), "couverture": ((R > 0) & eau).sum() / eau.sum(),
                    "max_conf": R[conf].max(), "max_hors": R[eau & ~conf].max() if (eau & ~conf).any() else 0})
    return out


@pytest.mark.skipif(not os.path.exists(os.path.join(HYDRO, "PRET")), reason="sorties Hydraulique absentes")
def test_sortie_reelle_la_confluence_d_abord():
    """Clément, 17/12 : la confluence doit sauter aux yeux ; berges discrètes (couverture d'avant : 12 à 18 %)."""
    avant = {"etiage": 0.178, "normal": 0.120, "crue": 0.160, "grosse_crue": 0.119}   # mesuré le 17/12 avant recalcul
    for s, p in zip(ca.SITUATIONS, _parts_reelles()):
        assert p["part"] >= 0.60, (s, p)
        assert p["couverture"] <= 0.11 and p["couverture"] <= 0.9 * avant[s], (s, p)
        assert p["max_conf"] > p["max_hors"], (s, p)
