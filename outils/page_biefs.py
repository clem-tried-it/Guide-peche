"""Page commune des biefs : index.html (gabarit), lieux.js (biefs prêts, de l'amont vers l'aval) et lieu/<id>/meta.js.

Appelé par scene_bief.py. L'adresse choisit le bief : #sambre-09, #sambre-09-map, #sambre-09-3d. Tout est lu par des balises
<script> : la page marche aussi ouverte depuis un disque. Relançable : ne lit que ce qui est déjà dans SITE et dans le cache.
"""
import glob
import json
import os
import re
import sys

ICI = os.path.dirname(os.path.abspath(__file__))
RECHERCHE = ("Bed of the rivers and canals of Wallonia, one whole reach at a time, built from the Service public de Wallonie bathymetry survey, one point every 50 cm. A home screen offers a guide, "
             "the fishing rules and two views: a zoomable map of depth differences with a pit finder and a section from bank to bank, and a 3D scene of the bed to dive into, drain, or watch as an automatic tour. "
             "Bathymetry viewer, depth chart, relief model of the Sambre and of the canals.")
CHARGEUR = '''<script src="lieux.js"></script>
<script>
/* The reach asked for by the address (#sambre-09, #sambre-09-map, #sambre-09-3d), else the first one ready */
(function(){
  var L = window.LIEUX || [], h = location.hash.slice(1), q = null;
  L.forEach(function(p){ if((h === p.id || h.indexOf(p.id + "-") === 0) && (!q || p.id.length > q.id.length)) q = p; });
  q = q || L[0]; if(q) document.write('<script src="lieu/' + q.id + '/meta.js"><\\/script>');
})();
</script>
<script>
(function(){
  var e = document.createElement("script"); e.src = LIEU.base + "accueil.js";      // the three pictures of the home screen
  e.onload = function(){ var i, L = document.querySelectorAll("[data-lieu]"); for(i = 0; i < L.length; i++) L[i].src = LIEU.fichiers[L[i].getAttribute("data-lieu")] || ""; };
  document.head.appendChild(e); document.getElementById("homeTitle").textContent = document.title = LIEU.meta.title;
})();
</script>
'''


def poser(chemin, texte):
    """Écrit d'un coup : une page ouverte pendant la fabrication ne lit jamais un fichier à moitié écrit."""
    with open(chemin + ".tmp", "w", encoding="utf-8") as f:
        f.write(texte)
    os.replace(chemin + ".tmp", chemin)


PERIME = []  # pages dont le niveau d'eau n'est plus celui de la fiche


WALLONIE = "https://claude.ai/artifact/KSCRcUrtqh6tEjPUVLUvFb"  # la carte de Wallonie : tous les biefs, et le bouton « Carte 3D » qui mène ici
STYLE = """<style>
.hm-suite{display:flex;flex-wrap:wrap;gap:9px 26px;margin:0 16px;font-size:13.5px;line-height:1.35}
.hm-suite>*{display:block;margin:0;padding:3px 0;border:0;background:none;color:inherit;font:inherit;text-align:left;text-decoration:none;cursor:pointer}
.hm-suite [hidden]{display:none}
.hm-suite b{color:#a9d6e6;font-weight:600}.hm-suite small{display:block;font-size:12.5px;color:#a59b8a}
.hm-suite>*:hover b{text-decoration:underline;text-underline-offset:3px}
@container (min-width:700px){.hm-suite{margin:0 36px;font-size:14.5px}}
@container (min-width:1080px){.hm-suite{margin:12px 0 0}}
#homeTitle{max-width:none;white-space:normal;font-size:clamp(26px,7.9cqw,46px);line-height:1.03;text-wrap:balance}
@container (min-width:700px){#homeTitle{font-size:clamp(42px,5.4cqw,58px)}}
@container (min-width:1080px){#homeTitle{max-width:23em;font-size:clamp(44px,4.2cqw,70px)}}
.hm-body>.hm-suite{grid-column:1/-1}
#titre.long b{font-size:clamp(23px,6.5vw,40px);line-height:1.08}
#absent{position:fixed;inset:0;display:grid;align-content:center;justify-items:start;gap:14px;padding:32px;background:#15120e;color:#ddd5c5;font:400 16px/1.45 'Schibsted Grotesk',system-ui,sans-serif}
#absent[hidden]{display:none}
#absent h1{margin:0;font-size:30px;line-height:1.1;letter-spacing:-.02em;color:#fff}#absent p{margin:0 0 8px;max-width:40ch}
#absent a,#absent button{padding:6px 0;border:0;background:none;color:#a9d6e6;font:600 17px/1.3 'Schibsted Grotesk',system-ui,sans-serif;text-decoration:none;cursor:pointer}
</style>
"""
SUITE = f"""<nav class="hm-suite"><button data-reach="amont" type="button" hidden><b></b><small></small></button><button data-reach="aval" type="button" hidden><b></b><small></small></button><a href="{WALLONIE}" target="_blank" rel="noopener"><b data-t="wallMap">Map of Wallonia</b><small data-t="wallMapS">all the rivers and canals</small></a></nav>
    """
