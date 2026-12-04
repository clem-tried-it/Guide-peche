"""Données et notes du bulletin week-end du Guide pêche (04/12/2026).

Lancé le mercredi par GitHub Actions (weekend.yml). Écrit data/weekend.md, que la tâche planifiée
« Bulletin week-end pêche » lit le soir même pour rédiger le conseil. Tout ce qui est calcul vit ici :
phase projetée, météo des fenêtres aube et soir, grilles de notes sandre (v1) et silure (v0), lune,
fiabilité. La note du spot (/10) reste à l'IA, qui choisit le spot avec le Dossier pêche.

Usage : python weekend.py [AAAA-MM-JJ du samedi]   (défaut : le samedi qui vient)
"""
import math
import sys
import time
from datetime import date, datetime, timedelta, timezone

import httpx

import debits as d

POINTS = {"Sambre": (50.385, 4.34, "Landelies"), "Meuse": (50.36, 4.87, "Chooz")}
MODELES = "icon_d2,icon_seamless,ecmwf_ifs025,gfs_seamless"
OUT = d.DATA / "weekend.md"
JOURS = ["lun", "mar", "mer", "jeu", "ven", "sam", "dim"]

# Grille v1 sandre et v0 silure (ancienne consigne du bulletin, sans le retex ni le spot)
PHASE_SANDRE = {"début de montée": 35, "fin de décrue": 35, "début de décrue": 28, "débit stable": 18,
                "hautes eaux": 18, "décrue en cours": 18, "montée prolongée": 12, "étiage stable": 8, "pic": 3}
PHASE_SILURE = dict(PHASE_SANDRE, **{"pic": 30, "hautes eaux": 30, "montée prolongée": 30})
GROS_DEBIT = {"début de montée", "montée prolongée", "pic", "hautes eaux", "début de décrue"}


def get_json(url: str, essais: int = 6, pause: int = 10):
    for i in range(essais):
        try:
            r = httpx.get(url, timeout=60)
            if r.status_code == 429:
                raise RuntimeError("429")
            r.raise_for_status()
            return r.json()
        except Exception as e:  # noqa: BLE001
            d.logger.warning("Requête refusée, nouvel essai", url=url[:60], error=str(e))
            if i < essais - 1:
                time.sleep(pause * (i + 1))
    return None


def _j(j: date) -> str:
    return f"{JOURS[j.weekday()]} {j:%d/%m}"


def _n(v, nd=1) -> str:
    return "–" if v is None else f"{v:.{nd}f}".replace(".", ",")


# ---------- Soleil et lune ----------

