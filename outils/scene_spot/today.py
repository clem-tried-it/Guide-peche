"""today.js d'une page « carte + 3D » : débits du jour (Sambre à Salzinnes, Meuse à Profondeville).

Usage : python3 -I today.py RELEVES.csv SORTIE/today.js
Lancé chaque matin par la tâche planifiée « Débits du jour sur la page de la confluence », qui republie ensuite ce
seul fichier sur la page.

Règle (décidée par Clément le 19/12/2026) :
- source : la série horaire complète du Service public de Wallonie (KiWIS) ; le fichier de relevés (RELEVES.csv)
  ne sert qu'en secours. Le 18/12/2026, ce fichier n'avait gardé que 13 heures sur 24 (relevés horaires sautés) et
  la page avait affiché 6,1 m³/s pour la Sambre au lieu de 16,3 ;
- valeur : la MOYENNE des 24 h qui précèdent la valeur la plus récente de chaque station. Les valeurs horaires de
  Salzinnes sautent beaucoup (de 0,65 à 53 m³/s le 17/12/2026, lâchers d'écluse et de barrage) ; l'eau lâchée par
  à-coups passe bel et bien, la médiane la sous-estimait ;
- au moins 18 heures sur 24 pour chaque station, sinon le script n'écrit rien et sort en erreur : la tâche ne
  publie rien et la page garde la valeur de la veille, avec sa date.
L'heure affichée est celle de la valeur la plus récente des deux ; une station en retard de plus de 3 h garde sa
dernière valeur, avec sa date (oracle du 17/12, examen 17).
"""
import csv, json, sys, urllib.request
from datetime import datetime, timedelta

KIWIS = ("https://hydrometrie.wallonie.be/services/KiWIS/KiWIS?service=kisters&type=queryServices"
         "&request=getTimeseriesValues&datasource=0&format=json&ts_id={ts}&from={de}&to={a}")
STATIONS = {"sambre": ("Salzinnes", "247060010"), "meuse": ("Profondeville", "347684010")}  # mêmes séries que debits.py
MIN_H = 18
FMT = "%Y-%m-%d %H:%M"


def spw(ts, maintenant):
    """Série horaire du SPW, heure locale belge, sur les 48 dernières heures. [] si le service ne répond pas."""
    url = KIWIS.format(ts=ts, de=(maintenant - timedelta(hours=48)).strftime("%Y-%m-%dT%H:%M"),
                       a=(maintenant + timedelta(hours=2)).strftime("%Y-%m-%dT%H:%M"))
    for essai in range(2):
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                data = json.load(r)[0]["data"]
            # "2026-12-18T22:00:00.000+01:00" : les 16 premiers caractères sont déjà l'heure locale, comme RELEVES.csv
            return [(datetime.strptime(t[:16], "%Y-%m-%dT%H:%M"), float(v)) for t, v in data if v is not None]
        except Exception as e:
            print("SPW %s, essai %d : %s" % (ts, essai + 1, e), file=sys.stderr)
    return []


def releves(chemin, colonne):
    out = []
    try:
        with open(chemin, encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                try: out.append((datetime.strptime(r["Date"], FMT), float(r[colonne])))
                except (ValueError, KeyError, TypeError): pass
    except OSError as e:
        print("relevés : %s" % e, file=sys.stderr)
    return out


def moyenne_24h(serie):
    """(moyenne arrondie, heure de la dernière valeur, nombre d'heures) ou None si moins de MIN_H heures."""
    if not serie: return None
    fin = max(t for t, _ in serie)
    par_heure = {t: x for t, x in serie if fin - timedelta(hours=24) < t <= fin}  # une valeur par heure
    if len(par_heure) < MIN_H: return None
    return round(sum(par_heure.values()) / len(par_heure), 1), fin, len(par_heure)


def main():
    chemin, sortie = sys.argv[1:3]
    maintenant = datetime.now()
    dernier = {}
    for k, (nom, ts) in STATIONS.items():
        m = moyenne_24h(spw(ts, maintenant)); src = "SPW"
        if m is None:
            m = moyenne_24h(releves(chemin, nom)); src = "relevés"
        if m is None:
            sys.exit("PAS_ASSEZ_DE_DONNEES : %s (%s), moins de %d heures sur 24 au SPW comme dans les relevés"
                     % (k, nom, MIN_H))
        dernier[k] = m + (src,)
    t = max(v[1] for v in dernier.values())
    T = {"sambre": dernier["sambre"][0], "meuse": dernier["meuse"][0], "date": t.strftime(FMT),
         "quand": t.strftime("%d/%m/%Y, %H h"), "quand_en": t.strftime("%d/%m/%Y, %H:00"),
         "stations": {k: v[0] for k, v in STATIONS.items()}, "regle": "moyenne des 24 h",
         "heures": {k: v[2] for k, v in dernier.items()}, "source": {k: v[3] for k, v in dernier.items()}}
    k, v = min(dernier.items(), key=lambda kv: kv[1][1])
    if t - v[1] > timedelta(hours=3):        # une station muette : sa dernière valeur connue, avec sa date
        nom = {"sambre": "Sambre", "meuse": "Meuse"}[k]
        T["quand"] += " (%s : %s)" % (nom, v[1].strftime("%d/%m/%Y, %H h"))
        T["quand_en"] += " (%s: %s)" % (nom, v[1].strftime("%d/%m/%Y, %H:00"))
    with open(sortie, "w", encoding="utf-8") as fh:
        fh.write("window.TODAY = " + json.dumps(T, ensure_ascii=False) + ";\n")
    print(T)


if __name__ == "__main__":
    main()