ABSENT = f"""<section id="absent" hidden><h1 data-t="absentH">This page is not ready yet</h1><p data-t="absentS"></p><a href="{WALLONIE}" target="_blank" rel="noopener" data-t="wallMap">Map of Wallonia</a><button id="absentGo" type="button" data-t="absentGo">See a reach that is ready</button></section>
"""


def nb(v, d, lang):
    t = f"{v:.{d}f}"
    return t.replace(".", ",") if lang == "fr" else t


def du(nom):
    """« de la Sambre », « du canal Blaton-Ath », « de l'embranchement… » : le nom d'une voie après « le fond »."""
    if re.match(r"(Meuse|Sambre|Dendre|Lys|Basse Meuse|Dérivation|Branche)", nom):
        return "de la " + (nom if re.match(r"(Meuse|Sambre|Dendre|Lys)", nom) else nom[0].lower() + nom[1:])
    if nom.startswith("Grand Large"):  # un nom propre
        return "du " + nom
    if re.match(r"(Canal|Bras)", nom):
        return "du " + nom[0].lower() + nom[1:]
    return ("de l'" + nom[0].lower() + nom[1:]) if nom[0] in "AEIOUÉ" else "du " + nom


def mots(m):
    """Titre, lieu et phrases propres au bief (META.title, META.fr, META.mots), rivière ou canal."""
    voie, bief = m["riviere"], m["nom"]
    canal = bool(re.search(r"canal|Branche|Embranchement|Bras du|Grand Large", voie["fr"], re.I))
    m["eau"] = "canal" if canal else "riviere"
    p = m.get("partie")
    fin = {"fr": f" ({p[0]}/{p[1]})" if p else "", "en": f" ({p[0]}/{p[1]})" if p else ""}
    bas = lambda t: t[0].lower() + t[1:]  # noqa: E731
    seul = voie["fr"] == bief["fr"]  # plan d'eau d'un seul tenant (Grand Large de Mons) : son nom ne se dit qu'une fois
    titre = {"fr": f"{voie['fr']}{'' if seul else ', ' + bas(bief['fr'])}{fin['fr']}", "en": f"{voie['en']}{'' if seul else ', ' + bief['en']}{fin['en']}"}
    m["title"] = m["mapTitle"] = titre["en"]
    m["place"] = "Wallonia, Belgium"
    m["fr"] = {"title": titre["fr"], "mapTitle": titre["fr"], "place": "Wallonie, Belgique"}
    km = m["longueur_m"] / 1000
    long_ = {q: (nb(km, 1, q) + " km") if km >= 1 else f"{round(m['longueur_m'], -1):.0f} m" for q in ("fr", "en")}
    vers = {1: (", de l'amont vers l'aval", ", from upstream to downstream"), -1: (", de l'aval vers l'amont", ", from downstream to upstream")}.get(m.get("sens"), ("", ""))  # les parts suivent l'abscisse du SPW
    part = {"fr": f" C'est la partie {p[0]} sur {p[1]} de ce bief{vers[0]}." if p else "", "en": f" This is part {p[0]} of {p[1]} of this reach{vers[1]}." if p else ""}
    fr = {"homeLead": f"Science & Pêche, outil d'analyse de poste. Cette page montre le fond {du(voie['fr'])}{'' if seul else ', ' + bas(bief['fr'])}, sur {long_['fr']}, sur une carte et en 3D.{part['fr']} Le courant n'a pas été calculé ici. Choisissez une vue."}
    en = {"homeLead": f"Science & Pêche, a fishing-spot analysis tool. This page shows the bed of the {re.sub('^The ', '', voie['en'])}{'' if seul else ', from ' + bief['en']}, over {long_['en']}, on a map and in 3D.{part['en']} The current was not computed here. Pick a view."}
    pente = m["level"].get("slope")
    if pente is not None and 8 <= abs(pente) <= 100:  # mesurée sur les lectures du relevé laser proches du niveau retenu
        cm, haut = round(abs(pente) / 5) * 5, pente < 0
        fr["waterMore"] = f"Ce jour-là, l'eau était plus haute d'environ {cm} cm {'à l’amont' if haut else 'à l’aval'} du bief : la page pose une surface plate.".replace("’", "'")
        en["waterMore"] = f"On that day the water stood about {cm} cm higher at the {'upstream' if haut else 'downstream'} end of the reach: the page draws a flat surface."
    m["mots"] = {"fr": fr, "en": en}


