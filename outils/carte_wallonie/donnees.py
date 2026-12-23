"""Voies, biefs, lacs, ouvrages, noms de lieux -> site/donnees.js (chargé d'abord) et site/lieuxdits.js (36 000 lieux-dits, chargé ensuite).
Coordonnées de la page : mètres depuis le coin (X0, Y0), y vers le bas. Tous les noms viennent du SPW (couches citées dans SOURCES)."""
import json, re
import cv2, numpy as np
from base import *
from scipy.spatial import cKDTree
from pyproj import Transformer
import reseau
from commun import simplifier, sans_accent, couche
F = {v["id"]: v for v in json.load(open(f"{CACHE}/fonds.json")).values()}
LIGNES = json.load(open(f"{CACHE}/axes_releve.json"))
RIV = {"sambre", "meuse-mitoyenne-amont", "meuse", "basse-meuse", "meuse-mitoyenne-sud", "derivation-meuse", "dendre", "haut-escaut", "lys-mitoyenne", "lys-petit-gabarit", "bras-basse-ville", "bras-warneton", "ourthe"}
W = lambda p: np.round(np.c_[np.asarray(p, float)[:, 0] - X0, Y0 - np.asarray(p, float)[:, 1]]).astype(int)
def delta(p): p = np.asarray(p, int); return [int(x) for x in np.vstack([p[:1], np.diff(p, axis=0)]).ravel()]
def du(v): return "de l'Ourthe" if v["id"] == "ourthe" else reseau.du(v["nom"]["fr"])
# ---- lacs : noms du SPW (couche 2 « Barrages »), contour tiré du relevé lui-même
NOMS = {"DE LA VESDRE": ("Lac d'Eupen", "Lake Eupen", "Barrage et réserve de la Vesdre", "Vesdre dam and reservoir"), "DE LA GILEPPE": ("Lac de la Gileppe", "Lake Gileppe", "Barrage et réserve de la Gileppe", "Gileppe dam and reservoir"),
        "DE L'OURTHE": ("Lac de Nisramont", "Lake Nisramont", "Barrage et réserve de l'Ourthe", "Ourthe dam and reservoir"), "DE LA PLATE TAILLE": ("Lac de la Plate Taille", "Plate Taille lake", 0, 0), "DE L'EAU D'HEURE": ("Lac de l'Eau d'Heure", "Eau d'Heure lake", 0, 0),
        "DE FERONVAL": ("Lac de Féronval", "Féronval lake", 0, 0), "DU RY JAUNE": ("Lac du Ry Jaune", "Ry Jaune lake", 0, 0), "DE FALEMPRISE": ("Lac de Falemprise", "Falemprise lake", 0, 0), "DU RY DE ROME": ("Lac du Ry de Rome", "Ry de Rome lake", "Barrage et réserve du Ry de Rome", "Ry de Rome dam and reservoir")}
