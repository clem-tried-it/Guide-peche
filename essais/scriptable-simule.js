// Simulation stricte de l'API Scriptable, bâtie sur la documentation officielle (docs.scriptable.app).
// Tout membre absent de la documentation lève une erreur : une faute de nom d'API fait échouer l'essai.

function strict(nom, cible, permis) {
  const ok = new Set(permis);
  return new Proxy(cible, {
    get(t, p) {
      if (typeof p === "symbol" || p === "then" || p === "constructor" || p === "toJSON" || p === "__nom" || p === "__arbre" || p === "__ops" || p === "inspect") return t[p];
      if (!ok.has(p)) throw new Error("API inconnue : " + nom + "." + String(p));
      return t[p];
    },
    set(t, p, v) {
      if (!ok.has(p)) throw new Error("Propriété inconnue : " + nom + "." + String(p));
      t[p] = v;
      return true;
    },
  });
}

function creer(opts) {
  const o = Object.assign({ famille: null, dansWidget: false, requete: {}, reseau: {}, fichiers: {}, dates: {}, reponses: [], clavier: false, schema: "scriptable:///run?scriptName=Claude" }, opts || {});
  const journal = { widget: null, presente: [], alertes: [], requetes: [], termine: false };

  class Color { constructor(hex, alpha) { if (typeof hex !== "string" || !/^#?[0-9a-fA-F]{6}$/.test(hex)) throw new Error("Color : hex invalide " + hex); this.hex = hex; this.alpha = alpha === undefined ? 1 : alpha; } }
  class Size { constructor(w, h) { if (!isFinite(w) || !isFinite(h)) throw new Error("Size invalide"); this.width = w; this.height = h; } }
  class Point { constructor(x, y) { if (!isFinite(x) || !isFinite(y)) throw new Error("Point invalide"); this.x = x; this.y = y; } }
  class Rect { constructor(x, y, w, h) { if (![x, y, w, h].every(isFinite)) throw new Error("Rect invalide"); this.x = x; this.y = y; this.width = w; this.height = h; } }

  const poids = ["ultraLight", "thin", "light", "regular", "medium", "semibold", "bold", "heavy", "black"];
  const polices = ["systemFont", "italicSystemFont"].concat(poids.map(p => p + "SystemFont"), poids.map(p => p + "MonospacedSystemFont"), poids.map(p => p + "RoundedSystemFont"));
  class FontBase { constructor(nom, taille) { this.nom = nom; this.taille = taille; } }
  const Font = new Proxy(FontBase, {
    get(t, p) {
      if (typeof p === "symbol" || p === "prototype" || p === "name" || p === "length") return t[p];
      if (!polices.includes(p)) throw new Error("API inconnue : Font." + String(p));
      return function (taille) { if (!(taille > 0)) throw new Error("Font." + p + " : taille invalide " + taille); return new FontBase(p, taille); };
    },
  });

  class Image { constructor(size, ops) { this.size = size; this.ops = ops || []; } }

  function Path() {
    const ops = [];
    const t = { __ops: ops };
    ["move", "addLine", "addRect", "addEllipse", "addRoundedRect", "addCurve", "addQuadCurve", "addLines", "addRects", "closeSubpath"].forEach(m => { t[m] = function () { ops.push([m, Array.from(arguments)]); }; });
    const lignes = t.addLines;
    t.addLines = function (pts) { if (!Array.isArray(pts) || pts.length < 2 || !pts.every(p => p instanceof Point)) throw new Error("Path.addLines : tableau de Point attendu"); lignes(pts); };
    return strict("Path", t, ["move", "addLine", "addRect", "addEllipse", "addRoundedRect", "addCurve", "addQuadCurve", "addLines", "addRects", "closeSubpath"]);
  }

  function DrawContext() {
    const ops = [];
    const t = { size: new Size(200, 200), respectScreenScale: false, opaque: true, __ops: ops };
    const methodes = ["drawImageInRect", "drawImageAtPoint", "setFillColor", "setStrokeColor", "setLineWidth", "fill", "fillRect", "fillEllipse", "stroke", "strokeRect", "strokeEllipse", "addPath", "strokePath", "fillPath", "drawText", "drawTextInRect", "setFontSize", "setFont", "setTextColor", "setTextAlignedLeft", "setTextAlignedCenter", "setTextAlignedRight"];
    methodes.forEach(m => { t[m] = function () { ops.push([m, Array.from(arguments)]); }; });
    const couleur = m => { const f = t[m]; t[m] = function (c) { if (!(c instanceof Color)) throw new Error("DrawContext." + m + " : Color attendue"); f(c); }; };
    ["setFillColor", "setStrokeColor", "setTextColor"].forEach(couleur);
    const dtr = t.drawTextInRect;
    t.drawTextInRect = function (s, r) { if (typeof s !== "string") throw new Error("drawTextInRect : texte non chaîne (" + typeof s + ")"); if (!(r instanceof Rect)) throw new Error("drawTextInRect : Rect attendu"); dtr(s, r); };
    const fe = t.fillEllipse;
    t.fillEllipse = function (r) { if (!(r instanceof Rect)) throw new Error("fillEllipse : Rect attendu"); fe(r); };
    const sf = t.setFont;
    t.setFont = function (f) { if (!(f instanceof FontBase)) throw new Error("setFont : Font attendue"); sf(f); };
    t.getImage = function () { return new Image(t.size, ops.slice()); };
    return strict("DrawContext", t, ["size", "respectScreenScale", "opaque", "getImage"].concat(methodes));
  }

  const texteProps = ["text", "textColor", "font", "textOpacity", "lineLimit", "minimumScaleFactor", "shadowColor", "shadowRadius", "shadowOffset", "url", "leftAlignText", "centerAlignText", "rightAlignText"];
  function noeudTexte(s) {
    if (typeof s !== "string") throw new Error("addText : chaîne attendue, reçu " + typeof s);
    const t = { __nom: "texte", text: s, leftAlignText() {}, centerAlignText() {}, rightAlignText() {} };
    return strict("WidgetText", t, texteProps);
  }
  function noeudDate(d) {
    if (!(d instanceof Date) || isNaN(d.getTime())) throw new Error("addDate : Date valide attendue");
    const t = { __nom: "date", date: d, style: "date", leftAlignText() {}, centerAlignText() {}, rightAlignText() {} };
    ["Time", "Date", "Relative", "Offset", "Timer"].forEach(k => { t["apply" + k + "Style"] = function () { t.style = k.toLowerCase(); }; });
    return strict("WidgetDate", t, ["date", "style", "textColor", "font", "textOpacity", "lineLimit", "minimumScaleFactor", "shadowColor", "shadowRadius", "shadowOffset", "url", "leftAlignText", "centerAlignText", "rightAlignText", "applyTimeStyle", "applyDateStyle", "applyRelativeStyle", "applyOffsetStyle", "applyTimerStyle"]);
  }
  function noeudImage(img) {
    if (!(img instanceof Image)) throw new Error("addImage : Image attendue");
    const t = { __nom: "image", image: img, leftAlignImage() {}, centerAlignImage() {}, rightAlignImage() {}, applyFittingContentMode() {}, applyFillingContentMode() {} };
    return strict("WidgetImage", t, ["image", "resizable", "imageSize", "imageOpacity", "cornerRadius", "borderWidth", "borderColor", "containerRelativeShape", "tintColor", "url", "leftAlignImage", "centerAlignImage", "rightAlignImage", "applyFittingContentMode", "applyFillingContentMode"]);
  }
  function conteneur(nom, extra, extraMethodes) {
    const enfants = [];
    const t = { __nom: nom, __arbre: enfants };
    t.addText = s => { const n = noeudTexte(s); enfants.push(n); return n; };
    t.addDate = d => { const n = noeudDate(d); enfants.push(n); return n; };
    t.addImage = i => { const n = noeudImage(i); enfants.push(n); return n; };
    t.addSpacer = l => { if (!(l === null || l === undefined || typeof l === "number")) throw new Error("addSpacer : nombre ou null"); const n = { __nom: "espace", length: l }; enfants.push(n); return n; };
    t.addStack = () => { const n = pile(); enfants.push(n); return n; };
    t.setPadding = function (a, b, c, d) { if (arguments.length !== 4 || ![a, b, c, d].every(isFinite)) throw new Error(nom + ".setPadding : 4 nombres"); t.padding = [a, b, c, d]; };
    t.useDefaultPadding = () => {};
    Object.assign(t, extraMethodes || {});
    return strict(nom, t, ["backgroundColor", "backgroundImage", "backgroundGradient", "spacing", "url", "padding", "addText", "addDate", "addImage", "addSpacer", "addStack", "setPadding", "useDefaultPadding"].concat(extra, Object.keys(extraMethodes || {})));
  }
  function pile() {
    return conteneur("WidgetStack", ["size", "cornerRadius", "borderWidth", "borderColor", "disposition", "alignement"], {
      topAlignContent() { this.alignement = "haut"; }, centerAlignContent() { this.alignement = "centre"; }, bottomAlignContent() { this.alignement = "bas"; },
      layoutHorizontally() { this.disposition = "h"; }, layoutVertically() { this.disposition = "v"; },
    });
  }
  function ListWidget() {
    const m = {};
    ["Small", "Medium", "Large", "ExtraLarge", "AccessoryInline", "AccessoryCircular", "AccessoryRectangular"].forEach(k => { m["present" + k] = async function () { journal.presente.push(k); }; });
    return conteneur("ListWidget", ["addAccessoryWidgetBackground", "refreshAfterDate"], m);
  }

  function Alert() {
    const t = { title: "", message: "", actions: [], champs: [] };
    const rec = { titre: null, message: null, actions: t.actions, champs: t.champs, mode: null };
    journal.alertes.push(rec);
    t.addAction = s => { t.actions.push(s); };
    t.addDestructiveAction = s => { t.actions.push(s); };
    t.addCancelAction = s => { t.annuler = s; };
    function champ(placeholder, text) {
      const c = { placeholder: placeholder, text: text || "", isSecure: false };
      const permis = ["text", "placeholder", "isSecure", "textColor", "font"];
      if (o.clavier) { c.setNumberPadKeyboard = () => { c.clavier = "nombre"; }; permis.push("setNumberPadKeyboard", "clavier"); }
      t.champs.push(c);
      // typeof sur un membre absent doit rendre "undefined" sans lever d'erreur : mandataire souple pour la détection.
      return new Proxy(c, { get(x, p) { if (typeof p === "symbol") return x[p]; if (!permis.includes(p)) return undefined; return x[p]; } });
    }
    t.addTextField = champ;
    t.addSecureTextField = champ;
    t.textFieldValue = i => { if (i < 0 || i >= t.champs.length) throw new Error("textFieldValue : indice hors limites"); return t.champs[i].text; };
    async function presenter(mode) {
      rec.titre = t.title; rec.message = t.message; rec.mode = mode;
      if (mode === "sheet" && t.champs.length) throw new Error("Alert : champs de texte interdits en feuille (documentation)");
      const r = o.reponses.shift();
      if (!r) return -1;
      (r.champs || []).forEach((v, i) => { t.champs[i].text = v; });
      return r.choix;
    }
    t.present = () => presenter("alert"); t.presentAlert = () => presenter("alert"); t.presentSheet = () => presenter("sheet");
    return strict("Alert", t, ["title", "message", "actions", "champs", "annuler", "addAction", "addDestructiveAction", "addCancelAction", "addTextField", "addSecureTextField", "textFieldValue", "present", "presentAlert", "presentSheet"]);
  }

  function Request(url) {
    if (typeof url !== "string") throw new Error("Request : url chaîne attendue");
    const t = { url: url, method: "GET", headers: {}, timeoutInterval: 60, response: null };
    async function charger() {
      journal.requetes.push(t.url);
      const cle = Object.keys(o.reseau).find(k => t.url.indexOf(k) === 0);
      if (!cle) throw new Error("réseau : hôte injoignable " + t.url);
      const v = o.reseau[cle];
      if (v instanceof Error) throw v;
      t.response = { url: t.url, statusCode: typeof v === "object" ? v.code : 200 };
      return typeof v === "object" ? v.corps : v;
    }
    t.load = charger; t.loadString = charger; t.loadJSON = async () => JSON.parse(await charger()); t.loadImage = charger;
    return strict("Request", t, ["url", "method", "headers", "body", "timeoutInterval", "onRedirect", "response", "allowInsecureRequest", "load", "loadString", "loadJSON", "loadImage"]);
  }

  const fs = o.fichiers;
  function gestionnaire() {
    const t = {
      documentsDirectory: () => "/docs", cacheDirectory: () => "/cache", libraryDirectory: () => "/lib", temporaryDirectory: () => "/tmp",
      joinPath: (a, b) => { if (typeof a !== "string" || typeof b !== "string") throw new Error("joinPath : 2 chaînes"); return a.replace(/\/$/, "") + "/" + b; },
      fileExists: p => Object.prototype.hasOwnProperty.call(fs, p),
      isDirectory: p => fs[p] === "<dossier>",
      createDirectory: (p, inter) => { if (typeof inter !== "boolean" && inter !== undefined) throw new Error("createDirectory : booléen"); fs[p] = "<dossier>"; },
      writeString: (p, s) => { if (typeof s !== "string") throw new Error("writeString : chaîne attendue"); fs[p] = s; o.dates[p] = Date.now(); },
      readString: p => { if (!Object.prototype.hasOwnProperty.call(fs, p)) throw new Error("readString : fichier absent " + p); return fs[p]; },
      remove: p => { delete fs[p]; },
      modificationDate: p => { if (!Object.prototype.hasOwnProperty.call(fs, p)) throw new Error("modificationDate : fichier absent " + p); return new Date(o.dates[p] || 0); },
    };
    return strict("FileManager", t, Object.keys(t));
  }
  const FileManager = { local: gestionnaire, iCloud: gestionnaire };

  const globaux = {
    Color, Size, Point, Rect, Font, Path, DrawContext, ListWidget, Alert, Request, FileManager,
    config: strict("config", { runsInWidget: o.dansWidget, runsInApp: !o.dansWidget, widgetFamily: o.famille }, ["runsInWidget", "runsInApp", "runsWithSiri", "runsInActionExtension", "runsInNotification", "runsFromHomeScreen", "runsInAccessoryWidget", "widgetFamily"]),
    args: strict("args", { queryParameters: o.requete, plainTexts: [], shortcutParameter: null, widgetParameter: null }, ["plainTexts", "urls", "fileURLs", "images", "queryParameters", "shortcutParameter", "widgetParameter", "notification"]),
    Script: strict("Script", { name: () => "Claude", complete: () => { journal.termine = true; }, setWidget: w => { journal.widget = w; }, setShortcutOutput: () => {} }, ["name", "complete", "setWidget", "setShortcutOutput"]),
    URLScheme: strict("URLScheme", { forRunningScript: () => o.schema, forOpeningScript: () => "scriptable:///open?scriptName=Claude", forOpeningScriptSettings: () => "" }, ["forRunningScript", "forOpeningScript", "forOpeningScriptSettings"]),
  };
  return { globaux, journal, fichiers: fs };
}

// Tous les textes visibles d'un widget (ou d'une pile), dans l'ordre.
function textes(noeud, sortie) {
  sortie = sortie || [];
  (noeud.__arbre || []).forEach(n => {
    if (n.__nom === "texte") sortie.push(n.text);
    else if (n.__nom === "date") sortie.push("<minuteur:" + n.style + ":" + n.date.toISOString() + ">");
    else if (n.__arbre) textes(n, sortie);
  });
  return sortie;
}

function images(noeud, sortie) {
  sortie = sortie || [];
  (noeud.__arbre || []).forEach(n => { if (n.__nom === "image") sortie.push(n); else if (n.__arbre) images(n, sortie); });
  return sortie;
}

module.exports = { creer, textes, images };