def ligne_du_bief(bief, F):
    """La ligne du bief, un point tous les 20 m : le milieu de l'eau relevée (carte_wallonie/donnees/lignes_releve.json).

    Jamais l'axe du service VOIESNAVIGABLES du SPW : ses tracés ne peuvent pas être republiés. Les bouts d'une part, connus de la
    fiche, ne servent qu'à couper cette ligne ; ils ne sont pas écrits dans la page.
    """
    import numpy as np

    p = np.array(json.load(open(os.path.join(ICI, "carte_wallonie", "donnees", "lignes_releve.json"), encoding="utf-8"))[bief], float)
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    fin = np.arange(0, s[-1], 1.0)
    q = np.c_[np.interp(fin, s, p[:, 0]), np.interp(fin, s, p[:, 1])]
    a, b = 0, len(q) - 1
    if F and F.get("partie"):
        a, b = sorted(int(np.argmin(((q - np.array(F["axe"][k], float)) ** 2).sum(1))) for k in (0, -1))
        a, b = (0 if F["partie"][0] == 1 else a), (len(q) - 1 if F["partie"][0] == F["partie"][1] else b)
    return q[np.r_[np.arange(a, b, 20), b]]


def fiche(a, ident):
    for d in (a.fiches or a.prep, os.path.join(a.prep, "sortie")):
        f = os.path.join(d, ident + ".json")
        if os.path.isfile(f):
            return json.load(open(f, encoding="utf-8"))
    return None


