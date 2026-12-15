// Tableau de bord Claude — chargeur (modèle).
// À coller une seule fois dans Scriptable, après avoir rempli CONFIG.
// Le dessin du widget vient de ce dépôt et se met à jour seul ; vos réglages restent sur l'iPhone.
// Ne publiez jamais votre chargeur rempli : un nom de canal ntfy vaut un mot de passe.

const CONFIG = {
  source: "https://raw.githubusercontent.com/clem-tried-it/Guide-peche/widget-claude/claude-dashboard.js",
  reset: { jour: 3, heure: 18 },        // remise à zéro hebdomadaire (lundi = 1)
  fuseau: "Europe/Brussels",
  canaux: [                              // canaux ntfy lus pour « dernière alerte »
    { nom: "Exemple", topic: "VOTRE-CANAL-NTFY" },
  ],
  taches: [                              // tâches planifiées récurrentes (lundi = 1)
    { nom: "Exemple", jours: [1, 4], h: 9, m: 30 },
  ],
  accent: "#D97757",
  // saisieRestant: true,                // si vous préférez saisir le % restant plutôt que le % utilisé
};

const fm = FileManager.local();
const copie = fm.joinPath(fm.documentsDirectory(), "claude-dashboard-code.js");
let code = null;
// Dans le widget, la copie sert 6 h ; ouvrir le script dans Scriptable force la mise à jour.
const recente = config.runsInWidget && fm.fileExists(copie) && Date.now() - fm.modificationDate(copie).getTime() < 6 * 3600 * 1000;
if (!recente) try {
  const req = new Request(CONFIG.source);
  req.timeoutInterval = 8;
  const recu = await req.loadString();
  if (req.response && req.response.statusCode === 200 && String(recu).indexOf("TABLEAU-DE-BORD-CLAUDE") !== -1) {
    code = recu;
    fm.writeString(copie, recu);
  }
} catch (e) {}
if (!code && fm.fileExists(copie)) code = fm.readString(copie);
if (!code) throw new Error("Tableau de bord Claude : code introuvable. Premier lancement sans réseau ?");

const FonctionAsync = Object.getPrototypeOf(async function () {}).constructor;
await new FonctionAsync("CONFIG", code)(CONFIG);
