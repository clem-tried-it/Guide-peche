// TABLEAU-DE-BORD-CLAUDE — module du widget Scriptable.
// Lancé par le chargeur : await new AsyncFunction("CONFIG", code)(CONFIG)
// Rien de personnel ici : canaux ntfy, horaires et relevés restent sur l'iPhone.

const VERSION = "1.0.0";
const SEMAINE = 604800;
const JOURS = ["lun.", "mar.", "mer.", "jeu.", "ven.", "sam.", "dim."];
const JOURS_LONGS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"];

const C = {
  fond: new Color("#141413"), carte: new Color("#1D1C1A"), bord: new Color("#2C2A27"),
  piste: new Color("#2E2C29"), ivoire: new Color("#FAF9F5"), gris1: new Color("#B4B1A7"),
  gris2: new Color("#8F8C83"), ok: new Color("#7FB8A4"), alerte: new Color("#F0625F"),
  blanc: new Color("#FFFFFF"), accent: new Color(CONFIG.accent || "#D97757"),
  halo: new Color(CONFIG.accent || "#D97757", 0.22), voile: new Color("#FFFFFF", 0.3),
};

// ---------- Temps (heure de Bruxelles, quel que soit le réglage de l'appareil) ----------

function deux(n) { return (n < 10 ? "0" : "") + n; }

function horloge(d) {
  try {
    const p = {};
    new Intl.DateTimeFormat("en-GB", {
      timeZone: CONFIG.fuseau || "Europe/Brussels", weekday: "short",
      hour: "2-digit", minute: "2-digit", second: "2-digit", hourCycle: "h23",
    }).formatToParts(d).forEach(function (x) { p[x.type] = x.value; });
    const jour = { Mon: 1, Tue: 2, Wed: 3, Thu: 4, Fri: 5, Sat: 6, Sun: 7 }[p.weekday];
    if (jour) return { jour: jour, h: Number(p.hour) % 24, m: Number(p.minute), s: Number(p.second) };
  } catch (e) {}
  return { jour: d.getDay() || 7, h: d.getHours(), m: d.getMinutes(), s: d.getSeconds() };
}

// Secondes écoulées depuis lundi 00:00.
function dansLaSemaine(d) {
  const p = horloge(d);
  return (p.jour - 1) * 86400 + p.h * 3600 + p.m * 60 + p.s;
}

function secondesReset() {
  const r = CONFIG.reset || { jour: 3, heure: 18 };
  return (r.jour - 1) * 86400 + r.heure * 3600 + (r.minute || 0) * 60;
}

function modulo(a, n) { return ((a % n) + n) % n; }

// Secondes écoulées depuis la dernière remise à zéro.
function ecoule(d) { return modulo(dansLaSemaine(d) - secondesReset(), SEMAINE); }

// Date exacte de la prochaine remise à zéro (corrige le changement d'heure).
function prochainReset(d) {
  let cible = new Date(d.getTime() + (SEMAINE - ecoule(d)) * 1000);
  const ecart = modulo(secondesReset() - dansLaSemaine(cible) + SEMAINE / 2, SEMAINE) - SEMAINE / 2;
  if (ecart !== 0 && Math.abs(ecart) <= 7200) cible = new Date(cible.getTime() + ecart * 1000);
  return cible;
}

function quand(d) {
  const p = horloge(d);
  return JOURS[p.jour - 1] + " " + deux(p.h) + ":" + deux(p.m);
}

function resteTexte(s) {
  if (s >= 86400) return Math.floor(s / 86400) + " j " + deux(Math.floor((s % 86400) / 3600)) + " h";
  return deux(Math.floor(s / 3600)) + ":" + deux(Math.floor((s % 3600) / 60)) + ":" + deux(s % 60);
}

function resteCourt(s) {
  if (s >= 86400) return Math.floor(s / 86400) + " j";
  if (s >= 3600) return Math.floor(s / 3600) + " h";
  return Math.max(1, Math.floor(s / 60)) + " min";
}

