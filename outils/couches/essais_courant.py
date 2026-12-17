"""Essais de courant.py (pytest). Lancer : python3 -m pytest -q outils/couches/essais_courant.py
Les essais sur le vrai relevé demandent BATHY=/dossier/du/GeoTIFF ; ceux du niveau B demandent gcc.
Les essais des critères du niveau B sur la confluence lisent TRAVAIL_COURANT (dossier de travail de courant.py)."""
import json
import os
import sys

import numpy as np
import pytest

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ICI)
import courant  # noqa: E402

PAS = 2.0
NIVEAU = 10.0


def canal(nj=60, ni=200, largeur=30, fond=5.0):
    """Canal droit d'ouest en est : altitude du fond à 2 m (NaN = hors de l'eau), cadre au milieu."""
    z = np.full((nj, ni), np.nan)
    j0 = (nj - largeur) // 2
    z[j0:j0 + largeur, :] = NIVEAU - fond
    cadre = (10, 70, 40, 60)  # j0, i0, H2, W2
    return z, cadre


def resoudre(z, cadre, entrees, sortie, prolongement=100.0, **k):
    dom = courant.construire_domaine(z, cadre, PAS, PAS, prolongement, NIVEAU)
    courant.affecter_bouts(dom, entrees, sortie)
    courant.niveau_a(dom)
    return dom


def test_canal_droit_conserve_le_debit_et_va_vers_l_aval():
    z, cadre = canal()
    dom = resoudre(z, cadre, {"meuse": 270}, 90)
    ch = courant.champ(dom, {"meuse": 100.0})
    c = courant.controle(dom, ch)
    assert abs(c["debit_entrant"] - 100.0) < 1e-6 * 100 and abs(c["debit_sortant"] - 100.0) < 1e-6 * 100
    assert abs(c["entrant_cadre"] - 100.0) < 1e-6 * 100 and abs(c["sortant_cadre"] - 100.0) < 1e-6 * 100
    j0, i0, H2, W2 = dom["cadre"]
    eau = dom["dom"][j0:j0 + H2, i0:i0 + W2]
    ux = ch["ux"][j0:j0 + H2, i0:i0 + W2][eau]
    uz = ch["uz"][j0:j0 + H2, i0:i0 + W2][eau]
    assert (ux > 0).all() and np.abs(uz).max() < 1e-6 * ux.max()
    # débit à travers une section quelconque du cadre
    col = i0 + 20
    assert abs(ch["qx"][:, col].sum() - 100.0) < 1e-6 * 100


def test_plus_d_eau_moins_de_frein():
    z, cadre = canal(largeur=40)
    j0 = 10
    z[j0:j0 + 20, :] = NIVEAU - 6.0   # moitié nord profonde
    z[j0 + 20:j0 + 40, :] = NIVEAU - 2.0  # moitié sud peu profonde
    dom = resoudre(z, cadre, {"meuse": 270}, 90)
    ch = courant.champ(dom, {"meuse": 50.0})
    v = np.hypot(ch["ux"], ch["uz"])
    profond, maigre = v[j0 + 10, 100], v[j0 + 30, 100]
    assert profond > maigre
    assert abs(profond / maigre - (6.0 / 2.0) ** (2 / 3)) < 0.25  # loi en h puissance deux tiers, loin des bords


def test_le_bord_ralentit():
    z, cadre = canal(largeur=30)
    dom = resoudre(z, cadre, {"meuse": 270}, 90)
    ch = courant.champ(dom, {"meuse": 50.0})
    v = np.hypot(ch["ux"], ch["uz"])
    assert v[15, 100] < 0.6 * v[30, 100]      # maille contre la berge contre milieu du canal
    assert v[18, 100] < v[30, 100]


def confluence():
    """Un bras principal d'ouest en est et un affluent qui arrive du nord."""
    z = np.full((120, 220), np.nan)
    z[70:100, :] = NIVEAU - 5.0
    z[0:70, 100:112] = NIVEAU - 3.0
    return z, (40, 60, 70, 100)


