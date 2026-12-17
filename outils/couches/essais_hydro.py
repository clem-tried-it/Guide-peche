"""Essais de hydro.py (pytest). Lancer : python3 -m pytest -q outils/couches/essais_hydro.py
Les essais du calcul demandent gcc ; celui des critères sur la confluence lit TRAVAIL_HYDRO (dossier de travail)."""
import json
import math
import os
import sys

import numpy as np
import pytest
from scipy import ndimage

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ICI)
import courant  # noqa: E402
import hydro  # noqa: E402

PAS = 2.0
NIVEAU = 10.0
GCC = pytest.mark.skipif(not courant.gcc_present(), reason="gcc absent")


def canal(nj=60, ni=200, largeur=40, fond=5.0):
    z = np.full((nj, ni), np.nan)
    j0 = (nj - largeur) // 2
    z[j0:j0 + largeur, :] = NIVEAU - fond
    return z, (10, 70, 40, 60)


def domaine(z, cadre, entrees, sortie, prolongement=100.0):
    dom = courant.construire_domaine(z, cadre, PAS, PAS, prolongement, NIVEAU)
    courant.affecter_bouts(dom, entrees, sortie)
    courant.niveau_a(dom)
    return dom


def confluence_90():
    """Bras principal d'ouest en est (60 m), affluent du nord à angle droit (30 m), même profondeur."""
    z = np.full((140, 260), np.nan)
    z[80:110, :] = NIVEAU - 5.0
    z[0:80, 110:125] = NIVEAU - 5.0
    return z, (50, 60, 80, 140)


_CACHE = {}


def calcul_confluence(q_affluent, q_principal):
    cle = (q_affluent, q_principal)
    if cle not in _CACHE:
        z, cadre = confluence_90()
        dom = domaine(z, cadre, {"meuse": 270, "sambre": 0}, 90, prolongement=80.0)
        deb = {"meuse": q_principal, "sambre": q_affluent}
        b = hydro.niveau_b_ke(dom, deb, traversees=8.0)
        _CACHE[cle] = (dom, deb, b)
    return _CACHE[cle]


# ---------------------------------------------------------------------------------------------------- k-epsilon

@GCC
def test_ke_redonne_elder_en_canal_uniforme():
    """Loin des bouts et des berges, k-epsilon moyenné redonne nu_t = u* h / 12,96 (Rastogi et Rodi)."""
    z, cadre = canal()
    dom = domaine(z, cadre, {"meuse": 270}, 90)
    b = hydro.niveau_b_ke(dom, {"meuse": 100.0}, traversees=4.0)
    assert b["stable"], b["journal"][-2:]
    j, i = 30, 100
    U = math.hypot(b["ux"][j, i], b["uz"][j, i])
    R = dom["R"][j, i]
    us = math.sqrt(9.81 * courant.MANNING ** 2 / R ** (1 / 3)) * U
    attendu = us * dom["h"][j, i] / 12.96
    assert abs(b["nut"][j, i] / attendu - 1) < 0.2, (b["nut"][j, i], attendu)


@GCC
def test_ke_conserve_le_debit_et_reste_stable():
    z, cadre = canal()
    z[10:26, 98:101] = np.nan
    dom = domaine(z, cadre, {"meuse": 270}, 90)
    b = hydro.niveau_b_ke(dom, {"meuse": 100.0}, traversees=6.0)
    assert b["stable"] and b["nut_borne_mailles"] == 0
    c = courant.controle(dom, b)
    assert abs(c["debit_sortant"] / c["debit_entrant"] - 1.0) < 0.02, c
    assert abs(c["sortant_cadre"] / c["entrant_cadre"] - 1.0) < 0.02, c


@GCC
def test_ke_retour_derriere_un_epi_et_pas_en_canal_droit():
    z, cadre = canal()
    dom = domaine(z, cadre, {"meuse": 270}, 90)
    b = hydro.niveau_b_ke(dom, {"meuse": 100.0}, traversees=6.0)
    assert courant.zones_de_retour(dom, courant.champ(dom, {"meuse": 100.0}), b).sum() == 0
    z[10:26, 98:101] = np.nan
    dom = domaine(z, cadre, {"meuse": 270}, 90)
    a = courant.champ(dom, {"meuse": 100.0})
    b = hydro.niveau_b_ke(dom, {"meuse": 100.0}, traversees=6.0)
    r = courant.zones_de_retour(dom, a, b)
    assert r[10:26, 101:160].mean() > 0.3
    assert r[:, :95].sum() == 0 and r[30:, :].sum() == 0