function ilYA(ms) {
  const min = Math.floor(ms / 60000);
  if (min < 2) return "à l'instant";
  if (min < 60) return "il y a " + min + " min";
  if (min < 2880) return "il y a " + Math.floor(min / 60) + " h";
  return "il y a " + Math.floor(min / 1440) + " j";
}

// Prochaines tâches planifiées, à partir des horaires du chargeur.
function prochaines(d) {
  const maintenant = dansLaSemaine(d), liste = [];
  (CONFIG.taches || []).forEach(function (t) {
    (t.jours || []).forEach(function (j) {
      const dans = modulo((j - 1) * 86400 + t.h * 3600 + (t.m || 0) * 60 - maintenant, SEMAINE);
      liste.push({ nom: t.nom, dans: dans, quand: JOURS[j - 1] + " " + deux(t.h) + ":" + deux(t.m || 0) });
    });
  });
  liste.sort(function (a, b) { return a.dans - b.dans; });
  return liste;
}

// ---------- Crédit : relevé à la main, calculs automatiques ----------

// Rend, pour chaque jauge, le % restant et sa fraîcheur.
function credit(cr, d) {
  const debut = d.getTime() - ecoule(d) * 1000, t = d.getTime();
  function jauge(cle, valide, perime) {
    if (!cr || typeof cr[cle] !== "number" || typeof cr["t_" + cle] !== "number") return null;
    const age = t - cr["t_" + cle];
    if (age < 0 || !valide(cr["t_" + cle], age)) return null;
    return { restant: Math.max(0, Math.min(100, Math.round(100 - cr[cle]))), utilise: cr[cle], t: cr["t_" + cle], age: age, vieux: age > perime };
  }
  const hebdo = function (quandLu) { return quandLu >= debut; };
  return {
    session: jauge("session", function (q, age) { return age < 5 * 3600000; }, 2 * 3600000),
    semaine: jauge("semaine", hebdo, 24 * 3600000),
    fable: jauge("fable", hebdo, 24 * 3600000),
  };
}

// Où mène le rythme de la semaine : crédit perdu, limite atteinte, ou pile juste.
function rythme(j, d) {
  if (!j) return null;
  const debut = d.getTime() - ecoule(d) * 1000;
  const part = (j.t - debut) / (SEMAINE * 1000);
  if (part < 0.1) return { type: "tot" };
  const projete = j.utilise / part;
  if (projete > 103) return { type: "vite", limite: new Date(debut + (100 / j.utilise) * (j.t - debut)) };
  if (projete < 97) return { type: "reserve", perdu: Math.round(100 - projete) };
  return { type: "juste" };
}

function verdict(d) {
  const r = d.rythme;
  if (!d.credit.semaine) return { texte: "Crédit à relever", couleur: C.gris2 };
  if (!r || r.type === "tot") return { texte: "Reste " + d.credit.semaine.restant + " % cette semaine", couleur: C.gris1 };
  if (r.type === "reserve") return { texte: "≈ " + r.perdu + " % perdus à ce rythme", couleur: C.accent };
  if (r.type === "vite") {
    const passe = r.limite.getTime() <= d.maintenant.getTime();
    return { texte: passe ? "Limite toute proche" : "Limite ≈ " + quand(r.limite) + " à ce rythme", couleur: C.alerte };
  }
  return { texte: "Rythme juste", couleur: C.ok };
}

// ---------- Fichiers et réseau ----------

const fm = FileManager.local();
const dossier = fm.joinPath(fm.documentsDirectory(), "claude-dashboard");
if (!fm.fileExists(dossier)) fm.createDirectory(dossier, true);
const fichierCredit = fm.joinPath(dossier, "credit.json");
const fichierAlertes = fm.joinPath(dossier, "alertes.json");

function lire(chemin) {
  try { if (fm.fileExists(chemin)) return JSON.parse(fm.readString(chemin)); } catch (e) {}
  return null;
}