def test_deux_entrees_une_sortie():
    z, cadre = confluence()
    dom = resoudre(z, cadre, {"meuse": 270, "sambre": 0}, 90, prolongement=60.0)
    assert sorted(b["role"] for b in dom["bouts"]) == ["entree", "entree", "sortie"]
    ch = courant.champ(dom, {"meuse": 100.0, "sambre": 20.0})
    c = courant.controle(dom, ch)
    assert abs(c["debit_entrant"] - 120.0) < 1e-4 and abs(c["debit_sortant"] - 120.0) < 1e-4
    assert abs(ch["qz"][30, 100:112].sum() - 20.0) < 1e-4      # l'affluent descend vers le sud
    assert abs(ch["qx"][70:100, 70].sum() - 100.0) < 1e-4      # amont de la confluence
    assert abs(ch["qx"][70:100, 150].sum() - 120.0) < 1e-4     # aval : la somme


def test_bout_sans_role_refuse():
    z, cadre = confluence()
    dom = courant.construire_domaine(z, cadre, PAS, PAS, 60.0, NIVEAU)
    with pytest.raises(SystemExit) as e:
        courant.affecter_bouts(dom, {"meuse": 270}, 90)   # le bras nord n'a pas de rôle
    assert "cap" in str(e.value)


def test_bras_ferme_avant_le_prolongement_reste_ferme():
    z, cadre = confluence()
    z[0:20, :] = np.nan   # l'affluent s'arrête : cul-de-sac, pas un bout ouvert
    dom = resoudre(z, cadre, {"meuse": 270}, 90, prolongement=100.0)
    assert len(dom["bouts"]) == 2
    ch = courant.champ(dom, {"meuse": 100.0})
    v = np.hypot(ch["ux"], ch["uz"])
    assert v[30, 105] < 0.01 * v[85, 80]      # eau immobile dans le cul-de-sac


def test_abri_derriere_une_pile():
    z, cadre = canal(largeur=40)
    z[28:31, 98:101] = np.nan          # pile de 6 m : trou entouré d'eau
    dom = resoudre(z, cadre, {"meuse": 270}, 90)
    ch = courant.champ(dom, {"meuse": 100.0})
    ab = courant.abris(dom, ch)
    assert ab["obstacle"][29, 103] and ab["obstacle"][29, 108]     # en aval de la pile
    assert not ab["obstacle"][29, 95] and not ab["obstacle"][29, 90]  # en amont
    assert not ab["obstacle"][15, 103] and not ab["obstacle"][29, 130]  # loin sur le côté, loin en aval
    assert not ab["obstacle"][10:50, 60:140][:, [0, -1]].any()


def test_pas_d_abri_le_long_d_une_berge_droite_ou_en_biais():
    z = np.full((140, 220), np.nan)
    for i in range(220):                # canal en biais (marches d'escalier)
        j = 20 + int(round(i * 0.35))
        z[j:j + 30, i] = NIVEAU - 5.0
    dom = resoudre(z, (20, 60, 100, 100), {"meuse": 250}, 70, prolongement=80.0)
    ch = courant.champ(dom, {"meuse": 100.0})
    ab = courant.abris(dom, ch)
    j0, i0, H2, W2 = dom["cadre"]
    eau = dom["dom"][j0:j0 + H2, i0:i0 + W2]
    part = ab["obstacle"][j0:j0 + H2, i0:i0 + W2][eau].mean()
    assert part < 0.01, part


def test_pas_de_faux_relief_sur_un_talus_en_biais():
    """Un talus de berge régulier, canal en biais : ce n'est pas un relief, donc pas d'abri."""
    z = np.full((140, 220), np.nan)
    for i in range(220):
        j = 20 + int(round(i * 0.35))
        for k in range(30):
            t = (j + k) - (20 + i * 0.35)                           # distance à la berge idéale, en mailles
            z[j + k, i] = NIVEAU - min(max(1.0 + min(t, 29 - t), 0.5), 5.0)   # talus régulier, fond plat à 5 m
    dom = resoudre(z, (20, 60, 100, 100), {"meuse": 250}, 70, prolongement=80.0)
    ch = courant.champ(dom, {"meuse": 100.0})
    ab = courant.abris(dom, ch)
    j0, i0, H2, W2 = dom["cadre"]
    eau = dom["dom"][j0:j0 + H2, i0:i0 + W2]
    part = ab["relief"][j0:j0 + H2, i0:i0 + W2][eau].mean()
    assert part < 0.01, part


def test_classes_parlantes_dans_un_canal_a_talus():
    """Le milieu tire, le bord est calme : les trois classes existent et aucune ne prend presque tout."""
    z = np.full((60, 200), np.nan)
    for k in range(40):
        z[10 + k, :] = NIVEAU - min(1.0 + 0.5 * min(k, 39 - k), 5.0)
    dom = resoudre(z, (10, 70, 40, 60), {"meuse": 270}, 90)
    r = courant.calculer(dom, [("normal", {"meuse": 100.0})])["cas"][0]
    eau = r["classe"] > 0
    parts = [(r["classe"][eau] == k).mean() for k in (1, 2, 3)]
    assert min(parts) > 0.08 and max(parts) < 0.70, parts
    assert r["classe"][20, 30] == 3 and r["classe"][0, 30] == 1


