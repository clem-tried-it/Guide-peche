"""today.js d'une page « carte + 3D » : débits du dernier relevé (Sambre à Salzinnes, Meuse à Profondeville).

Usage : python3 -I today.py RELEVES.csv SORTIE/today.js
Lancé chaque matin par la tâche planifiée « Débits du jour sur la page de la confluence », qui republie ensuite ce
seul fichier sur la page (les autres fichiers ne changent pas). Les valeurs horaires de Salzinnes sautent beaucoup
(de 0,65 à 53 m³/s le 17/12/2026, manœuvres d'écluse et de barrage) : on prend la médiane des 24 h qui précèdent le
relevé le plus récent de chaque station. L'heure affichée est celle du relevé le plus récent des deux.
"""
import csv, json, sys
from datetime import datetime

def main():
    releves, sortie = sys.argv[1:3]
    col = {"sambre": "Salzinnes", "meuse": "Profondeville"}; serie = {k: [] for k in col}; dernier = {}
    with open(releves, encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            for k, c in col.items():
                try: serie[k].append((datetime.strptime(r["Date"], "%Y-%m-%d %H:%M"), float(r[c])))
                except (ValueError, KeyError): pass
    for k, v in serie.items():
        if not v: continue
        fin = max(t for t, _ in v); vals = sorted(x for t, x in v if (fin - t).total_seconds() <= 24*3600)
        dernier[k] = (round(vals[len(vals)//2], 1), fin.strftime("%Y-%m-%d %H:%M"))
    T = None
    if len(dernier) == 2:
        d = max(dernier["sambre"][1], dernier["meuse"][1]); t = datetime.strptime(d, "%Y-%m-%d %H:%M")
        vieux = min(dernier.values(), key=lambda v: v[1]); k = [c for c, v in dernier.items() if v is vieux][0]
        tv = datetime.strptime(vieux[1], "%Y-%m-%d %H:%M"); retard = (t - tv).total_seconds() > 3*3600
    if len(dernier) == 2:
        T = {"sambre": dernier["sambre"][0], "meuse": dernier["meuse"][0], "date": d, "quand": t.strftime("%d/%m/%Y, %H h"),
             "quand_en": t.strftime("%d/%m/%Y, %H:00"), "stations": {"sambre": "Salzinnes", "meuse": "Profondeville"}, "regle": "médiane des 24 h"}
        if retard:                             # une station muette : sa dernière valeur connue, avec sa date (oracle du 17/12, examen 17)
            nom = {"sambre": ("Sambre", "Sambre"), "meuse": ("Meuse", "Meuse")}[k]
            T["quand"] += " (%s : %s)" % (nom[0], tv.strftime("%d/%m/%Y, %H h")); T["quand_en"] += " (%s: %s)" % (nom[1], tv.strftime("%d/%m/%Y, %H:00"))
    with open(sortie, "w", encoding="utf-8") as fh:
        fh.write("window.TODAY = " + json.dumps(T, ensure_ascii=False) + ";\n")
    print(T)

if __name__ == "__main__":
    main()
