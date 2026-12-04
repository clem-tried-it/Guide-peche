#!/usr/bin/env python3
"""Collecte des données d'une sortie pêche, en un seul appel, pour le skill « guide de pêche » (conditions-peche).

Rangé dans le dépôt le 04/12/2026 pour qu'il n'y ait plus de fichier à installer avec le skill. Le script n'a
aucune règle propre : phase, estimation, soleil, lune, fenêtres et notes viennent de debits.py et weekend.py.
Une seule définition, pas une de plus.

Usage, depuis un clone du dépôt :
  pip install -r requirements.txt
  python collecte.py --lat 50.33 --lon 4.30 [--jour AAAA-MM-JJ] [--ts 299978010,247569010]
    --lat/--lon : coordonnées du spot (météo)
    --jour      : jour de la sortie (défaut : aujourd'hui, ou demain après 18 h)
    --ts        : séries KiWIS en plus, propres au spot

Sortie : markdown court. Un bloc qui échoue affiche « INDISPONIBLE » et la raison : le skill complète alors ce
bloc à la main. Au-delà de la portée de la météo : « HORS PORTÉE ». Le script n'invente aucune valeur.
"""
import argparse
import sys
from datetime import date, datetime, timedelta, timezone

import httpx

import debits as d
import weekend as w

# Messages techniques vers stderr : la sortie reste lisible pour le skill
d.logger.warning = lambda msg, **kw: print("ATTENTION :", msg, kw or "", file=sys.stderr)
d.logger.info = lambda msg, **kw: None

HEURES = list(range(6, 23, 2))


def bloc(titre: str) -> None:
    print(f"\n## {titre}")