def test_abri_derriere_un_epi_de_berge():
    z, cadre = canal(largeur=40)
    z[10:22, 98:101] = np.nan          # épi de 24 m qui part de la berge nord
    dom = resoudre(z, cadre, {"meuse": 270}, 90)
    ch = courant.champ(dom, {"meuse": 100.0})
    ab = courant.abris(dom, ch)
    assert ab["obstacle"][14, 104] and not ab["obstacle"][14, 94] and not ab["obstacle"][40, 104]


def test_abri_derriere_un_relief_du_fond():
    z, cadre = canal(largeur=40)
    z[26:34, 96:100] = NIVEAU - 3.5    # bosse de 1,5 m sur un fond à 5 m
    dom = resoudre(z, cadre, {"meuse": 270}, 90)
    ch = courant.champ(dom, {"meuse": 100.0})
    ab = courant.abris(dom, ch)
    assert ab["relief"][30, 101] and ab["relief"][30, 104]
    assert not ab["relief"][30, 93] and not ab["relief"][30, 120] and not ab["relief"][14, 102]


def test_classes_et_intensite():
    z, cadre = canal(largeur=40)
    z[28:31, 98:101] = np.nan
    dom = resoudre(z, cadre, {"meuse": 270}, 90)
    cas = [("etiage", {"meuse": 10.0}), ("normal", {"meuse": 50.0}), ("crue", {"meuse": 200.0}),
           ("grosse_crue", {"meuse": 400.0})]
    res = courant.calculer(dom, cas)
    j0, i0, H2, W2 = dom["cadre"]
    eau = dom["dom"][j0:j0 + H2, i0:i0 + W2]
    for r in res["cas"]:
        cl = r["classe"][eau]
        assert set(np.unique(cl)) <= {1, 2, 3} and (cl == 3).any() and (cl == 1).any()
        assert (r["classe"][~eau] == 0).all()
        assert r["type"][29 - j0, 104 - i0] == 2 and r["classe"][29 - j0, 104 - i0] == 1   # abri de la pile : calme
    b = [r["intensite"][eau].mean() for r in res["cas"]]
    assert b == sorted(b) and b[0] < 0.5 * b[-1]       # échelle commune : la grosse crue est plus forte
    assert all((r["intensite"][eau] > 0).all() and r["intensite"].max() <= 1.0 for r in res["cas"])


def test_images_au_format_du_contrat(tmp_path):
    from PIL import Image
    z, cadre = canal(largeur=40)
    z[28:31, 98:101] = np.nan
    dom = resoudre(z, cadre, {"meuse": 270}, 90)
    cas = [(s, {"meuse": q}) for s, q in zip(courant.SITUATIONS, (10.0, 50.0, 200.0, 400.0))]
    res = courant.calculer(dom, cas)
    courant.ecrire_images(res, dom, str(tmp_path))
    j0, i0, H2, W2 = dom["cadre"]
    a = Image.open(tmp_path / "courant.png")
    b = Image.open(tmp_path / "courant_zones.png")
    assert a.mode == "RGB" and b.mode == "RGB" and a.size == (W2, 4 * H2) and b.size == (W2, 4 * H2)
    a, b = np.asarray(a), np.asarray(b)
    eau = np.tile(dom["dom"][j0:j0 + H2, i0:i0 + W2], (4, 1))
    assert (a[..., 2][~eau] == 0).all() and (a[..., 2][eau] >= 1).all()
    assert (a[..., 0][~eau] == 128).all() and (a[..., 1][~eau] == 128).all()
    assert (a[..., 0][eau].astype(int) - 128).mean() > 100          # vers l'est : ux proche de 1
    assert abs((a[..., 1][eau].astype(int) - 128).mean()) < 3
    assert set(np.unique(b[..., 0])) <= {0, 85, 170, 255} and (b[..., 0][~eau] == 0).all() and (b[..., 0][eau] > 0).all()
    assert set(np.unique(b[..., 1])) <= {0, 128, 255} and (b[..., 2] == 0).all()
    assert a[H2 * 3:, :, 2].astype(int).sum() > a[:H2, :, 2].astype(int).sum()   # panneaux dans l'ordre des situations


