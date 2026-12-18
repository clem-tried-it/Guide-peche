"""Essais de situations.py (pytest). Lancer : python3 -m pytest -q outils/couches/essais_situations.py"""
import json
import os
import subprocess
import sys

import pytest

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ICI)
HISTORIQUE = os.path.join(ICI, "..", "..", "data", "historique.csv")

# Repérage du 16/12/2026 (instruction, section 3) : centiles 10 / 50 / 90 / 99 en m³/s.
REPERAGE = {"sambre": (6.8, 15.3, 62.1, 146.7), "meuse": (24.9, 101.5, 405.5, 768.4)}


@pytest.fixture(scope="module")
def tab():
    import situations
    return situations.situations(HISTORIQUE)


def test_quatre_situations_dans_l_ordre(tab):
    import situations
    assert situations.SITUATIONS == ("etiage", "normal", "crue", "grosse_crue")
    assert [s["id"] for s in tab["situations"]] == list(situations.SITUATIONS)


def test_centiles_retombent_sur_le_reperage(tab):
    for riviere, attendu in REPERAGE.items():
        c = tab["rivieres"][riviere]["centiles"]
        for cle, val in zip(("10", "50", "90", "99"), attendu):
            assert abs(c[cle] - val) <= 0.06, (riviere, cle, c[cle], val)


def test_un_centile_est_un_jour_mesure(tab):
    import situations
    for riviere in ("sambre", "meuse"):
        mesures = set(v for _, v in situations.lire_debits(HISTORIQUE)[riviere])
        for v in tab["rivieres"][riviere]["centiles"].values():
            assert v in mesures


def test_stations_dites(tab):
    assert "Salzinnes" in tab["rivieres"]["sambre"]["station"]["fr"]
    assert "Profondeville" in tab["rivieres"]["meuse"]["station"]["fr"]
    assert tab["rivieres"]["sambre"]["jours"] >= 1850 and tab["rivieres"]["meuse"]["jours"] >= 1850


def test_grosse_crue_meuse_700_et_sambre_aussi_rare(tab):
    """18/12/2026, Clément : grosse crue à 700 m³/s pour la Meuse ; pour la Sambre, le débit mesuré dépassé autant de jours."""
    import situations
    m, s = tab["rivieres"]["meuse"], tab["rivieres"]["sambre"]
    assert m["grosse_crue_m3s"] == 700.0
    assert s["grosse_crue_m3s"] in set(v for _, v in situations.lire_debits(HISTORIQUE)["sambre"])   # un débit mesuré
    assert abs(s["grosse_crue_m3s"] - 131.14) <= 0.06
    assert m["jours_grosse_crue"] == s["jours_grosse_crue"] == 29
    g = tab["situations"][3]
    assert g["meuse"]["seuil"] == "≥ 700 m³/s" and g["sambre"]["seuil"] == "≥ 131,1 m³/s" and g["sambre"]["seuil_en"] == "≥ 131.1 m³/s"


def test_grosse_crue_calculee_a_1000_et_sambre_par_regle_de_trois(tab):
    """18/12/2026, Clément : la grosse crue est calculée à 1 000 m³/s pour la Meuse ; la Sambre par règle de trois."""
    g = tab["situations"][3]
    assert g["meuse"]["debit_m3s"] == 1000.0
    assert abs(g["sambre"]["debit_m3s"] - round(tab["rivieres"]["sambre"]["grosse_crue_m3s"] * 1000 / 700, 2)) < 1e-9
    assert abs(g["sambre"]["debit_m3s"] - 187.34) < 0.01
    c = tab["situations"][2]
    assert c["meuse"]["debit_m3s"] == 522.68 and c["sambre"]["debit_m3s"] == 80.58      # crue : débits d'avant, gardés par Clément


def test_classer_un_debit(tab):
    import situations
    c = situations.seuils(tab, "sambre")
    assert situations.classer(c["10"], c) == "etiage"          # seuil compris
    assert situations.classer(c["10"] + 0.01, c) == "normal"
    assert situations.classer(c["90"] - 0.01, c) == "normal"
    assert situations.classer(c["90"], c) == "crue"
    assert situations.classer(c["grosse"] - 0.01, c) == "crue"
    assert situations.classer(c["grosse"], c) == "grosse_crue"
    assert situations.classer(699.99, situations.seuils(tab, "meuse")) == "crue"
    assert situations.classer(700.0, situations.seuils(tab, "meuse")) == "grosse_crue"


def test_debit_representatif_dans_sa_classe_et_croissant(tab):
    import situations
    for riviere in ("sambre", "meuse"):
        c = situations.seuils(tab, riviere)
        q = [s[riviere]["debit_m3s"] for s in tab["situations"]]
        assert q == sorted(q) and len(set(q)) == 4
        for s in tab["situations"]:
            assert situations.classer(s[riviere]["debit_m3s"], c) == s["id"]


def test_textes_deux_langues_et_seuil_mesure(tab):
    for s in tab["situations"]:
        assert s["regle"]["fr"] and s["regle"]["en"]
        assert not any(ch.isdigit() for ch in s["regle"]["fr"] + s["regle"]["en"])
        for riviere in ("sambre", "meuse"):
            r = s[riviere]
            assert "m³/s" in r["seuil"] and "m³/s" in r["seuil_en"]
            assert "." not in r["seuil"] and "," not in r["seuil_en"]   # virgule en français, point en anglais
    e = tab["situations"][0]["sambre"]
    assert e["seuil"].startswith("≤") and "6,8" in e["seuil"] or "6,9" in e["seuil"]


def test_debits_par_riviere_en_entree(tab):
    """Cas mixte : un débit par rivière, chacun classé seul."""
    import situations
    r = situations.classer_debits(tab, sambre=200.0, meuse=30.0)
    assert r == {"sambre": "grosse_crue", "meuse": "normal"}


def test_ligne_de_commande(tmp_path):
    sortie = tmp_path / "s.json"
    r = subprocess.run([sys.executable, "-I", os.path.join(ICI, "situations.py"), HISTORIQUE, "--json", str(sortie),
                        "--sambre", "5", "--meuse", "900"], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    d = json.loads(sortie.read_text(encoding="utf-8"))
    assert [s["id"] for s in d["situations"]] == ["etiage", "normal", "crue", "grosse_crue"]
    assert d["demande"] == {"sambre": "etiage", "meuse": "grosse_crue"}


def test_niveau_par_situation_sur_donnees_d_essai(tab):
    """Hauteurs journalières (date -> m) croisées avec les classes : médiane par situation."""
    import situations
    debits = situations.lire_debits(HISTORIQUE)
    hauteurs = {d: 78.5 + (0.3 if q >= tab["rivieres"]["meuse"]["grosse_crue_m3s"] else 0.0) for d, q in debits["meuse"]}
    n = situations.niveau_par_situation(HISTORIQUE, hauteurs)
    assert abs(n["grosse_crue"]["mediane_m"] - 78.8) < 1e-6 and abs(n["normal"]["mediane_m"] - 78.5) < 1e-6
    assert n["grosse_crue"]["jours"] == 29