async function lireCanal(topic) {
  const req = new Request("https://ntfy.sh/" + encodeURIComponent(topic) + "/json?poll=1&since=12h");
  req.timeoutInterval = 6;
  const brut = await req.loadString();
  let dernier = null;
  String(brut).split("\n").forEach(function (ligne) {
    if (!ligne.trim()) return;
    try {
      const m = JSON.parse(ligne);
      if (m.event === "message" && (!dernier || m.time > dernier.time)) dernier = m;
    } catch (e) {}
  });
  return dernier;
}

// Dernière alerte de chaque canal ; ntfy n'en garde que 12 h, donc on mémorise.
async function alertes(d) {
  const memoire = lire(fichierAlertes) || {};
  const canaux = CONFIG.canaux || [];
  const recus = await Promise.all(canaux.map(function (c) {
    return lireCanal(c.topic).catch(function () { return null; });
  }));
  let change = false;
  recus.forEach(function (m, i) {
    if (!m) return;
    const cle = canaux[i].nom;
    if (memoire[cle] && memoire[cle].t >= m.time * 1000) return;
    const texte = String(m.message || "").split("\n")[0].trim();
    memoire[cle] = { t: m.time * 1000, titre: String(m.title || cle), texte: texte.length > 70 ? texte.slice(0, 69) + "…" : texte };
    change = true;
  });
  if (change) { try { fm.writeString(fichierAlertes, JSON.stringify(memoire)); } catch (e) {} }
  let derniere = null;
  Object.keys(memoire).forEach(function (cle) {
    const a = memoire[cle];
    if (d.getTime() - a.t < 7 * 86400000 && (!derniere || a.t > derniere.t)) derniere = a;
  });
  return derniere;
}

async function donnees() {
  const maintenant = new Date();
  const reset = prochainReset(maintenant);
  const reste = Math.max(0, Math.round((reset.getTime() - maintenant.getTime()) / 1000));
  const passe = SEMAINE - reste;
  const cr = credit(lire(fichierCredit), maintenant);
  const r = CONFIG.reset || { jour: 3, heure: 18 };
  const d = {
    maintenant: maintenant, reset: reset, reste: reste,
    jour: Math.min(7, Math.floor(passe / 86400) + 1), partJour: (passe % 86400) / 86400,
    resetLong: JOURS_LONGS[r.jour - 1] + " " + deux(r.heure) + ":" + deux(r.minute || 0),
    resetCourt: (JOURS[r.jour - 1] + " " + deux(r.heure) + ":" + deux(r.minute || 0)).toUpperCase(),
    credit: cr, rythme: rythme(cr.semaine, maintenant), taches: prochaines(maintenant),
    alerte: await alertes(maintenant),
  };
  d.verdict = verdict(d);
  return d;
}

// ---------- Dessin ----------

function arc(ctx, cx, cy, r, a0, a1, couleur, largeur) {
  if (a1 - a0 < 0.001) return;
  const n = Math.max(2, Math.ceil((a1 - a0) / 0.05)), points = [];
  for (let i = 0; i <= n; i++) {
    const a = a0 + ((a1 - a0) * i) / n;
    points.push(new Point(cx + r * Math.cos(a), cy + r * Math.sin(a)));
  }
  const p = new Path();
  p.addLines(points);
  ctx.addPath(p);
  ctx.setStrokeColor(couleur);
  ctx.setLineWidth(largeur);
  ctx.strokePath();
}

function toile(largeur, hauteur) {
  const ctx = new DrawContext();
  ctx.size = new Size(largeur, hauteur);
  ctx.opaque = false;
  ctx.respectScreenScale = true;
  return ctx;
}

function ecrire(ctx, texte, police, couleur, x, y, l, h) {
  ctx.setFont(police);
  ctx.setTextColor(couleur);
  ctx.setTextAlignedCenter();
  ctx.drawTextInRect(String(texte), new Rect(x, y, l, h));
}