def test_arrivee_ponctuelle_s_ajoute_au_debit():
    z, cadre = canal()
    dom = courant.construire_domaine(z, cadre, PAS, PAS, 100.0, NIVEAU)
    courant.affecter_bouts(dom, {"meuse": 270}, 90)
    courant.niveau_a(dom, arrivees=[{"nom": "egout", "i": 100.0 * 4 - 70 * 4, "j": 30 * 4 - 10 * 4}])
    ch = courant.champ(dom, {"meuse": 100.0, "egout": 5.0})
    c = courant.controle(dom, ch)
    assert abs(c["debit_sortant"] - 105.0) < 1e-4 and abs(c["debit_entrant"] - 105.0) < 1e-4
    assert abs(ch["qx"][:, 150].sum() - 105.0) < 1e-4 and abs(ch["qx"][:, 80].sum() - 100.0) < 1e-4


def test_json_au_format_du_contrat_et_sans_chiffre():
    d = courant.bloc_json("A", [], {"valeur_m_dng": 78.71, "note": {"fr": "x", "en": "y"}}, [])
    for cle in ("niveau", "situations", "methode", "pour_aller_plus_loin", "niveau_eau", "controle"):
        assert cle in d
    for niveau in ("A", "B"):
        d = courant.bloc_json(niveau, [], {"valeur_m_dng": 78.71, "note": {"fr": "x", "en": "y"}}, [])
        for cle in ("methode", "pour_aller_plus_loin", "mot", "classes"):
            for langue in ("fr", "en"):
                t = json.dumps(d[cle][langue], ensure_ascii=False) if not isinstance(d[cle][langue], str) else d[cle][langue]
                assert t and not any(ch.isdigit() for ch in t), (cle, langue, t)
        assert "\n" not in d["methode"]["fr"] and "\n" not in d["methode"]["en"]
        assert "tendance" in d["mot"]["fr"].lower() and "trend" in d["mot"]["en"].lower()
        for mot in ("calage", "niveau", "frottement"):
            assert mot in d["pour_aller_plus_loin"]["fr"].lower()


# ----------------------------------------------------------------------------------------------- niveau B (calcul 2D)

def _b(z, cadre, entrees, sortie, debits, frottement=1.0, traversees=6.0, **k):
    """Le domaine d'essai est court : il faut plusieurs traversées pour que le remous derrière l'épi s'installe."""
    dom = resoudre(z, cadre, entrees, sortie, **k)
    ch = courant.champ(dom, debits)
    return dom, ch, courant.niveau_b(dom, debits, frottement=frottement, traversees=traversees)


@pytest.mark.skipif(not courant.gcc_present(), reason="gcc absent")
def test_b_conserve_le_debit_et_reste_stable():
    z, cadre = canal(largeur=40)
    z[10:26, 98:101] = np.nan          # épi : de quoi créer un retour
    dom, ch, b = _b(z, cadre, {"meuse": 270}, 90, {"meuse": 100.0})
    assert b["stable"], b["journal"][-3:]
    assert np.isfinite(b["ux"][dom["dom"]]).all() and np.isfinite(b["uz"][dom["dom"]]).all()
    c = courant.controle(dom, b)
    assert abs(c["debit_sortant"] / c["debit_entrant"] - 1.0) < 0.02, c
    assert abs(c["sortant_cadre"] / c["entrant_cadre"] - 1.0) < 0.02, c
    assert abs(c["debit_entrant"] - 100.0) < 0.02 * 100.0
    vmax = np.hypot(b["ux"], b["uz"])[dom["dom"]].max()
    assert vmax < 6.0 * np.hypot(ch["ux"], ch["uz"])[dom["dom"]].max()


@pytest.mark.skipif(not courant.gcc_present(), reason="gcc absent")
def test_b_montre_un_retour_derriere_un_epi_et_pas_en_canal_droit():
    z, cadre = canal(largeur=40)
    dom, ch, b = _b(z, cadre, {"meuse": 270}, 90, {"meuse": 100.0})
    assert courant.zones_de_retour(dom, ch, b).sum() == 0
    z[10:26, 98:101] = np.nan
    dom, ch, b = _b(z, cadre, {"meuse": 270}, 90, {"meuse": 100.0})
    r = courant.zones_de_retour(dom, ch, b)
    assert r[10:26, 101:160].mean() > 0.3       # dans l'abri de l'épi, entre la berge et la ligne de sa pointe
    assert r[:, :95].sum() == 0 and r[30:, :].sum() == 0    # rien en amont, rien du côté où passe le courant