def soleil(j: date, lat: float, lon: float, zenith: float):
    """(lever, coucher) en UTC pour un zénith donné (90,833 = soleil ; 96 = crépuscule civil)."""
    n = j.timetuple().tm_yday
    res = []
    for matin in (True, False):
        t = n + ((6 if matin else 18) - lon / 15) / 24
        m = 0.9856 * t - 3.289
        long_ = (m + 1.916 * math.sin(math.radians(m)) + 0.020 * math.sin(math.radians(2 * m)) + 282.634) % 360
        ra = math.degrees(math.atan(0.91764 * math.tan(math.radians(long_)))) % 360
        ra = (ra + (long_ // 90) * 90 - (ra // 90) * 90) / 15
        sd = 0.39782 * math.sin(math.radians(long_))
        cd = math.cos(math.asin(sd))
        ch = (math.cos(math.radians(zenith)) - sd * math.sin(math.radians(lat))) / (cd * math.cos(math.radians(lat)))
        h = (360 - math.degrees(math.acos(ch)) if matin else math.degrees(math.acos(ch))) / 15
        ut = (h + ra - 0.06571 * t - 6.622 - lon / 15) % 24
        res.append(datetime(j.year, j.month, j.day, tzinfo=timezone.utc) + timedelta(hours=ut))
    return res


def lune(j: date) -> str:
    ref = datetime(2000, 1, 6, 18, 14, tzinfo=timezone.utc)
    age = ((datetime(j.year, j.month, j.day, 12, tzinfo=timezone.utc) - ref).total_seconds() / 86400) % 29.530588
    illu = (1 - math.cos(2 * math.pi * age / 29.530588)) / 2 * 100
    nom = ("nouvelle lune" if age < 1.85 or age > 27.68 else "premier croissant" if age < 5.54 else
           "premier quartier" if age < 9.23 else "gibbeuse croissante" if age < 12.92 else "pleine lune"
           if age < 16.61 else "gibbeuse décroissante" if age < 20.30 else "dernier quartier" if age < 23.99
           else "dernier croissant")
    return f"{nom}, {illu:.0f} % éclairée"


# ---------- Rivières : phase mesurée et projetée ----------

def riviere(station: str, flows: dict, hist, rows: list[dict], jours: list[date]) -> dict:
    import pandas as pd
    s = pd.Series(flows[station]).sort_index()
    cur = float(s.iloc[-1])
    today = datetime.now(d.TZ).date()
    m = hist[abs(((hist.index.dayofyear - today.timetuple().tm_yday) + 182) % 365 - 182) <= 7][station].dropna()
    p25, p90 = (float(m.quantile(q)) for q in (.25, .9)) if len(m) else (None, None)
    recent = hist[station].dropna().iloc[-30:]
    base = float(min(recent.min(), cur)) if len(recent) else cur
    mesure = d.phase_of(station, s, p25, p90)
    out = {"cur": cur, "base": base, "mesure": mesure, "proj": {}, "q": {}, "estime_le": None}
    lignes = [r for r in rows if r["Station"] == station and r.get("Estime")]
    if not lignes:
        return out
    dern = max(r["Alerte"] for r in lignes)
    out["estime_le"] = dern
    est = {date.fromisoformat(r["Date_cible"]): float(r["Estime"]) for r in lignes if r["Alerte"] == dern}
    j0 = date.fromisoformat(dern[:10])
    dates = [j0] + sorted(k for k in est if k > j0)
    seq = [float(next(r["Q0"] for r in lignes if r["Alerte"] == dern))] + [est[k] for k in dates[1:]]
    pics = list(recent.values) + seq
    fav = d.favorable_days(seq, dates, d.DEFAULT_RULES[station]["abs"] / 2)
    for j in jours:
        if j not in dates:
            continue
        k = dates.index(j)
        q, qp = seq[k], seq[k - 1]
        ch = q / qp - 1 if qp else 0
        pic_10j = max(pics[max(0, len(recent) + k - 10):len(recent) + k + 1])
        f = [x for x in fav if 0 <= (j - x).days <= 1]
        suiv = seq[k + 1] if k + 1 < len(seq) else None
        if f:  # même règle que les « conditions favorables » des alertes (favorable_days)
            i = dates.index(f[-1])
            ph = "début de montée" if seq[i] > seq[i - 1] else "début de décrue"
        elif ch > 0.10 and k >= 2 and seq[k - 1] > 1.10 * seq[k - 2]:
            ph = "montée prolongée"
        elif ch >= 0 and (suiv is None or q >= suiv) and k >= 3 and q >= 1.5 * seq[k - 3] and q >= 2 * base:
            ph = "pic"
        elif -0.05 < ch < 0 and pic_10j >= 2 * base and 1.0 <= q / base <= 1.4:
            ph = "fin de décrue"
        elif ch <= -0.05 and pic_10j >= 1.5 * q:
            ph = "décrue en cours"
        else:  # niveaux : mêmes repères de saison que phase_of (p25, p90)
            ph = ("étiage stable" if p25 is not None and q < p25 else
                  "hautes eaux" if p90 is not None and q > p90 else "débit stable")
        out["proj"][j], out["q"][j] = ph, q
    return out


# ---------- Météo et notes ----------

def serie(meteo: dict, var: str, ordre: list[str]) -> list:
    h = meteo["hourly"]
    vals = []
    for i in range(len(h["time"])):
        v = None
        for mod in ordre:
            x = h.get(f"{var}_{mod}")
            if x and x[i] is not None:
                v = x[i]
                break
        vals.append(v)
    return vals


def notes_fenetre(phase: str, q: float, base: float, eau: float, eau_tend: float, w: dict) -> dict:
    eau_pts = (10 if eau >= 12 else 8 if eau >= 8 else 5 if eau >= 5 else 2) if eau is not None else 0
    eau_pts += 5 if eau_tend is not None and eau_tend >= -0.1 else 2 if eau_tend is not None and eau_tend >= -0.3 else 0
    dp = w["dp3h"]
    pres = 2 if abs(dp) > 2 else 10 if dp <= -0.5 else 7 if dp < 0.5 else 5
    lum = 5 + (5 if w["nuages"] >= 70 else 0)
    v, g = w["vent"], w["rafales"]
    gros = phase in GROS_DEBIT
    vent_sa = 0 if v > 30 or g > 60 else (5 if gros else 2) if v >= 20 or g > 40 else 6 if v < 5 else 10
    vent_si = 0 if v > 30 or g > 60 else 8 if v >= 20 or g > 40 else 6 if v < 5 else 10
    tu = ("boueuse" if phase in ("pic", "montée prolongée") or w["pluie48"] > 20 else
          "teintée" if phase in ("début de montée", "début de décrue") or w["pluie48"] >= 5 else "claire")
    courant = 5 if q is not None and q >= 5 * base else 0
    sandre = {"Phase": PHASE_SANDRE[phase], "Eau": eau_pts, "Pression": pres, "Lumière": lum, "Vent": vent_sa,
              "Turbidité": {"teintée": 10, "claire": 4, "boueuse": 0}[tu]}
    silure = {"Phase": PHASE_SILURE[phase], "Eau": eau_pts, "Pression": pres, "Lumière": lum, "Vent": vent_si,
              "Turbidité": {"teintée": 10, "claire": 4, "boueuse": 8}[tu], "Courant": courant}
    return {"turbidite": tu, "sandre": sandre, "silure": silure}


def fenetres(meteo: dict, j: date, lat: float, lon: float) -> list[dict]:
    t = [datetime.fromisoformat(x).replace(tzinfo=d.TZ) for x in meteo["hourly"]["time"]]
    s = {"temp": serie(meteo, "temperature_2m", ["ecmwf_ifs025", "icon_seamless"]),
         "ressenti": serie(meteo, "apparent_temperature", ["gfs_seamless", "icon_seamless"]),
         "pluie": serie(meteo, "precipitation", ["icon_d2", "icon_seamless"]),
         "nuages": serie(meteo, "cloud_cover", ["icon_d2", "icon_seamless"]),
         "pression": serie(meteo, "pressure_msl", ["icon_seamless", "ecmwf_ifs025"]),
         "vent": serie(meteo, "wind_speed_10m", ["icon_d2", "icon_seamless"]),
         "rafales": serie(meteo, "wind_gusts_10m", ["icon_d2", "icon_seamless"]),
         "dir": serie(meteo, "wind_direction_10m", ["icon_d2", "icon_seamless"])}
    aube, crep = soleil(j, lat, lon, 96)
    lever, coucher = soleil(j, lat, lon, 90.833)
    res = []
    for nom, a, b in (("aube", aube, aube + timedelta(hours=2)), ("soir", coucher - timedelta(hours=2), crep)):
        idx = [i for i, x in enumerate(t) if a - timedelta(minutes=59) < x < b]
        if not idx:
            continue
        av = [i for i, x in enumerate(t) if a - timedelta(hours=48) <= x < a]

        def vals(k):
            return [s[k][i] for i in idx if s[k][i] is not None]
        p = [s["pression"][i] for i in idx[:4] if s["pression"][i] is not None]
        dirs = vals("dir")
        res.append({"nom": nom, "debut": a.astimezone(d.TZ), "fin": b.astimezone(d.TZ),
                    "temp": sum(vals("temp")) / len(vals("temp")) if vals("temp") else None,
                    "ressenti": min(vals("ressenti")) if vals("ressenti") else None,
                    "vent": sum(vals("vent")) / len(vals("vent")) if vals("vent") else 0,
                    "rafales": max(vals("rafales")) if vals("rafales") else 0,
                    "dir": "NNE NE ENE E ESE SE SSE S SSO SO OSO O ONO NO NNO N".split()[
                        int(((sum(dirs) / len(dirs)) % 360) / 22.5 - 0.5) % 16] if dirs else "–",
                    "nuages": sum(vals("nuages")) / len(vals("nuages")) if vals("nuages") else 0,
                    "dp3h": (p[-1] - p[0]) if len(p) >= 2 else 0,
                    "pression": p[0] if p else None,
                    "pluie48": sum(s["pluie"][i] or 0 for i in av)})
    jour = [i for i, x in enumerate(t) if x.date() == j]
    pluie_j = sum(s["pluie"][i] or 0 for i in jour)
    return res, {"lever": lever.astimezone(d.TZ), "coucher": coucher.astimezone(d.TZ),
                 "crep": crep.astimezone(d.TZ), "pluie": pluie_j}


def main(samedi: date | None = None) -> None:
    now = datetime.now(timezone.utc)
    today = now.astimezone(d.TZ).date()
    samedi = samedi or today + timedelta(days=(5 - today.weekday()) % 7)
    jours = [samedi, samedi + timedelta(days=1)]
    manque = []
    flows, temp, _, _ = d.fetch_all(now)
    hist = d.read_history()
    rows = [r for r in d.read_csv(d.PREVISIONS) if r["Type"] == d.QUOTIDIEN]
    riv = {nom: riviere(st, flows, hist, rows, jours) for nom, (_, _, st) in POINTS.items()}
    eau, eau_tend = None, None
    if temp:
        ts = sorted(temp)
        eau = temp[ts[-1]]
        t3 = [x for x in ts if x <= ts[-1] - timedelta(days=3)]
        eau_tend = (eau - temp[t3[-1]]) / 3 if t3 else None
    else:
        manque.append("température de l'eau")
    lat = ",".join(str(p[0]) for p in POINTS.values())
    lon = ",".join(str(p[1]) for p in POINTS.values())
    met = get_json(f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&hourly=temperature_2m,"
                   "apparent_temperature,precipitation,cloud_cover,pressure_msl,wind_speed_10m,wind_gusts_10m,"
                   f"wind_direction_10m&past_days=2&forecast_days=7&timezone=Europe%2FBrussels&models={MODELES}")
    ens = get_json("https://ensemble-api.open-meteo.com/v1/ensemble?latitude=50.385&longitude=4.34&hourly="
                   "precipitation&forecast_days=7&timezone=Europe%2FBrussels&models=icon_seamless_eps")
    if met is None:
        manque.append("météo")
    pct_ens = {}
    if ens:
        h = ens["hourly"]
        membres = [k for k in h if k.startswith("precipitation")]
        for j in jours:
            idx = [i for i, x in enumerate(h["time"]) if x.startswith(j.isoformat())]
            tot = [sum(h[m][i] or 0 for i in idx) for m in membres]
            pct_ens[j] = round(100 * sum(1 for x in tot if x > 5) / len(tot)) if tot else None
    else:
        manque.append("ensemble (pluie)")

    L = [f"# Week-end du {_j(jours[0])} et du {_j(jours[1])}",
         f"Calculé le {datetime.now(d.TZ):%Y-%m-%d %H:%M} (heure de Bruxelles) par weekend.py.", "", "## Rivières"]
    for nom, (_, _, st) in POINTS.items():
        r = riv[nom]
        proj = " ; ".join(f"{_j(j)} : {_n(r['q'].get(j), 0)} m³/s, {r['proj'].get(j, 'non estimée')}" for j in jours)
        L.append(f"- {nom} ({st}) : maintenant {_n(r['cur'], 0)} m³/s, phase mesurée « {r['mesure']} », "
                 f"base 30 j {_n(r['base'], 0)} m³/s. Projection (estimation du {r['estime_le'] or '–'}) : {proj}.")
    L.append("- Meuse : Profondeville et Namur suivent Chooz d'environ 12 h.")
    L.append(f"- Eau à Namur : {_n(eau)} °C, tendance {_n(eau_tend, 2)} °C/j sur 3 j (valeur actuelle, "
             "pas une prévision).")
    al = [a for a in d.read_csv(d.ALERTES) if a["Date"][:10] >= (today - timedelta(days=7)).isoformat()]
    L.append("- Alertes des 7 derniers jours : " + (" | ".join(a["Message"].rstrip(".") for a in al) if al else "aucune")
             + ".")
    fiab = {}
    for k, j in enumerate(jours):
        ecart = (j - today).days
        f = 90 - 5 * max(0, ecart - 1) - 10 * len(manque)
        if pct_ens.get(j) is not None and 30 <= pct_ens[j] <= 70:
            f -= 10
        fiab[j] = max(30, f)
        L += ["", f"## {_j(j).capitalize()} (J+{ecart})"]
        if met is None:
            L.append("Météo indisponible : notes impossibles.")
            continue
        for nom, (la, lo, st) in POINTS.items():
            mi = met[list(POINTS).index(nom)]
            fen, jo = fenetres(mi, j, la, lo)
            r = riv[nom]
            ph = r["proj"].get(j) or ("débit stable" if r["mesure"].startswith("débit stable") else r["mesure"])
            ph = {"autour du pic": "pic", "hautes eaux stables": "hautes eaux"}.get(ph, ph)
            L.append(f"### {nom} — phase {ph} ; lever {jo['lever']:%H:%M}, coucher {jo['coucher']:%H:%M}, "
                     f"fin du crépuscule civil {jo['crep']:%H:%M} ; pluie du jour {_n(jo['pluie'])} mm"
                     + (f" (ensemble : {pct_ens[j]} % des membres > 5 mm)" if nom == "Sambre" and pct_ens.get(j)
                        is not None else ""))
            for w in fen:
                n = notes_fenetre(ph, r["q"].get(j, r["cur"]), r["base"], eau, eau_tend, w)
                sa, si = sum(n["sandre"].values()), sum(n["silure"].values())
                L.append(f"- {w['nom'].capitalize()} {w['debut']:%H:%M}–{w['fin']:%H:%M} : {_n(w['temp'])} °C "
                         f"(ressenti {_n(w['ressenti'])}), vent {_n(w['vent'], 0)} km/h {w['dir']}, rafales "
                         f"{_n(w['rafales'], 0)}, nuages {w['nuages']:.0f} %, pression {_n(w['pression'], 0)} hPa "
                         f"({'+' if w['dp3h'] >= 0 else ''}{_n(w['dp3h'])} sur 3 h), pluie 48 h avant "
                         f"{_n(w['pluie48'])} mm, eau {n['turbidite']}.")
                L.append(f"  - Sandre {sa}/90 (" + " · ".join(f"{k} {v}" for k, v in n["sandre"].items()) + ")")
                L.append(f"  - Silure {si}/90 (" + " · ".join(f"{k} {v}" for k, v in n["silure"].items()) + ")")
    L += ["", "## Lune", *[f"- {_j(j)} : {lune(j)}" for j in jours], "",
          "## Fiabilité", " ; ".join(f"{_j(j)} : {fiab[j]} %" for j in jours)
          + (f". Manque : {', '.join(manque)}." if manque else "."),
          "", "Notes sur 90 : il manque la note du spot (/10), donnée par le bulletin selon la fiche du spot."]
    OUT.write_text("\n".join(L) + "\n", encoding="utf-8")
    d.logger.info("Données du week-end écrites", fichier=str(OUT), manque=manque)


if __name__ == "__main__":
    main(date.fromisoformat(sys.argv[1]) if len(sys.argv) > 1 else None)