@GCC
def test_ke_retour_au_meme_endroit_frottement_et_turbulence():
    z, cadre = canal()
    z[10:26, 98:101] = np.nan
    dom = domaine(z, cadre, {"meuse": 270}, 90)
    a = courant.champ(dom, {"meuse": 100.0})
    base = hydro.niveau_b_ke(dom, {"meuse": 100.0}, traversees=6.0)
    r0 = courant.zones_de_retour(dom, a, base)
    for f, t in ((0.7, 1.0), (1.3, 1.0), (1.0, 0.7), (1.0, 1.3)):
        b = hydro.niveau_b_ke(dom, {"meuse": 100.0}, frottement=f, turb=t, depart=base, traversees=3.0)
        assert b["stable"] and b["turb"] == t
        assert courant.meme_endroit(r0, courant.zones_de_retour(dom, a, b))["ok"], (f, t)


# ------------------------------------------------------------------------------------------ grille fine -> 2 m

def test_fine_vers_2m_garde_un_champ_uniforme_et_le_masque():
    fin = np.ones((30, 40)) * 2.0
    eau_fin = np.ones((30, 40), bool)
    eau_fin[:, :6] = False
    # cadre fin (j0, i0, H, W) en mailles de 1,5 m (bloc 3) ; cadre 2 m en bloc 4 ; marges en mailles de 50 cm
    geo = {"fin": {"cadre": (5, 5, 20, 28), "bloc": 3}, "gros": {"cadre": (3, 3, 15, 21), "bloc": 4}}
    eau2 = np.zeros((21, 27), bool)
    eau2[3:18, 3:24] = True
    out = hydro.fine_vers_2m(fin, eau_fin, geo, eau2)
    assert out.shape == eau2.shape
    assert np.allclose(out[eau2], 2.0)
    assert (out[~eau2] == 0).all()


# --------------------------------------------------------------------------------------------- traceur, nappes

@GCC
def test_traceur_part_de_l_affluent():
    dom, deb, b = calcul_confluence(20.0, 60.0)
    c = hydro.traceur(dom, b, "sambre")
    m = dom["dom"]
    assert c[m].min() >= -1e-6 and c[m].max() <= 1 + 1e-6
    assert c[20, 117] > 0.95                  # affluent en amont
    assert c[95, 40] < 0.05                   # bras principal en amont
    aval = c[80:110, 230][m[80:110, 230]]
    assert 0.05 < aval.mean() < 0.6           # mélangé en aval, part proche de 20 / 80
    assert abs((aval * 1).mean() - 0.25) < 0.15


def test_fond_plus_lent_que_mi_hauteur():
    h = np.array([0.3, 1.0, 3.0, 8.0])
    mi = hydro.facteur_profil(h, courant.MANNING, hydro.ZETA_MI)
    fond = hydro.facteur_profil(h, courant.MANNING, hydro.ZETA_FOND)
    assert (fond < mi).all() and (fond > 0.3).all() and (mi > 0.95).all() and (mi < 1.2).all()


def test_nappe_fond_au_ras_du_fond_moitie_de_la_mi_hauteur():
    """17/12/2026, Clément : « mets -50 % au fond ». Même profil logarithmique, nappe Fond prise au ras du fond
    (hauteur fixe Z_FOND_M) : environ la moitié de la mi-hauteur, un peu moins en eau profonde, un peu plus en eau basse."""
    h = np.array([2.0, 3.0, 4.8, 6.5])
    mi = hydro.facteur_profil(h, courant.MANNING, hydro.ZETA_MI)
    fond = hydro.facteur_profil_au_ras(h, courant.MANNING, hydro.Z_FOND_M)
    r = fond / mi
    assert 0.03 <= hydro.Z_FOND_M <= 0.15, hydro.Z_FOND_M
    assert (np.diff(r) < 0).all(), r                      # plus d'eau, fond relativement plus lent
    assert abs(r[2] - 0.5) < 0.03 and (r > 0.42).all() and (r < 0.62).all(), r


