"""Grille de la carte (Lambert 72), voies, biefs, lacs : ce que partagent tous les scripts."""
import json, os, sys
import numpy as np
sys.dont_write_bytecode = True
ICI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ICI, "outils")); sys.path.insert(0, "/home/claude/travail/biefs/donnees")
CACHE, SITE, VUES = (os.path.join(ICI, d) for d in ("cache", "site", "vues"))
# coin haut gauche de la pyramide : 256 m/px x 1024 px = toute la Wallonie ; en x, aligné sur les mailles du relevé
X0, Y0, T = 46079.243730912975 - 8151, 225572.0, 1024
from spw import js, tout, octets  # noqa
RES = json.load(open("/home/claude/travail/biefs/donnees/sortie/reseau.json", encoding="utf-8"))
import commun; from reseau import VOIES as _V
_A = commun.axes(); AXES = {i: _A[k] for k, (i, _, _) in _V.items() if k in _A}   # vrais axes du SPW, avec leurs abscisses
_o = commun.axes(False)[421]; _p = _o.portion(124159.0, _o.fin); _s = np.r_[0, np.cumsum(np.hypot(*np.diff(_p, axis=0).T))]
_o.p, _o.pk, _o.debut = _p, 124159.0 + _s * (_o.fin - 124159.0) / _s[-1], 124159.0; AXES["ourthe"] = _o   # non navigable, mais relevée sur ses 4 derniers kilomètres
RES["voies"].append(dict(id="ourthe", nom=dict(fr="Ourthe", en="Ourthe"), longueur_km=4.236, couverture=None, biefs=[   # ouvrages de la couche 0 du SPW
    dict(id="ourthe-01", nom=dict(fr="De Streupas aux Grosses-Battes", en="Streupas to Grosses-Battes"), pk0=124159.0, pk1=125873.0, longueur_m=1714, ouvrage_aval=dict(pk=125873.0, ouvrages=[dict(genre="barrage", x=237789.0, y=145539.0)])),
    dict(id="ourthe-02", nom=dict(fr="Des Grosses-Battes à la Meuse", en="Grosses-Battes to the Meuse"), pk0=125873.0, pk1=128395.0, longueur_m=2522)]))
for _v in RES["voies"]:   # corrections de langue sur les noms fabriqués par reseau.py
    for _b in _v["biefs"]:
        for _a, _z in (("De Trou d'Aulne", "Du Trou d'Aulne"), ("à Trou d'Aulne", "au Trou d'Aulne"), ("De la Ourthe", "De l'Ourthe"), ("à la Ourthe", "à l'Ourthe"), ("Leers-nord", "Leers-Nord"), ("Pommeroeul", "Pommerœul")): _b["nom"]["fr"] = _b["nom"]["fr"].replace(_a, _z)
        for _a, _z in (("Leers-nord", "Leers-Nord"), ("Pommeroeul", "Pommerœul")): _b["nom"]["en"] = _b["nom"]["en"].replace(_a, _z)
def pas(p, s):
    p = np.asarray(p, float); d = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; q = np.linspace(0, d[-1], max(2, int(d[-1] / s) + 1))
    return np.c_[np.interp(q, d, p[:, 0]), np.interp(q, d, p[:, 1])]
def barrages():
    return [(f["attributes"]["BARRAGE_NOM"], f["geometry"]["rings"]) for f in tout("MOBILITE/VOIESNAVIGABLES/MapServer/2")]