def indispo(e: Exception) -> None:
    print(f"INDISPONIBLE : {str(e)[:200]}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--lat", type=float, required=True)
    ap.add_argument("--lon", type=float, required=True)
    ap.add_argument("--jour")
    ap.add_argument("--ts", default="")
    a = ap.parse_args()
    now = datetime.now(timezone.utc)
    loc = now.astimezone(d.TZ)
    jour = date.fromisoformat(a.jour) if a.jour else (loc.date() + timedelta(days=1 if loc.hour >= 18 else 0))
    riviere = "Sambre" if a.lon < 4.6 else "Meuse"
    print(f"# Collecte pour le {w._j(jour)} — spot {a.lat}, {a.lon} ({riviere}) — "
          f"{loc:%Y-%m-%d %H:%M} heure de Bruxelles")

    flows, temp, ok = {}, {}, False
    bloc("Rivières (KiWIS, phase du dépôt)")
    try:
        flows, temp, _, _ = d.fetch_all(now)
        hist = d.read_history()
        rows = [r for r in d.read_csv(d.PREVISIONS) if r["Type"] == d.QUOTIDIEN]
        riv = {}
        for nom, (_, _, st) in w.POINTS.items():
            r = w.riviere(st, flows, hist, rows, [jour])
            riv[nom] = r
            s = sorted(flows[st].items())
            av = [v for t, v in s if t <= s[-1][0] - timedelta(hours=24)]
            tend = f"{(s[-1][1] / av[-1] - 1) * 100:+.0f} % sur 24 h" if av and av[-1] else "tendance inconnue"
            print(f"- {nom} ({st}) : {w._n(r['cur'], 1)} m³/s, {tend}, phase mesurée « {r['mesure']} », base 30 j "
                  f"{w._n(r['base'], 1)} m³/s ; {w._j(jour)} : "
                  + (f"{w._n(r['q'][jour], 1)} m³/s estimés, phase projetée « {r['proj'][jour]} »"
                     if jour in r["proj"] else "pas d'estimation pour ce jour"))
        for nom in ("Profondeville", "Chatelet"):
            if flows.get(nom):
                t_, v_ = max(flows[nom].items())
                print(f"- {nom} : {w._n(v_, 1)} m³/s à {t_.astimezone(d.TZ):%H:%M}"
                      + (" (débit de la Meuse à Namur, La Plante)" if nom == "Profondeville" else
                         " (ultrason, bruité : ouvrages seulement)"))
        if temp:
            ts = sorted(temp)
            t3 = [x for x in ts if x <= ts[-1] - timedelta(days=3)]
            print(f"- Eau à Namur : {w._n(temp[ts[-1]])} °C" +
                  (f", {w._n((temp[ts[-1]] - temp[t3[-1]]) / 3, 2)} °C/j sur 3 j" if t3 else ""))
        ok = True
    except Exception as e:  # noqa: BLE001
        indispo(e)

    bloc("Alertes des 7 derniers jours")
    try:
        lim = (loc.date() - timedelta(days=7)).isoformat()
        al = [x for x in d.read_csv(d.ALERTES) if x["Date"][:10] >= lim]
        print("\n".join(f"- {x['Date']} {x['Type']} : {x['Message']}" for x in al) if al else "Aucune.")
    except Exception as e:  # noqa: BLE001
        indispo(e)

    bloc("Retex (data/retex.csv)")
    try:
        rx = d.read_csv(d.DATA / "retex.csv")
        print("\n".join(f"- {x['Date']} {x['Spot']} ({x['Riviere']}) : {x['Resultat']} ; phase {x['Phase']}, "
                        f"{x['Debit']} m³/s, eau {x['Temp_eau']} °C" for x in rx) if rx else "Aucun.")
    except Exception as e:  # noqa: BLE001
        indispo(e)

    bloc("Fiabilité récente de l'estimation (controle_estimations.md)")
    try:
        txt = (d.DATA / "controle_estimations.md").read_text(encoding="utf-8").splitlines()
        print("\n".join(x for x in txt if x.startswith(("##", "- "))))
    except Exception as e:  # noqa: BLE001
        indispo(e)

    if a.ts:
        bloc("Séries du spot")
        for ts in [x.strip() for x in a.ts.split(",") if x.strip()]:
            try:  # une série à la fois : une série invalide ne bloque pas les autres
                r_ = httpx.get(d.KIWIS, timeout=30, params=dict(
                    service="kisters", type="queryServices", datasource="0", format="json",
                    request="getTimeseriesValues", ts_id=ts, returnfields="Timestamp,Value", period="P10D"))
                r_.raise_for_status()
                vals = d.to_hourly(next((x.get("data") or [] for x in r_.json()), []), now)
                if not vals:
                    print(f"- {ts} : série vide")
                    continue
                s = sorted(vals.items())
                av = [v for t, v in s if t <= s[-1][0] - timedelta(hours=24)]
                print(f"- {ts} : {w._n(s[-1][1], 2)} à {s[-1][0].astimezone(d.TZ):%d/%m %H:%M} ; min 10 j "
                      f"{w._n(min(v for _, v in s), 2)}, max {w._n(max(v for _, v in s), 2)}"
                      + (f", {(s[-1][1] / av[-1] - 1) * 100:+.0f} % sur 24 h" if av and av[-1] else ""))
            except Exception as e:  # noqa: BLE001
                print(f"- {ts} : INDISPONIBLE ({str(e)[:120]})")

    bloc(f"Météo du {w._j(jour)} au spot (modèles Windy.app de Clément)")
    if (jour - loc.date()).days > 6:
        print("HORS PORTÉE : prévision au-delà de 6 jours.")
    else:
        try:
            met = w.get_json(f"https://api.open-meteo.com/v1/forecast?latitude={a.lat}&longitude={a.lon}&hourly="
                             "temperature_2m,apparent_temperature,precipitation,cloud_cover,pressure_msl,wind_speed_10m,"
                             "wind_gusts_10m,wind_direction_10m&past_days=2&forecast_days=7&timezone=Europe%2FBrussels"
                             f"&models={w.MODELES}", essais=3, pause=5)
            if met is None:
                raise RuntimeError("Open-Meteo ne répond pas (429 ou panne)")
            h = met["hourly"]
            s = {k: w.serie(met, v, o) for k, v, o in (
                ("temp", "temperature_2m", ["ecmwf_ifs025", "icon_seamless"]),
                ("res", "apparent_temperature", ["gfs_seamless", "icon_seamless"]),
                ("pluie", "precipitation", ["icon_d2", "icon_seamless"]),
                ("nua", "cloud_cover", ["icon_d2", "icon_seamless"]),
                ("vent", "wind_speed_10m", ["icon_d2", "icon_seamless"]),
                ("raf", "wind_gusts_10m", ["icon_d2", "icon_seamless"]),
                ("pres", "pressure_msl", ["icon_seamless", "ecmwf_ifs025"]))}
            print("| h | °C | ressenti | pluie mm | nuages % | vent | rafales | hPa |\n|---|---|---|---|---|---|---|---|")
            for i, t in enumerate(h["time"]):
                if t.startswith(jour.isoformat()) and int(t[11:13]) in HEURES:
                    print(f"| {t[11:13]} | {w._n(s['temp'][i])} | {w._n(s['res'][i])} | {w._n(s['pluie'][i])} | "
                          f"{w._n(s['nua'][i], 0)} | {w._n(s['vent'][i], 0)} | {w._n(s['raf'][i], 0)} | "
                          f"{w._n(s['pres'][i], 0)} |")
            fen, jo = w.fenetres(met, jour, a.lat, a.lon)
            print(f"\nLever {jo['lever']:%H:%M}, coucher {jo['coucher']:%H:%M}, fin du crépuscule civil "
                  f"{jo['crep']:%H:%M} ; pluie du jour {w._n(jo['pluie'])} mm.")
            if ok:
                r = riv[riviere]
                ph = r["proj"].get(jour) or ("débit stable" if r["mesure"].startswith("débit stable") else r["mesure"])
                ph = {"autour du pic": "pic", "hautes eaux stables": "hautes eaux"}.get(ph, ph)
                eau = temp[max(temp)] if temp else None
                print(f"Notes /90 (grille du bulletin, sans le spot) — phase {ph} :")
                for f in fen:
                    n = w.notes_fenetre(ph, r["q"].get(jour, r["cur"]), r["base"], eau, None, f)
                    print(f"- {f['nom']} {f['debut']:%H:%M}–{f['fin']:%H:%M} : sandre {sum(n['sandre'].values())}, "
                          f"silure {sum(n['silure'].values())} (eau {n['turbidite']}, vent {w._n(f['vent'], 0)} km/h "
                          f"{f['dir']}, rafales {w._n(f['rafales'], 0)}, pression "
                          f"{'+' if f['dp3h'] >= 0 else ''}{w._n(f['dp3h'])} hPa sur 3 h)")
        except Exception as e:  # noqa: BLE001
            indispo(e)

    bloc("Lune")
    print(w.lune(jour))


if __name__ == "__main__":
    main()