def test_nappe_surface_meme_profil_un_peu_plus_vite_que_la_mi_hauteur():
    """17/12/2026, Clément : « rajoute surface aussi ». Même profil logarithmique, pris à la surface (ZETA_SURFACE = 1) :
    environ 10 % plus vite qu'à mi-hauteur."""
    h = np.array([2.0, 3.0, 4.8, 6.5])
    mi = hydro.facteur_profil(h, courant.MANNING, hydro.ZETA_MI)
    su = hydro.facteur_profil(h, courant.MANNING, hydro.ZETA_SURFACE)
    r = su / mi
    assert hydro.ZETA_SURFACE == 1.0 and ((r > 1.05) & (r < 1.2)).all(), r


def test_images_nappe_surface_meme_sens_que_la_mi_hauteur_plus_rapide(tmp_path):
    from PIL import Image
    res = _faux_resultats()
    for s in res["cas"]:
        s["v_surf"] = s["v_mi"] * 1.1
    hydro.ecrire_images(res, str(tmp_path))
    mi = np.asarray(Image.open(tmp_path / "courant_mi.png")).astype(int)
    su = np.asarray(Image.open(tmp_path / "courant_surface.png")).astype(int)
    eau = np.vstack([res["eau"]] * 4)
    assert su.shape == mi.shape and (su[..., :2] == mi[..., :2]).all()
    assert (su[..., 2][eau] >= mi[..., 2][eau]).all() and (su[..., 2][eau] > mi[..., 2][eau]).any() and (su[..., 2][~eau] == 0).all()
    vieux = _faux_resultats()
    hydro.ecrire_images(vieux, str(tmp_path / "vieux"))
    assert not (tmp_path / "vieux" / "courant_surface.png").exists()


def test_vitesse_verticale_l_eau_suit_le_fond_et_turbulence_du_k_epsilon():
    """17/12/2026, Clément : les bouillons, « mêmes mouvements que dans le modèle ». L'eau monte quand le courant
    grimpe une pente du fond, descend quand il plonge ; l'agitation verticale vient de k et epsilon."""
    n = 40
    z = np.zeros((n, n)); z[:, 20:] = np.linspace(0, 2, 20)[None, :]       # le fond monte vers l'est (x croissant)
    eau = np.ones((n, n), bool)
    ux, uz = np.full((n, n), 1.0), np.zeros((n, n))
    k, e = np.full((n, n), 0.015), np.full((n, n), 0.001)
    w, wt, tl = hydro.mouvement_vertical(z, eau, ux, uz, k, e, 2.0)
    assert w[20, 30] > 0.04 and abs(w[20, 5]) < 1e-6, (w[20, 30], w[20, 5])       # 1 m/s sur une pente de 2 m sur 40 m : environ 5 cm/s
    w2, _, _ = hydro.mouvement_vertical(z, eau, -ux, uz, k, e, 2.0)
    assert w2[20, 30] < -0.04                                                      # le courant inverse descend la pente
    assert abs(wt[0, 0] - (2 * 0.015 / 3) ** 0.5) < 1e-9 and abs(tl[0, 0] - 0.3 * 0.015 / 0.001) < 1e-9


def test_deviation_au_fond_vers_l_interieur_d_un_coude():
    """Écoulement tournant (lignes de courant en cercles) : au fond, la direction penche vers le centre du cercle."""
    n = 101
    jj, ii = np.mgrid[0:n, 0:n].astype(float)
    cx = cz = 50.0
    rx, rz = ii - cx, jj - cz
    r = np.hypot(rx, rz)
    eau = (r > 20) & (r < 45)
    ux = np.where(eau, -rz / np.maximum(r, 1e-9), 0.0)   # rotation : tangente au cercle
    uz = np.where(eau, rx / np.maximum(r, 1e-9), 0.0)
    h = np.where(eau, 4.0, 0.0)
    bx, bz, delta = hydro.direction_au_fond(ux, uz, h, eau, PAS)
    k = eau & (r > 28) & (r < 38)
    vers_centre = -(bx * rx + bz * rz) / r
    assert (vers_centre[k] > 0.05).mean() > 0.95
    attendu = np.degrees(np.arctan(hydro.A_ENGELUND * 4.0 / (r[k] * PAS)))
    assert np.abs(np.degrees(delta[k]) - np.minimum(attendu, hydro.DEVIATION_MAX_DEG)).mean() < 5.0
    # ligne droite : aucune déviation
    bx2, bz2, d2 = hydro.direction_au_fond(np.where(eau, 1.0, 0.0), np.zeros_like(ux), h, eau, PAS)
    assert np.abs(np.degrees(d2[k])).max() < 1.0


