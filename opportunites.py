"""Alertes « bonnes conditions » du Guide pêche, ajoutées le 04/12/2026 lors de la simplification
(les règles quittent les consignes des tâches planifiées pour vivre ici, en code).

1. Confluence Sambre / Eau d'Heure (silure) : franchissement des seuils de Clément (règle du 23/11/2026,
   point médian entre la sortie du 18/11 (4 silures) et celle du 23/11 (capot)). Franchissement confirmé
   sur 2 heures ; un pic isolé d'une heure ne compte pas ; une seule alerte par passage au-dessus du seuil.
2. Congé : crue estimée par le modèle (estimation quotidienne de debits.py) qui touche un jour ouvrable
   dans au moins 48 h, pour que Clément puisse poser un congé à temps. Même règle de crue que les alertes
   (config/seuils.json) ; une seule alerte par épisode et par rivière.

Appelé à chaque relevé horaire par debits.py. Silence total quand il n'y a rien.
"""
from datetime import date, datetime, timedelta, timezone

# ---------- 1. Confluence ----------

CONFLUENCE = {  # nom : (série KiWIS horaire, seuil m³/s) ; seuils de Clément, ne pas modifier sans lui
    "Sambre": ("387450010", 49.0),  # LANDELIES US
    "Eau d'Heure": ("299988010", 6.8),  # JAMIOULX
}
MAX_AGE_H = 2  # données plus vieilles : on ne conclut rien
JOURS = ["lun", "mar", "mer", "jeu", "ven", "sam", "dim"]


def _n(v: float) -> str:
    return f"{v:.1f}".replace(".", ",")


def _hh(t: datetime, tz) -> str:
    return t.astimezone(tz).strftime("%Hh")


def confluence_check(series: dict, state: dict, now: datetime, tz) -> list[tuple[str, str]]:
    """series : nom -> {datetime UTC: débit}. Met à jour state ; renvoie [(titre, texte)] à envoyer."""
    out = []
    last = {}
    for nom, (_, seuil) in CONFLUENCE.items():
        pts = sorted(series.get(nom, {}).items())
        if len(pts) < 2 or now - pts[-1][0] > timedelta(hours=MAX_AGE_H):
            continue
        last[nom] = pts
        a, b = pts[-2][1], pts[-1][1]
        niveau = "dessus" if a >= seuil and b >= seuil else "dessous" if a < seuil and b < seuil else None
        cle = f"confluence:{nom}"
        avant = state.get(cle)
        if niveau is None:
            continue
        state[cle] = niveau
        if avant == "dessous" and niveau == "dessus":
            i = len(pts) - 1
            while i > 0 and pts[i - 1][1] >= seuil:
                i -= 1
            out.append((nom, pts[i][0]))
    msgs = []
    for nom, t_franchi in out:
        pts, seuil = last[nom], CONFLUENCE[nom][1]
        q, t = pts[-1][1], pts[-1][0]
        txt = (f"Confluence : {nom} a franchi {_n(seuil).replace(',0', '')} m³/s vers {_hh(t_franchi, tz)} "
               f"(maintenant {_n(q)} m³/s à {_hh(t, tz)}). Seuil = mi-chemin entre le 18/11 (4 silures) "
               f"et le 23/11 (capot).")
        autre = "Eau d'Heure" if nom == "Sambre" else "Sambre"
        if autre in last:
            txt += f" {autre} : {_n(last[autre][-1][1])} m³/s."
        if nom == "Eau d'Heure" and "Sambre" in last:
            s = dict(last["Sambre"])
            t6 = max((x for x in s if x <= t - timedelta(hours=6)), default=None)
            if t6 is None or s[max(s)] <= 1.10 * s[t6]:
                txt += " Sambre pas en hausse : possible lâcher des lacs."
        msgs.append(("Alerte débit confluence", txt))
    return msgs


# ---------- 2. Congé ----------

def _paques(an: int) -> date:
    a, b, c = an % 19, an // 100, an % 100
    d, e = b // 4, b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    l_ = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l_) // 451
    mois = (h + l_ - 7 * m + 114) // 31
    jour = (h + l_ - 7 * m + 114) % 31 + 1
    return date(an, mois, jour)


def feries(an: int) -> set:
    p = _paques(an)
    fixes = [(1, 1), (5, 1), (7, 21), (8, 15), (11, 1), (11, 11), (12, 25)]
    return {date(an, m, j) for m, j in fixes} | {p + timedelta(days=1), p + timedelta(days=39), p + timedelta(days=50)}


def ouvrable(j: date) -> bool:
    return j.weekday() < 5 and j not in feries(j.year)