@pytest.mark.skipif(not courant.gcc_present(), reason="gcc absent")
def test_b_meme_forme_quel_que_soit_le_debit():
    """Fond fixe, niveau fixe, frottement en carré de la vitesse : doubler le débit double les vitesses."""
    z, cadre = canal(largeur=40)
    z[10:26, 98:101] = np.nan
    dom, ch, b1 = _b(z, cadre, {"meuse": 270}, 90, {"meuse": 50.0}, traversees=2.0)
    dom, ch, b2 = _b(z, cadre, {"meuse": 270}, 90, {"meuse": 100.0}, traversees=2.0)
    m = dom["dom"]
    assert np.abs(b2["ux"][m] - 2 * b1["ux"][m]).max() < 0.02 * np.abs(b2["ux"][m]).max()


@pytest.mark.skipif(not courant.gcc_present(), reason="gcc absent")
def test_b_retour_au_meme_endroit_quand_le_frottement_change():
    """Le critère de sensibilité, sur l'épi d'essai : Manning à -30 % et +30 %, en repartant du calcul de base."""
    z, cadre = canal(largeur=40)
    z[10:26, 98:101] = np.nan
    dom, ch, base = _b(z, cadre, {"meuse": 270}, 90, {"meuse": 100.0})
    r0 = courant.zones_de_retour(dom, ch, base)
    for f in (0.7, 1.3):
        b = courant.niveau_b(dom, {"meuse": 100.0}, frottement=f, depart=base, traversees=4.0)
        assert b["stable"] and abs(b["manning"] - f * courant.MANNING) < 1e-12
        assert courant.meme_endroit(r0, courant.zones_de_retour(dom, ch, b))["ok"]


@pytest.mark.skipif(not courant.gcc_present(), reason="gcc absent")
def test_b_tenter_ecrit_les_criteres_puis_les_relit(tmp_path):
    """Sur l'épi d'essai : les trois critères sont écrits, le niveau B est gardé, les retours sont marqués (type 1)."""
    z, cadre = canal(largeur=40)
    z[10:26, 98:101] = np.nan
    dom = resoudre(z, cadre, {"meuse": 270}, 90)
    cas = [("normal", {"meuse": 100.0})]
    res_a = courant.calculer(dom, cas)
    assert not (res_a["cas"][0]["type"] == 1).any()            # niveau A : aucun contre-courant
    res, plus = courant.tenter_niveau_b(dom, cas, res_a, str(tmp_path), processus=1)
    c = json.loads((tmp_path / "criteres.json").read_text(encoding="utf-8"))
    s = c["situations"][0]
    assert c["retenu"] and s["ok"] and s["stable"] and abs(s["debit_sortant"] / s["debit_entrant"] - 1) < 0.02
    assert s["frottement_moins_30"]["ok"] and s["frottement_plus_30"]["ok"] and s["retour_mailles"] > 50
    assert res["niveau"] == "B" and (res["cas"][0]["type"] == 1).sum() > 50
    t0 = __import__("time").time()
    res2, _ = courant.tenter_niveau_b(dom, cas, res_a, str(tmp_path), processus=1, reprendre=True)
    assert __import__("time").time() - t0 < 2.0 and (res2["cas"][0]["type"] == res["cas"][0]["type"]).all()


def test_un_retour_minuscule_n_est_pas_dessine(monkeypatch):
    """Moins de 10 pixels d'un seul tenant : pas de zone de contre-courant sur la couche (mais le compte brut reste)."""
    z, cadre = canal(largeur=40)
    dom = resoudre(z, cadre, {"meuse": 270}, 90)
    cas = [("normal", {"meuse": 100.0})]
    a = courant.champ(dom, cas[0][1])
    for n, attendu in ((7, 0), (12, 12)):
        faux = np.zeros_like(dom["dom"])
        faux[30, 100:100 + n] = True
        monkeypatch.setattr(courant, "zones_de_retour", lambda d, x, y, f=faux: f)
        r = courant.calculer(dom, cas, champs_b={"normal": a})["cas"][0]
        assert (r["type"] == 1).sum() == attendu and r["retour_brut"] == n