def lacs():
    D = np.load(f"{CACHE}/id1.npy", mmap_mode="r"); K = np.array(json.load(open(f"{CACHE}/z1.json"))); S = []
    for e, (nom, R) in enumerate(barrages()):
        t = 201 + e; ks = [k for k in np.nonzero((np.abs(K[:, 0] * 128 + X0 - R[0][0][0]) < 8000) & (np.abs(Y0 - K[:, 1] * 128 - R[0][0][1]) < 8000))[0] if (D[k] == t).any()]
        i0, j0 = K[ks].min(0); n = K[ks].max(0) - (i0, j0) + 1; M = np.zeros((n[1] * 32, n[0] * 32), np.uint8)
        for k in ks: i, j = K[k] - (i0, j0); M[j * 32:j * 32 + 32, i * 32:i * 32 + 32] = (D[k] == t).reshape(32, 4, 32, 4).any((1, 3))
        c, _ = cv2.findContours(cv2.morphologyEx(M, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); L = []
        for q in c:
            if cv2.contourArea(q) < 60: continue
            q = q[:, 0] * 4. + [i0 * 128 + 2, j0 * 128 + 2]; L.append(simplifier(np.vstack([q, q[:1]]), 7))
        q = np.vstack(L); f = F[nom]; a, b, sf, se = next(v for k, v in NOMS.items() if nom.endswith(k)); lo, hi = q.min(0), q.max(0)
        S.append(dict(id="lac-" + re.sub(r"[^a-z]+", "-", sans_accent(re.sub(r"^Lac (de la |de l'|du |de |d')", "", a))), nom=dict(fr=a, en=b), sous=dict(fr=sf or "Lacs de l'Eau d'Heure", en=se or "Eau d'Heure lakes"), ech=f["echelle"], ha=round(f["mailles"] / 1e4, 1), bb=[int(lo[0]), int(lo[1]), int(hi[0]), int(hi[1])], p=[delta(np.round(q)) for q in L]))
    return S
def couvert(a, b, R=[]):
    """Bief dont l'eau a été rendue à la nappe voisine : relevé quand même si le relevé passe sous son axe."""
    if not R: R.append(commun.Releve())
    r = R[0]; n = 0; q = np.arange(b["pk0"], b["pk1"], 10.)
    for p in q: c, l = r.maille(*a.a(p)); n += np.isfinite(r.lire(int(c) - 6, int(l) - 6, 13, 13)).any()
    print("sans maille à lui :", b["id"], "relevé sous l'axe à", round(100 * n / len(q)), "%"); return n > .3 * len(q)
def voies():
    S = []
    for v in RES["voies"]:
        a = AXES[v["id"]]; B = []
        for b in v["biefs"]:
            q = LIGNES.get(b["id"])      # ligne tirée du relevé (axes.py) : les tracés du SPW ne peuvent pas être republiés
            if q is None: print("pas de relevé, pas de ligne :", b["id"]); continue
            B.append(dict(id=b["id"], nom=b["nom"], l=round(b["longueur_m"]), m=1, p=delta(W(q))))
        S.append(dict(id=v["id"], nom=v["nom"], du=du(v), f="r" if v["id"] in RIV else "c", km=v["longueur_km"], biefs=B))
    return S
def ouvrages(V):
    """Écluses, barrages, ascenseurs, plan incliné, portes de garde à moins de 400 m d'une voie de la carte."""
    A = [np.c_[AXES[v["id"]].a(np.arange(AXES[v["id"]].debut, AXES[v["id"]].fin, 10.)), np.full(int(np.ceil((AXES[v["id"]].fin - AXES[v["id"]].debut) / 10.)), i)] for i, v in enumerate(V)]; A = np.vstack(A); t = cKDTree(A[:, :2]); S = []
    for f in couche(0):
        n = (f["attributes"]["OUVRAGE_NOM"] or "").strip(); n = re.sub(r"^Passerelle (sur|sue|du) (le )?barrage de (Landelies|l'Abbaye d'A|Bilhée).*", lambda m: "Barrage de " + m.group(3).replace("d'A", "d'Aulne"), n); x, y = f["geometry"]["x"], f["geometry"]["y"]
        g = re.match(r"(?i)(ecluses?|barrage(?: mobile| fixe| privé)?|grand barrage|petit barrage|ascenseur(?: funiculaire)?|plan incliné|porte de garde)(?=[ _\-n]|$)", n)
        if not g or not np.isfinite(x) or x < 1000: continue
        d, k = t.query((x, y))
        if d > 400 or re.search(r"(?i)remblay", n): continue
        g = g.group(1); r = n[len(g):]; r = re.sub(r"[_\-]\s*\d{2,3}([.,]\d+)?\s*(x.*|m.*)?$", "", r); r = re.sub(r"[_\- ]+\d{2,3}([.,]\d+)? x.*$", "", r); num = re.search(r"(?:n°\s*|^_)(\d+)", r); r = re.sub(r"n°\s*\d+|^_\d+(?=_)", "", r)
        des = "désaffectée" if re.search("(?i)désaffect", r) else ""; r = re.sub(r"(?i)[_(]*\s*désaffectée\s*\)?", "", r); r = re.sub(r"&.*$", "", r).replace("s/Sambre", "sur-Sambre").replace("s/sambre", "sur-Sambre").replace(" sur-", "-sur-").replace("Solré", "Solre").replace("Leers-nord", "Leers-Nord").replace("deux-Acren", "Deux-Acren").replace("kain", "Kain").replace("Pommeroeul", "Pommerœul").replace("Deux Acren", "Deux-Acren").replace("jonction_Thieu", "jonction de Thieu").strip(" _-&")
        G = {"e": "Écluse", "b": g.capitalize(), "a": "Ascenseur", "p": "Plan incliné", "g": "Porte de garde"}[k_ := {"e": "e", "a": "a", "p": "p" if g.lower().startswith("plan") else "g"}.get(sans_accent(g)[0], "b")] if not g.lower().startswith("petit") else "Petit barrage"
        if g.lower().startswith("petit"): k_ = "b"
        S.append([G, r, int(num.group(1)) if num else 0, k_, x, y, int(A[k, 2]), des])
    vus, R = {}, []
    from collections import Counter
    cle = Counter((o[0], re.sub(r"(?i)^(de la |de l'|de |d'|des |du |à )", "", o[1])) for o in S)
    for G, r, num, g, x, y, v, des in S:
        lieu = re.sub(r"(?i)^(de la |de l'|de |d'|des |du |à )", "", r); art = r[:len(r) - len(lieu)] if lieu != r else ("" if not lieu else "du " if lieu == "Trou d'Aulne" else "de l'" if lieu.startswith("Abbaye") else "des " if lieu in ("Grosses-Battes", "Grands-Malades") else ("d'" if sans_accent(lieu)[0] in "aeiou" or lieu in ("Hérinnes", "Havré", "Hastière", "Houplines") else "de "))
        if lieu == "Trou d'Aulne": art = "du "
        n = G + (f" n° {num}" if num and (not lieu or cle[(G, lieu)] > 1) else "") + (" " + art + lieu if lieu else "")
        n = n.replace("de Solre", "de Solre").replace("de l'Abbaye", "de l'abbaye").replace("  ", " ")
        q = next((o for o in R if o[0] == n and np.hypot(o[2] - x, o[3] - y) < 500), None)
        if q: continue
        R.append([n, g, x, y, v, num, des])
    return [[n, g, int(round(x - X0)), int(round(Y0 - y)), v, num, 1 if des else 0] for n, g, x, y, v, num, des in R]
VILLES1 = ["Tournai", "Mons", "Charleroi", "Namur", "Liège", "Dinant", "Arlon"]      # celles du rendu approuvé
VILLES2 = ["Nivelles", "Ath", "Soignies", "Thuin", "Huy", "Verviers", "Waremme", "Bastogne", "Marche-en-Famenne", "Neufchâteau", "Virton", "Philippeville", "La Louvière"]  # autres chefs-lieux d'arrondissement (SPW, limites administratives)
def lieux(V, L):
    T_ = tout("TOPOGRAPHIE/PICC_VDIFF/MapServer/0", champs="NATUR_CODE,LIEU_NOM", pas=2000); C = tout("LIMITES/LIMITES_ADMINISTRATIVES/MapServer/3", champs="NAMEFRE", pas=50)
    noms = sorted({f["attributes"]["NAMEFRE"] for f in C}); G = np.zeros((3400, 5300), np.int32)   # communes, mailles de 50 m
    for f in C: cv2.fillPoly(G, [np.round(W(r) / 50.).astype(np.int32).reshape(-1, 1, 2) for r in f["geometry"]["rings"]], noms.index(f["attributes"]["NAMEFRE"]) + 1)
    OFF = {re.sub(r"[^a-z0-9]", "", sans_accent(c)): c for c in noms}; ACO = {re.sub(r"[^a-z0-9]", "", sans_accent(f["attributes"]["LIEU_NOM"] or "")) for f in T_ if f["attributes"]["NATUR_CODE"] == "ACO"}
    for f in T_:   # « Kelmis (la Calamine) » : le nom officiel est l'un des deux
        m = re.match(r"(.+?) \((.+)\)", f["attributes"]["LIEU_NOM"] or "")
        if m and f["attributes"]["NATUR_CODE"] == "COM":
            for q in m.groups():
                if re.sub(r"[^a-z0-9]", "", sans_accent(q)) in OFF: f["attributes"]["LIEU_NOM"] = q
    a_ = {re.sub(r"[^a-z0-9]", "", sans_accent(f["attributes"]["LIEU_NOM"] or "")) for f in T_ if f["attributes"]["NATUR_CODE"] == "COM"}; manque = [c for k, c in OFF.items() if k not in a_]
    for f in tout("LIMITES/LIMITES_QS_STATBEL/MapServer/0", where="C_NIS7 LIKE '%A0'", champs="T_MUN_FR,T_SEC_FR,C_NIS7"):   # communes sans nom dans le PICC : milieu de leur secteur central (Statbel)
        if f["attributes"]["T_MUN_FR"] in manque:
            p = np.array(max(f["geometry"]["rings"], key=len)); manque.remove(f["attributes"]["T_MUN_FR"]); T_.append(dict(attributes=dict(NATUR_CODE="COM", LIEU_NOM=f["attributes"]["T_MUN_FR"]), geometry=dict(x=float((p[:, 0].min() + p[:, 0].max()) / 2), y=float((p[:, 1].min() + p[:, 1].max()) / 2))))
    print("communes encore sans point :", manque)
    P, Q = [], []
    for i, v in enumerate(V): a = AXES[v["id"]]; p = a.a(np.arange(a.debut, a.fin, 20.)); P.append(W(p)); Q += [i] * len(p)
    for i, l in enumerate(L):
        for q in l["p"]: q = pas(np.cumsum(np.array(q).reshape(-1, 2), 0), 20); P.append(q); Q += [len(V) + i] * len(q)
    t = cKDTree(np.vstack(P)); R = []; ordre = {"COM": 2, "ACO": 3, "HAM": 4, "LDT": 5}
    for f in T_:
        n = re.sub(r"\s+", " ", (f["attributes"]["LIEU_NOM"] or "")).strip().replace("Pommeroeul", "Pommerœul").replace(" - ", "-"); g = f.get("geometry")
        if len(n) < 2 or not g or not isinstance(g.get("x"), (int, float)): continue
        x, y = g["x"] - X0, Y0 - g["y"]
        if not (0 <= x < 262144 and 0 <= y < 262144): continue
        k = ordre[f["attributes"]["NATUR_CODE"]]; cle = re.sub(r"[^a-z0-9]", "", sans_accent(n))
        if k == 2:   # « Commune » du PICC : gardé comme commune si c'est un nom de commune officiel (avec ses accents), sinon ancienne commune ou lieu-dit
            if cle in OFF: n = OFF[cle]
            else: k = 3 if cle in ACO else 5
        d, q = t.query((x, y)); m = {2: 1200, 3: 900, 4: 700, 5: 500}[k]; c = int(G[min(int(y // 50), 3399), min(int(x // 50), 5299)])
        if k == 2 and n in VILLES1: k = 0
        elif k == 2 and sans_accent(n) in map(sans_accent, VILLES2): k = 1; n = next(q for q in VILLES2 if sans_accent(q) == sans_accent(n))
        R.append([n[0].upper() + n[1:], k, int(round(x)), int(round(y)), c - 1, Q[q] if d < m else -1, d])
    R.sort(key=lambda r: (r[1], r[6])); vus = {}; S = []
    for r in R:
        s = re.sub(r"[^a-z0-9]", "", sans_accent(r[0])); z = vus.setdefault(s, [])
        p = next((o for o in z if (o[2] - r[2]) ** 2 + (o[3] - r[3]) ** 2 < (4000 if r[1] < 4 and o[1] < 4 else 1500) ** 2), None)
        if p:   # même nom au même endroit : une seule fois, avec ses accents
            if len(re.findall(r"[^\x00-\x7f]", r[0])) > len(re.findall(r"[^\x00-\x7f]", p[0])) and r[1] < 5: p[0] = r[0]
            continue
        z.append(r); S.append(r)
    print("villes trouvées :", [r[0] for r in S if r[1] < 2]); return noms, S
def poly():
    """Lambert 72 <-> WGS 84 : polynômes ajustés sur pyproj (écart max. imprimé, en cm)."""
    T1 = Transformer.from_crs(31370, 4326, always_xy=True); u, w = np.meshgrid(np.linspace(0, 262144, 60), np.linspace(50000, 210000, 50)); u, w = u.ravel(), w.ravel(); lo, la = T1.transform(X0 + u, Y0 - w)
    def base(a, b): return np.stack([a ** i * b ** j for i in range(6) for j in range(6 - i)], -1)
    a, b = u / 131072 - 1, w / 131072 - 1; M = base(a, b); cl = np.linalg.lstsq(M, np.c_[la, lo], rcond=None)[0]; e1 = np.abs(M @ cl - np.c_[la, lo]) * [111200, 71000]
    c, d = la - 50.2, lo - 4.6; M2 = base(c, d); cx = np.linalg.lstsq(M2, np.c_[u, w], rcond=None)[0]; e2 = np.abs(M2 @ cx - np.c_[u, w]); print("polynômes : écart max", round(e1.max() * 100, 2), "cm et", round(e2.max() * 100, 2), "cm")
    return dict(ll=[[float(f"{q:.12g}") for q in r] for r in cl.T], xy=[[float(f"{q:.12g}") for q in r] for r in cx.T])
if __name__ == "__main__":
    V, L = voies(), lacs(); O = ouvrages(RES["voies"]); noms, S = lieux(RES["voies"], L)
    R = []
    for f in tout("LIMITES/LIMITES_ADMINISTRATIVES/MapServer/0", champs="OBJECTID"):
        for r in f["geometry"]["rings"]:
            q = simplifier(np.array(r), 40)
            if len(q) > 3: R.append(delta(W(q)))
    enc = lambda s: "\n".join("\t".join(map(str, r[:6])) for r in s); J = lambda x: json.dumps(x, ensure_ascii=False, separators=(",", ":"))
    open(f"{SITE}/donnees.js", "w", encoding="utf-8").write("window.CARTE=" + J(dict(voies=V, lacs=L, ouvrages=O, region=R, communes=noms, proj=poly(), lieux=enc([r for r in S if r[1] < 5]))) + ";\n")
    open(f"{SITE}/lieuxdits.js", "w", encoding="utf-8").write("window.LIEUXDITS=" + J(enc([r for r in S if r[1] == 5])) + ";\n")
    print(len(V), "voies", sum(len(v["biefs"]) for v in V), "biefs", len(L), "lacs", len(O), "ouvrages", len(S), "lieux ;", [f"{f} {os.path.getsize(SITE + '/' + f) // 1000} ko" for f in ("donnees.js", "lieuxdits.js")])
    json.dump(O, open(f"{CACHE}/ouvrages.json", "w"), ensure_ascii=False); print(" ; ".join(o[0] + (" (n° %d)" % o[5] if o[5] and "n°" not in o[0] else "") for o in O))
