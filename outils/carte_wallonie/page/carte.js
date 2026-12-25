/* Carte de Wallonie : moteur (canvas), titre, 3D, recherche, repères. Coordonnées internes : mètres Lambert 72 depuis le coin (x0, y0), y vers le bas. */
(function () {
"use strict";
const C = window.CARTE, G = window.CARREAUX, L3 = window.LIEUX3D || [], B3 = window.BIEFS3D || { pages: {}, biefs: {} }, Q = window.CHERCHER, TX = window.TEXTES;
const $ = i => document.getElementById(i), cv = $("carte"); let cx = cv.getContext("2d", { alpha: false });
const COUL = { r: "#a9dcff", c: "#f5be68", l: "#78f0c4" }, NUIT = "#0b0f14", POLICE = '"Schibsted Grotesk","Helvetica Neue",Helvetica,Arial,sans-serif';
const FORM = "https://htmlpreview.github.io/?https://github.com/clem-tried-it/Guide-peche/blob/formulaire/demande-spot.html", PAGES = "https://htmlpreview.github.io/?https://github.com/clem-tried-it/Guide-peche/blob/debits/";
const FOND = 13, LIGNE = 26, PRES = 7;                                  // m par pixel : fond visible, début du passage ligne -> fond, 3D proposée
const garde = { lire(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }, ecrire(k, v) { try { localStorage.setItem(k, v); return true; } catch (e) { return false; } } };
let lang = garde.lire("carte.langue") || ((navigator.language || "fr").toLowerCase().startsWith("fr") ? "fr" : "en"); if (!TX[lang]) lang = "fr";
const fin = s => lang === "fr" ? s.replace(/ ([:;?!»])/g, "\u00a0$1").replace(/« /g, "«\u00a0") : s;   // espaces insécables
const t = (k, o) => fin(TX[lang][k]).replace(/\{(\w+)\}/g, (_, x) => o[x]);
const nb = (x, d) => { const s = x.toFixed(d); return lang === "fr" ? s.replace(".", ",") : s; };
const km = x => nb(x, 1) + "\u00a0km", borne = (x, a, b) => Math.max(a, Math.min(b, x)), pente = (x, a, b) => borne((x - a) / (b - a), 0, 1);
const calme = window.matchMedia && matchMedia("(prefers-reduced-motion:reduce)").matches;

/* ------------------------------------------------ données */
const deplier = d => { const r = new Float64Array(d.length); let x = 0, y = 0; for (let i = 0; i < d.length; i += 2) { r[i] = x += d[i]; r[i + 1] = y += d[i + 1]; } return r; };
const boite = l => { const b = [1e9, 1e9, -1e9, -1e9]; for (const p of l) for (let i = 0; i < p.length; i += 2) { b[0] = Math.min(b[0], p[i]); b[1] = Math.min(b[1], p[i + 1]); b[2] = Math.max(b[2], p[i]); b[3] = Math.max(b[3], p[i + 1]); } return b; };
const chemin = (l, ferme) => { const c = new Path2D(); for (const p of l) { c.moveTo(p[0], p[1]); for (let i = 2; i < p.length; i += 2) c.lineTo(p[i], p[i + 1]); if (ferme) c.closePath(); } return c; };
const BIEFS = [];
for (const v of C.voies) { v.g = "voie"; for (const b of v.biefs) { b.p = deplier(b.p); b.v = v; b.g = "bief"; b.bb = boite([b.p]); b.chemin = chemin([b.p]); BIEFS.push(b); } v.bb = boite(v.biefs.map(b => b.p)); v.mesure = v.biefs.some(b => b.m); }
for (const l of C.lacs) { l.g = "lac"; l.f = "l"; l.p = l.p.map(deplier); l.chemin = chemin(l.p, true); }
const REGION = C.region.map(deplier), RB = boite(REGION);
const lieu = s => s.split("\n").map(x => { const c = x.split("\t"); return { n: c[0], g: "v" + c[1], k: Q.norme(c[0]), x: +c[2], y: +c[3], c: +c[4], e: +c[5] }; });
const LIEUX = lieu(C.lieux); C.lieux = null; let DITS = [];
const OUV = C.ouvrages.map(o => ({ n: o[0], g: "ouv", k: Q.norme(o[0]), t: o[1], x: o[2], y: o[3], v: C.voies[o[4]], num: o[5], des: o[6] }));
const base = (a, b, c) => { let s = 0, n = 0, p = 1; for (let i = 0; i < 6; i++) { let q = p; for (let j = 0; j < 6 - i; j++) { s += c[n++] * q; q *= b; } p *= a; } return s; };
const versLL = (x, y) => { const a = x / 131072 - 1, b = y / 131072 - 1; return { la: base(a, b, C.proj.ll[0]), lo: base(a, b, C.proj.ll[1]) }; };
const versXY = (la, lo) => { const a = la - 50.2, b = lo - 4.6; return { x: base(a, b, C.proj.xy[0]), y: base(a, b, C.proj.xy[1]) }; };
const dedans = (P, x, y) => { let r = false; for (const p of P) for (let i = 0, j = p.length - 2; i < p.length; j = i, i += 2) if ((p[i + 1] > y) !== (p[j + 1] > y) && x < (p[j] - p[i]) * (y - p[i + 1]) / (p[j + 1] - p[i + 1]) + p[i]) r = !r; return r; };
const surLigne = (p, x, y) => { let d = Infinity, X = 0, Y = 0; for (let i = 0; i + 3 < p.length; i += 2) { const ax = p[i], ay = p[i + 1], ux = p[i + 2] - ax, uy = p[i + 3] - ay, L = ux * ux + uy * uy, k = L ? borne(((x - ax) * ux + (y - ay) * uy) / L, 0, 1) : 0, qx = ax + k * ux, qy = ay + k * uy, e = (x - qx) ** 2 + (y - qy) ** 2; if (e < d) { d = e; X = qx; Y = qy; } } return { d: Math.sqrt(d), x: X, y: Y }; };
const horsBoite = (b, x, y) => Math.hypot(Math.max(b[0] - x, 0, x - b[2]), Math.max(b[1] - y, 0, y - b[3]));
/* voie, bief ou lac le plus proche d'un point ; f : une seule famille */
function proche(x, y, f) {
  let r = { d: Infinity };
  for (const l of C.lacs) { if (f && f !== "l") break; if (horsBoite(l.bb, x, y) >= r.d) continue; if (dedans(l.p, x, y)) return { d: 0, x, y, o: l, lac: l }; for (const p of l.p) { const q = surLigne(p, x, y); if (q.d < r.d) r = { ...q, o: l, lac: l }; } }
  for (const b of BIEFS) { if (f && b.v.f !== f || horsBoite(b.bb, x, y) >= r.d) continue; const q = surLigne(b.p, x, y); if (q.d < r.d) r = { ...q, o: b.v, bief: b }; }
  return r;
}

/* ------------------------------------------------ vue */
let W = 0, H = 0, R = 1, E0 = 700, FX = 131072, FY = 131072;            // taille en px, densité, échelle « toute la Wallonie » et son centre
const V = { x: 131072, y: 131072, e: 700 }, EMIN = .04;          // au plus près : 4 cm par px, une douzaine de px par mesure du relevé
let famille = null, prevu = 0, vol = null;
const demande = () => { if (!prevu) prevu = requestAnimationFrame(dessiner); };
function mesurer() {
  const loin = !W || V.e > E0 * .98; W = innerWidth; H = innerHeight; R = Math.min(devicePixelRatio || 1, 3); while (W * H * R * R > 15.5e6) R *= .95;
  cv.width = Math.round(W * R); cv.height = Math.round(H * R); zones();
  const m = W < 700 ? 8 : 30, haut = Z.haut + 6, bas = Z.bas + 6; E0 = Math.max((RB[2] - RB[0]) / (W - 2 * m), (RB[3] - RB[1]) / Math.max(80, H - haut - bas)); FX = (RB[0] + RB[2]) / 2;
  FY = (RB[1] + RB[3]) / 2 + E0 * (H / 2 - (haut + (H - haut - bas) * (H > W * 1.4 ? .56 : .5)));
  if (loin) { V.x = FX; V.y = FY; V.e = E0; } limiter(); demande();
}
function limiter() { V.e = borne(V.e, EMIN, E0 * 1.12); const k = pente(V.e, E0 * .55, E0), a = (RB[2] - RB[0]) / 2 * (1 - k), b = (RB[3] - RB[1]) / 2 * (1 - k), X = (RB[0] + RB[2]) / 2 * (1 - k) + FX * k, Y = (RB[1] + RB[3]) / 2 * (1 - k) + FY * k; V.x = borne(V.x, X - a, X + a); V.y = borne(V.y, Y - b, Y + b); }
const ecranX = x => (x - V.x) / V.e + W / 2, ecranY = y => (y - V.y) / V.e + H / 2, mondeX = x => V.x + (x - W / 2) * V.e, mondeY = y => V.y + (y - H / 2) * V.e;
/* vol d'un endroit à l'autre (van Wijk et Nuij) */
function voler(x, y, e, ms) {
  e = borne(e, EMIN, E0); arreter(); const x0 = V.x, y0 = V.y, w0 = V.e * W, w1 = e * W, d = Math.hypot(x - x0, y - y0), ro = 1.35;
  if (calme) { V.x = x; V.y = y; V.e = e; limiter(); demande(); return; }
  let S, u, w;
  if (d < 1e-3 * w0) { S = Math.abs(Math.log(w1 / w0)) / ro; const s = w1 < w0 ? -1 : 1; u = () => 0; w = a => w0 * Math.exp(s * ro * a); }
  else { const b0 = (w1 * w1 - w0 * w0 + ro ** 4 * d * d) / (2 * w0 * ro * ro * d), b1 = (w1 * w1 - w0 * w0 - ro ** 4 * d * d) / (2 * w1 * ro * ro * d), r0 = Math.log(Math.sqrt(b0 * b0 + 1) - b0), r1 = Math.log(Math.sqrt(b1 * b1 + 1) - b1); S = (r1 - r0) / ro;
    w = a => w0 * Math.cosh(r0) / Math.cosh(ro * a + r0); u = a => w0 / (ro * ro) * (Math.cosh(r0) * Math.tanh(ro * a + r0) - Math.sinh(r0)) / d; }
  const T = ms || borne(S * 620, 350, 2600), t0 = performance.now();
  vol = n => { let k = borne((n - t0) / T, 0, 1); k = k < .5 ? 2 * k * k : 1 - 2 * (1 - k) ** 2; const s = u(k * S); V.x = x0 + (x - x0) * s; V.y = y0 + (y - y0) * s; V.e = w(k * S) / W; if (k >= 1) { V.x = x; V.y = y; V.e = e; vol = null; } limiter(); };
  demande();
}
const arreter = () => { vol = null; elan = null; };
/* échelle des couleurs en rivière et en canal : 1,5 m de part et d'autre du fond médian, resserrée de près selon le relief du bief regardé (0,5 m dans un canal plat) ; la légende suit */
let serrage = .5, serrant = 0; const serre = doux => { if (!NIV.pres || RELIEF.mort) return 1.5; const x = (doux ? serrant : serrage), e = x + (1.5 - x) * borne(Math.log(V.e / .2) / Math.log(3), 0, 1); return doux ? e : Math.round(10 * e) / 10; };
/* m par px pour que la voie d'eau remplisse environ un quart de l'écran */
const LARG = G.larg || {}, juste = p => p && p.bief ? borne(4 * (LARG[p.bief.id] || 40) / Math.min(W, H), .16, 2) : 1.6, versPoint = (x, y) => { const p = proche(x, y); return p.d < 150 ? borne(juste(p) * 1.5, .3, 2) : 2; };
function cadrer(b, marge) { const e = Math.max((b[2] - b[0]) / Math.max(60, W - 2 * (marge || 30)), (b[3] - b[1]) / Math.max(60, H - Z.haut - Z.bas - 30)); const y = (b[1] + b[3]) / 2; voler((b[0] + b[2]) / 2, y + e * (Z.bas - Z.haut) / 2, Math.max(e, 1.6)); }
function versBief(b) { const p = b.p, i = (p.length >> 2) << 1; b.bb[2] - b.bb[0] + b.bb[3] - b.bb[1] < FOND * W ? cadrer(b.bb) : voler(p[i], p[i + 1], FOND * .9); }

/* ------------------------------------------------ images */
/* niveau d'images qui convient au zoom : le plus grossier qui reste net à l'écran (deux niveaux peuvent être séparés d'un facteur 2 ou 4) */
const niveau = (T, net) => { let k = T.length - 1; while (k > 0 && T[k - 1].m <= V.e / R * net * Math.sqrt(T[k - 1].m / T[k].m / 2)) k--; return k; };
const lireNiveau = (n, f) => { const ou = new Map(), p = n.p; if (n.d) { for (let k = 2; k < p.length; k++) p[k] += p[k - 2]; n.d = 0; } for (let k = 0; k < p.length; k += 2) ou.set(p[k] * 8192 + p[k + 1], k >> 1); return { ...n, L: n.c * n.m, ou, w: n.c + 2 * n.g, fond: f === "fond" }; };
const NIV = {}; for (const f of ["photo", "fond"]) NIV[f] = G[f].map(n => lireNiveau(n, f));
/* de près, le fond n'est plus une image : relief.js le calcule à partir des mesures (sinon, on garde les images) */
if (G.relief && window.RELIEF) { const n = lireNiveau(G.relief, "fond"); n.rel = 1; if (RELIEF.ouvrir(n, () => { for (const [c, p] of PL) if (c.startsWith(n.nom + "-")) { RELIEF.oublier(p); PL.delete(c); } demande(); })) NIV.pres = [...NIV.fond, n]; }
const PL = new Map(), MPX = Math.min(W, H) < 700 || /iPhone|iPad|Android/.test(navigator.userAgent) ? 72 : 130; let encours = 0, tour = 0, attente = [];
function planche(N, a) {
  const c = N.nom + "-" + a; let p = PL.get(c);
  if (!p) { p = { c, im: null, ok: 0, essais: 0, px: N.n * N.n * N.w * N.w / 1e6 }; PL.set(c, p); }
  p.vu = tour; if (!p.im && !p.ko) attente.push(p); return p;
}
function charger() {
  attente.sort((a, b) => a.rang - b.rang);
  for (const p of attente) { if (encours >= 6) break; if (p.im) continue; encours++; const im = p.im = new Image(); im.decoding = "async";
    const fini = () => { encours--; if (p.im === im) { p.ok = performance.now(); } demande(); }, rate = () => { encours--; p.im = null; if (++p.essais > 2) p.ko = true; else setTimeout(demande, 600 * p.essais); };
    im.onload = () => im.decode ? im.decode().then(fini, fini) : fini(); im.onerror = rate; im.src = "c/" + p.c + ".webp"; }
  attente = []; let s = 0; for (const p of PL.values()) if (p.im) s += p.px;
  if (s > MPX) for (const p of [...PL.values()].filter(p => p.im && p.ok && p.vu < tour).sort((a, b) => a.vu - b.vu)) { p.im.onload = p.im.onerror = null; p.im.src = ""; if (p.tex) RELIEF.oublier(p); PL.delete(p.c); s -= p.px; if (s <= MPX * .85) break; }
}
let fondu = false;
const voile = p => { if (!p.ok) return 0; const k = calme ? 1 : borne((performance.now() - p.ok) / 160, 0, 1); if (k < 1) fondu = true; return k; };
const bornes = N => [Math.floor(mondeX(0) / N.L), Math.floor(mondeX(W) / N.L), Math.floor(mondeY(0) / N.L), Math.floor(mondeY(H) / N.L)];
/* en mouvement, le calcul se fait à 60 % de la définition ; à l'arrêt, à 100 % */
let geste = 0, reveil = 0, pas = 0; const allure = () => vol || elan || performance.now() - geste < 140 ? .6 : 1, bouger = () => { geste = performance.now(); clearTimeout(reveil); reveil = setTimeout(demande, 170); };
function photos() {
  const T = NIV.photo, k = niveau(T, 1.5);
  /* demander le niveau voulu et tous ceux du dessous ; dessiner à partir du plus fin qui couvre déjà tout l'écran */
  let bas = 0;
  for (let n = k; n >= 0; n--) { const N = T[n], [a, b, c, d] = bornes(N); let plein = true; for (let j = c; j <= d; j++) for (let i = a; i <= b; i++) { const q = N.ou.get(i * 8192 + j); if (q === undefined) { plein = false; continue; } const p = planche(N, q / (N.n * N.n) | 0); p.rang = n === 0 ? -2 : k - n; if (voile(p) < 1) plein = false; } if (plein) { bas = n; break; } }
  const tout = () => { for (let n = bas; n <= k; n++) { const N = T[n], [a, b, c, d] = bornes(N); for (let j = c; j <= d; j++) for (let i = a; i <= b; i++) pave(N, i, j, 1); } cx.globalAlpha = 1; };
  /* au-delà de la finesse de la photo : la même peinture, à sa taille propre, que relief.js redessine à la taille de l'écran */
  const m = T[k].m, mpp = V.e / R; if (NIV.pres && m < 1 && mpp < m * .7 && RELIEF.photo(cx, cv.width, cv.height, allure(), m, V.x - W / 2 * V.e, V.y - H / 2 * V.e, mpp, (x, i0, j0, w, h) => { const garde = [cx, px]; cx = x; pas = m; px = (q, o) => Math.round(q / m) - (o === V.x ? i0 : j0); cx.globalAlpha = 1; cx.fillStyle = NUIT; cx.fillRect(0, 0, w, h); cx.imageSmoothingQuality = "high"; tout(); [cx, px] = garde; pas = 0; })) return;
  tout();
}
let px = (x, o, t) => Math.round(((x - o) / V.e + t / 2) * R);
function pave(N, i, j, al) {
  const q = N.ou.get(i * 8192 + j); if (q === undefined) return false; const n = N.n, p = PL.get(N.nom + "-" + (q / (n * n) | 0)), v = p ? voile(p) : 0; if (!v) return false;
  const k = q % (n * n), a = px(i * N.L, V.x, W), b = px(j * N.L, V.y, H), c = px((i + 1) * N.L, V.x, W), d = px((j + 1) * N.L, V.y, H);
  const u = k % n * N.w + N.g, w = (k / n | 0) * N.w + N.g, z = N.m / (pas || V.e / R); cx.globalAlpha = v * al;
  if (z > 2 && N.g && v * al === 1) { const f = .5, h = f * (c - a) / N.c; cx.drawImage(p.im, u - f, w - f, N.c + 2 * f, N.c + 2 * f, a - h, b - h, c - a + 2 * h, d - b + 2 * h); }   // agrandi : une demi-maille de plus de chaque côté, pour que le passage d'un pavé à l'autre soit aussi doux qu'à l'intérieur
  else cx.drawImage(p.im, u, w, N.c, N.c, a, b, c - a, d - b);
  return v === 1;
}
function fonds() {
  const ar = 1 - pente(V.e, FOND, LIGNE), al = 1 - pente(V.e, 45, 80); if (al <= 0) return; const T = NIV.pres && !RELIEF.mort ? NIV.pres : NIV.fond, k = niveau(T, 1.1);
  const N = T[k], [a, b, c, d] = bornes(N); let permis = true; cx.imageSmoothingQuality = "high"; if (N.rel) RELIEF.debut(cv.width, cv.height, allure());
  for (let j = c; j <= d; j++) for (let i = a; i <= b; i++) {
    const q = N.ou.get(i * 8192 + j); if (q === undefined) continue; const lac = q >= N.lac, f = lac ? al : ar; if (f <= 0) continue;
    const p = planche(N, q / (N.n * N.n) | 0); p.rang = -1; if (N.rel && !p.tex) { if (p.ok && !permis) fondu = true; if (RELIEF.envoyer(p, q / (N.n * N.n) | 0, permis)) permis = false; else if (RELIEF.mort) fondu = true; } const pret = !N.rel || p.tex, plein = pret && voile(p) === 1;
    if (!plein) for (let s = 1; s <= 3 && k - s >= 0; s++) { const M = T[k - s], u = i >> s, w = j >> s, z = M.ou.get(u * 8192 + w); if (z === undefined) break; const r = PL.get(M.nom + "-" + (z / (M.n * M.n) | 0)); if (!r || !r.ok) { if (s === 2) { const y = planche(M, z / (M.n * M.n) | 0); y.rang = -1.5; } continue; }
      r.vu = tour; const e = z % (M.n * M.n), g = M.c >> s, x0 = px(i * N.L, V.x, W), y0 = px(j * N.L, V.y, H); cx.globalAlpha = f * (1 - (pret ? voile(p) : 0)); cx.drawImage(r.im, e % M.n * M.w + M.g + (i - (u << s)) * g, (e / M.n | 0) * M.w + M.g + (j - (w << s)) * g, g, g, x0, y0, px((i + 1) * N.L, V.x, W) - x0, px((j + 1) * N.L, V.y, H) - y0); break; }
    if (!N.rel) pave(N, i, j, f);
    else if (pret) { const x0 = px(i * N.L, V.x, W), y0 = px(j * N.L, V.y, H), x1 = px((i + 1) * N.L, V.x, W), y1 = px((j + 1) * N.L, V.y, H), cp = V.e / R / N.m, U = (x, o, c, t) => ((x / R - t / 2) * V.e + c - o * N.L) / N.m;   // bords arrondis au pixel, relief placé exactement
      RELIEF.pave(p, q, x0, y0, x1, y1, U(x0, i, V.x, W), U(y0, j, V.y, H), U(x1, i, V.x, W), U(y1, j, V.y, H), serre(1) / 1.5, (lac ? 2 : 1) * (1.35 + 1.1 * (1 - pente(V.e, .12, 1))), f * voile(p), cp, (i % 8) * 128, (j % 8) * 128); }
  }
  if (N.rel) { cx.globalAlpha = 1; RELIEF.fin(cx, cv.width, cv.height); }
  cx.globalAlpha = 1; cx.imageSmoothingQuality = "low";
}
function lignes() {
  const f = pente(V.e, FOND, LIGNE), l = Math.log(V.e / 38) / Math.log(E0 / 38), ep = V.e > 38 ? 4 - 1.9 * borne(l, 0, 1) : 4, k = R / V.e, x0 = mondeX(0), y0 = mondeY(0), x1 = mondeX(W), y1 = mondeY(H);
  cx.setTransform(k, 0, 0, k, (W / 2 - V.x / V.e) * R, (H / 2 - V.y / V.e) * R); cx.lineJoin = cx.lineCap = "round";
  const vus = BIEFS.filter(b => b.bb[0] < x1 && b.bb[2] > x0 && b.bb[1] < y1 && b.bb[3] > y0);
  for (const passe of [0, 1]) for (const fam of ["c", "r"]) for (const b of vus) {
    if (b.v.f !== fam) continue; const a = (b.m ? f : Math.max(f, .75)) * (famille && famille !== fam && V.e > E0 * .3 ? .16 : 1); if (a <= 0) continue;
    cx.globalAlpha = passe ? a : a * .5; cx.strokeStyle = passe ? COUL[fam] : "#05080b"; cx.lineWidth = (ep + (passe ? 0 : 2.4)) * V.e; if (!b.m && V.e < LIGNE) cx.setLineDash([9 * V.e, 8 * V.e]); cx.stroke(b.chemin); cx.setLineDash([]);
  }
  const g = pente(V.e, 45, 80); if (g > 0) for (const L of C.lacs) { cx.globalAlpha = g * (famille && famille !== "l" && V.e > E0 * .3 ? .16 : 1); cx.fillStyle = cx.strokeStyle = COUL.l; cx.lineWidth = borne(V.e / 160, .6, 3.4) * V.e; cx.fill(L.chemin); cx.stroke(L.chemin); }
  cx.setTransform(1, 0, 0, 1, 0, 0); cx.globalAlpha = 1;
}

/* ------------------------------------------------ noms posés sur la carte */
const Z = { haut: 100, bas: 130, r: [] }; let pris = [];
function zones() { const r = []; for (const e of [$("maison"), $("titre"), $("sous"), $("legende"), $("langue"), $("familles"), $("go"), $("point"), $("regle"), document.querySelector("nav"), $("credit")]) if (e && !e.hidden && e.offsetParent !== null && e.textContent.trim()) { const g = document.createRange(); g.selectNodeContents(e); const b = g.getBoundingClientRect(), c = e.id === "legende" ? e.getBoundingClientRect() : b; if (b.width) r.push([c.left - 6, c.top - 4, c.right + 6, c.bottom + 4]); }
  Z.r = r; Z.haut = $("sous").getBoundingClientRect().bottom + 4; Z.bas = H - $("pied").getBoundingClientRect().top; }
const libre = r => r[0] > 2 && r[1] > 2 && r[2] < W - 2 && r[3] < H - 2 && !pris.some(q => q[0] < r[2] && q[2] > r[0] && q[1] < r[3] && q[3] > r[1]);
const larg = new Map(), mesure = (s, f) => { const k = f + s; let w = larg.get(k); if (w === undefined) { cx.font = f; w = cx.measureText(s).width; if (larg.size > 6000) larg.clear(); larg.set(k, w); } return w; };
function ecrire(s, x, y, f, c, halo) { cx.font = f; cx.lineWidth = halo || 3.5; cx.strokeStyle = "rgba(8,12,16,.86)"; cx.strokeText(s, x, y); cx.fillStyle = c; cx.fillText(s, x, y); }
/* pose un nom près d'un point : la première des places libres ; places = "c" dessous, "d" droite, "g" gauche, "h" dessus */
function poser(s, x, y, t, gras, c, places, ec) {
  const f = `${gras ? 600 : 400} ${t}px ${POLICE}`, w = mesure(s, f), h = t * 1.1; ec = ec === undefined ? 6 : ec;
  for (const p of places) { const a = p === "d" ? x + ec : p === "g" ? x - ec - w : x - w / 2, b = p === "h" ? y - ec : p === "b" ? y + ec + h * .85 : p === "c" ? y + h * .34 : y + h * .34, r = [a - 3, b - h, a + w + 3, b + h * .32]; if (libre(r)) { pris.push(r); ecrire(s, a, b, f, c); return true; } }
  return false;
}
const ENTETE = [["lys-petit-gabarit", "Lys", "Lys", 14.1], ["haut-escaut", "Escaut", "Scheldt", 44.8], ["nimy-blaton-peronnes", 0, 0, 60.9], ["blaton-ath", 0, 0, 71.6], ["dendre", 0, 0, 79.6], ["centre-grand-gabarit", "Canal du Centre", "Canal du Centre", 96.3], ["charleroi-bruxelles", 0, 0, 111], ["sambre", 0, 0, 134.4], ["meuse", 0, 0, 175.9], ["canal-albert", 0, 0, 203.3]];
const parId = {}; for (const v of C.voies) parId[v.id] = v; for (const l of C.lacs) parId[l.id] = l; for (const b of BIEFS) parId[b.id] = b;
for (const e of ENTETE) { const v = parId[e[0]]; let d = 1e9, y = 1e9; for (const b of v.biefs) for (let i = 0; i < b.p.length; i += 2) { const q = Math.abs(b.p[i] - e[3] * 1000); if (q < d - 700 || q < d + 700 && b.p[i + 1] < y) { d = Math.min(d, q); y = b.p[i + 1]; e.x = b.p[i]; e.y = y; } } e.v = v; }
const LACSLOIN = [["Lacs de l’Eau d’Heure", "Eau d’Heure lakes", "lac-plate-taille"], ["Lac du Ry de Rome", "Ry de Rome lake", "lac-ry-de-rome"], ["Nisramont", "Nisramont", "lac-nisramont"], ["La Gileppe", "La Gileppe", "lac-gileppe"], ["Eupen", "Eupen", "lac-eupen"]].map(e => ({ fr: e[0], en: e[1], l: parId[e[2]], x: (parId[e[2]].bb[0] + parId[e[2]].bb[2]) / 2, y: (parId[e[2]].bb[1] + parId[e[2]].bb[3]) / 2, h: parId[e[2]].bb[1], b: parId[e[2]].bb[3] }));
const teinte = f => famille && famille !== f ? 0 : 1;
function ouverture(op, villes) {                                                 // les noms du premier écran, avec leurs traits de rappel
  const f = `600 ${W < 350 ? 12 : W > 900 ? 15 : 13.5}px ${POLICE}`, vv = ENTETE.filter(e => teinte(e.v.f)), nom = e => lang === "fr" ? e[1] || e.v.nom.fr : e[2] || e.v.nom.en, trait = (x, a, b, c) => { cx.globalAlpha = op * .55; cx.strokeStyle = c; cx.lineWidth = 1; cx.beginPath(); cx.moveTo(x, a); cx.lineTo(x, b); cx.stroke(); cx.globalAlpha = op; };
  const y0 = Z.haut + 22, yC = Math.min(...vv.map(e => ecranY(e.y))), pas = Math.min(W > 900 ? 22 : 19, (yC - 12 - y0) / Math.max(1, vv.length - 1)), L = [];
  cx.globalAlpha = op; if (pas < 15.5) villes();
  if (vv.length && pas >= 15.5) { let r = 0; vv.forEach((e, i) => { const x = ecranX(e.x), s = nom(e), w = mesure(s, f), a = L[i - 1]; if (a && a.x + 5 + a.w + 10 < x) r--; let tx = x + 5; if (tx + w > W - 4) tx = W - 4 - w; L.push({ e, x, s, w, y: y0 + pas * r, tx, bout: tx < x + 5 }); r++; });
    for (const l of L) { const haut = l.bout ? l.y + 5 : l.y - 9; trait(l.x, haut, ecranY(l.e.y) - 2, COUL[l.e.v.f]); } for (const l of L) { ecrire(l.s, l.tx, l.y, f, COUL[l.e.v.f]); pris.push([l.tx - 3, l.y - 13, l.tx + l.w + 3, l.y + 5]); }
  } else for (const e of [...vv].sort((a, b) => b.v.km - a.v.km)) poser(nom(e), ecranX(e.x), ecranY(e.y), W > 900 ? 14 : 12.5, 1, COUL[e.v.f], "hdgb", 7);
  if (teinte("l")) for (const l of LACSLOIN) { const x = ecranX(l.x), h = ecranY(l.h), b = ecranY(l.b), s = l[lang], w = mesure(s, f), T = f; const pl = (tx, ty) => { const q = [tx - 3, ty - 13, tx + w + 3, ty + 5]; if (!libre(q)) return false; pris.push(q); ecrire(s, tx, ty, T, COUL.l); return true; };
    const ouest = x - 5 - w; if (l.l.id === "lac-plate-taille" || l.l.id === "lac-ry-de-rome") { const d = l.l.id === "lac-plate-taille" ? 48 : 66; if (H > W * 1.2 && ouest > 4 && b + d < H - Z.bas) { trait(x, b + 3, b + d, COUL.l); if (pl(ouest, b + d)) continue; } poser(s, x, (h + b) / 2, 12.5, 1, COUL.l, "gdbh", 8); }
    else if (l.l.id === "lac-eupen") { if (h - 34 > Z.haut + 20 && pas >= 15.5) { trait(x, h - 28, h - 3, COUL.l); if (pl(Math.min(x - w / 2, W - w - 6), h - 34)) continue; } poser(s, x, h, 12.5, 1, COUL.l, "hdgb", 7); }
    else poser(s, x, b, W < 350 ? 12 : 13, 1, COUL.l, "bgdh", 7); }
  cx.globalAlpha = 1;
}
/* le plus proche du centre parmi ce que l'écran montre vraiment (hors titre et bas de page) */
function procheVu() {
  const x0 = mondeX(10), x1 = mondeX(W - 10), y0 = mondeY(Z.haut), y1 = mondeY(H - 84), S = 12 * V.e; let r = null, m = Infinity;
  const voir = (p, o) => { for (let i = 0; i + 3 < p.length; i += 2) { const ax = p[i], ay = p[i + 1], bx = p[i + 2], by = p[i + 3]; if (Math.max(ax, bx) < x0 || Math.min(ax, bx) > x1 || Math.max(ay, by) < y0 || Math.min(ay, by) > y1) continue; const n = Math.min(400, Math.ceil(Math.hypot(bx - ax, by - ay) / S)) || 1; for (let k = 0; k <= n; k++) { const x = ax + (bx - ax) * k / n, y = ay + (by - ay) * k / n; if (x < x0 || x > x1 || y < y0 || y > y1) continue; const d = Math.hypot(x - V.x, y - V.y); if (d < m) { m = d; r = { d, x, y, ...o }; } } } };
  for (const b of BIEFS) if (b.bb[0] < x1 && b.bb[2] > x0 && b.bb[1] < y1 && b.bb[3] > y0) voir(b.p, { o: b.v, bief: b }); for (const l of C.lacs) if (l.bb[0] < x1 && l.bb[2] > x0 && l.bb[1] < y1 && l.bb[3] > y0) for (const p of l.p) voir(p, { o: l, lac: l });
  return r;
}
const TAILLE = [[13, 1, "#fff", 1e9], [12.5, 1, "#fff", 330], [12.5, 1, "#eef3f5", 125], [12, 0, "#e3e9ec", 42], [11.5, 0, "#cfd8dc", 13], [11, 0, "#b9c4c9", 3]];
const BANAL = /^(ferme|parking|mus[ée]e|th[ée][âa]tre|maison de repos|verger|vergers|[ée]cole|[ée]glise|chapelle|cimeti[èe]re|station|moulin|ch[âa]teau|cit[ée]|travaux|stade|casino|arsenal|h[ôo]pital|piscine|carri[èe]re|ancienne carri[èe]re|kilom[èe]tre ?\d+)$/i;   // mots seuls qui n'aident pas à se repérer (ils restent dans la recherche)
function noms() {
  pris = Z.r.map(r => r.slice()); cx.setTransform(R, 0, 0, R, 0, 0); cx.lineJoin = "round"; cx.textBaseline = "alphabetic"; const gd = W > 900 ? 1.5 : 0;
  if (pointe) croix(ecranX(pointe.x), ecranY(pointe.y)); for (const r of reperes) croix(ecranX(r.x), ecranY(r.y)); for (const r of reperes) nomCroix(ecranX(r.x), ecranY(r.y), r.n);
  const op = pente(V.e, E0 * .55, E0 * .8);
  const lieux = (T, a, b, max) => { for (const l of T) { const g = +l.g[1]; if (g > b) break; if (g < a || l.pose === tour || V.e > TAILLE[g][3] || g === 5 && (l.e < 0 || BANAL.test(l.n))) continue; const x = ecranX(l.x), y = ecranY(l.y); if (x < -20 || y < -10 || x > W + 20 || y > H + 10) continue; const S = TAILLE[g]; if (poser(l.n, x, y, S[0] + gd, S[1], S[2], g < 1 && op > .5 ? "bdgch" : "cbdgh", 4)) { l.pose = tour; if (!--max) break; } } };
  if (op > 0) ouverture(op, () => { cx.globalAlpha = 1; lieux(LIEUX, 0, 0, 7); cx.globalAlpha = op; });
  lieux(LIEUX, 0, 1, 30);
  if (op < 1 && V.e > 3) { cx.globalAlpha = 1 - op;                      // noms des voies, à des places fixes le long de l'eau
    const D = 2 ** Math.ceil(Math.log2(V.e * 430)), x0 = mondeX(0), x1 = mondeX(W), y0 = mondeY(0), y1 = mondeY(H);
    for (const v of C.voies) { if (v.bb[0] > x1 || v.bb[2] < x0 || v.bb[1] > y1 || v.bb[3] < y0 || v.km * 1000 < V.e * 45 || V.e < 1 && (LARG[v.biefs[0].id] || 40) / V.e > 90) continue; const f = v.f; if (!teinte(f) && V.e > E0 * .3) continue; let s = 0, but = Math.min(D, v.km * 1000) / 2;
      for (const b of v.biefs) for (let i = 2; i < b.p.length; i += 2) { const d = Math.hypot(b.p[i] - b.p[i - 2], b.p[i + 1] - b.p[i - 1]); if (s + d >= but) { const X = ecranX(b.p[i]), Y = ecranY(b.p[i + 1]); if (X > 0 && X < W && Y > 0 && Y < H) poser(v.nom[lang], X, Y, 13 + gd, 1, COUL[f], "dghb", V.e < FOND ? 24 : 9); but += D; } s += d; } }
    for (const l of C.lacs) if (l.bb[0] < x1 && l.bb[2] > x0 && l.bb[1] < y1 && l.bb[3] > y0 && (l.bb[2] - l.bb[0]) / V.e > 14) { const x = ecranX((l.bb[0] + l.bb[2]) / 2), y = ecranY(l.bb[3]); poser(l.nom[lang], x, y, 13 + gd, 1, COUL.l, "bdgh", 6); }
    cx.globalAlpha = 1; }
  if (V.e < 8) for (const o of OUV) { const x = ecranX(o.x), y = ecranY(o.y); if (x < 0 || y < 0 || x > W || y > H) continue; if (poser(o.n, x, y, 11.5 + gd, 1, "#fff", "dghb", 16)) { const r = pris[pris.length - 1]; cx.strokeStyle = "rgba(255,255,255,.75)"; cx.lineWidth = 1.2; cx.beginPath(); cx.moveTo(x, y); cx.lineTo(borne(x, r[0] + 1, r[2] - 1), borne(y, r[1], r[3])); cx.stroke(); } }
  lieux(LIEUX, 2, 4, 45); if (V.e < TAILLE[5][3]) lieux(DITS, 5, 5, W > 900 ? 16 : 7);
  cx.setTransform(1, 0, 0, 1, 0, 0);
}
function croix(x, y) { if (x < -40 || y < -20 || x > W + 40 || y > H + 20) return; for (const [c, w] of [["rgba(5,8,11,.8)", 3.6], ["#fff", 1.5]]) { cx.strokeStyle = c; cx.lineWidth = w; cx.beginPath(); cx.moveTo(x - 9, y); cx.lineTo(x + 9, y); cx.moveTo(x, y - 9); cx.lineTo(x, y + 9); cx.stroke(); } pris.push([x - 10, y - 10, x + 10, y + 10]); }
function nomCroix(x, y, n) { if (x < -40 || y < -20 || x > W + 40 || y > H + 20 || !n) return; { const f = `600 13px ${POLICE}`; while (mesure(n, f) > W - 24 && n.length > 4) n = n.slice(0, -2).trim() + "…"; const w = mesure(n, f), m = borne(x - w / 2, 6, W - 6 - w);   // à droite, à gauche, dessous, dessus : la première place libre, sinon la croix seule
    for (const [a, b] of [[x + 13, y + 4.5], [x - 13 - w, y + 4.5], [m, y + 25], [m, y - 14]]) { const r = [a - 3, b - 13, a + w + 3, b + 5]; if (libre(r)) { pris.push(r); ecrire(n, a, b, f, "#fff"); break; } } } }

function dessiner(n) {
  prevu = 0; tour++; fondu = false; if (vol) vol(performance.now()); else if (elan) glisser(performance.now());
  cx.setTransform(1, 0, 0, 1, 0, 0); cx.globalAlpha = 1; cx.fillStyle = NUIT; cx.fillRect(0, 0, cv.width, cv.height);
  photos(); fonds(); lignes(); if (!document.body.classList.contains("voir")) { noms(); if (regle.ouvert) { cx.setTransform(R, 0, 0, R, 0, 0); regle.tracer(cx, W, H, Z.haut); cx.setTransform(1, 0, 0, 1, 0, 0); } } charger(); situer(false);
  if (vol || elan || fondu) demande();
}

/* ------------------------------------------------ titre, légende, 3D */
let etat = "", dernier = 0, plus = 0, ici = null;
function situer(force) {
  const n = performance.now(); if (!force && n - dernier < 110) { if (!plus) plus = setTimeout(() => { plus = 0; situer(true); }, 120); return; } dernier = n;
  const loin = V.e > E0 * .5, q0 = loin ? null : proche(V.x, V.y), clair = p => p && ecranX(p.x) > 8 && ecranX(p.x) < W - 8 && ecranY(p.y) > Z.haut && ecranY(p.y) < H - 84, p = loin ? null : clair(q0) ? q0 : procheVu(), vu = !!p, B = vu && p.bief, releve = vu && (p.lac || B.m); let a, b, leg = null, go = null;
  if (loin) { a = t("ou"); b = t("ouSous"); }
  else if (!vu) { let d = 1e12, l = null; for (const o of LIEUX) { if (o.g > "v3") break; const q = (o.x - V.x) ** 2 + (o.y - V.y) ** 2; if (q < d) { d = q; l = o; } } a = l && Math.sqrt(d) < 12000 ? l.n : t("ou"); b = V.e <= FOND ? t("rien") : t("ouSous"); }
  else { a = p.o.nom[lang]; const pres = V.e <= (p.lac ? 45 : FOND); b = p.lac ? p.lac.sous[lang] + " ·\u00a0" + nb(p.lac.ha, p.lac.ha < 50 ? 1 : 0) + "\u00a0" + t("ha") : V.e <= FOND ? B.nom[lang] + " ·\u00a0" + km(B.l / 1000) + (B.m ? "" : " · " + t("nonReleve")) : t("encore"); if (p.bief && G.serre) { serrage = G.serre[p.bief.id] || .5; if (!serrant) serrant = serrage; else if (Math.abs(serrant - serrage) > .004) { serrant += (serrage - serrant) * .2; if (V.e < .6) demande(); } } if (pres && releve) leg = p.lac ? p.lac.ech : serre();
    if (V.e <= PRES && releve || p.lac && V.e <= 14) { const c = versXY2(); go = L3.find(o => { const q = c(o); return Math.hypot(q.x - V.x, q.y - V.y) < o.rayon_m + .2 * Math.min(W, H) * V.e; }) || B && bief3d(B, p) || p; } }
  ici = vu ? p : null; const c = go && !go.lien ? versLL(p.x, p.y) : null, clef = [lang, a, b, leg, go ? go.lien || c.la.toFixed(5) + c.lo.toFixed(5) : "", loin, !!pointe, regle.ouvert].join("|"); if (clef === etat) return; etat = clef;
  $("titre").textContent = a; $("sous").textContent = b; document.body.classList.toggle("loin", loin); $("familles").hidden = !loin || !!pointe || regle.ouvert; $("legende").hidden = leg === null; if (leg !== null) { const e = nb(leg, leg % 1 ? 1 : 0); $("lg1").textContent = t("bas", { e }); $("lg2").textContent = t("median"); $("lg3").textContent = t("haut", { e }); }
  const g = $("go"); g.hidden = !go || !!pointe || regle.ouvert; if (go) { const l = document.createElement("a"), x = document.createElement("b"); l.target = "_blank"; l.rel = "noopener";
    if (go.lien) { l.href = go.lien; x.textContent = t("c3d"); l.append(x); if (go.nom) { const s = document.createElement("small"); s.textContent = go.nom[lang]; l.append(s); } g.replaceChildren(l); }
    else { x.className = "venir"; x.textContent = t("venir"); l.href = FORM + "#" + ["gps=" + encodeURIComponent(c.la.toFixed(6) + ", " + c.lo.toFixed(6)), "nom=" + encodeURIComponent((B ? a + " : " + B.nom[lang] : a).slice(0, 60)), "note=" + encodeURIComponent(t("note")), "lang=" + lang].join("&"); const u = document.createElement("u"); u.textContent = t("demander"); l.append(u); g.replaceChildren(x, l); } }
  zones(); demande();
}
/* bief entier en 3D : B3.biefs[id] = [page, noms des parts], les parts étant de même longueur le long de la voie */
function bief3d(b, p) {
  const r = B3.biefs[b.id]; if (!r) return null; const n = (r[1] || []).length; let k = 0;
  if (n) { let l = 0, a = 0, d = Infinity; const q = b.p; for (let i = 0; i + 3 < q.length; i += 2) { const h = Math.hypot(q[i + 2] - q[i], q[i + 3] - q[i + 1]), m = surLigne([q[i], q[i + 1], q[i + 2], q[i + 3]], p.x, p.y); if (m.d < d) { d = m.d; a = l + Math.hypot(m.x - q[i], m.y - q[i + 1]); } l += h; } k = Math.min(n - 1, Math.floor(a / l * n)); }
  return { lien: B3.pages[r[0]] + "#" + b.id + (n ? "-" + (k + 1) : "") + "-3d", nom: n ? r[1][k] : null };
}
const versXY2 = () => o => o.xy || (o.xy = versXY(o.lat, o.lon));

/* ------------------------------------------------ doigts, souris, clavier */
const doigts = new Map(); let elan = null, appui = 0, bouge = 0, trace = [], tap = null, unTap = 0;
const zoomer = (f, x, y) => { const a = mondeX(x), b = mondeY(y); V.e = borne(V.e * f, EMIN, E0 * 1.12); V.x = a - (x - W / 2) * V.e; V.y = b - (y - H / 2) * V.e; limiter(); demande(); };
function glisser(n) { const d = Math.min(40, n - elan.n); elan.n = n; V.x -= elan.vx * d * V.e; V.y -= elan.vy * d * V.e; const k = Math.exp(-d / 260); elan.vx *= k; elan.vy *= k; limiter(); if (Math.hypot(elan.vx, elan.vy) < .015) elan = null; }
cv.addEventListener("pointerdown", e => { if (e.button) return; try { cv.setPointerCapture(e.pointerId); } catch (x) {} arreter(); doigts.set(e.pointerId, { x: e.clientX, y: e.clientY }); clearTimeout(appui); if (document.activeElement && document.activeElement !== cv) document.activeElement.blur();
  if (doigts.size === 1) { bouge = 0; trace = [[performance.now(), e.clientX, e.clientY]]; const x = e.clientX, y = e.clientY; if (regle.ouvert) regle.saisir(x, y); else appui = setTimeout(() => { if (doigts.size === 1 && bouge < 9) { bouge = 99; if (navigator.vibrate) navigator.vibrate(12); pointer(mondeX(x), mondeY(y)); } }, 600); } else { bouge = 99; if (regle.ouvert) regle.lacher(); } });
cv.addEventListener("pointermove", e => { const p = doigts.get(e.pointerId); if (!p) return; bouger(); const x = e.clientX, y = e.clientY;
  if (doigts.size === 1) { const dx = x - p.x, dy = y - p.y; bouge += Math.hypot(dx, dy); if (bouge < 5) { p.x0 = p.x0 || 0; } else if (regle.ouvert) regle.tirer(x, y); else { clearTimeout(appui); V.x -= dx * V.e; V.y -= dy * V.e; limiter(); demande(); } trace.push([performance.now(), x, y]); if (trace.length > 12) trace.shift(); }
  else if (doigts.size === 2) { const q = [...doigts.entries()].find(d => d[0] !== e.pointerId)[1], a = Math.hypot(p.x - q.x, p.y - q.y), b = Math.hypot(x - q.x, y - q.y), mx = (p.x + q.x) / 2, my = (p.y + q.y) / 2, nx = (x + q.x) / 2, ny = (y + q.y) / 2; V.x -= (nx - mx) * V.e; V.y -= (ny - my) * V.e; if (a > 8 && b > 8) zoomer(a / b, nx, ny); }
  p.x = x; p.y = y; });
const leve = e => { const p = doigts.get(e.pointerId); if (!p) return; const seul = doigts.size === 1; doigts.delete(e.pointerId); clearTimeout(appui); if (!seul) { bouge = 99; trace = []; return; }
  if (regle.ouvert) return regle.relacher(p.x, p.y, { annule: e.type === "pointercancel", toucher: bouge < 5 }); if (e.type === "pointercancel") return; const n = performance.now();
  if (bouge < 9) { if (tap && n - tap.n < 320 && Math.hypot(tap.x - p.x, tap.y - p.y) < 34) { clearTimeout(unTap); tap = null; const e1 = V.e / 2.6, a = mondeX(p.x), b = mondeY(p.y); voler(a - (p.x - W / 2) * Math.max(e1, EMIN), b - (p.y - H / 2) * Math.max(e1, EMIN), e1, 340); } else { tap = { n, x: p.x, y: p.y }; const q = tap; clearTimeout(unTap); unTap = setTimeout(() => toucher(q.x, q.y), 330); } return; }
  const a = trace.find(q => n - q[0] < 110), z = trace[trace.length - 1]; if (a && z && z[0] - a[0] > 12 && n - z[0] < 60 && !calme) { elan = { vx: (z[1] - a[1]) / (z[0] - a[0]), vy: (z[2] - a[2]) / (z[0] - a[0]), n }; if (Math.hypot(elan.vx, elan.vy) < .08) elan = null; demande(); } };
cv.addEventListener("pointerup", leve); cv.addEventListener("pointercancel", leve);
cv.addEventListener("wheel", e => { e.preventDefault(); arreter(); bouger(); zoomer(Math.exp(borne(e.deltaY * (e.deltaMode ? 24 : 1), -240, 240) * (e.ctrlKey ? .01 : .0022)), e.clientX, e.clientY); }, { passive: false });
cv.addEventListener("contextmenu", e => e.preventDefault()); for (const g of ["gesturestart", "gesturechange"]) document.addEventListener(g, e => e.preventDefault());
cv.addEventListener("keydown", e => { const k = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[e.key]; if (k) { arreter(); V.x += k[0] * 90 * V.e; V.y += k[1] * 90 * V.e; limiter(); demande(); } else if (e.key === "+" || e.key === "=") voler(V.x, V.y, V.e / 2, 220); else if (e.key === "-") voler(V.x, V.y, V.e * 2, 220); else if (e.key === "Escape") { fermerPoint(); mesurerIci(false); } else return; e.preventDefault(); });
function toucher(x, y) {                                                  // un doigt posé : de loin, la carte va à la voie touchée
  if (pointe) return fermerPoint(); const a = mondeX(x), b = mondeY(y), op = V.e > E0 * .5; let p = proche(a, b, famille && op ? famille : null);
  const lac = C.lacs.map(l => ({ l, d: Math.hypot((l.bb[0] + l.bb[2]) / 2 - a, (l.bb[1] + l.bb[3]) / 2 - b) - (l.bb[2] - l.bb[0]) / 2 })).sort((u, v) => u.d - v.d)[0]; if ((!famille || famille === "l") && op && lac.d / V.e < 18) { cadrer(groupe(lac.l)); return; }
  if (p.d / V.e > (op ? 26 : 22)) return; if (p.lac) { if (V.e > 14) cadrer(p.lac.bb); return; } if (V.e > 60) return voler(p.x, p.y, 34); const j = juste(p), m = Math.max(j, Math.min(2.4, 3.5 * j)); if (V.e > m * 1.6) voler(p.x, p.y, m); else if (V.e > j * 1.5) voler(p.x, p.y, j);   // en deux fois : d'abord la voie et ses berges, puis le fond de près
}
const groupe = l => { if (V.e < E0 * .5) return l.bb; const G = C.lacs.filter(o => o.sous.fr === l.sous.fr); return [0, 1, 2, 3].map(i => Math[i < 2 ? "min" : "max"](...G.map(o => o.bb[i]))); };

/* ------------------------------------------------ point montré, repères */
let pointe = null, reperes = []; try { reperes = (JSON.parse(garde.lire("carte.reperes") || "[]") || []).filter(r => isFinite(r.la) && isFinite(r.lo)); } catch (e) {} for (const r of reperes) Object.assign(r, versXY(r.la, r.lo));
const sauver = () => { if (!garde.ecrire("carte.reperes", JSON.stringify(reperes.map(r => ({ n: r.n, la: +r.la.toFixed(6), lo: +r.lo.toFixed(6) }))))) avis(t("nonGarde"), 6000); };
const coord = (la, lo) => lang === "fr" ? nb(la, 6) + "° N · " + nb(lo, 6) + "° E" : la.toFixed(6) + "° N · " + lo.toFixed(6) + "° E", brut = r => r.la.toFixed(6) + ", " + r.lo.toFixed(6);
const situation = (x, y) => { const p = proche(x, y); if (p.lac && p.d === 0) return t("pointL", { n: nomDans(p.lac) }); if (p.d > 3000) return t("pointN"); const d = p.d < 1000 ? Math.round(p.d) + " m" : nb(p.d / 1000, 1) + " km"; return p.lac ? d + " · " + p.lac.nom[lang] : t("pointA", { d, du: p.o.du, n: p.o.nom.en }); };
const nomDans = l => lang === "fr" ? l.nom.fr.replace(/^Lac/, "lac") : l.nom.en;
const mot = (txt, f, c) => { const b = document.createElement("button"); b.type = "button"; b.textContent = txt; b.onclick = f; if (c) b.className = c; return b; }, el = (g, txt, c) => { const e = document.createElement(g); if (txt) e.textContent = txt; if (c) e.className = c; return e; };
/* Vers le Roadbook : le lien porte les coordonnées et les noms, rien d'autre n'est envoyé. */
const versRoadbook = (L, txt) => { const a = document.createElement("a"); a.textContent = txt; a.target = "_blank"; a.rel = "noopener"; a.href = PAGES + "roadbook.html#lang=" + lang + "&spots=" + L.map(r => [r.la.toFixed(5), r.lo.toFixed(5), encodeURIComponent(r.n || "")].join(",")).join(";"); return a; };
function pointer(x, y, ll) { mesurerIci(false); const p = ll || versLL(x, y); pointe = { x, y, la: p.la, lo: p.lo }; const d = $("point"), m = el("div", "", "mots");
  m.append(mot(t("copier"), () => copier(brut(pointe))), mot(t("garder"), nommer), versRoadbook([pointe], t("rb")), mot(t("ferme"), fermerPoint, "x")); d.replaceChildren(el("b", coord(p.la, p.lo)), el("small", situation(x, y)), m); d.hidden = false; $("familles").hidden = $("go").hidden = true; etat = ""; situer(true); zones(); demande(); }
function nommer() { const f = document.createElement("form"), i = document.createElement("input"); let n = reperes.length + 1; while (reperes.some(r => r.n === t("repere") + " " + n)) n++; i.value = t("repere") + " " + n; i.maxLength = 40; i.setAttribute("aria-label", t("nomRep")); const b = mot(t("ok")); b.type = "submit"; const m = el("div", "", "mots"); m.append(b); f.append(i, m); f.onsubmit = e => { e.preventDefault(); reperes.push({ n: i.value.trim().slice(0, 40) || t("repere") + " " + n, la: pointe.la, lo: pointe.lo, x: pointe.x, y: pointe.y }); sauver(); fermerPoint(); avis(t("garde")); }; $("point").lastChild.replaceWith(f); i.focus(); i.select(); zones(); }
/* ------------------------------------------------ mesurer : un segment, du bord à l'endroit visé (mesurer.js, fichier commun) */
const regle = Mesure({ ecran: p => [ecranX(p.x), ecranY(p.y)], monde: (x, y) => ({ x: mondeX(x), y: mondeY(y) }), metres: (a, b) => Math.hypot(b.x - a.x, b.y - a.y), langue: () => lang, change: () => { direRegle(); demande(); } });
function mesurerIci(oui) { if (regle.ouvert === oui) return; if (oui) { fermer(); fermerPoint(); } regle.ouvrir(oui); $("bMes").setAttribute("aria-pressed", String(oui)); $("regle").hidden = !oui; etat = ""; situer(true); zones(); demande(); }
function direRegle() { if (!regle.ouvert) return; const m = el("div", "", "mots"), r = $("regle"), avant = r.offsetHeight; r.firstChild.textContent = regle.texte || t("mesTitre"); r.children[1].textContent = t(regle.b ? "mesFait" : regle.a ? "mesSuite" : "mesDit"); if (regle.a) m.append(mot(t("efface"), regle.effacer)); m.append(mot(t("ferme"), () => mesurerIci(false), "x")); r.lastChild.replaceWith(m); if (r.offsetHeight !== avant) zones(); }
function fermerPoint() { if (!pointe) return; pointe = null; $("point").hidden = true; etat = ""; situer(true); zones(); demande(); }
let av = 0; function avis(s, ms) { const a = $("avis"); a.textContent = s; a.classList.add("vu"); clearTimeout(av); av = setTimeout(() => a.classList.remove("vu"), ms || 1800); }
function copier(s) { const vieux = () => { const a = document.createElement("textarea"); a.value = s; a.style.cssText = "position:fixed;top:0;left:0;height:1px;opacity:.01"; document.body.append(a); a.select(); a.setSelectionRange(0, s.length); let ok = false; try { ok = document.execCommand("copy"); } catch (e) {} a.remove(); return ok; };
  const dire = ok => { avis(t(ok ? "copie" : "pasCopie"), ok ? 1500 : 5000); return ok; }; if (navigator.clipboard && navigator.clipboard.writeText) return navigator.clipboard.writeText(s).then(() => dire(true), () => dire(vieux())); return Promise.resolve(dire(vieux())); }
function ecranReperes() {
  const c = $("corpsRep"); c.replaceChildren(); document.querySelector("#reperes h2").textContent = t("bRep");
  if (!reperes.length) c.append(el("p", t("repVide"), "dit"));
  for (const r of reperes) { const d = el("div", "", "rep"), i = document.createElement("input"), m = el("div", "", "mots gauche"); i.value = r.n; i.maxLength = 40; i.setAttribute("aria-label", t("nomRep")); i.onchange = () => { r.n = i.value.trim().slice(0, 40) || r.n; i.value = r.n; sauver(); demande(); m.children[2].replaceWith(versRoadbook([r], t("rb"))); }; m.append(mot(t("aller"), () => { fermer(); voler(r.x, r.y, versPoint(r.x, r.y)); }), mot(t("copier"), () => copier(brut(r))), versRoadbook([r], t("rb")), mot(t("suppr"), () => { reperes.splice(reperes.indexOf(r), 1); sauver(); ecranReperes(); demande(); }, "x")); d.append(i, el("small", coord(r.la, r.lo) + " · " + situation(r.x, r.y)), m); c.append(d); }
  const m = el("div", "", "mots gauche"), z = el("div"); if (reperes.length > 1) m.append(versRoadbook(reperes, t("rbTout"))); if (reperes.length) m.append(mot(t("copTout"), () => { const s = reperes.map(r => r.n + " : " + brut(r)).join("\n"); copier(s).then(ok => { if (!ok) { const a = document.createElement("textarea"); a.value = s; z.replaceChildren(a); a.select(); } }); }));
  m.append(mot(t("coller"), () => { const a = document.createElement("textarea"); a.setAttribute("aria-label", t("coller")); const b = el("div", "", "mots gauche"); b.append(mot(t("ajouter"), () => { const r = lireReperes(a.value); reperes.push(...r.ok); if (r.ok.length) sauver(); ecranReperes(); demande(); avis(t("ajoutes", { n: r.ok.length }) + (r.non ? " · " + t("nonLus", { n: r.non }) : ""), 3500); })); z.replaceChildren(el("p", t("collerDit"), "dit"), a, b); a.focus(); }));
  c.append(m, z, el("p", t("repDit"), "dit"));
}
function lireReperes(s) { const ok = []; let non = 0; for (const l of s.split(/\r?\n/)) { if (!l.trim()) continue; const m = l.match(/^(.*?)\s*[:：]\s*(-?\d.*)$/), p = Q.lirePoint(m ? m[2] : l); if (p && !p.err) { const n = (m ? m[1].trim() : "").slice(0, 40) || t("repere") + " " + (reperes.length + ok.length + 1), xy = versXY(p.la, p.lo); if (![...reperes, ...ok].some(r => r.n === n && Math.abs(r.la - p.la) < 1e-6 && Math.abs(r.lo - p.lo) < 1e-6)) ok.push({ n, la: p.la, lo: p.lo, ...xy }); } else non++; } return { ok, non }; }

/* ------------------------------------------------ chercher */
const svg = (p, c, w, h, plein) => { w = w || 46; h = h || 34; const b = boite(p), s = Math.min((w - 4) / Math.max(b[2] - b[0], 1), (h - 4) / Math.max(b[3] - b[1], 1)), X = (b[0] + b[2]) / 2, Y = (b[1] + b[3]) / 2; let d = ""; for (const q of p) { let u = 1e9, v = 1e9; for (let i = 0; i < q.length; i += 2) { const x = (q[i] - X) * s + w / 2, y = (q[i + 1] - Y) * s + h / 2; if (Math.hypot(x - u, y - v) < .7 && i < q.length - 2) continue; d += (u === 1e9 ? "M" : "L") + x.toFixed(1) + " " + y.toFixed(1); u = x; v = y; } if (plein) d += "Z"; } return `<svg width="${w}" height="${h}" aria-hidden="true"><path d="${d}" fill="${plein ? c : "none"}" stroke="${c}" stroke-width="${plein ? 1 : 2.2}" stroke-linejoin="round" stroke-linecap="round"/></svg>`; };
const PIN = '<svg width="46" height="34" aria-hidden="true"><path d="M23 6a8 8 0 0 1 8 8c0 6-8 14-8 14s-8-8-8-14a8 8 0 0 1 8-8z" fill="none" stroke="#fff" stroke-width="2"/></svg>', ECL = '<svg width="46" height="34" aria-hidden="true"><path d="M10 8v18M36 8v18M10 17l13-7M36 17l-13-7" fill="none" stroke="#a9dcff" stroke-width="2.2" stroke-linecap="round"/></svg>', CX = '<svg width="46" height="34" aria-hidden="true"><path d="M23 7v20M13 17h20" fill="none" stroke="#fff" stroke-width="2" stroke-linecap="round"/></svg>';
const LISTE = C.voies.filter(v => v.mesure).map(v => ({ nom: v.nom, f: v.f, km: v.km, n: v.biefs.length, v: [v] })); { const a = LISTE.find(l => l.v[0].id === "centre-grand-gabarit"), b = LISTE.find(l => l.v[0].id === "centre-historique"); a.nom = { fr: "Canal du Centre", en: "Canal du Centre" }; a.km += b.km; a.n += b.n; a.v.push(b.v[0]); LISTE.splice(LISTE.indexOf(b), 1); LISTE.sort((x, y) => y.km - x.km); }
let onglet = "r", INDEX = null, res = [];
const en3d = b => !!B3.biefs[b.id] || L3.some(o => { const q = versXY2()(o); return horsBoite(b.bb, q.x, q.y) < o.rayon_m && surLigne(b.p, q.x, q.y).d < o.rayon_m; });
function indexer() { INDEX = [];
  for (const v of C.voies) INDEX.push({ g: "voie", n: v.nom[lang], k: Q.norme(v.nom[lang]), k2: Q.norme(v.nom.fr + " " + v.nom.en), o: v }); for (const l of C.lacs) INDEX.push({ g: "lac", n: l.nom[lang], k: Q.norme(l.nom.fr), k2: Q.norme(l.nom.fr + " " + l.sous.fr + " " + l.nom.en + " " + l.sous.en), o: l });
  for (const b of BIEFS) INDEX.push({ g: "bief", n: b.nom[lang], k: Q.norme(b.nom[lang]), o: b }); for (const o of OUV) INDEX.push(o); for (const o of LIEUX) INDEX.push(o); for (const o of DITS) INDEX.push(o); for (const o of LIEUX) o.d = o.e >= 0 ? -.6 : 0; for (const o of DITS) o.d = o.e >= 0 ? -1.5 : 0; }
const eau = i => i < C.voies.length ? C.voies[i] : C.lacs[i - C.voies.length];
function sousTitre(o) {
  if (o.g === "ouv") return o.v.nom[lang] + (o.num && !/n°/.test(o.n) ? " · n° " + o.num : ""); if (o.g === "lac") return o.o.sous[lang] + " · " + nb(o.o.ha, o.o.ha < 50 ? 1 : 0) + "\u00a0ha"; if (o.g === "voie") return km(o.o.km) + " · " + o.o.biefs.length + " " + t(o.o.biefs.length > 1 ? "biefs" : "bief"); if (o.g === "bief") return o.o.v.nom[lang] + " · " + km(o.o.l / 1000) + " · ";
  const w = o.e >= 0 ? eau(o.e) : null, com = C.communes[o.c]; let s = t("t" + o.g[1]); if (w) s += " " + (w.f === "l" ? t("bord", { du: "du " + nomDans(w), n: w.nom.en }) : t("bord", { du: w.du, n: w.nom.en })); if (com && Q.norme(com) !== o.k) s += " · " + com; return s;
}
function ligne(ic, nom, sous, f, marque, bout) { const li = document.createElement("li"), b = document.createElement("button"), d = el("div"), s = el("small", sous); b.type = "button"; b.className = "l"; b.innerHTML = ic; if (marque) { let i = 0; for (const [x, y] of Q.surligner(nom, marque)) { if (x < i) continue; d.append(nom.slice(i, x)); d.append(el("mark", nom.slice(x, y))); i = y; } d.append(nom.slice(i)); } else d.append(nom); if (bout) { const q = el("span", bout[0]); q.style.color = bout[1]; s.append(q); } d.append(s); b.append(d); b.onclick = f; li.append(b); return li; }
function lister() {
  const s = $("q").value, L = $("liste"); L.replaceChildren(); $("onglets").hidden = !!s.trim(); document.querySelector("#chercher .corps").scrollTop = 0;
  if (!s.trim()) { for (const b of document.querySelectorAll("#onglets button")) b.setAttribute("aria-pressed", b.dataset.f === onglet);
    if (onglet === "l") for (const l of [...C.lacs].sort((a, b) => b.ha - a.ha)) L.append(ligne(svg(l.p, COUL.l, 46, 34, true), l.nom[lang], l.sous[lang] + " · " + nb(l.ha, l.ha < 50 ? 1 : 0) + "\u00a0ha", () => aller({ g: "lac", o: l })));
    else for (const l of LISTE) if (l.f === onglet) L.append(ligne(svg(l.v.flatMap(v => v.biefs.map(b => b.p)), COUL[l.f]), l.nom[lang], km(l.km) + " · " + l.n + " " + t(l.n > 1 ? "biefs" : "bief"), () => { fermer(); const b = l.v.map(v => v.bb); cadrer([0, 1, 2, 3].map(i => Math[i < 2 ? "min" : "max"](...b.map(q => q[i])))); }));
    return; }
  const p = Q.lirePoint(s); res = [];
  if (p) { let e = p.err, xy; if (!e) { xy = versXY(p.la, p.lo); if (!dedans(REGION, xy.x, xy.y) && Math.min(...REGION.map(r => surLigne(r, xy.x, xy.y).d)) > 400) e = "hors"; } if (e) { L.append(el("li", t(e), "dit")); return; }
    const f = () => { fermer(); pointer(xy.x, xy.y, p); voler(xy.x, xy.y, versPoint(xy.x, xy.y)); }; res = [f]; L.append(ligne(CX, coord(p.la, p.lo), situation(xy.x, xy.y), f)); return; }
  if (!INDEX) indexer(); const T = Q.chercher(INDEX, s, 40); if (!T.length) { L.append(el("li", t("aucun"), "dit")); return; }
  for (const o of T) { const f = () => aller(o); res.push(f); const ic = o.g === "ouv" ? ECL : o.g === "lac" ? svg(o.o.p, COUL.l, 46, 34, true) : o.g === "voie" ? svg(o.o.biefs.map(b => b.p), COUL[o.o.f]) : o.g === "bief" ? svg([o.o.p], COUL[o.o.v.f]) : PIN, d3 = o.g === "bief" && en3d(o.o); L.append(ligne(ic, o.n, sousTitre(o), f, s, o.g === "bief" ? (o.o.m ? [t(d3 ? "c3d" : "venir"), d3 ? COUL.r : "#9aa4aa"] : [t("nonReleve"), "#9aa4aa"]) : null)); }
}
function aller(o) { fermer(); fermerPoint(); famille = null; familles(); if (o.g === "voie" || o.g === "lac") cadrer(o.o.bb); else if (o.g === "bief") versBief(o.o); else voler(o.x, o.y, o.g === "ouv" ? versPoint(o.x, o.y) : +o.g[1] < 3 ? 14 : 7); }

/* ------------------------------------------------ écrans, langue */
SP.poser({ page: "carte", dans: $("langue"), aide: window.AIDE });
const ouvrir = i => { fermer(); mesurerIci(false); $(i).hidden = false; document.body.classList.add("voir"); demande(); if (i === "chercher") { $("q").value = ""; lister(); if (!matchMedia("(pointer:coarse)").matches) $("q").focus(); } if (i === "reperes") ecranReperes(); };
function fermer() { document.body.classList.remove("voir"); for (const e of document.querySelectorAll(".ecran")) e.hidden = true; if (document.activeElement) document.activeElement.blur(); demande(); }
$("bCh").onclick = () => ouvrir("chercher"); $("bRep").onclick = () => ouvrir("reperes"); $("bMes").onclick = () => mesurerIci(!regle.ouvert); for (const b of document.querySelectorAll(".ferme")) b.onclick = fermer;
document.addEventListener("keydown", e => { if (e.key === "Escape") fermer(); }); $("q").addEventListener("input", lister); $("q").addEventListener("keydown", e => { if (e.key === "Enter") { e.preventDefault(); if (res.length && $("q").value.trim()) res[0](); } });
for (const b of document.querySelectorAll("#onglets button")) b.onclick = () => { onglet = b.dataset.f; lister(); };
const familles = () => { $("familles").classList.toggle("un", !!famille); for (const b of document.querySelectorAll("#familles button")) b.setAttribute("aria-pressed", b.dataset.f === famille); };
for (const b of document.querySelectorAll("#familles button")) b.onclick = () => { famille = famille === b.dataset.f ? null : b.dataset.f; familles(); demande(); };
const parler = x => { if (x === lang) return; lang = x; garde.ecrire("carte.langue", lang); langue(); };
for (const b of document.querySelectorAll(".sp-lgs button")) b.onclick = () => parler(b.dataset.l);
function langue() {
  document.documentElement.lang = lang; document.title = (lang === "fr" ? "Carte" : "Map") + " · Science & Pêche"; cv.setAttribute("aria-label", t("carte")); for (const i of ["bRep", "bCh", "bMes"]) $(i).textContent = t(i); $("credit").textContent = t("credit"); $("q").placeholder = t("place"); $("q").setAttribute("aria-label", t("bCh"));
  for (const b of document.querySelectorAll("[data-f]")) b.textContent = t(b.dataset.f); for (const b of document.querySelectorAll(".ferme")) b.setAttribute("aria-label", t("ferme")); document.querySelector("#chercher h2").textContent = t("bCh");
  direRegle(); INDEX = null; etat = ""; if (W) { situer(true); mesurer(); }
}
const t2 = k => TX[lang][k];
for (const n of NIV.fond) { const f = G.fond.find(x => x.nom === n.nom); n.lac = f.lac === undefined ? 1e9 : f.lac; }
langue(); mesurer(); situer(true); mesurer();
addEventListener("resize", mesurer); addEventListener("orientationchange", () => setTimeout(mesurer, 250)); if (document.fonts && document.fonts.ready) { const f = () => { larg.clear(); zones(); mesurer(); }; Promise.all([400, 600, 800].map(w => document.fonts.load(w + ' 16px "Schibsted Grotesk"'))).then(f, f); }
const s = document.createElement("script"); s.src = "lieuxdits.js"; s.onload = () => { DITS = lieu(window.LIEUXDITS); window.LIEUXDITS = null; INDEX = null; demande(); }; setTimeout(() => document.body.append(s), 400);
const h = decodeURIComponent(location.hash.slice(1)); if (parId[h]) { const o = parId[h]; o.g === "bief" ? versBief(o) : cadrer(o.bb); }
window.__carte__ = { V, voler, cadrer, versLL, versXY, proche, parId, PL, NIV, situer, mesurer, demande, toucher, pointer, ecranX, ecranY, lireReperes, mesurerIci, regle, chercher: s => { if (!INDEX) indexer(); return Q.chercher(INDEX, s, 40); }, get etat() { return [!!vol, !!elan, encours, attente.length, prevu, fondu, tour]; }, get calme() { return !vol && !elan && !encours && !attente.length; }, get E0() { return E0; }, get reperes() { return reperes; }, get pris() { return pris; }, get reserve() { return Z.r.length; } };
})();