def _j(j: date) -> str:
    return f"{JOURS[j.weekday()]} {j:%d/%m}"


def conge_check(rows: list[dict], rules: dict, state: dict, today: date, p_fav: dict) -> list[tuple[str, str]]:
    """rows : lignes « quotidien » de data/previsions.csv. Renvoie [(titre, texte)] et met à jour state."""
    msgs = []
    for st, riviere in (("Landelies", "Sambre"), ("Chooz", "Meuse")):
        lignes = [r for r in rows if r["Station"] == st and r.get("Estime")]
        if not lignes:
            continue
        dern = max(r["Alerte"] for r in lignes)
        if dern[:10] != today.isoformat():
            continue  # pas encore d'estimation du jour
        est = {}
        for r in lignes:
            if r["Alerte"] == dern and 1 <= int(r["Horizon"]) <= 7:
                est[int(r["Horizon"])] = (date.fromisoformat(r["Date_cible"]), float(r["Estime"]))
        if not est:
            continue
        q0 = float(next(r["Q0"] for r in lignes if r["Alerte"] == dern))
        rule = rules[st]
        k_pic = max(est, key=lambda k: est[k][1])
        j_pic, q_pic = est[k_pic]
        if q_pic < q0 * (1 + rule["pct"] / 100) or q_pic < q0 + rule["abs"]:
            continue  # pas de crue estimée sur 7 jours (même règle que les alertes crue)
        k_deb = min(k for k in est if est[k][1] >= 1.15 * q0)
        j_deb = est[k_deb][0]
        utiles = [j_deb + timedelta(days=n) for n in range((j_pic - j_deb).days + 2)]
        utiles = [j for j in utiles if ouvrable(j) and (j - today).days >= 2]
        if not utiles:
            continue  # rien qui demande un congé (week-end, férié ou trop tôt pour le poser)
        cle = f"conge:{st}"
        deja = state.get(cle)
        if deja:
            d0 = date.fromisoformat(deja)
            if d0 >= today - timedelta(days=1) and abs((j_pic - d0).days) <= 3:
                continue  # même épisode, déjà signalé
        state[cle] = j_pic.isoformat()
        fiab = p_fav.get(st, {}).get(3, (None,))[0]
        txt = (f"{riviere} : crue estimée. Début de montée {_j(j_deb)}, pic vers {q_pic:.0f} m³/s {_j(j_pic)} "
               f"(aujourd'hui {q0:.0f} m³/s). Jours ouvrables utiles : {', '.join(_j(j) for j in utiles)}.")
        if st == "Chooz":
            txt += " Arrivée à Profondeville et Namur environ 12 h après Chooz."
        txt += (f" Estimation du modèle : ~{fiab} % fiable à 3 jours, moins au-delà ; l'alerte crue confirmera."
                if fiab else " Estimation du modèle, à confirmer par l'alerte crue.")
        msgs.append((f"Congé à envisager – {riviere}", txt))
    return msgs


# ---------- Appel depuis debits.py ----------

def verifier(state: dict, d) -> None:
    """d = module debits (push, kiwis_values, to_hourly, read_csv, read_rules, constantes)."""
    now = datetime.now(timezone.utc)
    try:
        data = d.kiwis_values([ts for ts, _ in CONFLUENCE.values()], period="PT20H")
        series = {nom: d.to_hourly(data.get(ts, []), now) for nom, (ts, _) in CONFLUENCE.items()}
        for titre, txt in confluence_check(series, state, now, d.TZ):
            if not d.notif_on("confluence"):
                d.logger.info("Alerte confluence en pause (config/seuils.json)", texte=txt)
                continue
            d.push(titre, txt, "fish", 4)
            d.logger.info("Alerte confluence envoyée", texte=txt)
    except Exception as e:
        d.logger.warning("Contrôle confluence impossible", error=str(e))
    try:
        today = datetime.now(d.TZ).date()
        if state.get("conge:jour") != today.isoformat() and d.PREVISIONS.exists():
            rows = [r for r in d.read_csv(d.PREVISIONS) if r["Type"] == d.QUOTIDIEN]
            if any(r["Alerte"][:10] == today.isoformat() for r in rows):
                for titre, txt in conge_check(rows, d.read_rules(), state, today, d.P_FAV):
                    if not d.notif_on("conge"):
                        d.logger.info("Alerte congé en pause (config/seuils.json)", texte=txt)
                        continue
                    d.push(titre, txt, "calendar", 4)
                    d.logger.info("Alerte congé envoyée", texte=txt)
                state["conge:jour"] = today.isoformat()
    except Exception as e:
        d.logger.warning("Contrôle congé impossible", error=str(e))
