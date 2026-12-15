// Sort en JSON les ordres de dessin (anneau, cadrans) pour les tracer et les regarder.
const fs = require("fs"), path = require("path");
const { creer, images } = require("./scriptable-simule.js");
const code = fs.readFileSync(path.join(process.argv[2], "claude-dashboard.js"), "utf8");
const AF = Object.getPrototypeOf(async function () {}).constructor, VD = Date;
async function tirer(famille, iso, credit) {
  const fixe = new VD(iso).getTime();
  global.Date = class extends VD { constructor(...a) { if (a.length) super(...a); else super(fixe); } static now() { return fixe; } };
  const sim = creer({ dansWidget: true, famille, reseau: {}, fichiers: credit ? { "/docs/claude-dashboard/credit.json": JSON.stringify(credit) } : {} });
  Object.keys(sim.globaux).forEach(n => { global[n] = sim.globaux[n]; });
  await new AF("CONFIG", code)({ reset: { jour: 3, heure: 18 }, taches: [], canaux: [], accent: "#D97757" });
  const sortie = images(sim.journal.widget).map(n => ({
    l: n.image.size.width, h: n.image.size.height,
    ops: n.image.ops.map(([m, a]) => [m, a.map(x => x && x.__ops ? { lignes: x.__ops.filter(o => o[0] === "addLines").map(o => o[1][0].map(p => [p.x, p.y])) } : x)]),
  }));
  Object.keys(sim.globaux).forEach(n => { delete global[n]; });
  global.Date = VD;
  return sortie;
}
(async () => {
  const t = new VD("2026-12-15T20:00:00Z").getTime();
  const plein = { session: 29, t_session: t, semaine: 62, t_semaine: t, fable: 91, t_fable: t };
  const out = {
    "grand_mardi_23h": await tirer("large", "2026-12-15T22:04:00Z", plein),
    "grand_jeudi_sans_releve": await tirer("large", "2026-12-17T08:30:00Z", null),
    "grand_dimanche_releve_vieux": await tirer("large", "2026-12-13T12:00:00Z", { semaine: 40, t_semaine: new VD("2026-12-11T20:00:00Z").getTime(), fable: 100, t_fable: new VD("2026-12-13T11:00:00Z").getTime() }),
    "verrou_rond": await tirer("accessoryCircular", "2026-12-15T22:04:00Z", null),
  };
  fs.writeFileSync(process.argv[3], JSON.stringify(out));
  console.log(Object.keys(out).map(k => k + " : " + out[k].length + " image(s)").join(" ; "));
})();
