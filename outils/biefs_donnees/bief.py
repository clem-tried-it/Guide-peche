"""Rassemble la fiche <id>.json d'un bief, et contrôle une voie. Appelé par prepare.py."""
import time
from prepare import *
from lieux import chercher, en_, fr_
import lieux as lx
SORTIE = ICI; VOIES_FAITES = ["blaton-ath", "nimy-blaton-peronnes", "grand-large-mons", "grand-large-peronnes", "sambre"]
RAISONS = {"ecluse": ("écluse", "lock"), "echelle a poissons": ("échelle à poissons", "fish ladder"), "noue": ("noue", "backwater (noue)"), "frayere": ("frayère", "spawning ground"), "50m aval pied du deversoir": ("50 m en aval du pied du déversoir", "50 m downstream of the foot of the weir"),
           "50 m aval echelle a poissons et pied du deversoir": ("50 m en aval de l'échelle à poissons et du pied du déversoir", "50 m downstream of the fish ladder and the foot of the weir"), "50 metres aval du pied de 2 deversoirs": ("50 m en aval du pied des deux déversoirs", "50 m downstream of the foot of the two weirs"),
           "50m echelle a poissons": ("50 m autour de l'échelle à poissons", "50 m around the fish ladder"), "50 m aval echelle a poissons": ("50 m en aval de l'échelle à poissons", "50 m downstream of the fish ladder"), "50m aval echelle a poissons": ("50 m en aval de l'échelle à poissons", "50 m downstream of the fish ladder")}
GROUPES = [("ecluse", "dans l'écluse", "in the lock", "dans les écluses", "in the locks"), ("deversoir", "au pied du barrage", "below the weir", "au pied des barrages", "below the weirs"), ("echelle", "à l'échelle à poissons", "at the fish ladder", "aux échelles à poissons", "at the fish ladders"), ("noue", "dans la noue", "in the backwater (noue)", "dans les noues", "in the backwaters (noues)"), ("frayere", "dans la frayère", "in the spawning ground", "dans les frayères", "in the spawning grounds")]
def plat(s): return " ".join(commun.sans_accent(s or "").split())
def lst(L, et): return L[0] if len(L) == 1 else ", ".join(L[:-1]) + f" {et} " + L[-1]
def noms_corriges(n):     # mêmes corrections que la carte de Wallonie (base.py)
    fr, e = n["fr"], n["en"]
    for a, b in (("De Trou d'Aulne", "Du Trou d'Aulne"), ("à Trou d'Aulne", "au Trou d'Aulne"), ("Pommeroeul", "Pommerœul")): fr = fr.replace(a, b)
    return dict(fr=fr, en=e.replace("Pommeroeul", "Pommerœul"))
