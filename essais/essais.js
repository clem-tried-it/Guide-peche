// Essais du tableau de bord Claude : le module et le chargeur tournent dans la simulation stricte de Scriptable.
// Usage : node essais/essais.js <dossier du module> [chemin du chargeur]   (par défaut : chargeur-modele.js)
// Les canaux ntfy ci-dessous sont factices : aucun vrai nom de canal ne doit entrer dans ce dépôt.
const fs = require("fs");
const path = require("path");
const { creer, textes, images } = require("./scriptable-simule.js");

const dossier = process.argv[2];
const codeModule = fs.readFileSync(path.join(dossier, "claude-dashboard.js"), "utf8");
const codeChargeur = fs.readFileSync(process.argv[3] ? path.resolve(process.argv[3]) : path.join(dossier, "chargeur-modele.js"), "utf8");
const FonctionAsync = Object.getPrototypeOf(async function () {}).constructor;
const VraieDate = Date;

const CANAL_A = "canal-essai-a-0a1b2c", CANAL_D = "canal-essai-d-3d4e5f";
const SOURCE = "https://raw.githubusercontent.com/clem-tried-it/Guide-peche/widget-claude/claude-dashboard.js";
function config(extra) {
  return Object.assign({
    source: SOURCE, reset: { jour: 3, heure: 18 }, fuseau: "Europe/Brussels",
    canaux: [{ nom: "Passage A", topic: CANAL_A }, { nom: "Canal D", topic: CANAL_D }],
    taches: [
      { nom: "Passage A", jours: [2, 3], h: 0, m: 26 }, { nom: "Bulletin B", jours: [3], h: 19, m: 36 },
      { nom: "Veille C", jours: [4], h: 18, m: 38 }, { nom: "Point D", jours: [6], h: 18, m: 48 },
    ],
    accent: "#D97757",
  }, extra || {});
}

function figer(iso) {
  const fixe = new VraieDate(iso).getTime();
  global.Date = class extends VraieDate {
    constructor(...a) { if (a.length) super(...a); else super(fixe); }
    static now() { return fixe; }
  };
}

// Lance un code (module ou chargeur) dans la simulation. Rend { journal, fichiers, outils, erreur }.
async function lancer(code, opts) {
  opts = opts || {};
  figer(opts.quand || "2026-12-15T22:04:00Z");
  const sim = creer(opts.sim);
  const noms = Object.keys(sim.globaux);
  noms.forEach(n => { global[n] = sim.globaux[n]; });
  let outils = null, erreur = null;
  const cfg = config(Object.assign({ __essai: o => { outils = o; } }, opts.config || {}));
  try {
    if (opts.chargeur) await new FonctionAsync(code)();
    else await new FonctionAsync("CONFIG", code)(cfg);
  } catch (e) { erreur = e; }
  noms.forEach(n => { delete global[n]; });
  const maintenant = new Date();
  global.Date = VraieDate;
  return { journal: sim.journal, fichiers: sim.fichiers, outils, erreur, maintenant };
}

let reussis = 0, rates = 0;
function verifier(nom, condition, detail) {
  if (condition) { reussis++; console.log("  ok  " + nom); }
  else { rates++; console.log("  KO  " + nom + (detail !== undefined ? "  →  " + JSON.stringify(detail) : "")); }
}
function egal(nom, obtenu, attendu) { verifier(nom, JSON.stringify(obtenu) === JSON.stringify(attendu), { obtenu, attendu }); }

const ntfy = (topic) => "https://ntfy.sh/" + topic + "/json?poll=1";
const messageFable = JSON.stringify({ id: "a1", time: Math.floor(new VraieDate("2026-12-15T00:13:29Z").getTime() / 1000), event: "message", topic: CANAL_A, title: "Passage A", message: "1 tâche faite : exemple\n1 question en attente" });
const reseauNormal = { [ntfy(CANAL_A)]: '{"id":"o","time":1,"event":"open","topic":"x"}\n' + messageFable + "\n", [ntfy(CANAL_D)]: "" };

