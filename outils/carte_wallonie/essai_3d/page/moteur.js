/* Moteur : prépare les hauteurs, règle la caméra, dessine vite en mouvement et de mieux en mieux à l'arrêt. */
window.MOTEUR = (function () {
"use strict";
const N = 2048, Z = window.NUANCEURS, rad = Math.PI / 180, borne = (x, a, b) => Math.min(b, Math.max(a, x));
let gl, cv, M, par, P = {}, U = {}, T = {}, F = {}, dpr = 1, W = 0, H = 0, hf, hl, cbs = {};
const vue = { x: 0, y: 0, d: 500, az: 307, el: 14 }, cam = {}, etat = { ex: 2, ech: 2.5, eau: 0, naturel: 0, niveaux: 0, coua: 0, heure: .62, fov: 50 };
const mes = { vite: 0, echelle: .5, passe: 0, net: 0, prep: 0, t0: 0 };
const NP = 48;
let passes = 0, propre = false, tBouge = -1e9, cloture = null, tSoumis = 0, quoi = "", nbLignes = 64, ligne = 0, fine = null, pret = false, copie = false, boucle = 0, finPret = false, tArret = 0, perdu = false;
/* ---- programmes ---- */
function lancer(nom, fs) { const p = gl.createProgram(), sh = [[gl.VERTEX_SHADER, Z.VS], [gl.FRAGMENT_SHADER, fs]].map(([t, s]) => { const h = gl.createShader(t); gl.shaderSource(h, s); gl.compileShader(h); gl.attachShader(p, h); return h; }); gl.bindAttribLocation(p, 0, "p"); gl.linkProgram(p); P[nom] = p; p.sh = sh; }
function finir(nom) { const p = P[nom]; if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw Error(nom + " : " + (p.sh.map(h => gl.getShaderInfoLog(h)).join(" ") || gl.getProgramInfoLog(p))); const u = U[nom] = {}, k = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS); for (let i = 0; i < k; i++) { const a = gl.getActiveUniform(p, i).name; u[a] = gl.getUniformLocation(p, a); } gl.useProgram(p); for (const [n, v] of Object.entries({ H: 0, PH0: 1, PH1: 2, FOND: 3, K: 4, COU: 5, LOIN: 6, PREV: 7, A: 7, B: 8, T: 9 })) if (u[n]) gl.uniform1i(u[n], v); }
/* ---- textures ---- */
const lier = (u, t, c = gl.TEXTURE_2D) => { gl.activeTexture(gl.TEXTURE0 + u); gl.bindTexture(c, t); };
function texture(u, f, filtre, w, h, src, mip) { const t = gl.createTexture(); lier(u, t); if (src && src.tagName) gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, src); else { gl.texStorage2D(gl.TEXTURE_2D, 1, f, w, h); if (src) gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, w, h, gl.RGBA, gl.UNSIGNED_BYTE, src); }
  if (mip) gl.generateMipmap(gl.TEXTURE_2D); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, mip ? gl.LINEAR_MIPMAP_LINEAR : filtre); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, filtre); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE); return t; }
