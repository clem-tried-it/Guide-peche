"""Situations de débit d'un spot, tirées des débits mesurés (aucune valeur inventée).

Usage : python3 -I situations.py HISTORIQUE.csv [--json SORTIE.json] [--sambre Q] [--meuse Q] [--hauteurs KIWIS.json]

Quatre situations, toujours dans cet ordre : etiage, normal, crue, grosse_crue.
  etiage       débit <= centile 10 des jours mesurés
  normal       entre les deux
  crue         débit >= centile 90
  grosse_crue  Meuse >= 700 m³/s (seuil choisi par Clément le 18/12/2026, au lieu du centile 99 : 768,4 m³/s) ;
               Sambre >= le débit aussi rare, c'est-à-dire mesuré autant de jours (29 jours sur 1 855 depuis 2021 :
               le 29e plus fort, 131,14 m³/s). Contrôle : les 29 jours où la Meuse dépasse 700 m³/s, la Sambre est à
               128,6 m³/s en médiane.
Les centiles sont calculés par rivière sur data/historique.csv (une ligne par jour) :
  Sambre = colonne « Salzinnes » (Salzinnes Ronet, Sambre à Namur), Meuse = colonne « Profondeville » (Meuse en amont
  de Namur). Un centile est toujours un débit réellement mesuré un jour donné (méthode « higher » : première valeur
  mesurée à ce rang ou au-dessus, sans interpolation).
Débit représentatif d'une situation = médiane des jours mesurés de la classe (classes disjointes : la crue s'arrête
où commence la grosse crue), sauf choix de Clément (DEBITS_CHOISIS : grosse crue à 1 000 m³/s pour la Meuse, Sambre par
règle de trois ; crue gardée aux débits d'avant le 18/12/2026). C'est ce débit que courant.py et hydro.py reçoivent.

--sambre / --meuse : classe un débit donné, rivière par rivière (cas mixtes possibles plus tard).
--hauteurs         : fichier KiWIS (getTimeseriesValues, hauteur journalière) pour dire si le niveau d'eau change
                     d'une situation à l'autre. Pour Namur (station 8001, série 354678010) :
    curl -G https://hydrometrie.wallonie.be/services/KiWIS/KiWIS --data-urlencode service=kisters \
      --data-urlencode type=queryServices --data-urlencode datasource=0 --data-urlencode format=json \
      --data-urlencode request=getTimeseriesValues --data-urlencode ts_id=354678010 \
      --data-urlencode from=2021-11-01 --data-urlencode returnfields=Timestamp,Value -o KIWIS.json

Code isolé : ce module ne dépend d'aucun autre outil du dépôt (numpy seulement).
"""
import argparse
import csv
import json
import sys

import numpy as np

SITUATIONS = ("etiage", "normal", "crue", "grosse_crue")
CENTILES = (10, 50, 90, 99)
GROSSE_CRUE = {"riviere": "meuse", "debit_m3s": 700.0}   # Clément, 18/12/2026 ; les autres rivières : le débit aussi rare
# Débit calculé pour une situation, quand Clément le choisit au lieu de la médiane de la classe : la rivière nommée prend
# ce débit, les autres la règle de trois sur la paire de seuils de grosse crue (Clément, 18/12/2026 : grosse crue calculée
# d'abord à 750 m³/s, « ça met vraiment en évidence les tourbillons », puis à 1 000 m³/s pour la Meuse, le soir même ;
# Sambre 131,14 x 1000 / 700 = 187,34 m³/s ; le plus fort débit mesuré depuis nov. 2021 : Meuse 1 111 m³/s, 05/01/2024).
# Crue : Clément garde les débits calculés avant le 18/12/2026 (médiane de l'ancienne classe 90-99 %), Meuse 522,68 et
# Sambre 80,58 m³/s, plutôt que la nouvelle médiane (512,16 et 79,24) ; ils restent dans la classe crue.
DEBITS_CHOISIS = {"grosse_crue": {"riviere": "meuse", "debit_m3s": 1000.0},
                  "crue": {"debits": {"meuse": 522.68, "sambre": 80.58}}}
NIVEAU_DEFAUT_M_DNG = 78.71  # niveau retenu par scene_spot.py pour la confluence
ECART_NIVEAU_QUI_COMPTE_M = 0.25  # en dessous, le niveau ne distingue pas les situations

RIVIERES = {
    "sambre": {"colonne": "Salzinnes",
               "station": {"fr": "Salzinnes (Sambre à Namur)", "en": "Salzinnes (Sambre at Namur)"}},
    "meuse": {"colonne": "Profondeville",
              "station": {"fr": "Profondeville (Meuse en amont de Namur)",
                          "en": "Profondeville (Meuse upstream of Namur)"}},
}

