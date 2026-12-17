// Rend le vrai widget en page HTML (arbre Scriptable → flexbox, dessins rejoués sur canvas)
// pour le regarder avant de le pousser. Usage : node rendu.js <dossier du module> <sortie.html>
// Approximation : polices Inter au lieu de SF, mise en page proche de celle d'iOS, pas identique.
const fs = require("fs"), path = require("path");
const { creer } = require("./scriptable-simule.js");
const code = fs.readFileSync(path.join(process.argv[2], "claude-dashboard.js"), "utf8");
const AF = Object.getPrototypeOf(async function () {}).constructor, VD = Date;
const TAILLES = { small: [170, 170], medium: [364, 170], large: [364, 382], accessoryRectangular: [172, 76], accessoryCircular: [76, 76], accessoryInline: [257, 26] };
const CONFIG = {
  reset: { jour: 3, heure: 18 }, canaux: [], accent: "#D97757",
  taches: [{ nom: "Passage A", jours: [2, 3], h: 0, m: 26 }, { nom: "Bulletin B", jours: [3], h: 19, m: 36 }, { nom: "Veille C", jours: [4], h: 18, m: 38 }],
};

function couleur(c) {
  if (!c) return null;
  const h = c.hex.replace("#", "");
  return "rgba(" + [0, 2, 4].map(i => parseInt(h.slice(i, i + 2), 16)).join(",") + "," + c.alpha + ")";
}
function police(f) {
  const m = /^(ultraLight|thin|light|regular|medium|semibold|bold|heavy|black)?(Monospaced|Rounded)?SystemFont$/i.exec(f.nom.replace(/^system/, "regularSystem")) || [];
  const poids = { ultraLight: 200, thin: 250, light: 300, regular: 400, medium: 500, semibold: 600, bold: 700, heavy: 800, black: 900 }[m[1]] || 400;
  const famille = m[2] === "Monospaced" ? "'JetBrains Mono','DejaVu Sans Mono',monospace" : "Inter,'DejaVu Sans',sans-serif";
  return poids + " " + f.taille + "px " + famille;
}
function chrono(d, maintenant) {
  let s = Math.max(0, Math.round((d.getTime() - maintenant) / 1000));
  const deux = n => (n < 10 ? "0" : "") + n;
  return (s >= 3600 ? deux(Math.floor(s / 3600)) + ":" : "") + deux(Math.floor((s % 3600) / 60)) + ":" + deux(s % 60);
}

function lire(n, k) { try { return n[k]; } catch (e) { return undefined; } }
function html(n, sens, ctx) {
  const st = [];
  if (n.__nom === "texte" || n.__nom === "date") {
    const t = n.__nom === "date" ? chrono(lire(n, "date"), ctx.maintenant) : lire(n, "text");
    if (lire(n, "font")) st.push("font:" + police(lire(n, "font")));
    st.push("color:" + (couleur(lire(n, "textColor")) || "#fff"), "white-space:nowrap", "flex:none", "line-height:1.2");
    return '<div style="' + st.join(";") + '">' + t.replace(/&/g, "&amp;").replace(/</g, "&lt;") + "</div>";
  }
  if (n.__nom === "image") {
    const l = lire(n, "imageSize") ? lire(n, "imageSize").width : lire(n, "image").size.width, h = lire(n, "imageSize") ? lire(n, "imageSize").height : lire(n, "image").size.height;
    ctx.dessins.push({ l: lire(n, "image").size.width, h: lire(n, "image").size.height, ops: lire(n, "image").ops.map(([m, a]) => [m, a.map(x => x && x.__ops ? x.__ops.filter(o => o[0] === "addLines").map(o => o[1][0].map(p => [p.x, p.y])) : x)]) });
    return '<canvas data-i="' + (ctx.dessins.length - 1) + '" style="width:' + l + "px;height:" + h + 'px;flex:none"></canvas>';
  }
  if (n.__nom === "espace") {
    if (lire(n, "length") === null || lire(n, "length") === undefined) return '<div style="flex:1 1 0"></div>';
    return '<div style="flex:none;' + (sens === "h" ? "width" : "height") + ":" + lire(n, "length") + 'px"></div>';
  }
  const racine = n.__nom === "ListWidget", dir = racine ? "v" : lire(n, "disposition") || "h";
  st.push("display:flex", "flex-direction:" + (dir === "v" ? "column" : "row"), "box-sizing:border-box", "flex:none");
  const al = { haut: "flex-start", centre: "center", bas: "flex-end" }[lire(n, "alignement")] || "flex-start";
  st.push("align-items:" + (racine ? "center" : al));
  if (racine) st.push("justify-content:center");
  if (lire(n, "spacing")) st.push("gap:" + lire(n, "spacing") + "px");
  const pad = lire(n, "padding") || (racine ? ctx.marge : null);
  if (pad) st.push("padding:" + pad.map(x => x + "px").join(" "));
  if (lire(n, "backgroundColor")) st.push("background:" + couleur(lire(n, "backgroundColor")));
  if (lire(n, "cornerRadius")) st.push("border-radius:" + lire(n, "cornerRadius") + "px");
  if (lire(n, "borderWidth")) st.push("border:" + lire(n, "borderWidth") + "px solid " + couleur(lire(n, "borderColor")));
  if (racine) st.push("width:" + ctx.taille[0] + "px", "height:" + ctx.taille[1] + "px", "border-radius:" + (ctx.rond ? "50%" : "24px"), "overflow:hidden", "color:#fff");
  else if (lire(n, "size")) { if (lire(n, "size").width) st.push("width:" + lire(n, "size").width + "px"); if (lire(n, "size").height) st.push("height:" + lire(n, "size").height + "px"); }
  else if (sens === "v" && dir === "h" && (n.__arbre || []).some(e => e.__nom === "espace" && e.length == null)) st.push("align-self:stretch");
  return '<div style="' + st.join(";") + '">' + (n.__arbre || []).map(e => html(e, dir, ctx)).join("") + "</div>";
}