// Anneau de la semaine : 7 segments, un par jour depuis la remise à zéro.
// style : "couleur" (accueil) ou "blanc" (écran verrouillé) ; centre : texte ou null.
function anneau(d, taille, style, centre) {
  const ctx = toile(taille, taille), c = taille / 2;
  const trait = Math.round(taille * 0.087), r = c - trait * 0.5 - taille * 0.035 - (style === "blanc" ? 0 : trait * 0.33);
  const trou = 0.1, pas = (2 * Math.PI) / 7, depart = -Math.PI / 2 + trou / 2;
  const plein = style === "blanc" ? C.blanc : C.accent, piste = style === "blanc" ? C.voile : C.piste;
  let bout = null;
  for (let i = 0; i < 7; i++) {
    const a0 = depart + i * pas, a1 = a0 + pas - trou;
    arc(ctx, c, c, r, a0, a1, piste, trait);
    const part = i < d.jour - 1 ? 1 : i === d.jour - 1 ? Math.max(d.partJour, 0.03) : 0;
    if (part > 0) {
      const fin = a0 + (a1 - a0) * part;
      if (style !== "blanc") arc(ctx, c, c, r, a0, fin, C.halo, trait * 1.7);
      arc(ctx, c, c, r, a0, fin, plein, trait);
      bout = fin;
    }
  }
  if (bout !== null && style !== "blanc") {
    const pr = trait * 0.34;
    ctx.setFillColor(C.ivoire);
    ctx.fillEllipse(new Rect(c + r * Math.cos(bout) - pr, c + r * Math.sin(bout) - pr, pr * 2, pr * 2));
  }
  if (centre === "jour") {
    const u = taille / 104;
    ecrire(ctx, "JOUR", Font.semiboldSystemFont(8.5 * u), C.gris2, 0, 27 * u, taille, 12 * u);
    ecrire(ctx, d.jour, Font.boldRoundedSystemFont(30 * u), C.ivoire, 0, 35 * u, taille, 36 * u);
    ecrire(ctx, "sur 7", Font.systemFont(9 * u), C.gris2, 0, 68 * u, taille, 12 * u);
  } else if (centre) {
    const corps = taille * 0.25;
    ecrire(ctx, centre, Font.boldRoundedSystemFont(corps), C.blanc, 0, c - corps * 0.62, taille, corps * 1.3);
  }
  return ctx.getImage();
}

function couleurJauge(j) {
  if (!j || j.vieux) return C.gris2;
  return j.restant >= 40 ? C.ok : j.restant >= 15 ? C.accent : C.alerte;
}

// Cadran de crédit restant : arc de 240°, ouvert vers le bas.
function cadran(j) {
  const ctx = toile(60, 44), cx = 30, cy = 28, r = 22, a0 = (150 * Math.PI) / 180, tour = (240 * Math.PI) / 180;
  arc(ctx, cx, cy, r, a0, a0 + tour, C.piste, 6);
  if (j) arc(ctx, cx, cy, r, a0, a0 + (tour * Math.max(j.restant, 3)) / 100, couleurJauge(j), 6);
  ecrire(ctx, j ? j.restant : "–", Font.boldRoundedSystemFont(17), j ? (j.vieux ? C.gris1 : C.ivoire) : C.gris2, 6, 16, 48, 22);
  ecrire(ctx, "%", Font.semiboldSystemFont(8), C.gris2, 20, 34, 20, 10);
  return ctx.getImage();
}

// ---------- Mise en page ----------

function texte(parent, contenu, police, couleur) {
  const t = parent.addText(String(contenu));
  t.font = police;
  t.textColor = couleur;
  t.lineLimit = 1;
  return t;
}