def test_comparer_les_zones_de_retour():
    a = np.zeros((40, 40), bool); a[10:20, 10:20] = True
    b = np.zeros((40, 40), bool); b[11:21, 10:20] = True
    c = np.zeros((40, 40), bool); c[25:35, 25:35] = True
    assert courant.meme_endroit(a, b)["recouvrement"] > 0.8 and courant.meme_endroit(a, b)["ok"]
    assert not courant.meme_endroit(a, c)["ok"]
    assert courant.meme_endroit(np.zeros((4, 4), bool), np.zeros((4, 4), bool))["ok"]


# ------------------------------------------------------------------------------------------- vrai relevé (confluence)

BATHY = os.environ.get("BATHY", "/home/claude/data/bathy")
VRAI = os.path.exists(os.path.join(BATHY, "PRET")) or bool(os.environ.get("BATHY"))
HISTORIQUE = os.path.join(ICI, "..", "..", "data", "historique.csv")


@pytest.fixture(scope="module")
def vrai():
    import situations
    dom = courant.lire_domaine(BATHY, 4.8710, 50.4612, 260, 220, prolongement=600.0, niveau=78.71)
    courant.affecter_bouts(dom, {"sambre": 290, "meuse": 215}, 60)
    courant.niveau_a(dom)
    cas = list(situations.debits_des_situations(situations.situations(HISTORIQUE)).items())
    return dom, cas, courant.calculer(dom, cas)


@pytest.mark.skipif(not VRAI, reason="relevé absent")
def test_confluence_grille_et_bouts(vrai):
    dom, cas, res = vrai
    assert dom["cadre"][2:] == (220, 260)
    assert sorted(b["role"] for b in dom["bouts"]) == ["entree", "entree", "sortie"]
    assert dom["prolongement_atteint_m"] >= 590


@pytest.mark.skipif(not VRAI, reason="relevé absent")
def test_confluence_debit_entrant_egale_sortant(vrai):
    dom, cas, res = vrai
    for (ident, debits), r in zip(cas, res["cas"]):
        c = r["controle"]
        total = sum(debits.values())
        assert abs(c["debit_entrant"] - total) < 0.02 * total, (ident, c)
        assert abs(c["debit_sortant"] / c["debit_entrant"] - 1) < 0.02, (ident, c)
        assert abs(c["sortant_cadre"] / c["entrant_cadre"] - 1) < 0.02, (ident, c)


@pytest.mark.skipif(not VRAI, reason="relevé absent")
def test_confluence_sens_general_vers_l_aval_de_la_meuse(vrai):
    dom, cas, res = vrai
    for r in res["cas"]:
        eau = r["classe"] > 0
        aval = np.zeros_like(eau); aval[:, 180:] = True    # partie est du cadre : la Meuse en aval de la pointe
        m = eau & aval & (r["type"] == 0)
        assert r["ux"][m].mean() > 0.5 and r["uz"][m].mean() < 0   # vers l'est-nord-est
        ouest = np.zeros_like(eau); ouest[:, :60] = True
        sambre = eau & ouest & (np.arange(eau.shape[0])[:, None] < 110) & (r["type"] == 0)
        assert r["ux"][sambre].mean() > 0.5                         # la Sambre coule vers l'est


@pytest.mark.skipif(not VRAI, reason="relevé absent")
def test_confluence_changer_de_situation_change_le_courant(vrai):
    dom, cas, res = vrai
    b = [r["intensite"][r["classe"] > 0].mean() for r in res["cas"]]
    assert b == sorted(b) and len(set(np.round(b, 4))) == 4


TRAVAIL = os.environ.get("TRAVAIL_COURANT", "/home/claude/travail/courant/b")


@pytest.mark.skipif(not os.path.exists(os.path.join(TRAVAIL, "criteres.json")), reason="niveau B non calculé")
def test_criteres_du_niveau_b_sur_la_confluence():
    """Les trois critères écrits : débit conservé à 2 %, calcul stable, zones de retour au même endroit à ± 30 %."""
    c = json.load(open(os.path.join(TRAVAIL, "criteres.json"), encoding="utf-8"))
    for s in c["situations"]:
        assert s["stable"], s["id"]
        assert abs(s["debit_sortant"] / s["debit_entrant"] - 1) < 0.02, s
        assert abs(s["sortant_cadre"] / s["entrant_cadre"] - 1) < 0.02, s
        for cle in ("frottement_moins_30", "frottement_plus_30"):
            assert s[cle]["stable"] and s[cle]["ok"], (s["id"], cle, s[cle])
    assert c["retenu"] == all(s["ok"] for s in c["situations"])