async function tirer(famille, iso, credit, titre) {
  const fixe = new VD(iso).getTime();
  global.Date = class extends VD { constructor(...a) { if (a.length) super(...a); else super(fixe); } static now() { return fixe; } };
  const sim = creer({ dansWidget: true, famille, reseau: {}, fichiers: credit ? { "/docs/claude-dashboard/credit.json": JSON.stringify(credit) } : {} });
  Object.keys(sim.globaux).forEach(n => { global[n] = sim.globaux[n]; });
  try { await new AF("CONFIG", code)(CONFIG); } finally { Object.keys(sim.globaux).forEach(n => { delete global[n]; }); global.Date = VD; }
  const ctx = { maintenant: fixe, dessins: [], taille: TAILLES[famille], marge: famille.indexOf("accessory") === 0 ? [0, 0, 0, 0] : [16, 16, 16, 16], rond: famille === "accessoryCircular" };
  const fond = famille.indexOf("accessory") === 0 ? "#3a4656" : "#000";
  return { titre, corps: '<div class="cadre" style="background:' + fond + '">' + html(sim.journal.widget, "v", ctx) + "</div>", dessins: ctx.dessins };
}

(async () => {
  const t = new VD("2026-12-17T09:00:00Z").getTime();
  const plein = { session: 29, t_session: t, semaine: 62, t_semaine: t };
  const vues = [
    await tirer("large", "2026-12-17T09:12:00Z", plein, "Grand · 71 % et 38 %"),
    await tirer("large", "2026-12-17T09:12:00Z", null, "Grand · en attente du crédit"),
    await tirer("large", "2026-12-17T09:12:00Z", { session: 92, t_session: t, semaine: 100, t_semaine: t }, "Grand · presque vide / épuisé"),
    await tirer("medium", "2026-12-17T09:12:00Z", plein, "Moyen"),
    await tirer("accessoryRectangular", "2026-12-17T09:12:00Z", plein, "Écran verrouillé · rectangle"),
    await tirer("accessoryCircular", "2026-12-17T09:12:00Z", plein, "Écran verrouillé · rond"),
  ];
  const page = `<!doctype html><meta charset="utf-8"><style>body{margin:0;padding:24px;background:#0b0b0b;font-family:Inter,sans-serif;color:#aaa;display:flex;flex-wrap:wrap;gap:28px;width:820px}
.vue{display:flex;flex-direction:column;gap:8px;font-size:12px}.cadre{padding:14px;border-radius:30px;display:inline-flex}</style>
${vues.map((v, k) => '<div class="vue" data-v="' + k + '"><div>' + v.titre + "</div>" + v.corps + "</div>").join("")}
<script>
const dessins = ${JSON.stringify(vues.map(v => v.dessins))};
const col = c => { const h = c.hex.replace("#", ""); return "rgba(" + [0, 2, 4].map(i => parseInt(h.slice(i, i + 2), 16)).join(",") + "," + c.alpha + ")"; };
${police.toString()}
document.querySelectorAll(".vue").forEach(vue => vue.querySelectorAll("canvas").forEach(cv => {
  const d = dessins[vue.dataset.v][cv.dataset.i], E = 3;
  cv.width = d.l * E; cv.height = d.h * E;
  const g = cv.getContext("2d"); g.scale(E, E); g.lineJoin = "round";
  let lignes = [], align = "left", remplir = "#000", encre = "#fff";
  d.ops.forEach(([m, a]) => {
    if (m === "setFillColor") remplir = col(a[0]);
    else if (m === "setStrokeColor") g.strokeStyle = col(a[0]);
    else if (m === "setTextColor") encre = col(a[0]);
    else if (m === "setLineWidth") g.lineWidth = a[0];
    else if (m === "setFont") g.font = police(a[0]);
    else if (m === "setTextAlignedCenter") align = "center";
    else if (m === "addPath") lignes = a[0];
    else if (m === "strokePath") { g.beginPath(); lignes.forEach(l => l.forEach((p, i) => i ? g.lineTo(p[0], p[1]) : g.moveTo(p[0], p[1]))); g.stroke(); }
    else if (m === "fillEllipse") { const r = a[0]; g.beginPath(); g.ellipse(r.x + r.width / 2, r.y + r.height / 2, r.width / 2, r.height / 2, 0, 0, 7); g.fillStyle = remplir; g.fill(); }
    else if (m === "drawTextInRect") { const r = a[1]; g.textAlign = align; g.textBaseline = "top"; g.fillStyle = encre; g.fillText(a[0], align === "center" ? r.x + r.width / 2 : r.x, r.y + 1); }
  });
}));
</script>`;
  fs.writeFileSync(process.argv[3], page);
  console.log(vues.length + " vues écrites dans " + process.argv[3]);
})();