// Compte à rebours : minuteur vivant d'iOS sur les dernières 24 h, texte fixe avant.
function minuteur(parent, d, corps, couleur) {
  if (d.reste > 0 && d.reste < 86400) {
    const t = parent.addDate(d.reset);
    t.applyTimerStyle();
    t.font = Font.boldMonospacedSystemFont(corps);
    t.textColor = couleur;
    t.lineLimit = 1;
    t.minimumScaleFactor = 0.6;
    return t;
  }
  const fixe = texte(parent, resteTexte(d.reste), Font.boldMonospacedSystemFont(corps), couleur);
  fixe.minimumScaleFactor = 0.6;
  return fixe;
}

function lienSaisie() {
  try {
    const base = URLScheme.forRunningScript();
    return base + (base.indexOf("?") === -1 ? "?" : "&") + "action=credit";
  } catch (e) { return null; }
}

function pastille(parent, v, corps) {
  const p = parent.addStack();
  p.centerAlignContent();
  p.spacing = 5;
  texte(p, "●", Font.systemFont(corps * 0.6), v.couleur);
  texte(p, v.texte, Font.semiboldSystemFont(corps), v.couleur).minimumScaleFactor = 0.7;
  return p;
}

function releve(d) {
  const lus = [d.credit.session, d.credit.semaine, d.credit.fable].filter(Boolean);
  if (!lus.length) return "Touchez ici pour relever votre crédit (10 s)";
  const age = Math.min.apply(null, lus.map(function (j) { return j.age; }));
  return "Relevé " + ilYA(age) + " · touchez pour mettre à jour";
}

function ligneAlerte(d) {
  if (!d.alerte) return { texte: "Aucune alerte récente", couleur: C.gris2 };
  const a = d.alerte;
  return { texte: a.titre + " · " + quand(new Date(a.t)) + (a.texte ? " · " + a.texte : ""), couleur: C.gris1 };
}

function base(marge) {
  const w = new ListWidget();
  w.backgroundColor = C.fond;
  w.setPadding(marge, marge, marge, marge);
  return w;
}

function grand(d) {
  const w = base(16), saisie = lienSaisie();

  const tete = w.addStack();
  tete.centerAlignContent();
  texte(tete, "CLAUDE", Font.boldSystemFont(11), C.gris2);
  tete.addSpacer(null);
  pastille(tete, d.verdict, 11);
  w.addSpacer(null);

  const heros = w.addStack();
  heros.centerAlignContent();
  heros.spacing = 14;
  heros.addImage(anneau(d, 104, "couleur", "jour")).imageSize = new Size(104, 104);
  const colonne = heros.addStack();
  colonne.layoutVertically();
  colonne.spacing = 2;
  texte(colonne, "REMISE À ZÉRO", Font.semiboldSystemFont(10.5), C.gris2);
  minuteur(colonne, d, 34, C.ivoire);
  texte(colonne, d.resetLong, Font.systemFont(13), C.gris1);
  heros.addSpacer(null);
  w.addSpacer(null);

  const rangee = w.addStack();
  if (saisie) rangee.url = saisie;
  [["5 H", d.credit.session], ["SEMAINE", d.credit.semaine], ["FABLE", d.credit.fable]].forEach(function (paire, i) {
    if (i) rangee.addSpacer(null);
    const carte = rangee.addStack();
    carte.layoutVertically();
    carte.size = new Size(100, 80);
    carte.backgroundColor = C.carte;
    carte.cornerRadius = 14;
    carte.borderWidth = 1;
    carte.borderColor = C.bord;
    carte.setPadding(7, 0, 6, 0);
    const haut = carte.addStack();
    haut.addSpacer(null);
    haut.addImage(cadran(paire[1])).imageSize = new Size(60, 44);
    haut.addSpacer(null);
    carte.addSpacer(null);
    const bas = carte.addStack();
    bas.addSpacer(null);
    texte(bas, paire[0], Font.semiboldSystemFont(9.5), C.gris2);
    bas.addSpacer(null);
  });
  w.addSpacer(5);
  const note = w.addStack();
  if (saisie) note.url = saisie;
  texte(note, releve(d), Font.systemFont(10.5), C.gris2).minimumScaleFactor = 0.8;
  note.addSpacer(null);
  w.addSpacer(null);

  d.taches.slice(0, 3).forEach(function (t, i) {
    if (i) w.addSpacer(3);
    const ligne = w.addStack();
    ligne.centerAlignContent();
    ligne.spacing = 10;
    const heure = ligne.addStack();
    heure.size = new Size(78, 16);
    texte(heure, t.quand, Font.mediumMonospacedSystemFont(12), i ? C.gris1 : C.accent);
    heure.addSpacer(null);
    texte(ligne, t.nom, i ? Font.systemFont(12.5) : Font.semiboldSystemFont(12.5), C.ivoire);
    ligne.addSpacer(null);
  });
  w.addSpacer(null);

  const pied = w.addStack();
  const a = ligneAlerte(d);
  texte(pied, a.texte, Font.systemFont(11), a.couleur);
  pied.addSpacer(null);
  return w;
}