# ---------------------------------------------------------------- noms des parts
def noms_parts(ident, P, rep):
    """Chaque coupure prend le nom du pont ou de la localité (SPW) le plus proche ; deux coupures n'ont jamais le même."""
    v, k, b = trouver(ident); nb = noms_corriges(b["nom"])
    if len(P) == 1: return [nb], [None]
    V = voie(v["id"]); e = [min(p[3][0] for p in P) - 100, min(p[3][1] for p in P) - 100, max(p[3][2] for p in P) + 100, max(p[3][3] for p in P) + 100]; L = localites(e); cle = lambda t: re.sub(r"[^a-z0-9]", "", plat(t))
    coeur = lambda t: cle(re.sub(r"(?i)^((pont|passerelle|viaduc|porte)[\w-]*( piétonne| de garde)?|\d\w* pont[\w-]*) (de la |de l'|des |du |de |d')?", "", t)); vus = {cle(b["de"]["fr"]), cle(b["a"]["fr"])}; B = []
    for p in P[1:]:
        x, y = V.axe.a(p[1]); C_ = []
        for r in rep:
            if r["sert"] and r["nom"] and r["axe_m"] <= 45 and r["genre"] in ("pont", "passerelle", "porte de garde") and not re.search(r"écluse|TGV|SNC[BV]|TEC|STIC|Thy|piéton", r["nom"]):
                d = abs(r["pk"] - p[1]); C_.append((d + (150 if re.search(r"(?i)rails?\b", r["nom"]) or r["genre"] != "pont" else 0), d, r["nom"], r["genre"]))
        for r in rep:          # à défaut, les ponts-rails numérotés du SPW (deux portent le n° 13 : écartés)
            m = re.match(r"Pont-rails? n° ?(\d+)$", r["nom"] or "")
            if m and m.group(1) != "13": d = abs(r["pk"] - p[1]); C_.append((d + 450, d, f"Pont-rails n° {m.group(1)}", "pont"))
        for l in L:
            if plat(l["nom"]) in ("abattoir", "gare", "station", "cimetiere", "centre", "le centre"): continue
            d = math.hypot(l["x"] - x, l["y"] - y); C_.append((d * .8 + 150 + (300 if l["genre"] == "hameau" else 0), d, l["nom"], l["genre"]))
        C_ = [(c[0] + (300 if any(coeur(c[2]) in q or q in coeur(c[2]) for q in map(coeur, vus | {c_["nom"] for c_ in B}) if q and coeur(c[2])) else 0), *c[1:]) for c in C_]      # deux bouts du même lieu : on préfère un autre repère, sauf s'il est bien plus loin
        s = next(c for c in sorted(C_) if cle(c[2]) not in vus); vus.add(cle(s[2])); B.append(dict(pk=round(p[1], 1), nom=s[2], genre=s[3], distance_m=round(s[1])))
    # premier et dernier bout : ceux du bief
    N = []; n = len(P); de0, a1 = bouts_du_bief(nb, noms_corriges(b["a"])) or ((None, None), (None, None))
    if de0[0] is None: sys.exit(f"{ident} : bouts illisibles dans « {nb['fr']} »")
    for q in range(n):
        g = de0 if q == 0 else (majuscule(avec(B[q - 1]["nom"], "de")), en(B[q - 1]["nom"])); h = a1 if q == n - 1 else (avec(B[q]["nom"], "à"), en(B[q]["nom"])); N.append(dict(fr=f"{g[0]} {h[0]}", en=f"{majuscule(g[1])} to {h[1]}"))
    return N, [dict(debut=B[q - 1] if q else None, fin=B[q] if q < n - 1 else None) for q in range(n)]
def majuscule(s): return s[0].upper() + s[1:]
def bouts_du_bief(nb, a):
    """« Du canal du Centre à grand gabarit à Maubray » -> (« Du canal du Centre à grand gabarit », « à Maubray »), et l'anglais : la coupure est celle qui laisse à droite le nom du bout aval (a)."""
    R = []
    for lg, sep in (("fr", r" (?=(?:à|au|aux) )"), ("en", r" to ")):
        t = nb[lg]; C_ = [(t[:m.start()], t[m.end():]) for m in re.finditer(sep, t)]; C_ = [c for c in C_ if plat(a[lg]) in plat(c[1])]
        if not C_: return None
        R.append(C_[-1])
    return (R[0][0], R[1][0]), (R[0][1], R[1][1])