(async function () {
  console.log("1. Calculs, mardi 15/12 à 23:04 (heure de Bruxelles)");
  {
    const r = await lancer(codeModule, { sim: { dansWidget: true, famille: "large", reseau: reseauNormal } });
    verifier("le module tourne sans erreur", !r.erreur, r.erreur && r.erreur.message);
    figer("2026-12-15T22:04:00Z");
    const o = r.outils, d = new Date();
    egal("secondes écoulées depuis mercredi 18:00", o.ecoule(d), 536640);
    egal("prochaine remise à zéro", o.prochainReset(d).toISOString(), "2026-12-16T17:00:00.000Z");
    egal("texte du reste", o.resteTexte(68160), "18:56:00");
    egal("reste court", [o.resteCourt(68160), o.resteCourt(590400), o.resteCourt(59)], ["18 h", "6 j", "1 min"]);
    egal("prochaines tâches", o.prochaines(d).map(t => t.quand + " " + t.nom), ["mer. 00:26 Passage A", "mer. 19:36 Bulletin B", "jeu. 18:38 Veille C", "sam. 18:48 Point D", "mar. 00:26 Passage A"]);
    egal("délai avant le prochain passage (s)", o.prochaines(d)[0].dans, 4920);
    global.Date = VraieDate;
  }

  console.log("2. Changement d'heure");
  {
    const r = await lancer(codeModule, { sim: { dansWidget: true, famille: "small", reseau: {} } });
    const o = r.outils;
    egal("semaine du passage à l'heure d'été", o.prochainReset(new VraieDate("2027-03-24T18:00:00Z")).toISOString(), "2027-03-31T16:00:00.000Z");
    egal("semaine du retour à l'heure d'hiver", o.prochainReset(new VraieDate("2027-10-27T17:00:00Z")).toISOString(), "2027-11-03T17:00:00.000Z");
    egal("une seconde avant la remise à zéro", o.prochainReset(new VraieDate("2026-12-16T16:59:59Z")).toISOString(), "2026-12-16T17:00:00.000Z");
    egal("à la seconde de la remise à zéro : semaine suivante", o.prochainReset(new VraieDate("2026-12-16T17:00:00Z")).toISOString(), "2026-12-23T17:00:00.000Z");
  }

  console.log("3. Crédit et rythme");
  {
    const t = iso => new VraieDate(iso).getTime();
    const r = await lancer(codeModule, { sim: { dansWidget: true, famille: "small", reseau: {} } });
    const o = r.outils, d = new VraieDate("2026-12-15T22:04:00Z");
    const lu = { session: 29, t_session: t("2026-12-15T20:00:00Z"), semaine: 62, t_semaine: t("2026-12-15T20:00:00Z"), fable: 78, t_fable: t("2026-12-15T20:00:00Z") };
    const c = o.credit(lu, d);
    egal("restant des 2 jauges", [c.session.restant, c.semaine.restant], [71, 38]);
    egal("plus de jauge Fable, même si un ancien relevé en contient une", Object.keys(c).sort(), ["semaine", "session"]);
    egal("relevé récent : pas périmé", [c.semaine.vieux, c.session.vieux], [false, true]);
    egal("rythme : crédit perdu", o.rythme(c.semaine, d), { type: "reserve", perdu: 29 });
    const ancien = o.credit({ semaine: 40, t_semaine: t("2026-12-09T10:00:00Z"), session: 10, t_session: t("2026-12-15T16:00:00Z") }, d);
    egal("relevé de la semaine d'avant ou session de plus de 5 h : ignorés", [ancien.semaine, ancien.session], [null, null]);
    const vite = o.credit({ semaine: 80, t_semaine: t("2026-12-12T12:00:00Z") }, d);
    const rv = o.rythme(vite.semaine, d);
    // 80 % lus 67 h après le début (09/12 17:00Z) : 100 % à 67 h x 100/80 = 83 h 45, soit le 13/12 à 04:45Z.
    egal("rythme trop rapide : type et heure de la limite", [rv.type, rv.limite.toISOString()], ["vite", "2026-12-13T04:45:00.000Z"]);
    egal("relevé de plus de 24 h : marqué périmé", vite.semaine.vieux, true);
    egal("rythme juste", o.rythme(o.credit({ semaine: 87.5, t_semaine: t("2026-12-15T20:00:00Z") }, d).semaine, d), { type: "juste" });
    egal("trop tôt dans la semaine", o.rythme(o.credit({ semaine: 3, t_semaine: t("2026-12-09T20:00:00Z") }, new VraieDate("2026-12-09T21:00:00Z")).semaine, new VraieDate("2026-12-09T21:00:00Z")), { type: "tot" });
    egal("aucun relevé", o.rythme(null, d), null);
    egal("0 % utilisé", o.rythme(o.credit({ semaine: 0, t_semaine: t("2026-12-15T20:00:00Z") }, d).semaine, d), { type: "reserve", perdu: 100 });
    egal("âges lisibles", [o.ilYA(30000), o.ilYA(25 * 60000), o.ilYA(3 * 3600000), o.ilYA(3 * 86400000)], ["à l'instant", "il y a 25 min", "il y a 3 h", "il y a 3 j"]);
  }

  console.log("4. Grand widget, mardi 23:04, avec relevé et alerte");
  {
    const t = new VraieDate("2026-12-15T20:00:00Z").getTime();
    const fichiers = { "/docs/claude-dashboard/credit.json": JSON.stringify({ session: 29, t_session: t, semaine: 62, t_semaine: t }) };
    const r = await lancer(codeModule, { sim: { dansWidget: true, famille: "large", reseau: reseauNormal, fichiers } });
    verifier("sans erreur", !r.erreur, r.erreur && r.erreur.message);
    const w = r.journal.widget, tx = textes(w);
    console.log("      " + tx.join(" | "));
    verifier("pas de widget d'erreur", !tx.some(x => x.indexOf("Tableau de bord Claude v") === 0), tx);
    ["CLAUDE", "≈ 29 % perdus à ce rythme", "REMISE À ZÉRO", "<minuteur:timer:2026-12-16T17:00:00.000Z>", "mercredi 18:00", "SESSION 5 H", "il y a 2 h", "SEMAINE", "à surveiller", "mer. 00:26", "Passage A", "mer. 19:36", "Bulletin B", "jeu. 18:38", "Veille C", "Passage A · mar. 01:13 · 1 tâche faite : exemple"].forEach(x => verifier("affiche « " + x + " »", tx.includes(x)));
    verifier("plus rien sur Fable ni sur une saisie à la main", !tx.some(x => /FABLE|Touchez|Relevé/.test(x)), tx);
    egal("3 images : anneau + 2 cadrans", images(w).map(i => i.imageSize.width + "x" + i.imageSize.height), ["104x104", "64x50", "64x50"]);
    const cartes = []; (function chercher(n) { (n.__arbre || []).forEach(e => { if (e.__arbre && e.cornerRadius === 14) cartes.push(e); else chercher(e); }); })(w);
    egal("2 cartes de même taille, côte à côte", cartes.map(k => k.size.width + "x" + k.size.height), ["160x80", "160x80"]);
    egal("redessin demandé dans 15 min", w.refreshAfterDate.toISOString(), "2026-12-15T22:19:00.000Z");
    const liens = []; (function parcourir(n) { (n.__arbre || []).forEach(e => { if (e.url) liens.push(e.url); parcourir(e); }); })(w);
    egal("aucun lien vers la saisie à la main", liens, []);
    egal("marges du widget", w.padding, [16, 16, 16, 16]);
    egal("alerte mémorisée pour après les 12 h de ntfy", JSON.parse(r.fichiers["/docs/claude-dashboard/alertes.json"])["Passage A"].texte, "1 tâche faite : exemple");
    verifier("requêtes ntfy : 2 canaux, 12 h", r.journal.requetes.length === 2 && r.journal.requetes.every(u => /^https:\/\/ntfy\.sh\/canal-essai-(a|d)-[0-9a-f]+\/json\?poll=1&since=12h$/.test(u)), r.journal.requetes);
    verifier("script terminé proprement", r.journal.termine === true);
  }

  console.log("5. Plus de 24 h avant la remise à zéro : texte fixe, pas de minuteur");
  {
    const r = await lancer(codeModule, { quand: "2026-12-17T08:30:00Z", sim: { dansWidget: true, famille: "large", reseau: {} } });
    const tx = textes(r.journal.widget);
    console.log("      " + tx.join(" | "));
    verifier("texte « 6 j 08 h »", tx.includes("6 j 08 h"));
    verifier("aucun minuteur", !tx.some(x => x.indexOf("<minuteur") === 0));
    verifier("sans réseau ni relevé : messages par défaut", tx.includes("Crédit en attente") && tx.filter(x => x === "en attente").length === 2 && tx.includes("Aucune alerte récente"), tx);
    egal("première tâche après jeudi 09:30", tx[tx.indexOf("jeu. 18:38") + 1], "Veille C");
  }

  console.log("6. Autres formats");
  {
    const t = new VraieDate("2026-12-15T20:00:00Z").getTime();
    const cr = () => ({ "/docs/claude-dashboard/credit.json": JSON.stringify({ session: 29, t_session: t, semaine: 62, t_semaine: t }) });
    const formats = { medium: ["REMISE À ZÉRO · MER. 18:00", "Passage A", "mer. 00:26", "≈ 29 % perdus à ce rythme"], small: [], accessoryRectangular: ["REMISE À ZÉRO", "Semaine 38 % · 5 h 71 %"], accessoryCircular: [], accessoryInline: ["Claude · remise à zéro dans 18 h"], extraLarge: ["CLAUDE"] };
    for (const f of Object.keys(formats)) {
      const r = await lancer(codeModule, { sim: { dansWidget: true, famille: f, reseau: reseauNormal, fichiers: cr() } });
      const tx = r.journal.widget ? textes(r.journal.widget) : [];
      verifier(f + " : construit, sans erreur", !r.erreur && r.journal.widget && !tx.some(x => x.indexOf("Tableau de bord Claude v") === 0), (r.erreur && r.erreur.message) || tx);
      formats[f].forEach(x => verifier(f + " affiche « " + x + " »", tx.includes(x), tx));
      if (f !== "accessoryCircular" && f !== "accessoryInline") verifier(f + " : minuteur vivant", tx.includes("<minuteur:timer:2026-12-16T17:00:00.000Z>"), tx);
    }
    const rond = await lancer(codeModule, { sim: { dansWidget: true, famille: "accessoryCircular", reseau: {} } });
    egal("rond de l'écran verrouillé : fond adaptatif et image 64", [rond.journal.widget.addAccessoryWidgetBackground, images(rond.journal.widget)[0].imageSize.width], [true, 64]);
    const semaineSeule = await lancer(codeModule, { sim: { dansWidget: true, famille: "accessoryRectangular", reseau: {}, fichiers: { "/docs/claude-dashboard/credit.json": JSON.stringify({ semaine: 62, t_semaine: t }) } } });
    verifier("écran verrouillé, semaine seule", textes(semaineSeule.journal.widget).includes("Reste 38 % cette semaine"), textes(semaineSeule.journal.widget));
    const sansRel = await lancer(codeModule, { sim: { dansWidget: true, famille: "accessoryRectangular", reseau: {} } });
    verifier("écran verrouillé sans relevé : prochaine tâche", textes(sansRel.journal.widget).includes("Passage A · mer. 00:26"), textes(sansRel.journal.widget));
  }

  console.log("7. Réseau coupé : le widget garde la dernière alerte");
  {
    const fichiers = { "/docs/claude-dashboard/alertes.json": JSON.stringify({ "Canal D": { t: new VraieDate("2026-12-12T17:49:00Z").getTime(), titre: "Point D", texte: "Action : exemple" } }) };
    const r = await lancer(codeModule, { sim: { dansWidget: true, famille: "large", reseau: { [ntfy(CANAL_A)]: new Error("hors ligne"), [ntfy(CANAL_D)]: new Error("hors ligne") }, fichiers } });
    const tx = textes(r.journal.widget);
    verifier("construit malgré la panne", !r.erreur && tx.includes("CLAUDE"), r.erreur && r.erreur.message);
    verifier("alerte tirée de la mémoire", tx.includes("Point D · sam. 18:49 · Action : exemple"), tx);
    const vieux = { "/docs/claude-dashboard/alertes.json": JSON.stringify({ "Canal D": { t: new VraieDate("2026-12-01T17:49:00Z").getTime(), titre: "Point D", texte: "vieux" } }) };
    const r2 = await lancer(codeModule, { sim: { dansWidget: true, famille: "large", reseau: {}, fichiers: vieux } });
    verifier("alerte de plus de 7 jours : non affichée", textes(r2.journal.widget).includes("Aucune alerte récente"));
    const casse = { "/docs/claude-dashboard/alertes.json": "{pas du json", "/docs/claude-dashboard/credit.json": "###" };
    const r3 = await lancer(codeModule, { sim: { dansWidget: true, famille: "large", reseau: { [ntfy(CANAL_A)]: "<html>erreur</html>", [ntfy(CANAL_D)]: "" }, fichiers: casse } });
    verifier("fichiers abîmés et réponse HTML : pas de plantage", !r3.erreur && textes(r3.journal.widget).includes("Crédit en attente"), textes(r3.journal.widget));
  }

  console.log("8. Relevé du crédit dans l'app");
  {
    const r = await lancer(codeModule, { sim: { requete: { action: "credit" }, reseau: {}, reponses: [{ choix: 0, champs: ["29", "62,5"] }] } });
    verifier("sans erreur", !r.erreur, r.erreur && r.erreur.message);
    const cr = JSON.parse(r.fichiers["/docs/claude-dashboard/credit.json"]);
    egal("valeurs enregistrées (virgule acceptée)", [cr.session, cr.semaine, typeof cr.t_session, cr.fable], [29, 62.5, "number", undefined]);
    egal("aperçu du grand widget après le relevé", r.journal.presente, ["Large"]);
    egal("2 champs, présentés en alerte", [r.journal.alertes[0].champs.length, r.journal.alertes[0].mode], [2, "alert"]);
    const annule = await lancer(codeModule, { sim: { requete: { action: "credit" }, reseau: {}, reponses: [{ choix: -1, champs: ["50", "50"] }] } });
    verifier("annuler n'écrit rien", !annule.fichiers["/docs/claude-dashboard/credit.json"] && annule.journal.presente.length === 0);
    for (const champs of [["abc", "150"], ["-3", ""]]) {
      const faux = await lancer(codeModule, { sim: { requete: { action: "credit" }, reseau: {}, reponses: [{ choix: 0, champs }] } });
      verifier("valeurs impossibles refusées : " + champs.join(" / "), !faux.fichiers["/docs/claude-dashboard/credit.json"] && faux.journal.presente.length === 0);
    }
    const garde = await lancer(codeModule, { sim: { requete: { action: "credit" }, reseau: {}, fichiers: { "/docs/claude-dashboard/credit.json": JSON.stringify({ session: 70, t_session: 5 }) }, reponses: [{ choix: 0, champs: ["", "40 %"] }] } });
    egal("un relevé partiel garde l'autre jauge", JSON.parse(garde.fichiers["/docs/claude-dashboard/credit.json"]).session, 70);
    egal("« 40 % » accepté", JSON.parse(garde.fichiers["/docs/claude-dashboard/credit.json"]).semaine, 40);
    const clavier = await lancer(codeModule, { sim: { requete: { action: "credit" }, reseau: {}, clavier: true, reponses: [{ choix: -1 }] } });
    egal("clavier numérique demandé quand il existe", clavier.journal.alertes[0].champs.map(c => c.clavier), ["nombre", "nombre"]);
    const restant = await lancer(codeModule, { config: { saisieRestant: true }, sim: { requete: { action: "credit" }, reseau: {}, reponses: [{ choix: 0, champs: ["", "38"] }] } });
    egal("option « je saisis le restant »", JSON.parse(restant.fichiers["/docs/claude-dashboard/credit.json"]).semaine, 62);
  }

  console.log("9. Menu dans l'app");
  {
    const attendu = { 1: ["Large"], 2: ["Medium"], 3: ["AccessoryRectangular"], "-1": [] };
    for (const choix of [1, 2, 3, -1]) {
      const r = await lancer(codeModule, { sim: { reseau: {}, reponses: [{ choix }] } });
      egal("choix " + choix, [r.journal.presente, !!r.erreur, r.journal.alertes[0].mode], [attendu[choix], false, "sheet"]);
    }
    const r = await lancer(codeModule, { sim: { reseau: {}, reponses: [{ choix: 0 }, { choix: 0, champs: ["10", "20"] }] } });
    egal("menu → relevé → aperçu", [r.journal.presente, JSON.parse(r.fichiers["/docs/claude-dashboard/credit.json"]).semaine], [["Large"], 20]);
  }

  console.log("10. Panne interne : le widget affiche l'erreur au lieu de rester vide");
  {
    const r = await lancer(codeModule, { config: { taches: "oups" }, sim: { dansWidget: true, famille: "large", reseau: {} } });
    const tx = r.journal.widget ? textes(r.journal.widget) : [];
    verifier("widget d'erreur lisible", !r.erreur && tx.length === 1 && tx[0].indexOf("Tableau de bord Claude v" + /VERSION = "([^"]+)"/.exec(codeModule)[1] + " : ") === 0, tx);
    const app = await lancer(codeModule, { config: { taches: "oups" }, sim: { reseau: {}, reponses: [{ choix: 1 }, { choix: -1 }] } });
    egal("dans l'app : alerte « Erreur »", app.journal.alertes[app.journal.alertes.length - 1].titre, "Erreur");
  }

  console.log("11. Chargeur");
  {
    const r = await lancer(codeChargeur, { chargeur: true, sim: { dansWidget: true, famille: "large", reseau: Object.assign({ [SOURCE]: codeModule }, reseauNormal) } });
    verifier("télécharge et lance le module", !r.erreur && textes(r.journal.widget).includes("CLAUDE"), r.erreur && r.erreur.message);
    egal("garde une copie du code", r.fichiers["/docs/claude-dashboard-code.js"] === codeModule, true);
    const hors = await lancer(codeChargeur, { chargeur: true, sim: { dansWidget: true, famille: "medium", reseau: {}, fichiers: { "/docs/claude-dashboard-code.js": codeModule } } });
    verifier("hors ligne : repart de la copie", !hors.erreur && textes(hors.journal.widget).some(x => x.indexOf("REMISE À ZÉRO") === 0), hors.erreur && hors.erreur.message);
    const page404 = await lancer(codeChargeur, { chargeur: true, sim: { dansWidget: true, famille: "small", reseau: { [SOURCE]: { code: 404, corps: "404: Not Found" } }, fichiers: { "/docs/claude-dashboard-code.js": codeModule } } });
    verifier("réponse 404 : copie gardée intacte", !page404.erreur && page404.fichiers["/docs/claude-dashboard-code.js"] === codeModule);
    const html = await lancer(codeChargeur, { chargeur: true, sim: { dansWidget: true, famille: "small", reseau: { [SOURCE]: "<html>portail wifi</html>" }, fichiers: { "/docs/claude-dashboard-code.js": codeModule } } });
    verifier("page d'un portail wifi : non prise pour du code", !html.erreur && html.fichiers["/docs/claude-dashboard-code.js"] === codeModule);
    const recent = await lancer(codeChargeur, { chargeur: true, sim: { dansWidget: true, famille: "small", reseau: { [SOURCE]: codeModule }, fichiers: { "/docs/claude-dashboard-code.js": codeModule }, dates: { "/docs/claude-dashboard-code.js": new VraieDate("2026-12-15T20:04:00Z").getTime() } } });
    verifier("widget : copie de moins de 6 h, pas de téléchargement", !recent.erreur && !recent.journal.requetes.includes(SOURCE), recent.journal.requetes);
    const vieille = await lancer(codeChargeur, { chargeur: true, sim: { dansWidget: true, famille: "small", reseau: { [SOURCE]: codeModule }, fichiers: { "/docs/claude-dashboard-code.js": "// TABLEAU-DE-BORD-CLAUDE ancien\nScript.complete();" }, dates: { "/docs/claude-dashboard-code.js": new VraieDate("2026-12-15T10:04:00Z").getTime() } } });
    verifier("widget : copie de plus de 6 h, mise à jour", !vieille.erreur && vieille.fichiers["/docs/claude-dashboard-code.js"] === codeModule, vieille.erreur && vieille.erreur.message);
    const dansApp = await lancer(codeChargeur, { chargeur: true, sim: { reseau: { [SOURCE]: codeModule }, reponses: [{ choix: -1 }], fichiers: { "/docs/claude-dashboard-code.js": "// TABLEAU-DE-BORD-CLAUDE ancien\nScript.complete();" }, dates: { "/docs/claude-dashboard-code.js": new VraieDate("2026-12-15T22:00:00Z").getTime() } } });
    verifier("dans l'app : mise à jour forcée, même avec une copie récente", !dansApp.erreur && dansApp.fichiers["/docs/claude-dashboard-code.js"] === codeModule, dansApp.erreur && dansApp.erreur.message);
    const rien = await lancer(codeChargeur, { chargeur: true, sim: { dansWidget: true, famille: "small", reseau: {} } });
    verifier("sans réseau ni copie : erreur claire", !!rien.erreur && rien.erreur.message.indexOf("code introuvable") !== -1, rien.erreur && rien.erreur.message);
    verifier("aucun nom de canal ntfy écrit dans le module", !/ntfy\.sh\/[A-Za-z0-9_-]{4,}/.test(codeModule));
    verifier("le chargeur vise la bonne branche", codeChargeur.indexOf(SOURCE) !== -1);
  }

  console.log("\n" + reussis + " réussis, " + rates + " ratés");
  process.exit(rates ? 1 : 0);
})().catch(e => { console.error("ARRÊT :", e); process.exit(2); });