REGLES = {
    "etiage": {"fr": "Eaux basses : le débit des jours les plus faibles, un jour sur dix.",
               "en": "Low water: the flow of the lowest days, one day in ten."},
    "normal": {"fr": "Débit habituel : huit jours sur dix.",
               "en": "Usual flow: eight days in ten."},
    "crue": {"fr": "Crue : le débit des jours les plus forts, un jour sur dix.",
             "en": "High water: the flow of the highest days, one day in ten."},
    "grosse_crue": {"fr": "Grosse crue : au-dessus du seuil choisi pour la Meuse et, pour la Sambre, au-dessus d'un débit aussi rare.",
                    "en": "Major flood: above the threshold chosen for the Meuse and, for the Sambre, above an equally rare flow."},
}


def lire_debits(historique, rivieres=None):
    """Renvoie {riviere: [(date, débit en m³/s), ...]} ; les jours sans mesure sont sautés."""
    rivieres = rivieres or RIVIERES
    sortie = {nom: [] for nom in rivieres}
    with open(historique, newline="", encoding="utf-8") as f:
        for ligne in csv.DictReader(f):
            for nom, r in rivieres.items():
                brut = (ligne.get(r["colonne"]) or "").strip()
                try:
                    v = float(brut)
                except ValueError:
                    continue
                if np.isfinite(v):
                    sortie[nom].append((ligne["Date"], v))
    return sortie


def centiles(valeurs):
    """Centiles 10, 50, 90, 99 : chacun est une valeur mesurée (pas d'interpolation)."""
    v = np.sort(np.asarray(valeurs, dtype="float64"))
    return {str(p): float(np.percentile(v, p, method="higher")) for p in CENTILES}


def classer(debit, c):
    """Situation d'un débit pour une rivière dont les seuils sont c (seuils compris). c["grosse"], s'il est là, remplace
    le centile 99 pour la grosse crue (voir GROSSE_CRUE et seuils())."""
    if debit >= c.get("grosse", c["99"]):
        return "grosse_crue"
    if debit >= c["90"]:
        return "crue"
    if debit <= c["10"]:
        return "etiage"
    return "normal"


def _nombre(v, langue):
    t = str(int(v)) if float(v).is_integer() else f"{v:.1f}"
    return t.replace(".", ",") if langue == "fr" else t


def _seuil(ident, c, langue):
    n = lambda cle: _nombre(c[cle], langue)  # noqa: E731
    if ident == "etiage":
        return f"≤ {n('10')} m³/s"
    if ident == "normal":
        return (f"de {n('10')} à {n('90')} m³/s" if langue == "fr" else f"{n('10')} to {n('90')} m³/s")
    return f"≥ {n('90' if ident == 'crue' else 'grosse')} m³/s"


def grosse_crue(debits, centiles_par_riviere):
    """Seuil de grosse crue par rivière : celui de GROSSE_CRUE pour sa rivière ; pour les autres, le débit mesuré aussi
    rare (dépassé le même nombre de jours). Sans la rivière de référence dans les données : centile 99, comme avant."""
    ref = GROSSE_CRUE["riviere"]
    if ref not in debits:
        return {nom: c["99"] for nom, c in centiles_par_riviere.items()}
    q = GROSSE_CRUE["debit_m3s"]
    k = int(sum(1 for _, v in debits[ref] if v >= q))
    sortie = {}
    for nom, serie in debits.items():
        if nom == ref:
            sortie[nom] = float(q)
        else:
            vals = sorted((v for _, v in serie), reverse=True)
            sortie[nom] = float(vals[max(0, min(len(vals), k) - 1)])
    return sortie


def seuils(tab, nom):
    """Les centiles d'une rivière avec son seuil de grosse crue (clé « grosse ») : ce que classer() attend."""
    r = tab["rivieres"][nom]
    return dict(r["centiles"], grosse=r["grosse_crue_m3s"])


def situations(historique, rivieres=None):
    """Table complète : centiles par rivière, puis les quatre situations avec seuil et débit représentatif."""
    rivieres = rivieres or RIVIERES
    debits = lire_debits(historique, rivieres)
    tab = {"source": "data/historique.csv", "rivieres": {}, "situations": []}
    classes = {}
    cs = {}
    for nom, serie in debits.items():
        vals = np.array([v for _, v in serie])
        if len(vals) < 365:
            sys.exit(f"Moins d'un an de mesures pour {nom} : pas de situations.")
        cs[nom] = centiles(vals)
    gc = grosse_crue(debits, cs)
    for nom, serie in debits.items():
        c = dict(cs[nom], grosse=gc[nom])
        classes[nom] = {d: classer(v, c) for d, v in serie}
        tab["rivieres"][nom] = {"station": rivieres[nom]["station"], "colonne": rivieres[nom]["colonne"],
                                "jours": int(len(serie)), "du": serie[0][0], "au": serie[-1][0], "centiles": cs[nom],
                                "methode_centile": "valeur mesurée au rang du centile ou juste au-dessus",
                                "grosse_crue_m3s": gc[nom],
                                "jours_grosse_crue": int(sum(1 for _, v in serie if v >= gc[nom]))}
    for ident in SITUATIONS:
        s = {"id": ident, "regle": REGLES[ident]}
        for nom, serie in debits.items():
            c = seuils(tab, nom)
            dans = np.array([v for d, v in serie if classes[nom][d] == ident])
            s[nom] = {"station": rivieres[nom]["station"]["fr"], "station_en": rivieres[nom]["station"]["en"],
                      "seuil": _seuil(ident, c, "fr"), "seuil_en": _seuil(ident, c, "en"),
                      "debit_m3s": round(float(np.median(dans)), 2), "jours": int(len(dans)),
                      "debit_regle": "médiane des jours mesurés de la classe"}
            choix = DEBITS_CHOISIS.get(ident)
            if choix and nom in choix.get("debits", {}):
                s[nom]["debit_m3s"] = float(choix["debits"][nom])
                s[nom]["debit_regle"] = "gardé par Clément : débit calculé avant le 18/12/2026"
            elif choix and choix.get("riviere") in debits:
                r0, q0 = choix["riviere"], float(choix["debit_m3s"])
                q = q0 if nom == r0 else tab["rivieres"][nom]["grosse_crue_m3s"] * q0 / tab["rivieres"][r0]["grosse_crue_m3s"]
                s[nom]["debit_m3s"] = round(float(q), 2)
                s[nom]["debit_regle"] = (f"choisi par Clément : {q0:g} m³/s" if nom == r0 else
                                         f"règle de trois sur les seuils de grosse crue ({r0} {q0:g} m³/s)")
        noms = list(debits)
        if len(noms) >= 2:  # jours où toutes les rivières sont ensemble dans cette situation
            communs = set(classes[noms[0]]).intersection(*[set(classes[n]) for n in noms[1:]])
            s["jours_ensemble"] = int(sum(all(classes[n][d] == ident for n in noms) for d in communs))
        tab["situations"].append(s)
    return tab