def test_decollement_au_fond_derriere_une_cassure_raide_seulement():
    z, cadre = canal()
    z[20:40, 100:] = NIVEAU - 8.0            # marche descendante de 3 m dans le sens du courant (vers l'est)
    eau = np.isfinite(z)
    ux = np.where(eau, 1.0, 0.0)
    uz = np.zeros_like(ux)
    d = hydro.decollement_au_fond(np.where(eau, z, np.nan), eau, ux, uz, PAS)
    assert d[25:35, 100:104].all()                       # juste derrière la cassure
    assert not d[25:35, 112:].any()                      # 6 x 3 m = 18 m, soit 9 pixels au plus
    assert not d[:, :98].any()
    z2 = z.copy()
    z2[20:40, 100:160] = NIVEAU - 5.0 - 3.0 * np.clip((np.arange(100, 160) - 100) / 60.0, 0, 1)[None, :]  # pente douce
    d2 = hydro.decollement_au_fond(np.where(eau, z2, np.nan), eau, ux, uz, PAS)
    assert not d2.any()


# ------------------------------------------------------------------------------ zones de Best, cisaillement

@GCC
def test_zones_de_best_sur_une_confluence_a_angle_droit():
    dom, deb, b = calcul_confluence(40.0, 40.0)        # affluent fort : rapport de quantité de mouvement 2
    z = hydro.analyser(dom, deb, b, "sambre")
    zones = z["zones"]
    assert zones["stagnation"][76:86, 104:114].any()            # coin amont de la jonction
    assert zones["decollement"][80:92, 125:170].sum() >= hydro.ZONE_MIN   # berge nord, en aval du coin aval
    assert not zones["decollement"][95:, :].any()
    assert zones["cisaillement"].any() and zones["vitesse_max"].any()
    # (essai corrigé le 17/12 : il attendait la vitesse maximale sur la berge opposée ; chez Best, elle longe le
    # décollement, là où l'écoulement est resserré, ce que montre le calcul)
    vm = zones["vitesse_max"]
    assert vm[:, 110:].sum() > 0.8 * vm.sum() and not (vm & zones["decollement"]).any()
    assert (ndimage.binary_dilation(zones["decollement"], iterations=4) & vm).any()
    assert zones["deviation"].any() and zones["recuperation"].any()
    assert z["retour"][80:92, 125:170].any()


@GCC
def test_cisaillement_cote_lent_sur_l_affluent_lent():
    dom, deb, b = calcul_confluence(5.0, 100.0)          # affluent lent, bras principal qui tire
    z = hydro.analyser(dom, deb, b, "sambre")
    force, lent = z["cisaillement_force"], z["cisaillement_lent"]
    assert force.any()
    c = z["traceur"]
    assert c[lent & (force > 0)].mean() > c[~lent & (force > 0)].mean()   # le côté lent est celui de l'affluent


@GCC
def test_rien_de_trouve_dans_un_canal_droit():
    z, cadre = canal()
    dom = domaine(z, cadre, {"meuse": 270}, 90)
    b = hydro.niveau_b_ke(dom, {"meuse": 100.0}, traversees=4.0)
    r = hydro.analyser(dom, {"meuse": 100.0}, b, None)
    assert not r["retour"].any()
    assert not any(r["zones"][k].any() for k in ("stagnation", "decollement", "cisaillement"))


# ------------------------------------------------------------------------------------------------ sorties

def _faux_resultats(H2=20, W2=30):
    eau = np.zeros((H2, W2), bool)
    eau[4:16, :] = True
    cas = []
    for k, s in enumerate(courant.SITUATIONS):
        v = np.where(eau, 0.2 * (k + 1), 0.0)
        z = {cle: np.zeros_like(eau) for _, cle, _ in hydro.ZONES}
        z["cisaillement"][9:11, 10:20] = True
        z["stagnation"][4:6, 0:3] = True
        cas.append({"id": s, "eau": eau, "ux": np.where(eau, 1.0, 0.0), "uz": np.zeros_like(v),
                    "fx": np.where(eau, 0.95, 0.0), "fz": np.where(eau, 0.3, 0.0),
                    "v_mi": v * 1.05, "v_fond": v * 0.8, "classe": np.where(eau, 2, 0).astype(np.uint8),
                    "type": np.zeros(eau.shape, np.uint8), "zones": z,
                    "cisaillement_force": np.where(z["cisaillement"], 0.5, 0.0), "cisaillement_lent": z["cisaillement"] & (np.arange(H2)[:, None] == 9)})
    return {"cas": cas, "eau": eau}


