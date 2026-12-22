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

Stations de secours pour la Meuse (demande de Clément du 22/12/2026, après une panne de Profondeville : 4 heures sur 24
au SPW, Lustin et Waulsort muettes en même temps) : si Profondeville n'a pas 18 heures sur 24, le script essaie les
autres stations de débit horaire de la Meuse en amont de Namur, dans l'ordre de leur accord mesuré avec Profondeville
(moyennes journalières du 01/09 au 21/12/2026, écart à Profondeville) :
  Lustin   +9 % en médiane, de -3 à +19 % (110 jours) ;
  Waulsort -5 %, de -27 à +23 % (109 jours ; en amont de la Lesse) ;
  Chooz    -6 %, de -32 à +29 % (110 jours ; frontière, en amont de la Lesse) ;
  Tailfer  +6 %, de -56 à +24 % (13 jours seulement : série coupée du 08/09 au 13/12/2026).
La valeur écrite est celle mesurée à la station de secours, sans correction, et la ligne affichée la nomme.
Écartées : Amay, Huy, Liège (en aval de Namur, elles comptent la Sambre) ; Namur, Dinant, Anseremme (pas de débit
horaire au SPW).

Station de secours pour la Sambre (décision de Clément du 22/12/2026, prise en connaissant l'écart) : Châtelet, si
Salzinnes n'a pas 18 heures sur 24. Écart mesuré à Salzinnes (moyennes journalières, même période) : -39 % en médiane,
de -70 à -4 % (110 jours) : la page affiche alors une Sambre nettement plus faible qu'à Namur, et la ligne le dit en
nommant Châtelet. Les autres stations de la Sambre sont plus loin encore : Landelies US -32 % (de -64 à +74 %),
Landelies -65 %, Solre -67 % ; elles ne sont pas prises.
"""
import csv, json, sys, urllib.request
from datetime import datetime, timedelta

KIWIS = ("https://hydrometrie.wallonie.be/services/KiWIS/KiWIS?service=kisters&type=queryServices"
         "&request=getTimeseriesValues&datasource=0&format=json&ts_id={ts}&from={de}&to={a}")
# Par rivière : la station de référence d'abord (mêmes séries que debits.py), puis les secours, dans l'ordre.
# (nom affiché, série SPW, colonne du fichier de relevés ou None)
STATIONS = {"sambre": [("Salzinnes", "247060010", "Salzinnes"), ("Châtelet", "247553010", "Chatelet")],
            "meuse": [("Profondeville", "347684010", "Profondeville"), ("Lustin", "347774010", None),
                      ("Waulsort", "251113010", None), ("Chooz", "301632010", "Chooz"), ("Tailfer", "367453010", None)]}
RIVIERE = {"sambre": "Sambre", "meuse": "Meuse"}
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


def premiere_station(k, chemin, maintenant):
    """(moyenne, fin, heures, source, station) de la première station de la rivière k qui a MIN_H heures sur 24."""
    for nom, ts, col in STATIONS[k]:
        for src, lire in (("SPW", lambda: spw(ts, maintenant)), ("relevés", lambda: releves(chemin, col) if col else [])):
            m = moyenne_24h(lire())
            if m is not None:
                return m + (src, nom)
        print("%s (%s) : moins de %d heures sur 24, station suivante" % (k, nom, MIN_H), file=sys.stderr)
    return None


def main():
    chemin, sortie = sys.argv[1:3]
    maintenant = datetime.now()
    dernier = {}
    for k in STATIONS:
        m = premiere_station(k, chemin, maintenant)
        if m is None:
            sys.exit("PAS_ASSEZ_DE_DONNEES : %s (%s), moins de %d heures sur 24 au SPW comme dans les relevés"
                     % (k, ", ".join(s[0] for s in STATIONS[k]), MIN_H))
        dernier[k] = m
    t = max(v[1] for v in dernier.values())
    T = {"sambre": dernier["sambre"][0], "meuse": dernier["meuse"][0], "date": t.strftime(FMT),
         "quand": t.strftime("%d/%m/%Y, %H h"), "quand_en": t.strftime("%d/%m/%Y, %H:00"),
         "stations": {k: v[4] for k, v in dernier.items()}, "regle": "moyenne des 24 h",
         "heures": {k: v[2] for k, v in dernier.items()}, "source": {k: v[3] for k, v in dernier.items()}}
    fr, en = [], []
    for k, v in dernier.items():
        ref, nom = STATIONS[k][0][0], v[4]
        retard = t - v[1] > timedelta(hours=3)    # une station muette : sa dernière valeur connue, avec sa date
        if nom != ref:                            # station de secours : la ligne affichée la nomme
            le_fr = " le " + v[1].strftime("%d/%m/%Y, %H h") if retard else ""
            le_en = " on " + v[1].strftime("%d/%m/%Y, %H:00") if retard else ""
            f = "%s à %s%s, %s sans relevé suffisant" % (RIVIERE[k], nom, le_fr, ref)
            e = "%s at %s%s, not enough readings at %s" % (RIVIERE[k], nom, le_en, ref)
        elif retard:
            f = "%s : %s" % (RIVIERE[k], v[1].strftime("%d/%m/%Y, %H h"))
            e = "%s: %s" % (RIVIERE[k], v[1].strftime("%d/%m/%Y, %H:00"))
        else:
            continue
        fr.append(f); en.append(e)
    if fr:
        T["quand"] += " (" + " ; ".join(fr) + ")"
        T["quand_en"] += " (" + "; ".join(en) + ")"
    with open(sortie, "w", encoding="utf-8") as fh:
        fh.write("window.TODAY = " + json.dumps(T, ensure_ascii=False) + ";\n")
    print(T)


if __name__ == "__main__":
    main()
