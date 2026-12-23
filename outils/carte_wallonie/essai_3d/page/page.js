(function () {
"use strict";
const $ = i => document.getElementById(i), E = window.MOTEUR, V = E.vue, S = E.etat, G = window.DONNEES, borne = (x, a, b) => Math.min(b, Math.max(a, x)), DEPART = { x: -124, y: 27, d: 501, az: 307.4, el: 14.3 };
const RAMPE = [[-1, 12, 52, 110], [-.6, 30, 110, 212], [-.25, 140, 190, 240], [0, 245, 245, 245], [.25, 245, 190, 178], [.6, 226, 62, 58], [1, 140, 24, 24]];
const PLASMA = [[13, 8, 135], [84, 2, 163], [139, 10, 165], [185, 50, 137], [219, 92, 104], [244, 136, 73], [254, 188, 43], [240, 249, 33]];
let lang = "fr"; try { lang = localStorage.getItem("gp-langue") || (/^fr/i.test(navigator.language) ? "fr" : "en"); } catch (e) { lang = /^fr/i.test(navigator.language) ? "fr" : "en"; }
let T = window.TEXTES[lang], menu = "", zones = "", cour = "", fond = "couleurs", debit = G.jour.q, champ = null;
const nb = (x, d = 1) => x.toFixed(d).replace(".", lang === "fr" ? "," : "."), plasma = t => { t = borne(t, 0, 1) * 7; const i = Math.min(6, t | 0), f = t - i; return PLASMA[i].map((a, k) => Math.round(a + (PLASMA[i + 1][k] - a) * f)); };
/* ---- textes et menus ---- */
function ecrire() {
  T = window.TEXTES[lang]; document.documentElement.lang = lang; $("titre").textContent = T.titre; $("sous").textContent = T.sous; $("langue").textContent = lang === "fr" ? "EN" : "FR"; $("credit").textContent = T.credit;
  $("eau").textContent = S.eau ? T.vider : T.remettre; for (const b of $("nav").children) { b.textContent = T.nav[b.dataset.m]; b.setAttribute("aria-pressed", menu === b.dataset.m); } legende(); options();
}
function legende() {
  const l = $("legende"), i = l.firstElementChild, w = [...l.lastElementChild.children]; l.hidden = false;
  if (cour === "vitesse") { i.style.background = "linear-gradient(90deg," + PLASMA.map(c => `rgb(${c})`).join() + ")"; w[0].textContent = T.lent; w[1].textContent = ""; w[2].textContent = T.vif; }
  else if (zones) { i.style.background = window.ZTEINTES[zones]; w[0].textContent = T.zones[zones]; w[1].textContent = w[2].textContent = ""; }
  else if (fond === "couleurs" && !(S.eau && S.eauNat)) { i.style.background = ""; w[0].textContent = nb(S.ech) + T.bas; w[1].textContent = T.median; w[2].textContent = nb(S.ech) + T.haut; }
  else l.hidden = true;
}
function mots(liste, actif, f) { const d = document.createElement("div"); d.className = "mots"; for (const [k, t] of liste) { const b = document.createElement("button"); b.textContent = t; b.setAttribute("aria-pressed", Array.isArray(actif) ? actif.includes(k) : actif === k); b.onclick = () => { f(k); ecrire(); }; d.append(b); } return d; }
function curseur(min, max, pas, v, f, fini) { const c = document.createElement("input"); c.type = "range"; c.min = min; c.max = max; c.step = pas; c.value = v; c.oninput = () => f(+c.value); if (fini) c.onchange = fini; return c; }
function options() {
  const o = $("options"); o.replaceChildren(); o.hidden = !menu; if (!menu) return; const dit = t => { const p = document.createElement("p"); p.textContent = t; return p; };
  if (menu === "fond") o.append(mots([["couleurs", T.fond.couleurs], ["naturel", T.fond.naturel], ["niveaux", T.fond.niveaux]], [fond, S.niveaux ? "niveaux" : ""], k => { if (k === "niveaux") S.niveaux = S.niveaux ? 0 : 1; else { fond = k; S.naturel = k === "naturel" ? 1 : 0; S.eauNat = k === "naturel" ? 1 : 0; } E.refaire(); }));
  if (menu === "courant") { const p = dit(debitDit()); o.append(mots([["", T.aucun], ["lignes", T.lignes], ["vitesse", T.vitesse]], cour, k => { cour = k; if (k) zones = ""; courant(); }), p, curseur(Math.log(20), Math.log(1400), .01, Math.log(debit), v => { debit = Math.exp(v); if (Math.abs(Math.log(debit / G.jour.q)) < .06) debit = G.jour.q; p.textContent = debitDit(); })); }
  if (menu === "zones") o.append(mots([["", T.aucune], ...Object.entries(T.zones)], zones, k => { zones = k; if (k) cour = cour === "vitesse" ? "" : cour; peindre(); }), ...(zones ? [dit(T.zdit[zones])] : []));
  if (menu === "vue") { o.append(mots([[1, T.relief + " × 1"], [2, "× 2"], [3, "× 3"]], S.ex, k => { S.ex = k; E.relief(); }), dit(T.heure), curseur(0, 1, .01, S.heure, v => { S.heure = v; E.bouger(); }), mots([["d", T.depart], ["h", T.dessus]], null, k => { aller(k === "d" ? DEPART : { ...V, el: 89, d: Math.min(1000, Math.max(300, V.d)) }); })); }
}
const rang = q => { let k = 0; while (k < 100 && G.rangs[k + 1] < q) k++; return k; };
const debitDit = () => (debit === G.jour.q ? T.jour.replace("{q}", nb(debit, 0)).replace("{d}", T.date(G.jour)) : T.choisi.replace("{q}", nb(debit, 0))) + T.rang.replace("{r}", rang(debit)).replace("{a}", G.depuis);
/* ---- déplacements ---- */
let vol = null; function aller(b) { const a = { ...V }, t0 = performance.now(), da = ((b.az - a.az + 540) % 360) - 180; const f = () => { let t = (performance.now() - t0) / 1100; if (vol !== f) return; t = Math.min(1, t); const e = t * t * (3 - 2 * t); V.x = a.x + (b.x - a.x) * e; V.y = a.y + (b.y - a.y) * e; V.d = a.d * Math.pow(b.d / a.d, e); V.az = a.az + da * e; V.el = a.el + (b.el - a.el) * e; E.bouger(); if (t < 1) requestAnimationFrame(f); else vol = null; }; vol = f; f(); }
const cv = $("scene"), doigts = new Map(); let geste = null, elan = null, tap = null, dernier = 0;
const mppx = () => V.d * 2 * E.cam.tan / cv.clientHeight;
function glisser(dx, dy) { const k = mppx(), a = V.az * Math.PI / 180, s = Math.max(.22, Math.sin(E.cam.el * Math.PI / 180)), X = -dx * k, Y = dy * k / s; V.x += Math.cos(a) * X + Math.sin(a) * Y; V.y += -Math.sin(a) * X + Math.cos(a) * Y; }
const etat2 = () => { const [a, b] = [...doigts.values()]; return { x: (a.x + b.x) / 2, y: (a.y + b.y) / 2, l: Math.hypot(b.x - a.x, b.y - a.y), a: Math.atan2(b.y - a.y, b.x - a.x) }; };
cv.addEventListener("pointerdown", e => { cv.setPointerCapture(e.pointerId); vol = elan = null; V.el = E.cam.el; doigts.set(e.pointerId, { x: e.clientX, y: e.clientY }); tap = doigts.size === 1 ? { x: e.clientX, y: e.clientY, t: performance.now() } : null; geste = doigts.size === 2 ? { ...etat2(), mode: "" , x0: 0, y0: 0 } : null; });
cv.addEventListener("pointermove", e => { const p = doigts.get(e.pointerId); if (!p) return; const dx = e.clientX - p.x, dy = e.clientY - p.y; p.x = e.clientX; p.y = e.clientY; if (tap && Math.hypot(p.x - tap.x, p.y - tap.y) > 8) tap = null;
  if (doigts.size === 1) { if (tap) return; if (e.pointerType === "mouse" && (e.buttons & 2 || e.shiftKey || e.ctrlKey)) { V.az -= dx * .28; V.el = borne(V.el + dy * .22, 4, 89.5); } else { glisser(dx, dy); elan = { dx, dy, t: performance.now() }; } E.bouger(); }
  else if (doigts.size === 2 && geste && !rG) rG = requestAnimationFrame(pincer); });
/* deux doigts : une seule lecture par image, quand les deux doigts ont bougé ; on décide entre pencher et zoomer d'après le chemin total */
let rG = 0; function pincer() { rG = 0; const g = geste; if (!g || doigts.size !== 2) return; const n = etat2(), tr = a => a > Math.PI ? a - 2 * Math.PI : a < -Math.PI ? a + 2 * Math.PI : a, da = tr(n.a - g.a), mx = n.x - g.x, my = n.y - g.y; g.x0 += mx; g.y0 += my; g.r = (g.r || 0) + da; g.l0 = g.l0 || g.l;
  if (!g.mode) { const z = Math.abs(Math.log(n.l / g.l0)), r = Math.abs(g.r), y = Math.abs(g.y0); if (z > .09 || r > .16) g.mode = "zoom"; else if (y > 16) g.mode = "pencher"; else if (Math.abs(g.x0) > 24) g.mode = "zoom"; }
  if (g.mode === "pencher") { V.el = borne(V.el + my * .22, 4, 89.5); V.az += mx * .12; } if (g.mode === "zoom") { V.d *= g.l / n.l; V.az -= da * 180 / Math.PI; glisser(mx, my); } g.x = n.x; g.y = n.y; g.l = n.l; g.a = n.a; if (g.mode) E.bouger(); }
const lever = e => { if (!doigts.delete(e.pointerId)) return; geste = null; if (doigts.size) { tap = null; return; }
  if (tap && performance.now() - tap.t < 450) { const now = performance.now(), p = E.viser(tap.x, tap.y); if (now - dernier < 330 && p) { dernier = 0; aller({ ...V, x: p.x, y: p.y, d: Math.max(14, V.d * .42), el: borne(V.el + 6, 14, 60) }); } else { dernier = now; dire(p); } }
  else if (elan && performance.now() - elan.t < 60) { let { dx, dy } = elan, u = performance.now(); const f = () => { if (!elan || elan.f !== f) return; const k = Math.exp(-(performance.now() - u) / 180); u = performance.now(); dx *= k; dy *= k; glisser(dx, dy); E.bouger(); if (Math.hypot(dx, dy) > .4) requestAnimationFrame(f); }; elan.f = f; f(); } };
cv.addEventListener("pointerup", lever); cv.addEventListener("pointercancel", e => { doigts.delete(e.pointerId); geste = tap = null; }); cv.addEventListener("contextmenu", e => e.preventDefault());
cv.addEventListener("wheel", e => { e.preventDefault(); vol = null; V.d *= Math.exp(borne(e.deltaY, -120, 120) * .0016); E.bouger(); }, { passive: false }); for (const n of ["gesturestart", "gesturechange"]) document.addEventListener(n, e => e.preventDefault());
addEventListener("keydown", e => { const k = { ArrowLeft: [40, 0], ArrowRight: [-40, 0], ArrowUp: [0, 40], ArrowDown: [0, -40] }[e.key]; if (e.target.tagName === "INPUT") return; if (k) glisser(...k); else if (e.key === "+" || e.key === "=") V.d *= .8; else if (e.key === "-") V.d *= 1.25; else return; E.bouger(); });
/* ce qu'il y a sous le doigt : hauteur d'eau, et position par rapport au fond médian */
let tI = 0; function dire(p) { const i = $("info"); clearTimeout(tI); if (!p) { i.hidden = true; return; } const M = E.M, u = Math.round((p.x - M.coin[0]) * 2 - .5), v = Math.round((M.coin[1] - p.y) * 2 - .5), z = E.hauteur(p.x, p.y, true), lit = u >= 0 && v >= 0 && u < 2048 && v < 2048 && M.bord[v * 2048 + u] > 127 && z < M.wl + .2; if (!lit) { i.hidden = true; return; }
  const e = Math.max(0, M.wl - z), m = Math.abs(z) < .05 ? T.pareil : (nb(Math.abs(z)) + (z < 0 ? T.dessous : T.auDessus)), c = champ && T.vit ? vitesse(p.x, p.y) : null; i.replaceChildren(); const b = document.createElement("b"), s = document.createElement("small"); b.textContent = nb(e) + T.deau; s.textContent = m + (cour && c !== null ? " · " + T.vit[c < .2 ? 0 : c < .45 ? 1 : c < .75 ? 2 : 3] : ""); i.append(b, s); i.hidden = false; tI = setTimeout(() => { i.hidden = true; }, 7000); }
/* ---- couches posées sur le fond ---- */
window.ZTEINTES = { creux: "#17d9c0", cassures: "#ffd21f", hauts: "#ff7f2a", calme: "#b57bff" };
const ZT = { creux: [["fosse"], ["creux"], ["relief1", 0], ["bassin"]], cassures: [["tombant"]], hauts: [["plage"], ["plateau"], ["relief1", 1]], calme: [["calme"], ["ralentie"], ["bordabri"], ["sillage"], ["anse"], ["courbe", 0]] };
const toile = (n, f) => { const c = document.createElement("canvas"); c.width = c.height = n; f(c.getContext("2d"), c); return c; };
function peindre() {
  if (zones) E.teinte(toile(2048, x => { x.fillStyle = window.ZTEINTES[zones]; for (const [t, k, m, A] of window.ZONES) { const q = ZT[zones].find(z => z[0] === t && (z[1] === undefined || z[1] === k)); if (!q) continue; x.globalAlpha = t === "courbe" ? .45 : t === "tombant" ? [.55, .8, 1][k] : t === "creux" ? .7 : 1; x.beginPath(); for (const a of A) { for (let i = 0; i < a.length; i += 2) i ? x.lineTo(a[i], a[i + 1]) : x.moveTo(a[i], a[i + 1]); x.closePath(); } x.fill("evenodd"); if (t === "tombant" || t === "bordabri") { x.lineWidth = 2; x.strokeStyle = x.fillStyle; x.stroke(); } } }), .82);
  else if (cour === "vitesse" && champ) { const n = G.n, p = new Uint8ClampedArray(n * n * 4); for (let i = 0; i < n * n; i++) { const c = plasma(Math.sqrt(champ.s[i] / champ.max)); p[4 * i] = c[0]; p[4 * i + 1] = c[1]; p[4 * i + 2] = c[2]; p[4 * i + 3] = champ.s[i] >= 0 && G.masque[i] ? 255 : 0; } E.teinte(toile(n, x => x.putImageData(new ImageData(p, n, n), 0, 0)), .9); }
  else E.teinte(null, 0);
}
/* ---- courant ---- */
function melanger() { if (champ) return; const A = G.champ, n = A.u.length, s = new Float32Array(n), h = []; for (let k = 0; k < n; k++) { s[k] = Math.hypot(A.u[k], A.v[k]); if (G.masque[k] && k % 7 === 0) h.push(s[k]); } h.sort((a, b) => a - b); champ = { u: A.u, v: A.v, s, max: h[Math.floor(h.length * .985)] || 1 }; }
const maille = (x, y) => { const M = E.M, i = Math.floor((x - M.coin[0]) / G.pas), j = Math.floor((M.coin[1] - y) / G.pas); return i < 0 || j < 0 || i >= G.n || j >= G.n ? -1 : j * G.n + i; };
const vitesse = (x, y) => { const k = maille(x, y); return k < 0 || !G.masque[k] ? null : champ.s[k] / champ.max; };
const fil = $("fils"), fx = fil.getContext("2d"), NG = 420, NQ = 14; let gouttes = [], tF = 0, tour = 0, rF = 0;
function naitre(g) { const R = borne(V.d * .85, 25, 620); for (let k = 0; k < 40; k++) { const r = R * Math.sqrt(Math.random()), a = Math.random() * 6.283, x = V.x + Math.cos(a) * r, y = V.y + Math.sin(a) * r, m = maille(x, y); if (m >= 0 && G.masque[m]) { g.x = x; g.y = y; g.q = []; g.vie = 1.5 + Math.random() * 3.5; g.age = 0; g.cache = true; return g; } } g.vie = 0; g.q = []; return g; }
function filer(t) {
  rF = 0; if (cour !== "lignes" || !champ) { fx.clearRect(0, 0, fil.width, fil.height); return; } const dt = Math.min(.05, (t - tF) / 1000 || .016); tF = t; tour++; while (gouttes.length < NG) gouttes.push(naitre({}));
  const w = fil.clientWidth, h = fil.clientHeight, k = Math.min(2, window.devicePixelRatio || 1); if (fil.width !== Math.round(w * k)) { fil.width = Math.round(w * k); fil.height = Math.round(h * k); } fx.setTransform(k, 0, 0, k, 0, 0); fx.clearRect(0, 0, w, h); fx.lineCap = "round";
  const vmax = V.d * .085 * borne(Math.sqrt(debit / G.jour.q), .4, 2.6), P = Array.from({ length: 32 }, () => []); const wl = E.M.wl * S.ex;
  gouttes.forEach((g, n) => { g.age += dt; if (g.age > g.vie || !g.q) return naitre(g); const m = maille(g.x, g.y); if (m < 0 || !G.masque[m]) return naitre(g); const s = champ.s[m] / champ.max, a = vmax / champ.max * dt * (.35 + .65 * Math.min(1, s)) ; g.x += champ.u[m] * a; g.y += champ.v[m] * a; const z = S.eau ? wl : E.hauteur(g.x, g.y) + .25 * S.ex; if (tour % 3 === 0 || !g.q.length) { g.q.push([g.x, g.y, z]); if (g.q.length > NQ) g.q.shift(); }
    if ((tour + n) % 10 === 0) g.cache = E.cache([g.x, g.y], z + .3); if (g.cache) return; let b = E.projeter(g.x, g.y, z); if (!b || b[0] < -40 || b[0] > w + 40 || b[1] < -40 || b[1] > h + 40) return; const c = Math.min(7, Math.floor(Math.sqrt(s) * 8)), vie = Math.min(1, g.age * 3, (g.vie - g.age) * 2);
    for (let i = g.q.length - 1; i >= 0; i--) { const p = E.projeter(...g.q[i]); if (!p) break; const al = Math.floor(borne((i + 1) / g.q.length * vie, 0, .999) * 4); P[c * 4 + al].push(b[0], b[1], p[0], p[1]); b = p; } });
  P.forEach((q, i) => { if (!q.length) return; const c = plasma(((i >> 2) + .7) / 8); fx.strokeStyle = `rgba(${c[0]},${c[1]},${c[2]},${[.22, .48, .75, 1][i & 3]})`; fx.lineWidth = 1.5 + (i & 3) * .35; fx.beginPath(); for (let j = 0; j < q.length; j += 4) { fx.moveTo(q[j], q[j + 1]); fx.lineTo(q[j + 2], q[j + 3]); } fx.stroke(); });
  rF = requestAnimationFrame(filer);
}
function courant() { if (!champ) melanger(); peindre(); if (cour === "lignes") { gouttes = []; if (!rF) rF = requestAnimationFrame(filer); } }
/* ---- mode d'emploi, mesures ---- */
function aide() { const c = $("corps"); c.replaceChildren(); $("aide").querySelector("h2").textContent = T.nav.aide; const esp = t => lang === "fr" ? t.replace(/ ([;:!?»%×])/g, "\u00a0$1").replace(/« /g, "«\u00a0").replace(/(\d) (cm|m|ms|s)\b/g, "$1\u00a0$2") : t; for (const [h, p] of T.aide) { const a = document.createElement("h3"), b = document.createElement("p"); a.textContent = h; b.textContent = esp(p); c.append(a, b); }
  const m = E.mes, d = E.dessin, a = document.createElement("h3"), b = document.createElement("p"); a.textContent = T.mesures; b.id = "mesures"; b.textContent = T.mdit.replace("{v}", nb(m.vite, 0)).replace("{e}", nb(m.echelle * 100, 0)).replace("{n}", m.net ? nb(m.net) : "…").replace("{p}", nb(m.passe, 0)).replace("{o}", nb(m.prep)).replace("{r}", d.W + " × " + d.H); c.append(a, b); $("aide").hidden = false; }
$("aide").querySelector("button").onclick = () => { $("aide").hidden = true; };
$("langue").onclick = () => { lang = lang === "fr" ? "en" : "fr"; try { localStorage.setItem("gp-langue", lang); } catch (e) {} ecrire(); if (!$("aide").hidden) aide(); };
$("eau").onclick = () => { S.eau = S.eau ? 0 : 1; S.eauNat = S.eau && fond === "couleurs" && !zones && cour !== "vitesse" ? 1 : fond === "naturel" ? 1 : 0; E.refaire(); ecrire(); };
for (const b of $("nav").children) b.onclick = () => { if (b.dataset.m === "aide") return aide(); menu = menu === b.dataset.m ? "" : b.dataset.m; ecrire(); };
/* ---- ouverture ---- */
Object.assign(V, DEPART); let n = 0; const total = 5, av = () => { n++; $("barre").style.width = Math.round(n / total * 88) + "%"; };
E.cbs.perdu = () => { $("attente").hidden = false; $("attente").querySelector("p").textContent = T.perdu; }; addEventListener("resize", () => E.taille()); addEventListener("orientationchange", () => setTimeout(() => E.taille(), 300));
function lireCourant(i) { const c = document.createElement("canvas"), k = G.n; c.width = c.height = k; const x = c.getContext("2d", { willReadFrequently: true }); x.drawImage(i, 0, 0); const d = x.getImageData(0, 0, k, k).data, u = new Float32Array(k * k), v = new Float32Array(k * k); G.masque = new Uint8Array(k * k); for (let a = 0; a < k * k; a++) { u[a] = (d[4 * a] - 128) / 127 * G.vmax; v[a] = (d[4 * a + 1] - 128) / 127 * G.vmax; G.masque[a] = d[4 * a + 2] > 127 ? 1 : 0; } G.champ = { u, v }; }
ecrire(); const ci = new Image(), cp = new Promise((ok, non) => { ci.onload = () => { av(); ok(); }; ci.onerror = non; }); ci.src = "courant.webp";
Promise.all([E.ouvrir($("scene"), window.META, RAMPE, av), cp]).then(() => { lireCourant(ci); melanger(); $("barre").style.width = "100%"; $("attente").classList.add("fini"); setTimeout(() => { $("attente").hidden = true; }, 700); window.PRET = true; }).catch(e => { console.error(e); $("attente").querySelector("p").textContent = T.echec + " (" + (e && e.message || e) + ")"; });
window.__page__ = { V, E, S, aller, regler(o) { if (o.zones !== undefined) zones = o.zones; if (o.cour !== undefined) cour = o.cour; if (o.menu !== undefined) menu = o.menu; if (o.debit) debit = o.debit; if (o.fond) { fond = o.fond; S.naturel = fond === "naturel" ? 1 : 0; } if (o.lang) lang = o.lang; melanger(); courant(); ecrire(); }, champ: () => champ };
})();