def classer_debits(tab, **debits):
    """Un débit par rivière en entrée : renvoie la situation de chacune (cas mixtes possibles)."""
    return {nom: classer(float(q), seuils(tab, nom)) for nom, q in debits.items() if q is not None}


def debits_des_situations(tab):
    """{situation: {riviere: débit représentatif}} : l'entrée de courant.py."""
    return {s["id"]: {nom: s[nom]["debit_m3s"] for nom in tab["rivieres"]} for s in tab["situations"]}


def lire_hauteurs_kiwis(fichier):
    """Lit un fichier KiWIS getTimeseriesValues (hauteur journalière) : {date: hauteur en m}."""
    with open(fichier, encoding="utf-8") as f:
        bloc = json.load(f)[0]
    return {ligne[0][:10]: float(ligne[1]) for ligne in bloc["data"] if ligne[1] is not None}


def niveau_par_situation(historique, hauteurs, riviere="meuse", rivieres=None):
    """Médiane de la hauteur mesurée par situation (jours classés d'après la rivière donnée)."""
    rivieres = rivieres or RIVIERES
    debits = lire_debits(historique, rivieres)
    serie = debits[riviere]
    cs = {nom: centiles([v for _, v in s]) for nom, s in debits.items()}
    c = dict(cs[riviere], grosse=grosse_crue(debits, cs)[riviere])
    sortie = {}
    for ident in SITUATIONS:
        h = np.array([hauteurs[d] for d, v in serie if d in hauteurs and classer(v, c) == ident])
        if len(h):
            sortie[ident] = {"jours": int(len(h)), "mediane_m": round(float(np.median(h)), 3),
                             "p10_m": round(float(np.percentile(h, 10)), 3),
                             "p90_m": round(float(np.percentile(h, 90)), 3)}
    med = [v["mediane_m"] for v in sortie.values()]
    ecart = round(max(med) - min(med), 3) if med else None
    sortie["ecart_max_des_medianes_m"] = ecart
    sortie["distingue_les_situations"] = bool(ecart is not None and ecart >= ECART_NIVEAU_QUI_COMPTE_M)
    return sortie


def main():
    p = argparse.ArgumentParser(description="Situations de débit tirées des débits mesurés.")
    p.add_argument("historique")
    p.add_argument("--json")
    p.add_argument("--sambre", type=float)
    p.add_argument("--meuse", type=float)
    p.add_argument("--hauteurs", help="fichier KiWIS de hauteurs journalières")
    a = p.parse_args()
    tab = situations(a.historique)
    if a.sambre is not None or a.meuse is not None:
        tab["demande"] = classer_debits(tab, sambre=a.sambre, meuse=a.meuse)
    if a.hauteurs:
        tab["niveau_mesure"] = niveau_par_situation(a.historique, lire_hauteurs_kiwis(a.hauteurs))
    texte = json.dumps(tab, ensure_ascii=False, indent=1)
    if a.json:
        with open(a.json, "w", encoding="utf-8") as f:
            f.write(texte + "\n")
    for nom, r in tab["rivieres"].items():
        print(nom, r["station"]["fr"], r["jours"], "jours, centiles", r["centiles"])
    for s in tab["situations"]:
        print(s["id"], {nom: (s[nom]["seuil"], s[nom]["debit_m3s"]) for nom in tab["rivieres"]},
              "jours ensemble :", s.get("jours_ensemble"))
    for cle in ("demande", "niveau_mesure"):
        if cle in tab:
            print(cle, tab[cle])


if __name__ == "__main__":
    main()