import re
# ---------------------------------------------------------------- réglementation
def reglementation(o):
    J, N = tout("EAU/LEGIS_PECHE/MapServer/0"), tout("EAU/LEGIS_PECHE/MapServer/1"); f0 = CACHE + "/" + hashlib.md5(("EAU/LEGIS_PECHE/MapServer/0/query" + json.dumps(dict(f="json", where="1=1", outFields="*", outSR=31370, returnGeometry="true", resultOffset=0, resultRecordCount=1000), sort_keys=True)).encode()).hexdigest() + ".json"; jour = time.strftime("%Y-%m-%d", time.localtime(os.path.getmtime(f0))) if os.path.isfile(f0) else None
    nuit = {f["attributes"]["ID_CARTO"]: f["attributes"] for f in N}; h, w = o.eau.shape; e = (o.xs[0] - .5, o.ys[-1] - .5, o.xs[-1] + .5, o.ys[0] + .5); n = int(o.eau.sum()); vu = np.zeros_like(o.eau); interdit = np.zeros_like(o.eau); R, I = {}, []
    for f in J:
        a, an = f["attributes"], f.get("geometry", {}).get("rings", [])
        if not an: continue
        t = np.vstack(an); x0, y0, x1, y1 = t[:, 0].min(), t[:, 1].min(), t[:, 0].max(), t[:, 1].max()
        if x1 < e[0] or x0 > e[2] or y1 < e[1] or y0 > e[3]: continue
        i0, i1 = max(0, int((x0 - o.xs[0]) / o.px) - 1), min(w, int((x1 - o.xs[0]) / o.px) + 3); j0, j1 = max(0, int((o.ys[0] - y1) / o.py) - 1), min(h, int((o.ys[0] - y0) / o.py) + 3)
        if i1 <= i0 or j1 <= j0: continue
        q = masque(an, (o.xs[i0] - o.px / 2, o.ys[j0] + o.py / 2), i1 - i0, j1 - j0, o.px, o.py); s = np.s_[j0:j1, i0:i1]; c = int((q & o.eau[s]).sum()); pj = a["PECH_JOUR"] or ""
        if pj.lower().startswith("interdite"):
            pres = c > 20 or bool((q & o.autre[s] & (cv2.dilate(o.eau[s].astype(np.uint8), np.ones((41, 41), np.uint8)) > 0)).any())     # le sas n'est à aucun bief, mais il touche la page
            if not pres: continue
            interdit[s] |= q & o.eau[s]; vu[s] |= q & o.eau[s]; r = RAISONS.get(plat(a["DESC_INT"]), (a["DESC_INT"], a["DESC_INT"]))
            I.append(dict(raison=dict(fr=r[0], en=r[1]), raison_spw=a["DESC_INT"], lieu=a["NOM_VH"], id_spw=a["ID_CARTO"], eau_m2=round(c * o.px * o.py), anneaux=[[[round(x, 1), round(y, 1)] for x, y in k] for k in an]))
        elif c:
            vu[s] |= q & o.eau[s]; m = nuit.get(a["ID_CARTO"], {}); k = (pj, m.get("PE_NUIT"), a["ZONE_EAUX"], a["PRELEVEMENT"], a["NOM"], a["FED_PECH"]); R[k] = R.get(k, 0) + c
    regles = [dict(riviere=k[4], federation=k[5], jour=k[0], nuit=k[1], zone_eaux=k[2], prelevement=k[3], part_eau_pct=round(100 * c / n, 1)) for k, c in sorted(R.items(), key=lambda t: -t[1])]
    # ponts et passerelles : emprise du PICC
    P = []; O = o.rep
    for f in tout("TOPOGRAPHIE/PICC_VDIFF/MapServer/12", where="NATUR_CODE IN ('PON','PAS')", geometry=",".join("%.0f" % v for v in e), geometryType="esriGeometryEnvelope", inSR=31370, spatialRel="esriSpatialRelIntersects"):
        an = f.get("geometry", {}).get("rings", [])
        if not an: continue
        q = masque(an, (o.xs[0] - o.px / 2, o.ys[0] + o.py / 2), w, h, o.px, o.py); c = q & o.eau
        if c.sum() < 40: continue
        jj, ii = np.nonzero(c); x, y = float(o.xs[ii].mean()), float(o.ys[jj].mean()); pas = f["attributes"]["NATUR_CODE"] == "PAS"; pr = [(math.hypot(r["x"] - x, r["y"] - y), r) for r in O if r["genre"] in ("pont", "passerelle", "barrage", "porte de garde")]; pr = min(pr, key=lambda t: t[0], default=(1e9, None))
        P.append(dict(nom=pr[1]["nom"] if pr[0] <= 45 and pr[1]["genre"] in ("pont", "passerelle") else None, genre="passerelle" if pas else "pont", x=round(x, 1), y=round(y, 1), pk=round(float(np.nanmedian(o.s[jj, ii]))), eau_m2=round(len(jj) * o.px * o.py), anneaux=[[[round(a, 1), round(b, 1)] for a, b in k] for k in an]))
    P.sort(key=lambda p: p["pk"]); o.interdit = interdit
    # le contour de la carte officielle et celui du relevé ne se superposent pas au mètre : à moins de 5 m d'une zone, c'est un bord, pas un blanc de la carte
    hors = o.eau & ~vu; loin = hors & (cv2.distanceTransform((~vu).astype(np.uint8), cv2.DIST_L2, 5) * o.px > 5) if vu.any() else hors; sans = round(100 * float(loin.sum()) / n, 1); bord = round(100 * float(hors.sum() - loin.sum()) / n, 1)
    # phrases : seulement ce que disent les attributs
    js = {k[0] for k in R}; ns = {k[1] for k in R}; canal = "canal" in plat(o.v["nom"]["fr"]) or "grand large" in plat(o.v["nom"]["fr"]); lieu = ("Sur ce canal", "On this canal") if canal else ("Sur ce bief", "On this reach")
    if not regles: ph = dict(fr=f"<b>{lieu[0]}</b>\u00a0: la carte du Service public de Wallonie ne donne aucune indication ici.", en=f"<b>{lieu[1]}</b>: the map of the Service public de Wallonie gives no indication here.")
    else:
        sauf_ponts = all("excepté des ponts et passerelles" in j for j in js); G = []
        for cle, a1, b1, a2, b2 in GROUPES:
            k = {i["lieu"] if cle == "ecluse" else round(sum(p[0] for p in i["anneaux"][0]) / len(i["anneaux"][0]) / 300) for i in I if cle in plat(i["raison_spw"])}
            if k: G.append((a1, b1) if len([i for i in I if cle in plat(i["raison_spw"])]) == 1 else (a2, b2))
        connus = [i for i in I if any(g[0] in plat(i["raison_spw"]) for g in GROUPES)]; autres = [i for i in I if i not in connus]; G += [(f"à l'endroit noté «\u00a0{i['raison_spw']}\u00a0»", f"at the spot marked “{i['raison_spw']}”") for i in autres[:3]]
        fr = f"<b>{lieu[0]}</b>\u00a0: la carte du Service public de Wallonie autorise la pêche" + (", sauf du haut des ponts et passerelles" if sauf_ponts else "") + (f"{', ainsi que' if sauf_ponts else ', sauf'} {lst([g[0] for g in G], 'et')}" if G else "") + "."
        e_ = f"<b>{lieu[1]}</b>: the map of the Service public de Wallonie allows fishing" + (", except from the top of bridges and footbridges" if sauf_ponts else "") + (f"{', and' if sauf_ponts else ', except'} {lst([g[1] for g in G], 'and')}" if G else "") + "."
        M = {"Carpe autorisée": ("«\u00a0carpe autorisée\u00a0»", "“carp allowed”"), "Interdite": ("«\u00a0interdite\u00a0»", "“banned”"), None: ("aucune indication", "no indication")}; nn = [M.get(x, (f"«\u00a0{x}\u00a0»", f"“{x}”")) for x in sorted(ns, key=lambda x: -sum(c for k, c in R.items() if k[1] == x))]
        fr += f" Pour la pêche de nuit, elle indique {lst([x[0] for x in nn], 'ou')}" + (", selon l'endroit." if len(nn) > 1 else "."); e_ += f" For fishing at night, it reads {lst([x[1] for x in nn], 'or')}" + (", depending on the spot." if len(nn) > 1 else ".")
        if sans >= 5: fr += f" Pour {round(sans)}\u00a0% de l'eau montrée, elle ne dit rien."; e_ += f" For {round(sans)}% of the water shown, it says nothing."
        ph = dict(fr=fr, en=e_)
    return dict(regles=regles, interdites=I, ponts=P, phrase=ph, sans_indication_pct=sans, bord_pct=bord, date_lecture=jour, source="SPW, Cartographie de la législation sur la pêche dans les voies hydrauliques wallonnes ; ponts et passerelles : PICC (SPW, CC BY 4.0)", carte="https://portalarcgis.spw.wallonie.be/portail/apps/webappviewer/index.html?id=49f3afa6301b4457a3c6d4e7c3f6e808", exceptions_non_reconnues=[i["raison_spw"] for i in I if not any(g[0] in plat(i["raison_spw"]) for g in GROUPES)])
