/* Recherche et lecture des coordonnées. Fonctions pures, essayées par outils/essais_carte.py. */
(function () {
"use strict";
const LIM = { la0: 49.45, la1: 50.86, lo0: 2.8, lo1: 6.45 };           // boîte de la Wallonie : latitude et longitude ne s'y chevauchent pas
const norme = s => (s || "").toLowerCase().replace(/œ/g, "oe").replace(/æ/g, "ae").normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/[^a-z0-9]+/g, " ").trim();
const num = s => parseFloat(String(s).replace(",", "."));
/* deux nombres -> {la, lo}, ordre inversé reconnu ; {err: "hors"} si le point existe mais n'est pas dans la boîte */
function ordre(a, b) {
  if (!isFinite(a) || !isFinite(b)) return null;
  const dans = (la, lo) => la >= LIM.la0 && la <= LIM.la1 && lo >= LIM.lo0 && lo <= LIM.lo1;
  if (dans(a, b)) return { la: a, lo: b };
  if (dans(b, a)) return { la: b, lo: a };
  return Math.abs(a) <= 180 && Math.abs(b) <= 180 ? { err: "hors" } : null;
}
function lirePoint(texte) {
  let s = (texte || "").trim();
  if (!s) return null;
  if (/(maps\.app\.goo\.gl|goo\.gl\/maps|g\.co\/kgs|share\.google)/i.test(s)) return { err: "court" };
  const lien = /https?:\/\/|www\.|^geo:|maps\.google|google\.[a-z.]+\/maps|maps\.apple/i.test(s);
  if (lien) {
    try { s = decodeURIComponent(s.replace(/\+/g, " ")); } catch (e) {}
    const n = "(-?\\d{1,3}(?:\\.\\d+)?)"; let m = [...s.matchAll(new RegExp("!3d" + n + "!4d" + n, "g"))].pop();   // le lieu lui-même, avant le centre de la vue
    const d = s.match(/\/place\/([^/@]+)/), p = !m && d && /\d/.test(d[1]) ? lirePoint(d[1]) : null; if (p && !p.err) return p;
    m = m || s.match(new RegExp("[?&](?:q|query|ll|sll|destination|daddr|center|coordinate|cp)=(?:loc:)?\\s*" + n + "\\s*,\\s*" + n)) || s.match(new RegExp("@" + n + "," + n)) || s.match(new RegExp("^geo:" + n + "," + n)) || s.match(new RegExp("/(?:search|place|dir)/(?:[^/]*/)?" + n + "\\s*,\\s*" + n));
    if (m) return ordre(num(m[1]), num(m[2])) || { err: "illisible" };
    return p || { err: "illisible" };
  }
  /* degrés, minutes, secondes ; lettre avant ou après, O = ouest seulement si la valeur l'accompagne */
  if (/[°º]/.test(s) || /\d\s*[NSEWO]\b/i.test(s) || /\b[NSEW]\s*\d/i.test(s)) {
    let d = s.replace(/[^\d.,°º'′’´"″”“NSEWO\s-]/gi, " ").trim();
    if (/^[NSEWO]/i.test(d)) d = d.replace(/([NSEWO])\s*([^NSEWO]+)/gi, "$2$1 ");      // « N 50° … E 4° … » : la lettre passe derrière
    const re = /(-?\d{1,3}(?:[.,]\d+)?)\s*[°º]?\s*(?:(\d{1,2}(?:[.,]\d+)?)(?![\d.,]*\s*[°º])\s*['′’´]?\s*)?(?:(\d{1,2}(?:[.,]\d+)?)(?![\d.,]*\s*[°º])\s*(?:["″”“]|''|′′|’’)?\s*)?([NSEWO](?![a-z]))?/gi;
    const v = [...d.matchAll(re)];
    if (v.length === 2) {
      const L = v.map(m => { let x = Math.abs(num(m[1])) + (m[2] ? num(m[2]) / 60 : 0) + (m[3] ? num(m[3]) / 3600 : 0); return /^-/.test(m[1]) || /[SWO]/i.test(m[4] || "") ? -x : x; });
      return ordre(L[0], L[1]);
    }
  }
  if (/[a-zà-ÿ]{2}/i.test(s.replace(/\b(lat|latitude|lon|long|lng|longitude)\b/gi, ""))) return null;
  s = s.replace(/[a-z:=()[\]]/gi, " ");
  let t = s.match(/^\s*(-?\d{1,3}(?:\.\d+)?)[\s,;/|]+(-?\d{1,3}(?:\.\d+)?)\s*$/) && !/\d,\d+\s*[\s,;/|]\s*-?\d+,\d/.test(s) ? s.match(/-?\d+(?:\.\d+)?/g) : s.match(/-?\d+(?:,\d+)?/g);
  if (/\./.test(s)) t = s.match(/-?\d+(?:\.\d+)?/g);
  if (!t || t.length !== 2 || !(t.some(x => /[.,]\d\d/.test(x)) || t.every(x => /[.,]\d/.test(x)))) return null;
  return ordre(num(t[0]), num(t[1]));
}
/* index : {n: nom, k: clé normalisée, g: genre, ...} ; rang du genre à égalité de correspondance */
const POIDS = { voie: 0, lac: 0, v0: 1, v1: 1, v2: 2, v3: 3, ouv: 3.4, bief: 4, v4: 7, v5: 9 };
function chercher(index, texte, max) {
  const q = norme(texte); if (!q) return [];
  const mots = q.split(" "), R = [];
  for (const o of index) {
    let s = 0; const k = " " + o.k + " ";
    if (o.k === q) s = 0; else if (o.k.startsWith(q)) s = 1; else if (k.includes(" " + q)) s = 2; else if (mots.every(m => k.includes(" " + m))) s = 3; else if (q.length > 2 && o.k.includes(q)) s = 4; else if (o.k2 && mots.every(m => (" " + o.k2 + " ").includes(" " + m))) s = 3; else continue;
    R.push([s * 1.6 + POIDS[o.g] + (o.d || 0), o.k.length, o]);
  }
  return R.sort((a, b) => a[0] - b[0] || a[1] - b[1] || (a[2].n < b[2].n ? -1 : 1)).slice(0, max || 40).map(r => r[2]);
}
/* où surligner : positions du texte cherché dans le nom affiché */
function surligner(nom, texte) {
  const plat = []; let p = "";
  for (let i = 0; i < nom.length; i++) { const c = norme(nom[i]) || " "; for (const x of c) { p += x; plat.push(i); } }
  const q = norme(texte), R = [];
  const un = m => { let i = (" " + p).indexOf(" " + m); if (i < 0) i = p.indexOf(m); if (i >= 0) R.push([plat[i], plat[i + m.length - 1] + 1]); };
  if (p.includes(q)) un(q); else q.split(" ").forEach(un);
  return R.sort((a, b) => a[0] - b[0]);
}
window.CHERCHER = { norme, lirePoint, chercher, surligner, LIM };
})();