def test_images_au_format_du_contrat_v2(tmp_path):
    from PIL import Image
    res = _faux_resultats()
    hydro.ecrire_images(res, str(tmp_path))
    for nom in ("courant_mi.png", "courant_fond.png", "courant.png", "courant_zones.png", "cisaillement.png"):
        im = Image.open(tmp_path / nom)
        assert im.mode == "RGB" and im.size == (30, 80), nom
    mi = np.asarray(Image.open(tmp_path / "courant_mi.png"))
    fond = np.asarray(Image.open(tmp_path / "courant_fond.png"))
    assert (np.asarray(Image.open(tmp_path / "courant.png")) == mi).all()
    eau = np.vstack([res["eau"]] * 4)
    assert (mi[..., 2][~eau] == 0).all() and (mi[..., 2][eau] >= 1).all()
    assert (fond[..., 2][eau] < mi[..., 2][eau]).all()          # une seule échelle : le fond paraît plus lent
    z = np.asarray(Image.open(tmp_path / "courant_zones.png"))
    assert set(np.unique(z[..., 2])) <= {0, 40, 80, 120, 160, 200, 240}
    assert set(np.unique(z[..., 2])) >= {40, 200}
    assert set(np.unique(z[..., 0])) <= {0, 85, 170, 255} and set(np.unique(z[..., 1])) <= {0, 128, 255}
    c = np.asarray(Image.open(tmp_path / "cisaillement.png"))
    assert (c[..., 2] == 0).all() and c[..., 0].max() > 0 and set(np.unique(c[..., 1])) <= {0, 255}
    assert (c[..., 1][c[..., 0] == 0] == 0).all()


def test_json_v2_complet_et_sans_chiffre():
    res = _faux_resultats()
    d = hydro.bloc_json_v2(res, {"retenu": True}, {"situations": []}, {"valeur_m_dng": 78.71, "note": {"fr": "x", "en": "x"}}, [])
    assert d["nappes"] == ["mi", "fond"]
    for cle in ("turbulence", "zones_best", "cisaillement", "contre_courants", "source_scientifique", "methode"):
        assert cle in d
    assert [z["id"] for z in d["zones_best"]] == [1, 2, 3, 4, 5, 6]
    for z in d["zones_best"]:
        assert set(z["trouvee"]) == set(courant.SITUATIONS) and set(z["nom"]) == {"fr", "en"}
        for lg in ("fr", "en"):
            assert not any(ch.isdigit() for ch in z["explique"][lg])
    assert z["trouvee"]["etiage"] is False                    # récupération absente des faux résultats
    assert d["zones_best"][0]["trouvee"]["etiage"] is True
    for cle in ("cisaillement", "contre_courants"):
        for lg in ("fr", "en"):
            assert not any(ch.isdigit() for ch in d[cle]["note"][lg])
    assert isinstance(d["contre_courants"]["trouves"], bool)


# ------------------------------------------------------------------------------------- critères sur la confluence

TRAVAIL = os.environ.get("TRAVAIL_HYDRO", "/home/claude/travail/hydro/calcul")


@pytest.mark.skipif(not os.path.exists(os.path.join(TRAVAIL, "criteres.json")), reason="calcul non fait")
def test_criteres_sur_la_confluence():
    c = json.load(open(os.path.join(TRAVAIL, "criteres.json"), encoding="utf-8"))
    for s in c["situations"]:
        assert s["stable"], s["id"]
        assert abs(s["debit_sortant"] / s["debit_entrant"] - 1) < 0.02, s
        assert abs(s["sortant_cadre"] / s["entrant_cadre"] - 1) < 0.02, s
        for cle in ("frottement_moins_30", "frottement_plus_30", "turbulence_moins_30", "turbulence_plus_30"):
            assert s[cle]["stable"] and s[cle]["ok"], (s["id"], cle, s[cle])
    assert c["retenu"] == all(s["ok"] for s in c["situations"])