# ---------------------------------------------------------------- jonctions avec une autre voie de la même eau
def jonctions(o):
    f = FONDS[o.bief]; plan = [q for q in f.get("plan", []) if q != o.bief and not q.startswith(o.v["id"] + "-0")]; J = []
    for q in plan:
        m = (o.I == FONDS[q]["num"]) & o.autre; w = o.eau & (cv2.dilate(m.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0)
        if w.sum() * o.px < 6: continue
        jj, ii = np.nonzero(w); x, y = float(o.xs[ii].mean()), float(o.ys[jj].mean()); lab, k = nd.label(w, np.ones((3, 3))); v = trouver(q)[0]; pk = float(voie(v["id"]).abscisse(x, y)[0][0]); d = next((p[0] for p in parts(q) if p[1] <= pk <= p[2]), None) if v["id"] in VOIES_FAITES else None
        J.append(dict(id=d, bief=q, x=round(x, 1), y=round(y, 1), contact_m=round(math.hypot(o.xs[ii].max() - o.xs[ii].min(), o.ys[jj].max() - o.ys[jj].min()))))
    return J
# ---------------------------------------------------------------- une fiche
def fiche(ident_bief):
    t0 = time.time(); v, k, b = trouver(ident_bief); P = parts(ident_bief); rep = reperes_voie(v["id"]); vol = [r for w in sorted({trouver(q)[0]["id"] for q in FONDS[ident_bief].get("plan") or []} - {v["id"]}) for r in reperes_voie(w)]; noms, bouts = noms_parts(ident_bief, P, rep); F0 = FONDS[ident_bief]; O = []; Rb = []; zs = []; faits = []
    for p in P: o = mailles(p[0]); Rb.append(lectures(o)); zs.append(o.z[o.eau]); del o
    Rt = np.vstack(Rb); mb = round(float(np.median(np.concatenate(zs))), 3); del zs
    med = mb if F0.get("plan") else F0["median"]      # décision du 23/12 : le médian propre du bief ; celui du plan d'eau partagé ne sert qu'à la carte 2D
    for q, p in enumerate(P):
        o = mailles(p[0]); o.rep, o.vol = rep, vol; n = niveau(o, Rb[q], Rt); u = n["eau"] - med; F, seuil = fosses(o, n["eau"], med); L, G = chercher(o, n["eau"], med, F, rep, ""); reg = reglementation(o)
        for l in L: j, i = int(round((o.ys[0] - l["y"]) / o.py)), int(round((l["x"] - o.xs[0]) / o.px)); l["peche_interdite"] = bool(o.interdit[max(0, j - 1):j + 2, max(0, i - 1):i + 2].any())
        z = o.z[o.eau]; e = [round(float(x), 1) for x in (o.xs[np.nonzero(o.eau.any(0))[0][0]], o.ys[np.nonzero(o.eau.any(1))[0][-1]], o.xs[np.nonzero(o.eau.any(0))[0][-1]], o.ys[np.nonzero(o.eau.any(1))[0][0]])]
        A = commun.simplifier(o.V.axe.portion(p[1], p[2]), .5); prox = [dict(genre=r["genre"], nom=dict(fr=r["nom"], en=en(r["nom"])) if r["nom"] else None, nom_spw=r["nom_spw"], x=r["x"], y=r["y"], pk=r["pk"], axe_m=r["axe_m"], source=r["source"]) for r in rep if p[1] - 60 <= r["pk"] <= p[2] + 60 and e[0] - 150 < r["x"] < e[2] + 150 and e[1] - 150 < r["y"] < e[3] + 150]
        for l in localites(e, 300): s, d, _ = o.V.abscisse(l["x"], l["y"]); prox.append(dict(genre=l["genre"], nom=dict(fr=l["nom"], en=l["nom"]), nom_spw=l["nom"], x=l["x"], y=l["y"], pk=round(float(s[0])), axe_m=round(float(d[0])), source=l["source"]))
        an = []; au = n["au_dessus"]["mailles"] / len(z)
        if au > .005: an.append(f"{100 * au:.1f} % des mailles relevées sont au-dessus du niveau retenu (jusqu'à {n['au_dessus']['max_cm']:.0f} cm) : relevé fait par eau plus haute, ou rive")
        if n["troncons_a_10_cm"] < 6: an.append(f"le laser n'a touché l'eau, à 10 cm près, que dans {n['troncons_a_10_cm']} tronçons sur {len(n['troncons'])}")
        if n["pres"] < 40: an.append(f"niveau appuyé sur {n['pres']} lectures à 5 cm près seulement")
        if reg["sans_indication_pct"] >= 5: an.append(f"réglementation : {reg['sans_indication_pct']} % de l'eau sans indication sur la carte officielle")
        if reg["exceptions_non_reconnues"]: an.append("raison d'interdiction recopiée telle quelle : " + ", ".join(sorted(set(reg["exceptions_non_reconnues"]))))
        D = dict(version=1, id=p[0], bief=ident_bief, voie=v["id"], partie=[q + 1, len(P)] if len(P) > 1 else None, nom=noms[q], nom_bief=noms_corriges(b["nom"]), nom_voie=v["nom"], bouts=bouts[q], pk0=round(p[1], 2), pk1=round(p[2], 2), longueur_m=round(p[2] - p[1], 1), sens=None, precedent=None, suivant=None, jonctions=jonctions(o),
                 emprise=e, mailles=int(o.eau.sum()), cadre=o.cadre, axe=[[round(float(x), 1), round(float(y), 1)] for x, y in A], niveau=n,
                 fond=dict(median=med, median_carte=F0["median"], plan=F0.get("plan"), median_bief=mb, median_part=round(float(np.median(z)), 3), profondeur_mediane=round(u, 2), profondeur_mediane_part=round(n["eau"] - float(np.median(z)), 2), profondeur_max=round(n["eau"] - float(z.min()), 2), seuil_fosse=seuil), fosses=F, lieux=L, reglementation=reg, reperes=prox, controle=dict(anomalies=an))
        O.append(D); del o, G
    for D in O:
        ref = F0.get("median_propre", med)
        if abs(mb - ref) > .05: D["controle"]["anomalies"].append(f"fond médian mesuré ici {mb:.2f} m, carte de Wallonie {ref:.2f} m : la carte comptait des mailles de sas ou d'un bief voisin")
        D["genere"] = time.strftime("%Y-%m-%d %H:%M"); ecrire(D); faits.append(D["id"])
    for f in os.listdir(SORTIE):       # parts d'un ancien découpage
        if re.fullmatch(re.escape(ident_bief) + r"(-\d+)?\.json", f) and f[:-5] not in faits: os.remove(f"{SORTIE}/{f}")
    print(f"{ident_bief} {len(P)} part(s) {time.time() - t0:.0f} s : " + " ; ".join(f"{D['niveau']['eau']:.2f} m, {len(D['fosses'])} f, {len(D['lieux'])} l" for D in O), flush=True); return O
def renommer(vid):
    """Refait seulement les noms des parts d'une voie."""
    for b in biefs(vid):
        P = parts(b["id"])
        if len(P) < 2: continue
        N, B = noms_parts(b["id"], P, reperes_voie(vid))
        for p, n, q in zip(P, N, B):
            D = lire(p[0])
            if D and (D["nom"] != n or D["bouts"] != q): print(p[0], ":", D["nom"]["fr"], "=>", n["fr"], [t and t["distance_m"] for t in q.values()]); D["nom"], D["bouts"] = n, q; ecrire(D)
    index()
def ecrire(D):
    f = f"{SORTIE}/{D['id']}.json"; json.dump(D, open(f + ".tmp", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"), default=lambda x: x.item()); os.replace(f + ".tmp", f)
def lire(i): f = f"{SORTIE}/{i}.json"; return json.load(open(f, encoding="utf-8")) if os.path.isfile(f) else None
# ---------------------------------------------------------------- contrôle d'une voie
def controle(vid):
    """Voisins, sens, escalier des niveaux, somme des longueurs, parts égales. Écrit dans les fiches et dans controle-<voie>.txt."""
    B = biefs(vid); a = axe(vid); L = []; dire = lambda *t: L.append(" ".join(str(x) for x in t)); F = {b["id"]: [lire(p[0]) for p in parts(b["id"])] for b in B}; ordre = [p[0] for b in B for p in parts(b["id"])]; manque = [i for i in ordre if lire(i) is None]; dire(f"{vid} : {len(B)} biefs, {len(ordre)} fiches attendues, manquent : {manque or 'aucune'}")
    nb = {b["id"]: F[b["id"]][0]["niveau"]["bief"] for b in B if F[b["id"]][0]}
    for k, b in enumerate(B):
        g, d = (nb.get(B[k - 1]["id"]) if k else None), (nb.get(B[k + 1]["id"]) if k < len(B) - 1 else None); n = nb.get(b["id"])
        if n is None: continue
        s = None if g is None and d is None else 0 if (g is not None and d is not None and n > g and n > d) else 1 if (d is not None and d < n) or (d is None and g > n) else -1
        for D in F[b["id"]]:
            if not D: continue
            i = ordre.index(D["id"]); D["sens"] = s; N_ = D["niveau"]; N_["pente_cm"] = N_["pente_brute_cm"]
            if N_["pente_brute_cm"] is not None and (s in (1, -1) and N_["pente_brute_cm"] * s >= 3 or s in (0, None) and abs(N_["pente_brute_cm"]) >= 3): N_["pente_cm"] = None      # l'eau ne monte pas vers l'aval : c'est l'erreur du laser qu'on lit
            for cle, j in (("precedent", i - 1), ("suivant", i + 1)): D[cle] = None if j < 0 or j >= len(ordre) else dict(id=ordre[j], par="coupure" if bief_de(ordre[j]) == D["bief"] else "ouvrage")
            ecrire(D)
        dire(f"  {b['id']:24s} {n:7.2f} m  " + (f"{'chute' if d < n else 'montée'} de {abs(n - d):.2f} m vers le suivant" if d is not None else "") + f"  sens {s}  parts " + " ".join(f"{D['niveau']['eau']:.2f}" for D in F[b["id"]] if D) + f"  fond médian {F[b['id']][0]['fond']['median']:.2f}, le plus haut fond {max(D['niveau']['plus_haut_fond'] for D in F[b['id']] if D):.2f}")
    s = sum(b["pk1"] - b["pk0"] for b in B); lp = sum(D["longueur_m"] for q in F.values() for D in q if D); dire(f"  longueurs : somme des biefs {s:.1f} m, somme des parts {lp:.1f} m, voie du SPW {a.longueur:.1f} m ; écart {a.longueur - s:.1f} m" + (f" (la voie dépasse le dernier ouvrage, ou commence avant le premier : biefs de {B[0]['pk0']:.0f} à {B[-1]['pk1']:.0f} sur {a.debut:.0f} à {a.fin:.0f})" if abs(a.longueur - s) > 1 else ""))
    eg = max(max(D["longueur_m"] for D in q if D) - min(D["longueur_m"] for D in q if D) for q in F.values() if any(q)); cur = {f["id"]: f["median"] for f in json.load(open(CARTE + "/fonds.json")).values()}; vieux = [D["id"] for q in F.values() for D in q if D and abs(D["fond"].get("median_carte", 0) - cur[D["bief"]]) > .0005]; dire("  fond médian de la carte de Wallonie repris (`median_carte`) :", "oui" if not vieux else f"NON, la carte a changé depuis, fiches à refaire : {vieux}"); dire(f"  parts d'un même bief : longueurs égales à {eg:.1f} m près"); trous = [(x["id"], y["id"]) for x, y in zip(B, B[1:]) if abs(x["pk1"] - y["pk0"]) > .05]; dire("  biefs jointifs :", "oui" if not trous else trous)
    for q in F.values():
        for D in q:
            if D and D["mailles"] > MAX: dire("  TROP DE MAILLES", D["id"], D["mailles"])
            if D and max(D["emprise"][2] - D["emprise"][0], D["emprise"][3] - D["emprise"][1]) > COTE + 1: dire("  EMPRISE", D["id"])
            if D and not 4 <= len(D["lieux"]) <= 8: dire("  lieux :", D["id"], len(D["lieux"]))
            for x in (D or {}).get("controle", {}).get("anomalies", []): dire("  ", D["id"], ":", x)
    # niveaux de part et d'autre des ouvrages, d'après le contrôle indépendant de reseau.py (24 lectures de chaque côté)
    try:
        W = json.load(open("/home/claude/travail/biefs/donnees/cache/verif_coupures.json")); num = _noms_axe(vid); dire("  de part et d'autre des ouvrages (contrôle de reseau.py, tranche la plus fournie) :")
        for x, y in zip(B, B[1:]):
            w = W.get(f"{num}:{x['pk1']}")
            if w and x["id"] in nb and y["id"] in nb: dire(f"    {x['id']} | {y['id']} : ici {nb[x['id']]:.2f} | {nb[y['id']]:.2f} ; reseau.py {w.get('amont', [None])[0]} | {w.get('aval', [None])[0]}")
    except OSError: pass
    open(f"{SORTIE}/controle-{vid}.txt", "w").write("\n".join(L) + "\n"); index(); return L
def _noms_axe(vid): import sources; return sources._noms[vid]
def index():
    R = []
    for vid in VOIES_FAITES:
        for b in biefs(vid):
            for p in parts(b["id"]):
                D = lire(p[0])
                if D: R.append(dict(id=D["id"], bief=D["bief"], voie=vid, partie=D["partie"], nom=D["nom"], longueur_m=D["longueur_m"], mailles=D["mailles"], eau=D["niveau"]["eau"], profondeur_mediane=D["fond"]["profondeur_mediane"], fosses=len(D["fosses"]), lieux=len(D["lieux"]), anomalies=len(D["controle"]["anomalies"])))
    json.dump(R, open(f"{SORTIE}/index.json", "w", encoding="utf-8"), ensure_ascii=False, indent=0)
def principal(A):
    if not A: sys.exit(__import__("prepare").__doc__)
    if A[0] == "controle": print("\n".join(controle(A[1]))); return
    if A[0] == "noms": renommer(A[1]); return
    L = [b["id"] for b in biefs(A[1])] if A[0] == "voie" else [bief_de(x) for x in A]
    for i in dict.fromkeys(L):
        if A[-1] == "suite" and all(lire(p[0]) for p in parts(i)): continue
        fiche(i)
    for v in dict.fromkeys(trouver(i)[0]["id"] for i in L):
        c = controle(v)
        if A[0] == "voie": print("\n".join(c[:1]), f"-> controle-{v}.txt")