function moyen(d) {
  const w = base(16), saisie = lienSaisie();
  const ligne = w.addStack();
  ligne.centerAlignContent();
  ligne.spacing = 14;
  ligne.addImage(anneau(d, 104, "couleur", "jour")).imageSize = new Size(104, 104);
  const colonne = ligne.addStack();
  colonne.layoutVertically();
  texte(colonne, "REMISE À ZÉRO · " + d.resetCourt, Font.semiboldSystemFont(10.5), C.gris2).minimumScaleFactor = 0.8;
  minuteur(colonne, d, 32, C.ivoire);
  colonne.addSpacer(6);
  if (d.taches.length) {
    const tache = colonne.addStack();
    tache.spacing = 8;
    texte(tache, d.taches[0].nom, Font.semiboldSystemFont(12.5), C.ivoire);
    texte(tache, d.taches[0].quand, Font.systemFont(12.5), C.gris1);
  }
  colonne.addSpacer(4);
  const p = pastille(colonne, d.verdict, 12);
  if (saisie) p.url = saisie;
  ligne.addSpacer(null);
  return w;
}

function petit(d) {
  const w = base(12);
  const haut = w.addStack();
  haut.addSpacer(null);
  haut.addImage(anneau(d, 92, "couleur", "jour")).imageSize = new Size(92, 92);
  haut.addSpacer(null);
  w.addSpacer(6);
  const bas = w.addStack();
  bas.addSpacer(null);
  minuteur(bas, d, 20, C.ivoire);
  bas.addSpacer(null);
  return w;
}

function resumeCredit(d) {
  const s = d.credit.semaine, f = d.credit.fable;
  if (s && f) return "Reste " + s.restant + " % · Fable " + f.restant + " %";
  if (s) return "Reste " + s.restant + " % cette semaine";
  if (d.taches.length) return d.taches[0].nom + " · " + d.taches[0].quand;
  return d.resetLong;
}

function verrouLarge(d) {
  const w = new ListWidget();
  texte(w, "REMISE À ZÉRO", Font.boldSystemFont(10), C.blanc);
  minuteur(w, d, 22, C.blanc);
  texte(w, resumeCredit(d), Font.systemFont(12), C.blanc).minimumScaleFactor = 0.8;
  return w;
}

function verrouRond(d) {
  const w = new ListWidget();
  w.addAccessoryWidgetBackground = true;
  w.setPadding(0, 0, 0, 0);
  const pile = w.addStack();
  pile.addSpacer(null);
  pile.addImage(anneau(d, 64, "blanc", resteCourt(d.reste))).imageSize = new Size(64, 64);
  pile.addSpacer(null);
  return w;
}

function verrouLigne(d) {
  const w = new ListWidget();
  texte(w, "Claude · remise à zéro dans " + resteCourt(d.reste), Font.systemFont(12), C.blanc);
  return w;
}