function cible(t) { const f = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, f); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, t, 0); if (gl.checkFramebufferStatus(gl.FRAMEBUFFER) !== gl.FRAMEBUFFER_COMPLETE) throw Error("cible de rendu refusée"); return f; }
const tri = () => gl.drawArrays(gl.TRIANGLES, 0, 3);
const image = (src, avance) => new Promise((ok, non) => { const i = new Image(); i.decoding = "async"; i.onload = () => { avance && avance(); ok(i); }; i.onerror = () => non(Error("fichier introuvable : " + src)); i.src = src; });
function lire(img, somme) { const c = document.createElement("canvas"); c.width = c.height = N; const x = c.getContext("2d", { willReadFrequently: true, colorSpace: "srgb" }); x.imageSmoothingEnabled = false; x.drawImage(img, 0, 0); const d = x.getImageData(0, 0, N, N).data; let s = 0; for (let i = 0; i < d.length; i += 4) s += d[i] + d[i + 1] + d[i + 2]; c.width = c.height = 1; if (s !== somme) throw Error("le navigateur a modifié les hauteurs (" + s + " au lieu de " + somme + ")"); return d; }
/* ---- hauteurs ---- */
function uniformesCouche(u) { gl.uniform1f(u.WL, M.wl * etat.ex); gl.uniform1f(u.EX, etat.ex); if (u.PF) gl.uniform1f(u.PF, fine ? fine.pas : 0); if (u.CF) gl.uniform2f(u.CF, fine ? fine.x : 0, fine ? fine.y : 0); if (u.COIN) gl.uniform2fv(u.COIN, M.coin); if (u.MID) gl.uniform2fv(u.MID, M.mid); }
function fabriquer(c, ox, oy, pas) {
  gl.disable(gl.SCISSOR_TEST); gl.useProgram(P.fabrique); const u = U.fabrique; uniformesCouche(u); gl.uniform2f(u.ORG, ox, oy); gl.uniform1f(u.PAS, pas); gl.uniform1f(u.OR, M.OR - M.med); gl.uniform1i(u.QUI, c);
  gl.bindFramebuffer(gl.FRAMEBUFFER, F.T); gl.viewport(0, 0, N, N); tri(); gl.useProgram(P.niveau); let a = "T", b = "S";
  for (let l = 0; l < 10; l++) { const n = N >> l; gl.uniform1i(U.niveau.L, l); gl.viewport(0, 0, n, n); lier(9, T[a]); gl.bindFramebuffer(gl.FRAMEBUFFER, F[b]); tri();
    if (copie) { lier(0, T.H, gl.TEXTURE_2D_ARRAY); gl.copyTexSubImage3D(gl.TEXTURE_2D_ARRAY, l, 0, 0, c, 0, 0, n, n); } else { gl.bindFramebuffer(gl.FRAMEBUFFER, F.H); gl.framebufferTextureLayer(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, T.H, l, c); tri(); } [a, b] = [b, a]; }
}
/* la carte graphique a-t-elle rangé les bonnes hauteurs ? comparaison avec le calcul du processeur, en trois points */
function controler() { let pire = 0; for (const [i, j] of [[900, 1040], [1300, 1300], [300, 300]]) { gl.bindFramebuffer(gl.FRAMEBUFFER, F.H); gl.framebufferTextureLayer(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, T.H, 0, 0); if (gl.checkFramebufferStatus(gl.FRAMEBUFFER) !== gl.FRAMEBUFFER_COMPLETE) return copie ? 0 : 99; const p = new Float32Array(4); gl.readPixels(i, j, 1, 1, gl.RGBA, gl.FLOAT, p); const z = hf[j * N + i], v = z < M.wl ? z * etat.ex : z + (etat.ex - 1) * M.wl; pire = Math.max(pire, Math.abs(p[1] - v)); } return pire; }
function couches() { fabriquer(0, M.coin[0], M.coin[1], .5); fabriquer(1, M.mid[0] - 2048, M.mid[1] + 2048, 2); fine = null; }
/* couche fine : pas choisi d'après la distance, centrée un peu devant la caméra ; refaite quand le regard s'en éloigne */
function affiner(exact) {
  const D = Math.max(6, vue.d), pas = borne(Math.pow(2, Math.round(Math.log2(D * (exact ? .0007 : .0010)))), 1 / 64, .5), R = pas * 1024; if (pas >= .5) { fine = null; return; }
  const f = Math.min(D * .12, R * .3), cx = vue.x - cam.dv[0] / cam.hz * f, cy = vue.y - cam.dv[1] / cam.hz * f; if (fine && fine.pas === pas && Math.max(Math.abs(cx - fine.x), Math.abs(cy - fine.y)) < R * (exact ? .12 : .45)) return;
  const g = pas * 16; fine = { pas, x: Math.round(cx / g) * g, y: Math.round(cy / g) * g }; fabriquer(2, fine.x - R, fine.y + R, pas);
}
/* hauteur (m, relief exagéré) au point ; brute = sans exagération */
function hauteur(x, y, brute) {
  let z; const u = (x - M.coin[0]) * 2 - .5, v = (M.coin[1] - y) * 2 - .5;
  if (u >= 0 && v >= 0 && u < N - 1 && v < N - 1) { const i = u | 0, j = v | 0, a = u - i, b = v - j, k = j * N + i; z = (hf[k] * (1 - a) + hf[k + 1] * a) * (1 - b) + (hf[k + N] * (1 - a) + hf[k + N + 1] * a) * b; }
  else { const i = borne(Math.round((x - M.mid[0] + 2048) / 2 - .5), 0, N - 1), j = borne(Math.round((M.mid[1] + 2048 - y) / 2 - .5), 0, N - 1); z = hl[j * N + i]; }
  return brute ? z : z < M.wl ? z * etat.ex : z + (etat.ex - 1) * M.wl;
}
/* ---- caméra ---- */
function camera() {
  vue.x = borne(vue.x, -440, 440); vue.y = borne(vue.y, -440, 440); vue.d = borne(vue.d, 9, 1100); vue.el = borne(vue.el, 4, 89.5); const zt = Math.min(hauteur(vue.x, vue.y), M.wl * etat.ex + 1); let el = vue.el, f, c;
  for (let k = 0; k < 90; k++) { const a = vue.az * rad, e = el * rad; f = [Math.sin(a) * Math.cos(e), Math.cos(a) * Math.cos(e), -Math.sin(e)]; c = [vue.x - f[0] * vue.d, vue.y - f[1] * vue.d, zt - f[2] * vue.d]; let sol = -1e9; for (const t of [0, .06, .14]) { const x = c[0] + f[0] * vue.d * t, y = c[1] + f[1] * vue.d * t, h = hauteur(x, y), eau = h < M.wl * etat.ex + .5; sol = Math.max(sol, (etat.eau && eau ? M.wl * etat.ex : h) + (eau ? Math.min(2.2, vue.d * .12) : Math.min(16, 3 + vue.d * .06)) + f[2] * vue.d * -t); } if (c[2] >= sol || el >= 89.4) break; el += 1; }
  const r = [Math.cos(vue.az * rad), -Math.sin(vue.az * rad), 0], u = [r[1] * f[2] - r[2] * f[1], r[2] * f[0] - r[0] * f[2], r[0] * f[1] - r[1] * f[0]]; Object.assign(cam, { c, dv: f, dr: r, du: u, el, hz: Math.max(.05, Math.hypot(f[0], f[1])), tan: Math.tan(etat.fov * rad / 2) });
}
function projeter(x, y, z) { const a = x - cam.c[0], b = y - cam.c[1], c = z - cam.c[2], d = a * cam.dv[0] + b * cam.dv[1] + c * cam.dv[2]; if (d < 1) return null; const k = H / 2 / dpr / cam.tan / d; return [W / 2 / dpr + (a * cam.dr[0] + b * cam.dr[1]) * k, H / 2 / dpr - (a * cam.du[0] + b * cam.du[1] + c * cam.du[2]) * k, d]; }
/* point du relief sous le doigt */
function viser(px, py) { const q = (px - W / 2 / dpr) / (H / 2 / dpr) * cam.tan, s = (H / 2 / dpr - py) / (H / 2 / dpr) * cam.tan, d = [0, 1, 2].map(i => cam.dv[i] + cam.dr[i] * q + cam.du[i] * s), n = Math.hypot(...d); let t = 0, pas = .5; for (let k = 0; k < 900; k++) { const x = cam.c[0] + d[0] / n * t, y = cam.c[1] + d[1] / n * t, z = cam.c[2] + d[2] / n * t, e = z - hauteur(x, y); if (e < .05) { if (pas < .06) return { x, y, z, t }; t -= pas; pas *= .3; } else pas = Math.max(.05, Math.min(e * .35, 12)); t += pas; if (t > 4000) return null; } return null; }
function cache(p, z) { const n = 22, a = p[0] - cam.c[0], b = p[1] - cam.c[1], c = z - cam.c[2]; for (let k = 1; k < n; k++) { const t = 1 - Math.pow(k / n, 1.6); if (cam.c[2] + c * t < hauteur(cam.c[0] + a * t, cam.c[1] + b * t) - .3) return true; } return false; }
/* ---- dessin ---- */
function soleil() { const h = etat.heure, az = (105 + 215 * h) * rad, el = (9 + 33 * Math.sin(Math.PI * borne(h, .02, .98))) * rad, c = borne((el / rad - 8) / 22, 0, 1); return { d: [Math.sin(az) * Math.cos(el), Math.cos(az) * Math.cos(el), Math.sin(el)], l: [7.6, 4.6 + 1.3 * c, 2.3 + 1.8 * c] }; }
function uniformes(u, w, h) { uniformesCouche(u); const s = soleil(); gl.uniform2f(u.RES, w, h); gl.uniform1f(u.ECH, etat.ech); gl.uniform1f(u.EAU, etat.eau); gl.uniform1f(u.FOV, etat.fov * rad); if (u.FOC) gl.uniform1f(u.FOC, vue.d * .92); if (u.OUV) gl.uniform1f(u.OUV, Math.min(.4, vue.d * .0008)); gl.uniform1f(u.NATUREL, etat.naturel || (etat.eau && !etat.coua && !etat.niveaux && etat.eauNat !== 0 ? 1 : 0)); gl.uniform1f(u.NIVEAUX, etat.niveaux); gl.uniform1f(u.COUA, etat.coua); gl.uniform3fv(u.CAM, cam.c); gl.uniform3fv(u.DV, cam.dv); gl.uniform3fv(u.DR, cam.dr); gl.uniform3fv(u.DU, cam.du); gl.uniform3fv(u.SOL, s.d); gl.uniform3fv(u.LS, s.l); lier(0, T.H, gl.TEXTURE_2D_ARRAY); }
function vite(q) { const w = Math.max(2, Math.round(W * q)), h = Math.max(2, Math.round(H * q)); if (T.vw !== w || T.vh !== h) { if (T.V) { gl.deleteTexture(T.V); gl.deleteFramebuffer(F.V); } T.V = texture(7, gl.RGBA16F, gl.LINEAR, w, h); F.V = cible(T.V); T.vw = w; T.vh = h; } gl.useProgram(P.vite); uniformes(U.vite, w, h); gl.uniform1f(U.vite.REFLET, 1); gl.bindFramebuffer(gl.FRAMEBUFFER, F.V); gl.viewport(0, 0, w, h); tri(); }
function montrer(mel) { gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.viewport(0, 0, W, H); gl.useProgram(P.ecran); lier(7, T.V); lier(8, mel > 0 ? T["A" + passes % 2] : T.V); gl.uniform2f(U.ecran.RES, W, H); gl.uniform1f(U.ecran.MEL, mel); gl.uniform1f(U.ecran.NET, .28 + .22 * mel); tri(); }
function passe() { gl.useProgram(P.fin); const u = U.fin; if (!ligne) uniformes(u, W, H); lier(0, T.H, gl.TEXTURE_2D_ARRAY); gl.uniform1f(u.AN, passes); lier(7, T["A" + passes % 2]); gl.bindFramebuffer(gl.FRAMEBUFFER, F["A" + (passes + 1) % 2]); gl.viewport(0, 0, W, H); gl.enable(gl.SCISSOR_TEST); const n = Math.min(nbLignes, H - ligne); gl.scissor(0, ligne, W, n); tri(); gl.disable(gl.SCISSOR_TEST); ligne += n; if (ligne >= H) { ligne = 0; passes++; return true; } return false; }
const soumettre = q => { quoi = q; tSoumis = performance.now(); cloture = gl.fenceSync(gl.SYNC_GPU_COMMANDS_COMPLETE, 0); gl.flush(); };
function tour(t) {
  boucle = 0; if (!pret || perdu) return;
  if (cloture) { const s = gl.clientWaitSync(cloture, 0, 0); if (s === gl.TIMEOUT_EXPIRED) return demander(); const dt = performance.now() - tSoumis; gl.deleteSync(cloture); cloture = null;
    if (quoi === "vite") { mes.vite = mes.vite ? mes.vite * .8 + dt * .2 : dt; mes.echelle = borne(mes.echelle * (dt > 38 ? .86 : dt < 21 ? 1.05 : 1), .22, 1); }
    if (quoi === "passe") { mes.passe = mes.passe ? mes.passe * .9 + dt / Math.max(1, nbLignes) * H * .1 : dt / nbLignes * H; nbLignes = Math.round(borne(nbLignes * borne(26 / dt, .5, 1.6), 8, H)); } }
  const bouge = performance.now() - tBouge < 130;
  if (bouge) { camera(); affiner(false); vite(mes.echelle); montrer(0); passes = 0; ligne = 0; propre = false; soumettre("vite"); cbs.image && cbs.image(); return demander(); }
  if (!propre) { camera(); affiner(true); vite(Math.min(1, Math.max(mes.echelle * 1.5, .6))); montrer(0); propre = true; passes = 0; ligne = 0; tArret = performance.now(); soumettre("prep"); cbs.image && cbs.image(); return demander(); }
  if (!finPret) { if (!Z.par || gl.getProgramParameter(P.fin, Z.par.COMPLETION_STATUS_KHR)) { finir("fin"); finPret = true; } return demander(); }
  if (passes < NP) { if (passe()) { if (passes > 2 && (passes < 12 || passes % 3 === 0 || passes === NP)) montrer(borne((passes - 2) / 8, 0, 1)); if (passes === NP) { mes.net = (performance.now() - tArret) / 1000; cbs.net && cbs.net(); } } soumettre("passe"); return demander(); }
}
function demander() { if (!boucle) boucle = requestAnimationFrame(tour); }
function bouger() { tBouge = performance.now(); demander(); }
function refaire() { propre = false; demander(); }
function taille() { dpr = Math.min(3, window.devicePixelRatio || 1); let w = Math.round(cv.clientWidth * dpr), h = Math.round(cv.clientHeight * dpr); if (etat.qualite) { w = Math.round(w * etat.qualite); h = Math.round(h * etat.qualite); dpr *= etat.qualite; } const mx = Math.sqrt(4.2e6 / (w * h)); if (mx < 1) { w = Math.round(w * mx); h = Math.round(h * mx); dpr *= mx; } if (w === W && h === H) return; W = cv.width = w; H = cv.height = h; for (const i of [0, 1]) { if (T["A" + i]) { gl.deleteTexture(T["A" + i]); gl.deleteFramebuffer(F["A" + i]); } T["A" + i] = texture(7, gl.RGBA16F, gl.LINEAR, W, H); F["A" + i] = cible(T["A" + i]); } nbLignes = Math.min(nbLignes, H); if (pret) refaire(); }
async function ouvrir(canevas, meta, rampe, avance) {
  cv = canevas; M = meta; M.wl = M.WL - M.med; mes.t0 = performance.now(); gl = cv.getContext("webgl2", { antialias: false, alpha: false, depth: false, stencil: false, powerPreference: "high-performance", preserveDrawingBuffer: true }); if (!gl) throw Error("WebGL 2 absent");
  cv.addEventListener("webglcontextlost", e => { e.preventDefault(); perdu = true; cbs.perdu && cbs.perdu(); }); if (!gl.getExtension("EXT_color_buffer_float") && !gl.getExtension("EXT_color_buffer_half_float")) throw Error("rendu en virgule flottante absent"); Z.par = gl.getExtension("KHR_parallel_shader_compile");
  const b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0); gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1);
  lancer("fabrique", Z.FABRIQUE); lancer("niveau", Z.NIVEAU); lancer("vite", Z.VITE); lancer("ecran", Z.ECRAN); lancer("fin", Z.FIN);
  const [fo, lo, p0, p1] = await Promise.all(["fond.webp", "loin.webp", "photo.webp", "photo-loin.webp"].map(f => image(f, avance)));
  let d = lire(fo, M.somme[0]); hf = new Float32Array(N * N); const o = M.OR - M.med; M.bord = new Uint8Array(N * N); for (let i = 0, k = 0; i < hf.length; i++, k += 4) { hf[i] = (d[k] * 256 + d[k + 1]) * .01 + o; M.bord[i] = d[k + 2]; } T.FOND = texture(3, gl.RGBA8, gl.LINEAR, N, N, new Uint8Array(d.buffer)); await 0;
  d = lire(lo, M.somme[1]); hl = new Float32Array(N * N); for (let i = 0, k = 0; i < hl.length; i++, k += 4) hl[i] = (d[k] * 256 + d[k + 1]) * .25 + o; T.LOIN = texture(6, gl.RGBA8, gl.NEAREST, N, N, new Uint8Array(d.buffer)); d = null; await 0;
  T.P0 = texture(1, 0, gl.LINEAR, 0, 0, p0, true); T.P1 = texture(2, 0, gl.LINEAR, 0, 0, p1, true); const k = new Uint8Array(1024); for (let i = 0; i < 256; i++) { const x = (i / 255 - .5) / .498; let j = 0; while (j < rampe.length - 2 && x > rampe[j + 1][0]) j++; const A = rampe[j], B = rampe[j + 1], f = borne((x - A[0]) / (B[0] - A[0]), 0, 1); for (let c = 0; c < 3; c++) k[4 * i + c] = A[c + 1] + (B[c + 1] - A[c + 1]) * f; k[4 * i + 3] = 255; } T.K = texture(4, gl.RGBA8, gl.LINEAR, 256, 1, k); T.C = texture(5, gl.RGBA8, gl.LINEAR, 4, 4, new Uint8Array(64));
  T.T = texture(9, gl.RG16F, gl.NEAREST, N, N); F.T = cible(T.T); T.S = texture(9, gl.RG16F, gl.NEAREST, N, N); F.S = cible(T.S); T.H = gl.createTexture(); lier(0, T.H, gl.TEXTURE_2D_ARRAY); gl.texStorage3D(gl.TEXTURE_2D_ARRAY, 10, gl.RG16F, N, N, 3); gl.texParameteri(gl.TEXTURE_2D_ARRAY, gl.TEXTURE_MIN_FILTER, gl.NEAREST_MIPMAP_NEAREST); gl.texParameteri(gl.TEXTURE_2D_ARRAY, gl.TEXTURE_MAG_FILTER, gl.NEAREST);
  await new Promise(r => setTimeout(r, 0)); for (const n of ["fabrique", "niveau", "vite", "ecran"]) finir(n); gl.disable(gl.DITHER); F.H = gl.createFramebuffer(); couches(); let ec = controler(), er = gl.getError(); if (ec > 2.5 || er) { copie = true; couches(); ec = controler(); er = gl.getError(); if (ec > 2.5 || er) throw Error('hauteurs mal rangées (' + ec.toFixed(2) + ' m, ' + er + ')'); } mes.ecart = ec; mes.copie = copie; taille(); camera(); pret = true; mes.prep = (performance.now() - mes.t0) / 1000; const e = gl.getError(); if (e) throw Error("erreur graphique " + e); refaire();
}
function teinte(canevas, a) { if (canevas) { lier(5, T.C); gl.deleteTexture(T.C); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, true); T.C = texture(5, 0, gl.LINEAR, 0, 0, canevas, true); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false); } etat.coua = a; refaire(); }
return { ouvrir, vue, cam, etat, mes, cbs, bouger, refaire, taille, camera, projeter, viser, hauteur, cache, teinte, relief() { couches(); refaire(); }, get dessin() { return { passes, NP, fine, W, H, dpr, finPret, propre }; }, get M() { return M; } };
})();