def touche_le_voisin(q, F, carte):
    """La fosse touche-t-elle l'eau d'un autre bief sans écluse ni barrage entre les deux (jonction : F["fond"]["plan"]) ? Un sas ou un barrage, lui, ferme la fosse."""
    import numpy as np

    plan = [b for b in F["fond"].get("plan") or [] if b != F["bief"]]
    if not plan:
        return False
    if not hasattr(touche_le_voisin, "num"):
        R = json.load(open(os.path.join(ICI, "carte_wallonie/donnees/reseau.json"), encoding="utf-8"))  # id1.npy : numéro = rang du bief dans le réseau, à partir de 1
        touche_le_voisin.num = {b["id"]: n for n, b in enumerate([b for v in R["voies"] for b in v["biefs"]], 1)}
    from scene_bief import identites

    codes = [touche_le_voisin.num[b] for b in plan if b in touche_le_voisin.num]
    c = q["contour"]
    for (x, y), (u, v) in zip(c, c[1:] + c[:1]):
        n = max(1, int(max(abs(u - x), abs(v - y)) // 2))
        for t in np.arange(n) / n:
            xs, ys = x + t * (u - x) + np.arange(-2.0, 2.1), y + t * (v - y) + np.arange(-2.0, 2.1)
            if np.isin(identites(carte, xs, ys), codes).any():
                return True
    return False


def completer(m, F, carte):
    """Ce que dit la fiche du bief (prep/FORMAT.md) : noms, voisins, lieux de la visite, phrase de réglementation ; et la ligne du bief."""
    g = m["grid"]
    vers = lambda x, y: ((x - g["x0"]) / m["cellX"] - 0.5, (g["y0"] - y) / m["cellZ"] - 0.5)  # noqa: E731
    F = F or {}
    sens = F.get("sens") if F.get("sens") in (1, -1) else 1  # -1 : l'abscisse du SPW monte vers l'amont ; la page raconte toujours de l'amont vers l'aval
    m["axe"] = [[int(round(u)) for u in vers(x, y)] for x, y in ligne_du_bief(m["bief"], F)][::sens]
    if not F:
        print("  ATTENTION", m["id"], ": pas de fiche ; noms du réseau, ni lieux, ni réglementation")
        return
    m["riviere"], m["nom"], m["nom_bief"], m["sens"] = F["nom_voie"], F["nom"], F["nom_bief"], F["sens"]
    m["voisins"] = [(F.get(q) or {}).get("id") for q in ("precedent", "suivant")][::sens]
    pente = F["niveau"].get("pente_cm")
    m["level"]["slope"] = None if pente is None else sens * pente
    m["usual"] = round(F["fond"]["median"], 3)  # le fond médian ne change que les couleurs et les seuils : la page suit la fiche ; le niveau, lui, est dans relief.js
    m["depthMedian"] = round(m["water"] - m["usual"], 2)
    if abs(F["niveau"]["eau"] - m["water"]) > 0.0051:
        PERIME.append(m["id"])
        print("  À REFAIRE", m["id"], f": eau à {m['water']} m dans relief.js, {F['niveau']['eau']} m dans la fiche ; relancer sans --etape page")
    m["lieux"] = []
    for q in F.get("lieux") or []:
        zone = q["zone"][0] if q["zone"] and isinstance(q["zone"][0][0], (list, tuple)) else q["zone"]
        i, j = vers(q["x"], q["y"])
        nom = {"fr": "Un endroit plus creux", "en": "A deeper spot"} if q["type"] == "creux" and q["nom"]["fr"] == "Un creux" else q["nom"]  # « creux » a déjà un sens dans la page
        m["lieux"].append({"cle": q["cle"], "nom": nom, "ou": {n: q["ou"][n] for n in ("fr", "en")} if q.get("ou") else "", "dit": q["dit"], "i": round(i), "j": round(j),
                           "fosse": q.get("fosse"), "interdit": bool(q.get("peche_interdite")), "zone": [[round(u, 1) for u in vers(*z)] for z in zone]})
    m["coupees"] = [[round(u) for u in vers(q["x"], q["y"])] for q in F.get("fosses") or [] if q["coupee"] or touche_le_voisin(q, F, carte)]
    regl = F.get("reglementation") or {}
    m["regl"], m["regl_date"] = regl.get("phrase"), regl.get("date_lecture")


def lire_meta(f):
    t = open(f, encoding="utf-8").read()
    return json.loads(t[t.index("{"):t.rindex(";")])


def fabriques(a):
    """Les pages fabriquées pour ce bief (lui-même, ou ses parts), dans l'ordre."""
    L = [os.path.basename(f)[:-5] for f in glob.glob(os.path.join(a.cache, a.bief + "*.json")) if not f.endswith("-berges.json")]
    return sorted(L, key=lambda q: int(q[len(a.bief) + 1:] or 0))


def ecrire(a, ordre):
    """ordre : identifiants de tous les biefs du réseau, voie par voie, de l'amont vers l'aval."""
    for ident in fabriques(a):
        m = json.load(open(os.path.join(a.cache, ident + ".json"), encoding="utf-8"))
        completer(m, fiche(a, ident), a.prep + "/carte")
        mots(m)
        d = os.path.join(a.sortie, "lieu", m["id"])
        poser(os.path.join(d, "meta.js"), "window.LIEU=" + json.dumps({"base": f"lieu/{m['id']}/", "meta": m, "fichiers": {}}, ensure_ascii=False, separators=(",", ":")) + ";")
    index(a.sortie, ordre)


def index(sortie, ordre):
    prets = [lire_meta(f)["meta"] for f in glob.glob(os.path.join(sortie, "lieu", "*", "meta.js"))]
    rang = {b: k for k, b in enumerate(ordre)}
    prets.sort(key=lambda m: (rang[m["bief"]], (m.get("partie") or [0])[0]))
    L = []
    for k, m in enumerate(prets):
        q = {"id": m["id"], "bief": m["bief"], "en": m["nom"]["en"] + (f" ({m['partie'][0]}/{m['partie'][1]})" if m.get("partie") else ""), "fr": m["nom"]["fr"] + (f" ({m['partie'][0]}/{m['partie'][1]})" if m.get("partie") else "")}
        for sens, n in (("amont", -1), ("aval", 1)):
            if m.get("voisins"):  # dit par la fiche du bief ; une page qui n'est pas prête n'est pas proposée
                if m["voisins"][(n + 1) // 2] in {w["id"] for w in prets}:
                    q[sens] = m["voisins"][(n + 1) // 2]
                continue
            # voisin : la part d'à côté, sinon le bief d'à côté de la même voie, s'il est prêt
            if m.get("partie") and 1 <= m["partie"][0] + n <= m["partie"][1]:
                v = [w for w in prets if w["bief"] == m["bief"] and w["partie"][0] == m["partie"][0] + n]
            else:
                v = [w for w in prets if w["voie"] == m["voie"] and rang[w["bief"]] == rang[m["bief"]] + n]
                v = v[-1:] if n < 0 else v[:1]
            if v:
                q[sens] = v[0]["id"]
        L.append(q)
    poser(os.path.join(sortie, "lieux.js"), "window.LIEUX=" + json.dumps(L, ensure_ascii=False, separators=(",", ":")) + ";")
    h = open(os.path.join(ICI, "scene_spot", "gabarit.html"), encoding="utf-8").read()
    h = h.replace("/*META*/", "LIEU.meta").replace("%%TITLE%%", "Science &amp; Pêche")
    assert h.count('<script src="today.js"></script>\n') == 1 and h.count('<footer data-t="homeFoot">') == 1 and h.count('<section id="home" class="view">') == 1
    h = h.replace('<footer data-t="homeFoot">', SUITE + '<footer data-t="homeFoot">').replace('<section id="home" class="view">', STYLE + ABSENT + '<section id="home" class="view">')
    h = h.replace('<script src="today.js"></script>\n', CHARGEUR)
    h, n = re.subn(r'src="(accueil-(?:riviere|carte|3d)\.jpg)"', r'data-lieu="\1"', h)
    assert n >= 3, n
    sys.path.insert(0, os.path.join(ICI, "scene_spot"))
    import guide_biefs
    ex = json.load(open(os.path.join(ICI, "scene_spot", "guide_biefs_exemple.json"), encoding="utf-8"))
    h = guide_biefs.adapter(h, ex["meta"], ex["exemple"], ex["nom"])
    for lang, debut in (("fr", '<article data-lang="fr" lang="fr"><h1>Où la pêche est interdite</h1>'), ("en", '<article data-lang="en" lang="en"><h1>Where fishing is banned</h1>')):  # la phrase propre au bief, en tête de la réglementation
        assert h.count(debut) == 1, debut
        h = h.replace(debut, debut + '<p class="ici" data-regl></p>')
    h, n = re.subn(r'(<meta name="claude:search" content=")[^"]*"', lambda k: k.group(1) + RECHERCHE + '"', h)
    assert n == 1 and len(RECHERCHE) < 600
    poser(os.path.join(sortie, "index.html"), h)
    print("  page :", len(L), "lieu(x) :", " ".join(q["id"] for q in L))