function construire(format, d) {
  const w = format === "large" || format === "extraLarge" ? grand(d)
    : format === "medium" ? moyen(d)
    : format === "accessoryRectangular" ? verrouLarge(d)
    : format === "accessoryCircular" ? verrouRond(d)
    : format === "accessoryInline" ? verrouLigne(d)
    : petit(d);
  // Redessin demandé dans 15 min, ou pile à la remise à zéro si elle arrive avant.
  const dans = Math.min(900, d.reste > 5 ? d.reste + 5 : 900);
  w.refreshAfterDate = new Date(d.maintenant.getTime() + dans * 1000);
  return w;
}

// ---------- Dans l'app : relevé du crédit et aperçus ----------

async function saisirCredit() {
  const a = new Alert();
  a.title = "Crédit Claude";
  a.message = "Recopiez les « % utilisés » de Réglages › Utilisation. Laissez vide ce que vous ne relevez pas.";
  const champs = [["Session (5 h)", "session"], ["Semaine, tous les modèles", "semaine"], ["Semaine, Fable", "fable"]];
  champs.forEach(function (c) {
    const champ = a.addTextField(c[0] + " : % utilisés", "");
    if (champ && typeof champ.setNumberPadKeyboard === "function") champ.setNumberPadKeyboard();
  });
  a.addAction("Enregistrer");
  a.addCancelAction("Annuler");
  if ((await a.presentAlert()) === -1) return false;
  const cr = lire(fichierCredit) || {}, t = Date.now();
  let lus = 0;
  champs.forEach(function (c, i) {
    const brut = String(a.textFieldValue(i) || "").replace(",", ".").replace("%", "").trim();
    if (brut === "") return;
    const v = Number(brut);
    if (!isFinite(v) || v < 0 || v > 100) return;
    cr[c[1]] = CONFIG.saisieRestant ? 100 - v : v;
    cr["t_" + c[1]] = t;
    lus++;
  });
  if (lus) fm.writeString(fichierCredit, JSON.stringify(cr));
  return lus > 0;
}

async function menu() {
  const m = new Alert();
  m.title = "Tableau de bord Claude";
  m.message = "Version " + VERSION;
  ["Relever mon crédit", "Aperçu : grand", "Aperçu : moyen", "Aperçu : écran verrouillé"].forEach(function (t) { m.addAction(t); });
  m.addCancelAction("Fermer");
  const choix = await m.presentSheet();
  if (choix === 0) {
    if (await saisirCredit()) await construire("large", await donnees()).presentLarge();
  } else if (choix === 1) await construire("large", await donnees()).presentLarge();
  else if (choix === 2) await construire("medium", await donnees()).presentMedium();
  else if (choix === 3) await construire("accessoryRectangular", await donnees()).presentAccessoryRectangular();
}

async function principal() {
  if (config.runsInWidget) {
    Script.setWidget(construire(config.widgetFamily, await donnees()));
    return;
  }
  const demande = (args.queryParameters || {}).action;
  if (demande === "credit") {
    if (await saisirCredit()) await construire("large", await donnees()).presentLarge();
    return;
  }
  await menu();
}

if (typeof CONFIG.__essai === "function") {
  CONFIG.__essai({ ecoule: ecoule, prochainReset: prochainReset, prochaines: prochaines, credit: credit, rythme: rythme, resteTexte: resteTexte, resteCourt: resteCourt, ilYA: ilYA, quand: quand, donnees: donnees, construire: construire, saisirCredit: saisirCredit });
}

try {
  await principal();
} catch (e) {
  const message = "Tableau de bord Claude v" + VERSION + " : " + String(e && e.message ? e.message : e);
  if (config.runsInWidget) {
    const w = new ListWidget();
    w.backgroundColor = C.fond;
    const t = w.addText(message);
    t.font = Font.systemFont(11);
    t.textColor = C.alerte;
    Script.setWidget(w);
  } else {
    const a = new Alert();
    a.title = "Erreur";
    a.message = message;
    a.addCancelAction("Fermer");
    await a.presentAlert();
  }
}
Script.complete();
