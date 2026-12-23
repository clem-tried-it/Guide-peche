"""Noms des ouvrages et des lieux, tels que le SPW les écrit, remis au propre ; un nom coupé par le champ du SPW (38 caractères) n'est pas complété."""
import re
from sources import *
GENRES = [("ecluse", r"^ecluse"), ("barrage", r"^((grand|petit) )?barrage|^passerelle su[re] (le )?barrage"), ("porte de garde", r"^porte de garde"), ("ascenseur", r"^ascenseur"), ("confluent", r"^confluent"),
          ("passerelle", r"^(\d.? )?passerelle"), ("pont", r"^(\d+(er|e|°|eme)? )?(pont|pt |viaduc)"), ("bassin", r"^bassin")]
EXCLUS = r"desaffecte|ancien|demonte|culee|remblaye|^mur|^mole|^tete|^batiment|^future|prive|cable|conduite|gaz|fluxis|distrigaz|oxygene|transporteur|electrabel|intercom|solvay|boma|chauffage|swde|unerg|igretec|caral|tmm|scierie|acierie|coke"
LANG = [(r"n° \d+ \(ou (de [^)]+)\)", r"\1"), (r"\( ", "("), (r" \)", ")"), (r"^(\d)° ?", r"\1e "), (" - pont haubanné", ""), ("Evêché", "Évêché"), ("Ecacheries", "Écacheries"), (r"s/\s*[Ss]ambre", "-sur-Sambre"), (r"\s+-sur-", "-sur-"), ("Solré", "Solre"), ("Pommeroeul", "Pommerœul"), ("Merbes-le Château", "Merbes-le-Château"), (r"\bPt de\b", "Pont de"), ("Pont route", "Pont-route"), ("St-", "Saint-"), (r"\bSt ", "Saint-"), ("Pont de Pont de Loup", "Pont de Pont-de-Loup"), ("Risqu'à tout", "Risqu'à-tout")]
def propre(brut):
    """OUVRAGE_NOM -> (genre, nom affichable ou None, servable comme repère)."""
    s = " ".join((brut or "").split()); p = commun.sans_accent(s); g = next((g for g, r in GENRES if re.match(r, p)), None)
    if not g or re.search(r"desaffecte|demonte|culee|^mur|^mole", p): return None
    coupe = len(brut) >= 38; s = re.sub(r"[_\-]\s*\d{2,3}([.,]\d+)?\s*(x.*|m.*)?$", "", s); m = re.search(r"_([ANE]\d+)(?=_|$)", s); route = f" ({m.group(1)})" if m else ""
    if g in ("pont", "passerelle") and re.search(r"_[ANE]\d+|_route|_\d+[eè]", s): s = s.split("_")[0] + route; coupe = False
    s = re.sub(r"_A$", "", s); s = s.replace("_", " ").strip(" -")
    for a, b in LANG: s = re.sub(a, b, s)
    num = re.search(r"n°\s*(\d+)", s)
    if g == "ecluse":
        t = commun.sans_accent(s); lieu = reseau.nom_de_lieu(brut).strip(" -_"); lieu = re.sub(r"\bde l'", "", lieu)
        for a, b in LANG: lieu = re.sub(a, b, lieu)
        if re.search(r"^[\d°n]*$", lieu): lieu = ""
        return g, dict(num=int(num.group(1)) if num else None, lieu=lieu), True
    if g == "barrage":
        s = re.sub(r"^Passerelle su[re] (le )?barrage( gauche| droit)?", "Barrage", s); s = re.sub(r"^Barrage-", "Barrage de ", s)
        if s.endswith("l'Abbaye d'A"): s, coupe = s + "ulne", False      # l'autre ouvrage du site porte le nom entier
        return g, None if coupe else s.replace("l'Abbaye", "l'abbaye").replace("de Trou d'Aulne", "du Trou d'Aulne"), True
    if g == "confluent": return g, None, False
    if g in ("pont", "passerelle") and re.search(r"n° ?\d+$|\( ?\d ?x ?\)$", s): return g, s, False
    return g, None if coupe else s.replace("l'Abbaye", "l'abbaye"), not coupe and not re.search(EXCLUS, p)
