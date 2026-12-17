"""Essais de donnees.py. Lancer : cd /home/claude/gp/outils/couches && python3 -m pytest -q test_donnees.py
Les essais marqués « reseau » interrogent les services publics (SPW, INASEP)."""
import json, os, subprocess, sys, tempfile
import pytest

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ICI)
import donnees as D  # noqa: E402

META = {"w": 1040, "h": 880, "cellX": 0.5, "cellZ": 0.499950442, "grid": {"x0": 185401.244, "y0": 128159.191}}


def test_maille_formule_du_contrat():
    # x = x0 + (i + 0,5) cellX ; y = y0 - (j + 0,5) cellZ
    i, j = D.maille(META, 185401.244 + 10.5 * 0.5, 128159.191 - 20.5 * 0.499950442)
    assert abs(i - 10) < 1e-9 and abs(j - 20) < 1e-9


def test_verdict_jamais_oui_par_deduction():
    assert D.verdict("Licence CC-BY 4.0 : L'utilisateur peut publier les données") == "oui"
    assert D.verdict("CPU Type A SPW : L'Utilisateur ne peut pas redistribuer la donnée à un tiers.") == "incertain"
    assert D.verdict("CGU SPW : L'Utilisateur ne peut pas redistribuer les données à un tiers ni publier les données sur Internet via un service web.") == "non"
    assert D.verdict("") == "incertain"
    assert D.verdict(None) == "incertain"


def test_cadre_lambert_confluence():
    c = D.cadre_lambert(4.8710, 50.4612, 260, 220)
    # centre de la grille du socle : x0 + w/2·cellX, y0 - h/2·cellZ (à 1,5 m près, arrondi aux mailles entières)
    assert abs((c[0] + c[2]) / 2 - (185401.244 + 520 * 0.5)) < 1.5
    assert abs((c[1] + c[3]) / 2 - (128159.191 - 440 * 0.499950442)) < 1.5
    assert abs(c[2] - c[0] - 520) < 1e-6 and abs(c[3] - c[1] - 440) < 1e-6


TEMOINS = [
    ((4.867331, 50.459224, 4.874669, 50.463176), {"deversoirs": 0, "exutoires": 0, "bassins": 0}),
    ((4.82867, 50.43425, 4.91333, 50.48815), {"deversoirs": 21, "exutoires": 10}),
    ((4.78633, 50.4073, 4.95567, 50.5151), {"bassins": 1}),
]


@pytest.mark.parametrize("env,attendu", TEMOINS)
def test_comptages_temoins(env, attendu):
    for cle, n in attendu.items():
        assert D.compter_wgs84(cle, env) == n, cle


def test_bout_en_bout_confluence():
    with tempfile.TemporaryDirectory() as t:
        r = subprocess.run([sys.executable, "-I", os.path.join(ICI, "donnees.py"), "4.8710", "50.4612", "260", "220", t,
                            "--meta", "/home/claude/socle/cache/meta.json"], capture_output=True, text=True, timeout=600)
        assert r.returncode == 0, r.stderr
        a = json.load(open(os.path.join(t, "arrivees.json")))
        for k in ("egouts", "bassins"):
            for champ in ("existe", "publiable", "licence", "source", "date", "points"):
                assert champ in a[k]
            assert a[k]["points"] == []
            assert a[k]["publiable"] in ("oui", "non", "incertain")
        s = json.load(open(os.path.join(t, "sources.json")))
        for theme in ("egouts", "bassins", "zones_inondables", "ponts", "rivieres"):
            th = s["themes"][theme]
            for champ in ("service", "fiche", "date_lecture", "n_cadre", "n_marge", "licence", "publiable"):
                assert champ in th, (theme, champ)
        p = json.load(open(os.path.join(t, "ponts.geojson")))
        assert p["type"] == "FeatureCollection" and len(p["features"]) > 0
        f = p["features"][0]["properties"]
        for champ in ("x", "y", "lon", "lat", "i", "j", "dans_cadre"):
            assert champ in f
        riv = json.load(open(os.path.join(t, "rivieres.geojson")))
        noms = {x["properties"].get("NOMA") for x in riv["features"]}
        assert {"SAMBRE", "MEUSE"} <= noms
