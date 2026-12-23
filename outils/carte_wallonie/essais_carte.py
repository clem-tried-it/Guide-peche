"""Essais de la carte. Usage : python3 outils/essais_carte.py [couleurs] [positions] [recherche] [gestes] [mise] [poids]   (tout par défaut)
Les vues à regarder vont dans vues/ (préfixe e-)."""
import json, random, re, subprocess, sys
import numpy as np
from base import *
import commun
from atlas import RAMPE, couleur
quoi = sys.argv[1:] or ["couleurs", "positions", "recherche", "gestes", "mise", "poids"]; RATES = []
def dire(ok, s):
    print(("  ok    " if ok else "  RATÉ  ") + s, flush=True)
    if not ok: RATES.append(s)
lire = lambda f: json.loads(re.sub(r"^window\.\w+=|;\s*$", "", open(f"{SITE}/{f}", encoding="utf-8").read()))
CAR = lire("carreaux.js"); PL = {}
def pixel(niv, x, y, r=0):
    """Pixels du fond publié autour d'un point (Lambert 72), lus comme la page les lit."""
    from PIL import Image
    N = next(n for n in CAR["fond"] if n["nom"] == niv)
    if "ou" not in N: N["ou"] = {(N["p"][k], N["p"][k + 1]): k // 2 for k in range(0, len(N["p"]), 2)}
    S = []
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            u, v = int((x - CAR["x0"]) // N["m"]) + dx, int((CAR["y0"] - y) // N["m"]) + dy; k = N["ou"].get((u // N["c"], v // N["c"]))
            if k is None: S.append((0, 0, 0, 0)); continue
            n, w = N["n"], N["c"] + 2 * N["g"]; f = f"{SITE}/c/{niv}-{k // (n * n)}.webp"
            if f not in PL: PL[f] = np.array(Image.open(f).convert("RGBA"))
            q = k % (n * n); S.append(tuple(PL[f][q // n * w + N["g"] + v % N["c"], q % n * w + N["g"] + u % N["c"]]))
    return np.array(S, float)
def couleurs():
    print("Couleurs : 30 mailles au hasard, relevé brut contre carreau publié")
    F = {v["id"]: v for v in json.load(open(f"{CACHE}/fonds.json")).values()}; r = commun.Releve(); rng = random.Random(23); RIV = {"sambre", "meuse", "haut-escaut", "dendre", "lys-mitoyenne", "basse-meuse", "ourthe"}; E = []
    def essai(nom, x, y, f):
        c0, l0 = r.maille(X0 + np.floor(x - X0) + .01, Y0 - np.floor(Y0 - y) - .01); a = r.lire(int(c0), int(l0), 2, 2)
        if not np.isfinite(a).all(): return False
        n = float(np.clip((a.mean() - f["median"]) / f["echelle"], -1, 1)); p = pixel("f1b", x, y)[0]; att = couleur(np.array(n)); s = np.arange(.62, 1.32, .02); e = np.abs(np.clip(att * s[:, None], 0, 255) - p[:3]).max(1); k = int(e.argmin())
        g = np.linspace(-1, 1, 201); G = np.clip(couleur(g)[:, None] * s[None, :, None], 0, 255); d = np.abs(G - p[:3]).max(2).min(1); n2 = g[int(d.argmin())]; E.append(e[k]); dire(p[3] > 200 and e[k] <= 30, f"{nom:24s} écart {a.mean() - f['median']:+6.2f} m  attendu {n:+.2f}  lu {n2:+.2f}  différence de teinte {e[k]:.0f}/255"); return True
    for fam in ("r", "c", "l"):
        fait = 0
        while fait < 10:
            if fam == "l":
                e, (nom, R) = rng.choice(list(enumerate(barrages()))); p = np.array(R[0]); x, y = rng.uniform(p[:, 0].min(), p[:, 0].max()), rng.uniform(p[:, 1].min(), p[:, 1].max()); f = F[nom]
            else:
                v = rng.choice([v for v in RES["voies"] if (v["id"] in RIV) == (fam == "r") and v["longueur_km"] > 2]); b = rng.choice(v["biefs"]); f = F.get(b["id"])
                if not f: continue
                nom = b["id"]; x, y = AXES[v["id"]].a(rng.uniform(b["pk0"] + 150, max(b["pk1"] - 150, b["pk0"] + 151))); x += rng.uniform(-18, 18); y += rng.uniform(-18, 18)
            fait += bool(essai(nom[-24:], x, y, f))
    print(f"  différence moyenne {np.mean(E):.1f}, la plus grande {max(E):.0f} sur 255")
def navig():
    from playwright.sync_api import sync_playwright
    import voir; pw = sync_playwright().start(); return pw, voir.navigateur(pw), voir
def positions():
    print("Positions : 10 ouvrages du SPW, demandés au serveur en latitude et longitude"); pw, nav, voir = navig(); P = voir.Page(nav, 390, 844); brut = commun.Releve()
    O = {f["attributes"]["OUVRAGE_NOM"]: f["geometry"] for f in commun.couche(0)}; W84 = {f["attributes"]["OUVRAGE_NOM"]: f["geometry"] for f in js("MOBILITE/VOIESNAVIGABLES/MapServer/0/query", where="1=1", outFields="OUVRAGE_NOM", outSR=4326, returnGeometry="true")["features"]}
    for n, v in (("Ecluse n° 9 - Landelies_41.06 x 5.15m", "Sambre"), ("Ecluse n° 17 - Salzinnes_136.00 x 12.5", "Sambre"), ("Ecluse n°4-Dinant-100 x 12m", "Meuse"), ("Ecluse d'Ivoz-Ramet_225 x 25m", "Meuse"), ("Ecluse de Kain_124,5 x 14m", "Haut-Escaut"), ("Ecluse n° 5 - Ittre_90 x 12m", "Canal Charleroi-Bruxelles"), ("Ecluse d'Havré_124 x 12,5m", "Canal du Centre à grand gabarit"), ("Ecluse n°4_Blaton_41,11 x 5,14", "Canal Blaton-Ath"), ("Ecluse_Papignies_41,85 x 5,20", "Dendre"), ("Ecluse de Comines_185 x 12,50", "Lys mitoyenne à grand gabarit"), ("Ecluse d'Andenne-Seilles_200 x 25m", "Meuse")):
        g, w = O[n], W84[n]; q = P.js("a => { const q = __carte__.versXY(a[0], a[1]), p = __carte__.proche(q.x, q.y); return [q.x, q.y, p.o.nom.fr, p.d]; }", [w["y"], w["x"]]); e = np.hypot(q[0] + X0 - g["x"], Y0 - q[1] - g["y"])
        R = 5; a = pixel("f1b", X0 + q[0], Y0 - q[1], R)[:, 3].reshape(2 * R + 1, -1); j, i = np.nonzero(a > 100); d = min(np.hypot(i - R, j - R)) if len(i) else 99
        c, l = brut.maille(g["x"], g["y"])
        if d > 5 and not np.isfinite(brut.lire(int(c) - 10, int(l) - 10, 21, 21)).any(): dire(e < 5 and q[2] == v, f"{n[:34]:34s} {q[2]:32s} conversion à {e:.2f} m ; pas de relevé à cet endroit, ni brut ni publié (ne compte pas dans les 10)"); continue
        dire(e < 5 and d <= 5 and q[2] == v, f"{n[:34]:34s} {q[2]:32s} conversion à {e:.2f} m, eau relevée à {d:.0f} m, axe à {q[3]:.0f} m")
    dire(not P.err, "console vide " + str(P.err[:3])); nav.close(); pw.stop()
REQ = [("land", "Landelies"), ("LANDELIES", "Landelies"), ("liege", "Liège"), ("Liège", "Liège"), ("ecluse landelies", "Écluse de Landelies"), ("barrage lixhe", "Barrage de Lixhe"), ("sambre", "Sambre"), ("escaut", "Haut-Escaut"), ("blaton", "Blaton"), ("canal blaton", "Canal Blaton-Ath"), ("plate taille", "Lac de la Plate Taille"), ("eau d'heure", "Lac de l'Eau d'Heure"), ("gileppe", "Lac de la Gileppe"), ("eupen", "Eupen|Lac d'Eupen"), ("pommeroeul", "Pommerœul|Canal Pommerœul-Condé"), ("aulne a landelies", "De l'abbaye d'Aulne à Landelies"), ("strepy", "Strépy.*|Ascenseur de Strépy-Thieu"), ("ronquieres", "Ronquières")]
PTS = [("50.3637, 4.3331", 50.3637, 4.3331), ("50,3637 4,3331", 50.3637, 4.3331), ("4.3331, 50.3637", 50.3637, 4.3331), ("50°21'49.3\"N 4°19'59.2\"E", 50.3637, 4.3331), ("https://www.google.com/maps/@50.3637,4.3331,15z", 50.3637, 4.3331), ("https://maps.google.com/?q=50.3637,4.3331", 50.3637, 4.3331), ("https://www.google.com/maps/place/Dinant/@50.2,4.8,13z/data=!4m6!3m5!1s0x0:0x0!8m2!3d50.2606!4d4.9122", 50.2606, 4.9122)]
NON = [("https://maps.app.goo.gl/AbC123", "lien court"), ("48.8566, 2.3522", "hors de Wallonie"), ("50.8467, 4.3525", "hors de Wallonie"), ("xqzwv", "Rien à ce nom"), ("https://www.google.com/maps/place/Namur", "pas de coordonnées lisibles")]
def recherche():
    print("Lecture des points (node)"); r = subprocess.run(["node", ICI + "/outils/essai_points.js"], capture_output=True, text=True); dire(r.returncode == 0, r.stdout.strip().replace("\n", " | "))
    print("Recherche dans la page :", len(REQ) + len(PTS), "requêtes et", len(NON), "qui doivent échouer proprement"); pw, nav, voir = navig(); P = voir.Page(nav, 390, 844); p = P.p; p.wait_for_timeout(1500)
    for q, a in REQ:
        p.click("#bCh"); p.fill("#q", q); n = P.js("[...document.querySelectorAll('#liste button.l div')].map(d => [...d.childNodes].filter(x => x.nodeName !== 'SMALL').map(x => x.textContent).join('')).slice(0, 4)"); dire(bool(n) and bool(re.fullmatch(a, n[0])), f"« {q} » -> {' ; '.join(n)}"); p.click("#chercher .ferme")
    for q, la, lo in PTS:
        p.click("#bCh"); p.fill("#q", q); s = P.js("document.querySelector('#liste').innerText.replace(/\\n/g, ' | ')"); p.click("#liste button.l"); p.wait_for_function("__carte__.calme", timeout=30000); P.pret(); c = P.js("(() => { const V = __carte__.V, q = __carte__.versLL(V.x, V.y); return [q.la, q.lo, V.e]; })()"); dire(abs(c[0] - la) < 2e-5 and abs(c[1] - lo) < 3e-5 and c[2] < 3, f"« {q[:52]} » -> {s} ; la carte y est ({c[0]:.5f}, {c[1]:.5f})"); p.click("#point .x")
    for q, a in NON: p.click("#bCh"); p.fill("#q", q); s = P.js("document.querySelector('#liste').innerText"); dire(a in s and P.js("document.querySelectorAll('#liste button').length") == 0, f"« {q[:44]} » -> {s[:90]}"); p.click("#chercher .ferme")
    dire(not P.err, "console vide " + str(P.err[:3])); nav.close(); pw.stop()
def gestes():
    print("Gestes et repères"); pw, nav, voir = navig(); P = voir.Page(nav, 390, 844); p = P.p; c = P.ctx.new_cdp_session(p); V = lambda: P.js("(() => { const V = __carte__.V; return [V.x, V.y, V.e]; })()")
    def doigts(t, pts): c.send("Input.dispatchTouchEvent", {"type": t, "touchPoints": [{"x": x, "y": y, "id": k} for k, (x, y) in enumerate(pts)]})
    a = V(); doigts("touchStart", [(170, 420), (220, 420)])
    for k in range(1, 13): doigts("touchMove", [(170 - 9 * k, 420), (220 + 9 * k, 420)]); p.wait_for_timeout(16)
    doigts("touchEnd", []); P.pret(); b = V(); dire(3.5 < a[2] / b[2] < 6.5, f"écarter deux doigts : échelle {a[2]:.0f} -> {b[2]:.0f} m par px")
    a = V(); doigts("touchStart", [(200, 420)]); [(doigts("touchMove", [(200 - 8 * k, 420)]), p.wait_for_timeout(16)) for k in range(1, 11)]; doigts("touchEnd", []); P.pret(); b = V(); dire(b[0] - a[0] > 60 * a[2] and abs(b[2] - a[2]) < 1e-6, f"glisser : {(b[0] - a[0]) / a[2]:.0f} px, élan compris")
    P.js("__carte__.voler(131072,131072,600)"); P.pret(); a = V(); p.touchscreen.tap(200, 420); p.wait_for_timeout(90); p.touchscreen.tap(200, 420); P.pret(); b = V(); dire(2.3 < a[2] / b[2] < 2.9, f"toucher deux fois : échelle divisée par {a[2] / b[2]:.1f}")
    P.js("__carte__.voler(0,0,9999)"); P.pret(); q = P.js("(() => { const b = __carte__.parId['sambre-09'], i = b.p.length >> 2 << 1; return [__carte__.ecranX(b.p[i]), __carte__.ecranY(b.p[i + 1])]; })()"); p.touchscreen.tap(*q); p.wait_for_timeout(500); P.pret(); dire(p.inner_text("#titre") == "Sambre" and V()[2] < 60, "toucher la Sambre de loin : " + p.inner_text("#titre") + " / " + p.inner_text("#sous"))
    P.js("location.hash"); P.va(50.3637, 4.3331, 2); doigts("touchStart", [(195, 420)]); p.wait_for_timeout(750); doigts("touchEnd", []); P.pret(); dire(p.is_visible("#point"), "appui long : " + p.inner_text("#point b") + " / " + p.inner_text("#point small")); P.photo("e-point")
    p.click("#point .mots button:nth-child(2)"); p.fill("#point input", "Mon coin"); p.wait_for_timeout(200); P.photo("e-nommer"); p.click("#point form button"); P.pret(); a = P.js("['avis','go'].map(i => { const r = document.getElementById(i).getBoundingClientRect(); return [r.top, r.bottom]; })"); dire(a[0][1] <= a[1][0] or P.js("document.getElementById('go').hidden"), f"l'avis ne recouvre pas la 3D {a}"); dire(P.js("__carte__.reperes.length") == 1 and "Mon coin" in P.js("localStorage.getItem('carte.reperes')"), "repère gardé dans l'appareil : " + P.js("localStorage.getItem('carte.reperes')")); P.photo("e-repere")
    r = P.js("__carte__.lireReperes('Mon coin : 50.363700, 4.333100\\nBarrage: 50,2606 4,9122\\nn importe quoi\\n\\n50.5, 5.2')"); dire(len(r["ok"]) >= 2 and r["non"] == 1, f"coller des repères : {[o['n'] for o in r['ok']]}, {r['non']} ligne non lue")
    p.click("#bRep"); p.wait_for_timeout(250); P.photo("e-reperes"); p.click("#corpsRep .mots.gauche:last-of-type button:last-child") if False else p.get_by_text("Coller des repères").click(); p.fill("#corpsRep textarea", "Spot A : 50.40, 4.44\nSpot B : 50.46, 4.86"); p.get_by_text("Ajouter", exact=True).click(); dire(P.js("__carte__.reperes.length") == 3, "deux repères collés"); p.get_by_text("Supprimer").first.click(); dire(P.js("__carte__.reperes.length") == 2, "un repère supprimé"); p.click("#reperes .ferme")
    p.reload(); p.wait_for_function("window.__carte__"); dire(P.js("__carte__.reperes.length") == 2, "repères retrouvés après rechargement")
    P.va(50.4612, 4.8710, 1.6); h = P.js("[document.querySelector('#go a').href, document.querySelector('#go a').target, document.querySelector('#go a').rel, document.querySelector('#go').innerText]"); dire(h[0].endswith("RsBfkHDnHRJpjii7AioagA") and h[1:3] == ["_blank", "noopener"] and "Carte 3D" in h[3], "3D à Namur : " + h[0])
    # biefs entiers en 3D : à deux endroits de chaque bief, la bonne page et la bonne part
    faux = P.js("""() => { const B = window.BIEFS3D, bad = []; let n = 0; if (!B) return [0, ["pas de BIEFS3D"]];
      for (const id in B.biefs) for (const k of [.27, .77]) { const b = __carte__.parId[id], p = b.p, N = (B.biefs[id][1] || []).length; let L = 0; for (let i = 0; i + 3 < p.length; i += 2) L += Math.hypot(p[i+2]-p[i], p[i+3]-p[i+1]); let l = 0, x, y;
        for (let i = 0; i + 3 < p.length; i += 2) { const h = Math.hypot(p[i+2]-p[i], p[i+3]-p[i+1]); if (l + h >= k * L) { const q = (k * L - l) / h; x = p[i] + q * (p[i+2]-p[i]); y = p[i+1] + q * (p[i+3]-p[i+1]); break; } l += h; }
        const V = __carte__.V; V.x = x; V.y = y; V.e = 1.2; __carte__.situer(true); const a = document.querySelector('#go a'), lib = document.querySelector('#go b').textContent, veut = B.pages[B.biefs[id][0]] + '#' + id + (N ? '-' + (Math.floor(k * N) + 1) : '') + '-3d'; n++;
        if (!a || a.href !== veut || lib !== 'Carte 3D') { const f = (window.LIEUX3D || []).some(o => a && a.href === o.lien); if (!f) bad.push([id, k, a && a.href, veut]); } } return [n, bad]; }""")
    dire(faux[0] > 0 and not faux[1], f"biefs en 3D : {faux[0]} endroits essayés, {str(faux[1])[:300]}")
    P.va(50.3725, 4.345, 1.7); h = P.js("[document.querySelector('#go a').href, document.querySelector('#go').innerText]"); dire("3D à venir" in h[1] and "#gps=50.3" in h[0], "3D à venir : " + h[0][:260])
    dire(not P.err, "console vide " + str(P.err[:3])); nav.close(); pw.stop()
ETATS = {"ouverture": "", "loin": "va:50.385,4.36,38", "fond": "va:50.372,4.342,1.7", "namur": "va:50.4612,4.8710,1.6", "lac": "va:50.19,4.39,9", "long": "va:50.655,5.633,6", "non": "va:50.4545,3.690,5", "point": "pt", "ch-r": "ch:", "ch-c": "ch:c", "ch-q": "q:land", "ch-xy": "q:48.8566, 2.3522", "rep": "rep", "aide": "aide"}
def mise():
    print("Mise en page : textes coupés, hors de l'écran ou superposés"); pw, nav, voir = navig(); noms = []
    for (w, h) in ((390, 844), (320, 568), (844, 390), (1280, 800)):
        for lg in ("fr", "en"):
            P = voir.Page(nav, w, h, lg); p = P.p; P.js("localStorage.setItem('carte.reperes', JSON.stringify([{n:'Sous le pont de Landelies, rive gauche',la:50.3765,lo:4.3502},{n:'Repère 2',la:50.4612,lo:4.8710}]))"); p.reload(); p.wait_for_function("window.__carte__ && document.fonts.status==='loaded'"); P.pret(); mal = []
            for n, e in ETATS.items():
                if e.startswith("va:"): P.va(*map(float, e[3:].split(",")))
                if e == "pt": P.js("__carte__.pointer(__carte__.V.x, __carte__.V.y)"); P.pret()
                if e.startswith("ch:"): p.click("#bCh"); e[3:] and p.click("#onglets [data-f=" + e[3:] + "]")
                if e.startswith("q:"): p.click("#bCh"); p.fill("#q", e[2:])
                if e == "rep": p.click("#bRep")
                if e == "aide": p.click("#bAide")
                p.wait_for_timeout(120); P.photo(f"e-{w}-{lg}-{n}"); noms.append(f"e-{w}-{lg}-{n}")
                m = P.js("""() => { const M = [], W = innerWidth, H = innerHeight, vu = e => { const s = getComputedStyle(e); return s.visibility !== 'hidden' && s.display !== 'none' && e.offsetParent !== null; }, B = [];
                  const ec = [...document.querySelectorAll('.ecran')].find(e => !e.hidden), racine = ec || document.body;
                  for (const e of racine.querySelectorAll('h1,h2,h3,p,small,b,u,button,input,li,a')) { if (!vu(e) || e.id === 'avis' || !ec && e.closest('.ecran')) continue; if (e.scrollWidth > e.clientWidth + 1 && e.clientWidth && getComputedStyle(e).display !== 'inline' && e.tagName !== 'INPUT') M.push('coupé ' + (e.id || e.textContent).slice(0, 30)); const r = e.getBoundingClientRect(); if (r.width && (r.left < -1 || r.right > W + 1) || !ec && r.width && (r.top < -1 || r.bottom > H + 1)) M.push('dehors ' + (e.id || e.textContent).slice(0, 30)); }
                  const f = ec ? [...ec.querySelectorAll('header h2, header button, #q, #onglets button')] : [...document.querySelectorAll('#titre,#sous,#legende,#langue,#familles button,#go b,#go u,#go small,#point b,#point small,#point button,nav button,#credit')];
                  for (const e of f) if (vu(e) && e.textContent.trim() + e.tagName !== '') { const g = document.createRange(); g.selectNodeContents(e); let r = g.getBoundingClientRect(); if (e.tagName === 'INPUT' || e.id === 'legende') r = e.getBoundingClientRect(); if (r.width) B.push([e.id || e.textContent.slice(0, 20), r]); }
                  for (let i = 0; i < B.length; i++) for (let j = i + 1; j < B.length; j++) { const a = B[i][1], b = B[j][1]; if (a.left < b.right - 1 && b.left < a.right - 1 && a.top < b.bottom - 2 && b.top < a.bottom - 2) M.push('superposé ' + B[i][0] + ' / ' + B[j][0]); }
                  const q = __carte__.pris, z = __carte__.reserve; let c = 0; for (let i = 0; i < q.length; i++) for (let j = Math.max(z, i + 1); j < q.length; j++) if (q[i][0] < q[j][2] - 3 && q[j][0] < q[i][2] - 3 && q[i][1] < q[j][3] - 3 && q[j][1] < q[i][3] - 3) c++; if (!ec && c > 0) M.push('noms de carte superposés : ' + c); return M; }""")
                mal += [f"{n} : {x}" for x in m]
                for s in ("#point .x",) + tuple(f"#{i} .ferme" for i in ("chercher", "reperes", "aide")):
                    if p.is_visible(s): p.click(s)
            dire(not mal and not P.err, f"{w}x{h} {lg} : {len(ETATS)} écrans {mal[:8]} {P.err[:2]}"); P.ctx.close()
    nav.close(); pw.stop()
    for w, lg in [(w, l) for w in (390, 320, 844, 1280) for l in ("fr", "en")]:
        voir.planche([n for n in noms if n.startswith(f"e-{w}-{lg}-")], f"planche-{w}-{lg}", {390: 700, 320: 568, 844: 330, 1280: 480}[w], {390: 7, 320: 7, 844: 3, 1280: 3}[w])
def poids():
    print("Poids"); f = [os.path.join(d, x) for d, _, X in os.walk(SITE) for x in X]; o = [os.path.getsize(x) for x in f]; dire(len(f) <= 700 and sum(o) <= 130e6 and max(o) < 32e6, f"{len(f)} fichiers, {sum(o) / 1e6:.1f} Mo, le plus gros {max(o) / 1e6:.1f} Mo ({os.path.basename(f[int(np.argmax(o))])})")
    s = "".join(open(f"{SITE}/{x}", encoding="utf-8").read() for x in ("index.html", "carte.js", "chercher.js", "textes.js", "lieux3d.js", "relief.js")); dire(not re.search(r"\bfetch\(|XMLHttpRequest|window\.open|bot\d{6}|api\.telegram", s), "ni fetch, ni window.open, ni jeton"); m = [k for n in CAR["photo"] + CAR["fond"] for k in range((len(n["p"]) // 2 + n["n"] ** 2 - 1) // n["n"] ** 2) if not os.path.isfile(f"{SITE}/c/{n['nom']}-{k}.webp")]; dire(not m, "toutes les planches de l'index existent"); dire("habituel" not in s and "Clément" not in s, "ni « habituel », ni prénom")
for q in quoi: globals()[q]()
print("\nRATÉS :", len(RATES)); [print("  -", r) for r in RATES]; sys.exit(1 if RATES else 0)