def reperes_voie(voie):
    """Ouvrages du SPW à moins de 130 m de l'axe de la voie, dans l'ordre des abscisses."""
    a = axe(voie); L = []
    for f in commun.couche(0):
        g, n = f["geometry"], f["attributes"]["OUVRAGE_NOM"]
        try: x, y = float(g["x"]), float(g["y"])
        except (TypeError, ValueError, KeyError): continue
        if not math.isfinite(x) or x < 1000 or not n: continue
        pk, d = a.projeter(x, y)
        if d > 130: continue
        r = propre(n)
        if r: L.append(dict(genre=r[0], nom=r[1], nom_spw=n.strip(), sert=r[2], x=round(x, 1), y=round(y, 1), pk=round(float(pk), 1), axe_m=round(float(d), 1), source="SPW, voies hydrauliques (ouvrages)"))
    L.sort(key=lambda o: o["pk"]); ecl = [o for o in L if o["genre"] == "ecluse"]
    for o in ecl:                          # « écluse de Lobbes » ; le numéro seulement si le lieu en a plusieurs
        n, l = o["nom"]["num"], o["nom"]["lieu"]; memes = sum(q["nom"] is not None and isinstance(q["nom"], dict) and q["nom"]["lieu"] == l for q in ecl)
        o["_n"] = "Écluse" + (f" n° {n}" if n and (memes > 1 or not l) else "") + ((" " + ("de l'abbaye d'Aulne" if l.startswith("Abbaye") else "du Trou d'Aulne" if l == "Trou d'Aulne" else reseau.elide(l))) if l else "")
    for o in ecl: o["nom"] = o.pop("_n")
    return L
def localites(e, marge=1500):
    """Communes, anciennes communes, hameaux du PICC autour d'une emprise."""
    N = {"COM": "commune", "ACO": "localite", "HAM": "hameau"}; L = []
    for f in tout("TOPOGRAPHIE/PICC_VDIFF/MapServer/0", champs="NATUR_CODE,LIEU_NOM", pas=2000):
        g, a = f.get("geometry") or {}, f["attributes"]; n = " ".join((a["LIEU_NOM"] or "").split())
        if a["NATUR_CODE"] in N and isinstance(g.get("x"), (int, float)) and len(n) > 1 and e[0] - marge < g["x"] < e[2] + marge and e[1] - marge < g["y"] < e[3] + marge:
            L.append(dict(genre=N[a["NATUR_CODE"]], nom=n.replace(" - ", "-").replace("Pommeroeul", "Pommerœul"), x=round(g["x"], 1), y=round(g["y"], 1), source="SPW, PICC"))
    vus = {}; 
    for l in sorted(L, key=lambda l: ("commune", "localite", "hameau").index(l["genre"])): vus.setdefault((commun.sans_accent(l["nom"]), round(l["x"] / 1500), round(l["y"] / 1500)), l)
    return list(vus.values())
def avec(n, prep):
    """« de » ou « à » devant un nom : du pont…, à la passerelle…, de Harchies, aux Écacheries."""
    m = re.match(r"(?i)(\d+[eè°r]*\s*)?(pont|barrage|viaduc|bassin|grand barrage|petit barrage)", n); f = re.match(r"(?i)passerelle|porte|écluse|abbaye", n)
    if re.match(r"Pont-(de|à|du|la|le)-", n): return reseau.elide(n) if prep == "de" else "à " + n      # Pont-de-Loup est un village
    if m: return ("du " if prep == "de" else "au ") + n[0].lower() + n[1:]
    if f: v = n[0].lower() in "éea"; return ("de " if prep == "de" else "à ") + ("l'" if v else "la ") + n[0].lower() + n[1:]
    if n.startswith("Le "): return ("du " if prep == "de" else "au ") + n[3:]
    if n.startswith("Les "): return ("des " if prep == "de" else "aux ") + n[4:]
    if n.startswith("La "): return ("de la " if prep == "de" else "à la ") + n[3:]
    return reseau.elide(n) if prep == "de" else "à " + n
EN = [("Écluse n°", "Lock no."), ("Écluse", "Lock"), ("Barrage", "Weir")]
def en(n):
    """Nom anglais d'un ouvrage : le type est traduit, le nom propre reste."""
    m = re.match(r"(Écluse|Barrage|Grand barrage|Petit barrage)( n° (\d+))?( (de la|de l'|des|du|de|d')\s*(.+))?$", n)
    if not m: return n
    t = {"Écluse": "lock", "Barrage": "weir", "Grand barrage": "main weir", "Petit barrage": "small weir"}[m.group(1)]; l = (m.group(6) or "").strip(); l = l[0].upper() + l[1:] if l else ""
    return (l + " " if l else "") + t + (f" no. {m.group(3)}" if m.group(3) else "") if l else t + (f" no. {m.group(3)}" if m.group(3) else "")
if __name__ == "__main__":
    for v in sys.argv[1:]: print(v, " | ".join(f"{o['pk']:.0f} {o['nom']}{'' if o['sert'] else ' (-)'} / {en(o['nom']) if o['nom'] else ''}" for o in reperes_voie(v)))
