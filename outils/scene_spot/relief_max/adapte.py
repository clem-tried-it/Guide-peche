"""Prend la page Confluence en ligne (live/index.html) et y remplace le dessin de la 3D par le relief au rendu maximal (relief3d.js) : vrai terrain, soleil à l'heure. Tout le reste de la page est gardé.
Chaque remplacement doit trouver son texte exactement une fois : si la page en ligne a changé à cet endroit, le script s'arrête."""
import sys, re
s = open("live/index.html", encoding="utf-8").read()
s = s[s.index("<!DOCTYPE html>"):]; s = s[:s.index("</html>") + 7] + "\n"      # sans l'enveloppe que la plateforme ajoute en servant la page
def r(a, b, n=1):
    global s
    if s.count(a) != n: sys.exit(f"{s.count(a)} fois au lieu de {n} : {a[:140]}")
    s = s.replace(a, b)
r('<title>Sambre–Meuse confluence – riverbed map and 3D</title>', '<title>Confluence Sambre–Meuse · nouvelle 3D</title>')
r('Dark aerial photo, blue and red depth map, green underwater 3D;', 'Real terrain around the river with buildings, trees and hills, sunlight and shadows at a chosen hour, blue and red depth map, green underwater 3D;')
r('<script src="today.js"></script>', '<script src="today.js"></script>\n<script src="terrain.js"></script>\n<script src="relief3d.js"></script>')
# ---- ouverture : même toile, même carte graphique pour le relief et pour les couches ; sans WebGL 2, l'ancienne 3D reste
r('''  try{ renderer = new THREE.WebGLRenderer({canvas:$("gl"), antialias:true, powerPreference:"high-performance"}); }
  catch(e){ diveFail(txt("noGl")); return; }
  dpr = Math.min(window.devicePixelRatio || 1, 3); renderer.setPixelRatio(dpr);''', '''  let ctx = null; dpr = Math.min(window.devicePixelRatio || 1, 3);
  if(window.RELIEF && window.TERRAIN) try{ ctx = $("gl").getContext("webgl2", {alpha:false, antialias:dpr < 2, depth:true, stencil:false, powerPreference:"high-performance"}); }catch(e){}
  try{ renderer = new THREE.WebGLRenderer(ctx ? {canvas:$("gl"), context:ctx, antialias:dpr < 2} : {canvas:$("gl"), antialias:true, powerPreference:"high-performance"}); }
  catch(e){ diveFail(txt("noGl")); return; }
  if(ctx) $("gl").addEventListener("webglcontextlost", e => { e.preventDefault(); relief = false; S.ready = false; if(TOUR.on) TOUR.on = false; diveFail(txt("glLost")); });
  renderer.setPixelRatio(dpr); const terrain = ctx ? RELIEF.ouvrir(ctx, TERRAIN).then(() => true, e => { console.info("relief : " + (e && e.message)); return false; }) : false;''')
r('''  buildScene(d); waterRest();''', '''  relief = await terrain; renderer.resetState(); renderer.autoClear = !relief;
  buildScene(d); waterRest();''')
r('''let renderer, scene, camera, U,''', '''let relief = false;                              // true: the ground, the water and the sky are drawn by relief3d.js; false: by the former scene below (no WebGL 2)
let renderer, scene, camera, U,''')
r('''  for(let cj = 0; cj < HH - 1; cj += BLOCK) for(let ci = 0;''', '''  for(let cj = relief ? HH : 0; cj < HH - 1; cj += BLOCK) for(let ci = 0;''')
r('''  Hs = d.H; Ms = d.M; exact = d.exact; fogColor''', '''  Hs = d.H; Ms = d.M; exact = d.exact; if(relief){ Hs = new Float32Array(d.H); for(let j = 0, k = 0; j < HH; j++) for(let i = 0; i < W; i++, k++) if(!Ms[k]) Hs[k] = Math.max(0.3, RELIEF.hauteur(wx(i), wz(j))); }      // the banks: the laser survey, roofs and trees included
  fogColor''')
r('''function loadTextures(){                         // aerial photo and outline of the surveyed water around the frame
''', '''function loadTextures(){                         // aerial photo and outline of the surveyed water around the frame
  if(relief) return Promise.resolve();
''')
r('''function height(x, z){                           // real height of the terrain (m, 0 = water surface), between survey cells
''', '''const groundAt = (x, z) => relief && (Math.abs(x) > halfX || Math.abs(z) > halfZ) ? RELIEF.hauteur(x, z) : height(clamp(x, -halfX, halfX), clamp(z, -halfZ, halfZ));      // the same, past the frame too
function height(x, z){                           // real height of the terrain (m, 0 = water surface), between survey cells
''')
# ---- caméra : les toits, les arbres et la citadelle existent
r('''S.ground = exagY(height(clamp(S.x, -halfX, halfX), clamp(S.z, -halfZ, halfZ))); S.y = Math.max(S.y, S.ground + 2.2);''', '''S.ground = exagY(groundAt(S.x, S.z)); S.y = Math.max(S.y, S.ground + 2.2);''')
r('''    for(const p of P) for(const t of [4, 8, 12, 16, 22, 30]){''', '''    if(relief){ const cy = gy + D*sp; for(const p of P){ const dx = x - p[0], dz = z - p[1], dy = cy - p.y; for(let k = 1; k < 15; k++){ const u = k/15; if(exagY(groundAt(p[0] + dx*u, p[1] + dz*u)) > p.y + dy*u + 1){ hid += 1.5; break; } } } if(exagY(groundAt(x, z)) > cy - 6) hid += P.length; }
    else for(const p of P) for(const t of [4, 8, 12, 16, 22, 30]){''')
# ---- image
r('''function draw(){
  fallShow(); const w = setWater()''', '''/* The picture drawn by relief3d.js (real ground, light at the chosen hour), then the layers of the page over it, in the same image and at the right depth */
const SOLEIL = { heure: 18, saison: "ete" }, SAISONS = { jour: 0, printemps: 105, ete: 172, automne: 283 }, LOOK = { fond: "naturel", niveaux: false };
try{ const k = JSON.parse(localStorage.getItem("riverbed.lumiere") || "null"); if(k){ if(k.saison in SAISONS) SOLEIL.saison = k.saison; if(k.heure >= 4 && k.heure <= 23) SOLEIL.heure = k.heure; if(k.fond === "couleurs") LOOK.fond = k.fond; LOOK.niveaux = !!k.niveaux; } }catch(_){}
const dayOf = () => { if(SAISONS[SOLEIL.saison]) return SAISONS[SOLEIL.saison]; const n = new Date(); return Math.round((Date.UTC(n.getFullYear(), n.getMonth(), n.getDate()) - Date.UTC(n.getFullYear(), 0, 0))/864e5); };
const sunSpan = () => { if(sunSpan.d !== dayOf()){ sunSpan.d = dayOf(); let a = 12, b = 14; while(a > 3 && RELIEF.soleil(sunSpan.d, a).el > -0.8) a -= 1/12; while(b < 23.9 && RELIEF.soleil(sunSpan.d, b).el > -0.8) b += 1/12; sunSpan.v = [a, b]; } return sunSpan.v; };      // from sunrise to sunset that day
const sunHour = () => { const [a, b] = sunSpan(); return clamp(SOLEIL.heure, a, b); };
const REL = { v2: null, tint: -1, zone: -1, pool: null, sign: "" };
function drawRelief(){
  fallShow(); const w = setWater(), y0 = surfaceAt(S.x, S.z), under = S.y < y0, k = S.mix;
  camera.position.set(S.x, S.y, S.z); camera.rotation.set(S.pitch, S.yaw, 0, "YXZ"); camera.updateMatrixWorld(); camera.getWorldDirection(U.uAim.value);
  U.uCam.value.copy(camera.position); U.uTime.value = S.time; U.uUnder.value = under ? 1 : 0; U.uDens.value = w.dens; U.uLevel.value = S.water === 2 ? -1e4 : -S.level*S.exag;
  for(const o of [skyMesh, landMesh, waterMesh, downMesh, wallMesh]) o.visible = false; if(L3.pool) L3.pool.visible = false; dust.visible = under;
  const e = camera.matrixWorld.elements, p = camera.projectionMatrix.elements, h = Math.max(0.4, S.y - exagY(groundAt(S.x, S.z))), dive = Math.max(0.02, -U.uAim.value.y), near = Math.min(h/dive, 4 + 8*h), wet = S.water !== 2;
  const pits = []; if(wet && PIT.list && PIT.poolId && S.pool < poolDry() - 1e-6){ if(REL.pool !== PIT.poolId){ REL.pool = PIT.poolId; const b = U.uPoolBox.value; RELIEF.fosses(PIT.poolId, PW, PH, [b.x, b.y, b.z, b.w]); }
    for(const q of PIT.list.slice(0, 6)){ if(!q.cadre){ let i0 = 1e9, i1 = 0, j0 = 1e9, j1 = 0; for(const o of q.cells){ const i = o % PW, j = (o/PW) | 0; i0 = Math.min(i0, i); i1 = Math.max(i1, i); j0 = Math.min(j0, j); j1 = Math.max(j1, j); } q.cadre = [(i0 - 4)*PCX - halfX, -((j1 + 5)*PCZ - halfZ), (i1 + 5)*PCX - halfX, -((j0 - 4)*PCZ - halfZ)]; }
      pits.push({ z: -(q.lev + S.pool + poolLow(q.n))*S.exag, b: q.cadre }); } }
  if(LAY.tinted && REL.tint !== LAY.stamp){ REL.tint = LAY.stamp; RELIEF.teinte("TEI", new Uint8Array(LAY.tint.buffer), W2, H2, REL.box()); }
  const zoned = !!(TOUR.tint || (LAY.zoneSel && LAY.zoneN)); if(zoned && REL.zone !== LAY.zoneStamp){ REL.zone = LAY.zoneStamp; RELIEF.teinte("ZON", new Uint8Array(LAY.zoneTint.buffer), W2, H2, REL.box()); }
  const m = (a, b) => a.map((v, i) => v + (b[i] - v)*k), lum = under ? Math.max(0.55, Math.exp(-0.022*(y0 - S.y))) : 1, sign = [JSON.stringify(LAY.on), LAY.zoneSel, LAY.dessin, LAY.sit, LAY.stamp, !!GPS.p, WP.stamp, LIG.built, LAY.poissons].join("|"), fresh = sign !== REL.sign; REL.sign = sign;
  return RELIEF.dessiner({ cam: [S.x, S.y, S.z], dr: [e[0], e[1], e[2]], du: [e[4], e[5], e[6]], dv: [-e[8], -e[9], -e[10]], proj: [1/p[0], 1/p[5], p[8], p[9]], prof: [p[10], p[14]], loin: near, sol: near*Math.cos(S.pitch),
    eau: wet, lv: wet ? -S.level*S.exag : -1e4, sous: under, lc: under ? y0 : 0, fosses: pits, ext: m([0.20, 0.060, 0.052], [0.95, 0.50, 0.80]), fog: m([0.012, 0.047, 0.045], [0.048, 0.053, 0.022]).map(v => v*lum*(under ? 1.7 + 0.5*k : 1)), kl: 1.25 - 0.95*k, dens: 0.040 + 0.170*k, rayons: under ? 1 - 0.6*k : 0,
    lampe: S.lamp, bord: wet && (S.level > 0.01 || pits.length) ? 1 : 0, brume: 1 - S.mapK, naturel: LOOK.fond !== "couleurs", niveaux: LOOK.niveaux, jour: dayOf(), heure: Math.round(sunHour()*60)/60, teinte: LAY.tinted ? 1 : 0, zone: zoned ? (TOUR.tint ? TOUR.glow*(TOUR.tint.k || 0.5)*(1 + 0.12*Math.sin(S.time*3.5)) : 0.15 + zoneAlpha(S.time)) : 0,
    temps: S.time, fige: reducedMotion, couches: lay3dWanted() || zoned, anime: !reducedMotion && (lay3dWanted() || zoned || (wet && (under || S.eyes < 45))), neuf: fresh, essai: window.__TEST__ ? window.__FINESSE__ || 1 : 0, force: !!window.__TEST__ },
    () => { lay3dFrame(); renderer.resetState(); renderer.render(scene, camera); });
}
REL.box = () => [-halfX - 0.5*CX, -halfZ - 0.5*CZ, 1/(4*W2*CX), 1/(4*H2*CZ)];
function draw(){
  if(relief) return drawRelief();
  fallShow(); const w = setWater()''')
r('''  renderer.setSize(w, h, false);
  camera.aspect = w/h;''', '''  if(relief) renderer.setPixelRatio(Math.min(dpr, Math.sqrt(4.2e6/(w*h))));      // the picture is refined at rest: 4 million points at most
  renderer.setSize(w, h, false); if(relief){ const c = renderer.domElement; RELIEF.taille(c.width, c.height); }
  camera.aspect = w/h;''')
r('''if(slow > 30 && dpr > 1){''', '''if(slow > 30 && dpr > 1 && !relief){''')
# ---- réglages de la lumière
r('''  <nav id="diveDock" class="dock"''', '''  <section id="diveSunP" class="laypanel soleil" hidden aria-label="Light" data-ta="sunT">
    <p class="sunl"><b id="sunH"></b><span id="sunD"></span></p>
    <input id="sunR" type="range" min="0" max="1000" step="1" aria-label="Time of day" data-ta="sunAria">
    <div class="opt"><div class="rg"><u data-t="sunWhen">Season</u><div class="sit" id="sunS" role="radiogroup" aria-label="Season" data-ta="sunWhen"><button type="button" role="radio" data-s="jour"></button><button type="button" role="radio" data-s="printemps"></button><button type="button" role="radio" data-s="ete"></button><button type="button" role="radio" data-s="automne"></button></div></div>
    <div class="rg"><u data-t="bedLook">Bed</u><div class="dessin" id="bedS" role="group"><button type="button" role="menuitemradio" data-f="naturel"></button><button type="button" role="menuitemradio" data-f="couleurs"></button><button type="button" role="switch" id="bedN"></button></div></div></div>
    <p class="dit" id="sunN"></p>
  </section>
  <nav id="diveDock" class="dock"''')
r('''    <button id="bMore" type="button" aria-expanded="false" aria-controls="diveMoreP">''', '''    <button id="bSun" type="button" aria-expanded="false" aria-controls="diveSunP"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2.800v2.400M12 18.800v2.400M2.800 12h2.400M18.800 12h2.400M5.500 5.500l1.700 1.700M16.800 16.800l1.700 1.700M18.500 5.500l-1.700 1.700M7.200 16.800l-1.700 1.700"/></svg><span data-t="sunT">Light</span></button>
    <button id="bMore" type="button" aria-expanded="false" aria-controls="diveMoreP">''')
r('diveZonesP: "bZones", diveMoreP: "bMore" };', 'diveZonesP: "bZones", diveSunP: "bSun", diveMoreP: "bMore" };')
r('"diveZonesP", "diveMoreP"] };', '"diveZonesP", "diveSunP", "diveMoreP"] };')
r('''.lig .lkey,.lig .lnote:empty{display:none}''', '''.lig .lkey,.lig .lnote:empty{display:none}
.soleil .sunl{margin:0;padding:10px 18px 0;display:flex;align-items:baseline;gap:10px;font:400 13.5px/1.25 var(--ui);color:rgba(255,255,255,.86)} .soleil .sunl b{font:800 21px/1.1 var(--ui);color:#fff;font-variant-numeric:tabular-nums;min-width:4.2em}
.soleil input[type=range]{-webkit-appearance:none;appearance:none;display:block;width:calc(100% - 36px);height:44px;margin:0 18px;background:none;touch-action:none}
.soleil input[type=range]::-webkit-slider-runnable-track{height:5px;border-radius:3px;background:linear-gradient(90deg,#e0703a,#f6c063 16%,#fff3d0 38%,#fff8e6 62%,#f6c063 84%,#d85f34);box-shadow:0 0 5px rgba(var(--nuit),.6)} .soleil input[type=range]::-moz-range-track{height:5px;border-radius:3px;background:linear-gradient(90deg,#e0703a,#f6c063 16%,#fff3d0 38%,#fff8e6 62%,#f6c063 84%,#d85f34)}
.soleil input[type=range]::-webkit-slider-thumb{-webkit-appearance:none;width:26px;height:26px;margin-top:-10.5px;border:0;border-radius:50%;background:#fff;box-shadow:0 1px 8px rgba(var(--nuit),.55)} .soleil input[type=range]::-moz-range-thumb{width:26px;height:26px;border:0;border-radius:50%;background:#fff}
.soleil .sit{flex-wrap:wrap} @media (max-height:640px){ .soleil #sunN{display:none} .soleil .sunl{padding-top:6px} }''')
r('''  $("bLamp").onclick = () => { S.lamp''', '''  $("bSun").hidden = !relief;
  $("sunR").oninput = () => { const [a, b] = sunSpan(); SOLEIL.heure = Math.round((a + (b - a)*$("sunR").value/1000)*12)/12; sunPaint(); sunKeep(); };
  for(const b of document.querySelectorAll("#sunS button")) b.onclick = () => { SOLEIL.saison = b.dataset.s; sunPaint(); sunKeep(); };
  for(const b of document.querySelectorAll("#bedS [data-f]")) b.onclick = () => { LOOK.fond = b.dataset.f; sunPaint(); sunKeep(); };
  $("bedN").onclick = () => { LOOK.niveaux = !LOOK.niveaux; sunPaint(); sunKeep(); }; sunPaint();
  $("bLamp").onclick = () => { S.lamp''')
r('''REPAINT.push(paintBare, paintWater, paintToggles,''', '''const sunKeep = () => { clearTimeout(sunKeep.t); sunKeep.t = setTimeout(() => { try{ localStorage.setItem("riverbed.lumiere", JSON.stringify({ heure: SOLEIL.heure, saison: SOLEIL.saison, fond: LOOK.fond, niveaux: LOOK.niveaux })); }catch(_){} }, 250); };
function sunPaint(){                             // the hour on the watch in Namur, where the sun stands then, and the look of the bed
  if(!relief) return; const [a, b] = sunSpan(), h = sunHour(), s = RELIEF.soleil(dayOf(), h), mn = Math.round(h*12)*5, hh = Math.floor(mn/60), mm = String(mn % 60).padStart(2, "0"), r = $("sunR");
  $("sunH").textContent = lang === "fr" ? hh + " h " + mm : hh + ":" + mm; $("sunD").textContent = txt("sunAt")(txt("winds")[Math.round(s.az/45) % 8], Math.max(0, Math.round(s.el))); if(document.activeElement !== r || !r.matches(":active")) r.value = Math.round((h - a)/(b - a)*1000); r.setAttribute("aria-valuetext", $("sunH").textContent);
  for(const q of document.querySelectorAll("#sunS button")){ q.textContent = txt("seasons")[q.dataset.s]; q.setAttribute("aria-checked", q.dataset.s === SOLEIL.saison ? "true" : "false"); }
  for(const q of document.querySelectorAll("#bedS [data-f]")){ q.textContent = txt("looks")[q.dataset.f]; q.setAttribute("aria-checked", q.dataset.f === LOOK.fond ? "true" : "false"); }
  $("bedN").textContent = txt("contours"); $("bedN").setAttribute("aria-checked", LOOK.niveaux ? "true" : "false"); $("sunN").textContent = LOOK.fond === "couleurs" ? txt("bedKey")(num(META.bound, 1)) : txt("sunNote"); sheetFit();
}
REPAINT.push(sunPaint, paintBare, paintWater, paintToggles,''')
# ---- textes
r('''    layers: "Layers", situation: "River flow",''', '''    glLost: "The device ran out of graphics memory. Close other tabs, then reload the page.", sunT: "Light", sunAria: "Time of day", sunWhen: "Season", seasons: { jour: "Today", printemps: "Spring", ete: "Summer", automne: "Autumn" }, winds: ["north", "north-east", "east", "south-east", "south", "south-west", "west", "north-west"], sunAt: (w, d) => "sun in the " + w + ", " + d + "° high",
    bedLook: "Bed", looks: { naturel: "Natural", couleurs: "Colours" }, contours: "Contour lines", sunNote: "Shadows fall where they really do at that hour: buildings, trees and the citadel come from the laser survey.", bedKey: b => "Blue: deeper than the median bed. Red: shallower. Full colour at " + b + " m. As on the map.",
    layers: "Layers", situation: "River flow",''')
r('''    layers: "Couches", situation: "Situation de débit",''', '''    glLost: "L'appareil manque de mémoire graphique. Fermez les autres onglets, puis rechargez la page.", sunT: "Lumière", sunAria: "Heure de la journée", sunWhen: "Saison", seasons: { jour: "Ce jour", printemps: "Printemps", ete: "Été", automne: "Automne" }, winds: ["au nord", "au nord-est", "à l'est", "au sud-est", "au sud", "au sud-ouest", "à l'ouest", "au nord-ouest"], sunAt: (w, d) => "soleil " + w + ", haut de " + d + "°",
    bedLook: "Fond", looks: { naturel: "Naturel", couleurs: "Couleurs" }, contours: "Lignes de niveau", sunNote: "Les ombres tombent là où elles sont vraiment à cette heure : bâtiments, arbres et citadelle viennent du relevé laser.", bedKey: b => "Bleu : plus creux que le fond médian. Rouge : moins profond. Couleur pleine à " + b + " m. Comme sur la carte.",
    layers: "Couches", situation: "Situation de débit",''')

# ---- mode d'emploi de la 3D, dans les deux langues
r('avec ses treize commandes numérotées', 'avec ses quatorze commandes numérotées'); r('with its thirteen numbered controls', 'with its fourteen numbered controls')
r("""      <li><b>Trois points</b>&nbsp;: <b>Vue d'ensemble</b> et <b>Au fond</b>, deux points de vue tout faits&nbsp;;""", """      <li><b>Lumière</b>&nbsp;: l'heure et la saison du soleil, et l'aspect du fond (voir <a href="#g3-lumiere-fr">La lumière et le terrain</a>).</li>
      <li><b>Trois points</b>&nbsp;: <b>Vue d'ensemble</b> et <b>Au fond</b>, deux points de vue tout faits&nbsp;;""")
r("""      <li><b>Three dots</b>: <b>Overview</b> and <b>On the bed</b>, two ready-made viewpoints;""", """      <li><b>Light</b>: the hour and season of the sun, and the look of the bed (see <a href="#g3-lumiere-en">Light and ground</a>).</li>
      <li><b>Three dots</b>: <b>Overview</b> and <b>On the bed</b>, two ready-made viewpoints;""")
r("""        <li><a href="#g3-voir-fr">Bien voir le fond</a></li>""", """        <li><a href="#g3-voir-fr">Bien voir le fond</a></li>
        <li><a href="#g3-lumiere-fr">La lumière et le terrain</a></li>""")
r("""        <li><a href="#g3-voir-en">Seeing the bed well</a></li>""", """        <li><a href="#g3-voir-en">Seeing the bed well</a></li>
        <li><a href="#g3-lumiere-en">Light and ground</a></li>""")
r(""" Aux deux bouts du relevé, un mur d'eau rappelle que la rivière continue.</li>""", """ Le lit se vide aussi au-delà du cadre&nbsp;: la forme y est mesurée de la même façon, mais les profondeurs affichées, les fosses et les couches ne valent que dans le cadre de la petite carte.</li>""")
r(""" At both ends of the survey, a wall of water recalls that the river goes on.</li>""", """ The bed empties past the frame too: its shape is measured there in the same way, but the depths shown, the pits and the layers only hold inside the frame of the mini-map.</li>""")
r("""La couleur du fond, son grain, la lumière et la clarté de l'eau sont reconstitués pour le rendu&nbsp;; ils ne changent rien au relief.</p>
    <a class="gtop" href="#gtoc3-fr">↑ Sommaire</a>""", """La couleur naturelle du fond et la clarté de l'eau sont reconstituées pour le rendu. <b>Tout ce qui est plus petit que 50 cm est inventé</b>&nbsp;: cailloux, rides, grain. Ne cherchez pas un poste sur un caillou.</p>
    <a class="gtop" href="#gtoc3-fr">↑ Sommaire</a>

    <h2 id="g3-lumiere-fr">La lumière et le terrain</h2>
    <p>Touchez <b>Lumière</b>, puis faites glisser le point&nbsp;: du lever au coucher du soleil. L'heure est celle de votre montre, et le soleil est à sa vraie place à Namur, pour la saison choisie.</p>
    <figure>
      <img src="guide-3d-lumiere-fr.jpg" width="780" height="1688" loading="lazy" alt="Capture du réglage Lumière, avec l'heure, la saison et l'aspect du fond">
      <figcaption>Un soir d'été, le lit vidé.</figcaption>
    </figure>
    <ul>
      <li><b>À quoi ça sert</b>&nbsp;: voir quelle berge est à l'ombre, et à quelle heure. Bâtiments, arbres et citadelle ont leur vraie hauteur, donc leur vraie ombre. Les arbres sont ceux de 2021-2022.</li>
      <li><b>Saison</b>&nbsp;: <b>Ce jour</b> prend la date du jour. Printemps, Été et Automne&nbsp;: le 15 avril, le 21 juin et le 10 octobre.</li>
      <li><b>Soleil bas</b>, tôt ou tard&nbsp;: les ombres s'allongent et les petites bosses du fond ressortent. C'est la meilleure lumière pour lire un lit vidé.</li>
      <li><b>Fond</b>&nbsp;: <b>Naturel</b>, ou <b>Couleurs</b>, les mêmes que sur la carte&nbsp;: bleu, plus creux que le fond médian&nbsp;; rouge, moins profond. <b>Lignes de niveau</b>&nbsp;: une ligne tous les 50 cm.</li>
      <li><b>Au repos, l'image s'affine</b> pendant quelques secondes. Dès que vous bougez, elle redevient plus simple pour rester fluide.</li>
    </ul>
    <p>Les ponts ne sont pas dessinés&nbsp;: ils cacheraient l'eau. Sur les façades, les fenêtres sont inventées.</p>
    <a class="gtop" href="#gtoc3-fr">↑ Sommaire</a>""")
r("""The colour and grain of the bed, the light and the water clarity are reconstructed for the picture; they change nothing in the relief.</p>
    <a class="gtop" href="#gtoc3-en">↑ Contents</a>""", """The natural colour of the bed and the water clarity are reconstructed for the picture. <b>Everything smaller than 50 cm is invented</b>: stones, ripples, grain. Do not pick a spot because of a stone.</p>
    <a class="gtop" href="#gtoc3-en">↑ Contents</a>

    <h2 id="g3-lumiere-en">Light and ground</h2>
    <p>Tap <b>Light</b>, then slide the dot from sunrise to sunset. The hour is the one on your watch, and the sun stands in its true place over Namur for the season you pick.</p>
    <figure>
      <img src="guide-3d-lumiere-en.jpg" width="780" height="1688" loading="lazy" alt="Screenshot of the Light setting, with the hour, the season and the look of the bed">
      <figcaption>A summer evening, the bed drained.</figcaption>
    </figure>
    <ul>
      <li><b>What it is for</b>: seeing which bank is in the shade, and when. Buildings, trees and the citadel have their true height, so their true shadow. The trees are those of 2021-2022.</li>
      <li><b>Season</b>: <b>Today</b> takes today's date. Spring, Summer and Autumn: 15 April, 21 June and 10 October.</li>
      <li><b>Low sun</b>, early or late: shadows grow longer and small bumps stand out. It is the best light to read a drained bed.</li>
      <li><b>Bed</b>: <b>Natural</b>, or <b>Colours</b>, the same as on the map: blue, deeper than the median bed; red, shallower. <b>Contour lines</b>: one line every 50 cm.</li>
      <li><b>At rest, the picture gets finer</b> for a few seconds. As soon as you move, it becomes simpler again to stay smooth.</li>
    </ul>
    <p>Bridges are not drawn: they would hide the water. The windows on the walls are invented.</p>
    <a class="gtop" href="#gtoc3-en">↑ Contents</a>""")
r("""Chaque point du fond de la 3D est un point du relevé, à 5 mm près.""", """Chaque point du fond de la 3D est un point du relevé, à 1 cm près.""", n=1) if s.count("Chaque point du fond de la 3D est un point du relevé, à 5 mm près.") == 1 else sys.exit("fiabilité fr")
r("""Each point of the bed in the 3D view is a survey point, to within 5 mm.""", """Each point of the bed in the 3D view is a survey point, to within 1 cm.""", n=1) if s.count("Each point of the bed in the 3D view is a survey point, to within 5 mm.") == 1 else sys.exit("fiabilité en")
for x, y, n in (("orthophotos (2026), CC BY 4.0; water level from its airborne laser survey (2021–2022)", "airborne laser survey (2021–2022) and orthophotos (2023, 2026), CC BY 4.0, data modified", 2), ("orthophotos (2026), CC BY 4.0\u00a0; niveau de l'eau d'après son relevé laser aérien (2021-2022)", "relevé laser aérien (2021-2022) et orthophotos (2023, 2026), CC BY 4.0, données modifiées", 1)):
    if s.count(x) != n: sys.exit("pied de page : " + str(s.count(x)) + x)
    s = s.replace(x, y)
s = s.replace("bathymetry of navigable waterways (2023) and airborne", "bathymetry of navigable waterways (2023), airborne").replace("bathymétrie des voies navigables (2023) et relevé", "bathymétrie des voies navigables (2023), relevé")
i = s.index('<h2 id="g3-fiabilite-fr">'); j = s.index('<h2 id="g3-depannage-fr">'); b = s[i:j]; v = b
for x, y in ((r"""<tr><td>Berges</td><td><b>Photo à plat</b></td><td>Photos aériennes du SPW, 2026, pixels de 25 cm. Ni bâtiment ni pont en volume.</td></tr>""", """<tr><td>Berges, bâtiments, arbres, collines</td><td><b>Mesurés</b></td><td>Relevé laser aérien du SPW, 2021-2022&nbsp;: une hauteur tous les 50 cm sur 1 km, tous les 2 m sur 4 km. Couleurs&nbsp;: photos aériennes de l'été 2023. Ponts non dessinés&nbsp;; façades, fenêtres et feuillage de près, inventés.</td></tr>
        <tr><td>Place du soleil et ombres</td><td><b>Calculées</b></td><td>Astronomie et relevé laser, pour le jour et l'heure choisis. Le ciel et les nuages sont inventés.</td></tr>
        <tr><td>Cailloux, rides, grain du fond</td><td><b>Inventés</b></td><td>Tout ce qui est plus petit que 50 cm.</td></tr>"""), ("<tr><td>Couleur, grain, lumière, clarté de l'eau</td>", "<tr><td>Couleur naturelle du fond, clarté de l'eau</td>")):
    if v.count(x) != 1: sys.exit("table fr : " + x[:60])
    v = v.replace(x, y)
s = s.replace(b, v); i = s.index('<h2 id="g3-fiabilite-en">'); j = s.index('<h2 id="g3-depannage-en">'); b = s[i:j]; v = b
for x, y in ((r"""<tr><td>Banks</td><td><b>Flat photo</b></td><td>SPW aerial photos, 2026, 25 cm pixels. No buildings or bridges in relief.</td></tr>""", """<tr><td>Banks, buildings, trees, hills</td><td><b>Measured</b></td><td>SPW airborne laser survey, 2021-2022: one height every 50 cm over 1 km, every 2 m over 4 km. Colours: aerial photos of summer 2023. Bridges not drawn; walls, windows and close-up foliage invented.</td></tr>
        <tr><td>Place of the sun, shadows</td><td><b>Calculated</b></td><td>Astronomy and laser survey, for the day and hour chosen. The sky and the clouds are invented.</td></tr>
        <tr><td>Stones, ripples, grain of the bed</td><td><b>Invented</b></td><td>Everything smaller than 50 cm.</td></tr>"""), ("<tr><td>Colour, grain, light, water clarity</td>", "<tr><td>Natural colour of the bed, water clarity</td>")):
    if v.count(x) != 1: sys.exit("table en : " + x[:60])
    v = v.replace(x, y)
s = s.replace(b, v)
i = s.index('<h2 id="g3-depannage-fr">'); x = """      <li><b>La 3D saccade</b>&nbsp;: la page baisse d'elle-même la finesse de l'image si l'appareil peine. Fermez les autres onglets.</li>"""; k = s.index(x, i); s = s[:k] + x + """
      <li><b>L'image est moins nette quand vous bougez</b>&nbsp;: c'est voulu. Arrêtez-vous quelques secondes, elle s'affine.</li>""" + s[k + len(x):]
i = s.index('<h2 id="g3-depannage-en">'); x = """      <li><b>The 3D view stutters</b>: the page lowers the image detail by itself if the device struggles. Close other tabs.</li>"""; k = s.index(x, i); s = s[:k] + x + """
      <li><b>The picture is less sharp while you move</b>: this is on purpose. Stop for a few seconds and it gets finer.</li>""" + s[k + len(x):]
# ---- sources et limites, dans la 3D et sur la carte
r('infoBanksT: "Banks: aerial photo laid flat", infoLookT: "Look: reconstructed",', 'infoBanksT: "Banks: aerial photo laid flat", infoLookT: "Look: reconstructed", infoBanks3T: "Ground and buildings: measured", infoSunT: "Sun and shadows: calculated",\n    infoBanks3: "SPW airborne laser survey 2021-2022 (surface model): one height every 50 cm over 1 km, every 2 m over 4 km. Colours: SPW orthophotos of summer 2023. Licence CC BY 4.0, data modified for this page: resampled, bridges and boats removed above the water. Walls, windows and close-up foliage are invented. On the map, the banks are the orthophotos of 2026.",\n    infoSun: "The sun stands where it really is over Namur for the day and hour chosen, and the shadows fall on the measured ground. Sky and clouds are invented. Colour of the bed and water clarity are reconstructed; stones, ripples and grain, all smaller than 50 cm, are invented. Under water, the relief is drawn 3 times deeper than it is; the depth shown under “Bed” is the real one. Outside the frame of the mini-map, the bed is drawn from the same survey, without layers.",')
r('infoBanksT: "Berges\u00a0: photo aérienne posée à plat", infoLookT: "Aspect\u00a0: reconstitué",', 'infoBanksT: "Berges\u00a0: photo aérienne posée à plat", infoLookT: "Aspect\u00a0: reconstitué", infoBanks3T: "Terrain et bâtiments : mesurés", infoSunT: "Soleil et ombres : calculés",\n    infoBanks3: "Relevé laser aérien du SPW 2021-2022 (modèle de surface) : une hauteur tous les 50 cm sur 1 km, tous les 2 m sur 4 km. Couleurs : orthophotos du SPW de l\'été 2023. Licence CC BY 4.0, données modifiées pour cette page : rééchantillonnées, ponts et bateaux retirés au-dessus de l\'eau. Façades, fenêtres et feuillage de près sont inventés. Sur la carte, les berges sont les orthophotos de 2026.",\n    infoSun: "Le soleil est à sa vraie place à Namur pour le jour et l\'heure choisis, et les ombres tombent sur le terrain mesuré. Le ciel et les nuages sont inventés. La couleur du fond et la clarté de l\'eau sont reconstituées ; les cailloux, les rides et le grain, plus petits que 50 cm, sont inventés. Sous l\'eau, le relief est dessiné 3 fois plus profond qu\'il ne l\'est ; la profondeur affichée sous « Fond » est la vraie. Hors du cadre de la petite carte, le fond vient du même relevé, sans les couches.",')
r("""  $("infoBanks").textContent = txt("infoBanks")(flown, num(META.quay, 1));
  $("infoLook").textContent = txt("infoLook")(S.exag);""", """  $("infoBanks").textContent = relief ? txt("infoBanks3") : txt("infoBanks")(flown, num(META.quay, 1));
  $("infoLook").textContent = relief ? txt("infoSun") : txt("infoLook")(S.exag);
  if(relief) for(const [id, key] of [["infoBanks", "infoBanks3T"], ["infoLook", "infoSunT"]]) $(id).previousElementSibling.textContent = txt(key);""")
r('introP: "The relief is the one measured by the Service public de Wallonie, one point every 50 cm. Light, water clarity and the grain of the bed are reconstructed."', 'introP: "The bed and the banks are those measured by the Service public de Wallonie, one point every 50 cm. Water clarity and everything smaller than 50 cm are reconstructed."')
r('introP: "Le relief est celui mesuré par le Service public de Wallonie, un point tous les 50 cm. La lumière, la clarté de l\'eau et le grain du fond sont reconstitués."', 'introP: "Le fond et les berges sont ceux mesurés par le Service public de Wallonie, un point tous les 50 cm. La clarté de l\'eau et tout ce qui est plus petit que 50 cm sont reconstitués."')
s = re.sub(r"Guide for the version of 23/12/2026\.", "Guide for the version of 24/12/2026.", s); s = s.replace("Mode d'emploi de la version du 23/12/2026", "Mode d'emploi de la version du 24/12/2026").replace("Mode d'emploi de la 3D, version du 23/12/2026", "Mode d'emploi de la 3D, version du 24/12/2026")
for cle in ("sunNote: \"Les ombres", "infoBanks3: \"Relevé laser", "infoSun: \"Le soleil", "infoBanks3T: \"Terrain", "infoSunT: \"Soleil", "bedKey: b => \"Bleu", "introP: \"Le fond et les berges"):      # espaces insécables, comme dans le reste de la page
    i = s.index(cle); i += len(cle); j = i
    while not (s[j] == '"' and s[j - 1] != "\\" and s[j + 1] in ",}\n"): j += 1
    s = s[:i] + re.sub(r" ([:;»?!])", "\u00a0\\1", s[i:j]).replace("« ", "«\u00a0") + s[j:]
open("page/index.html", "w", encoding="utf-8").write(s); print("page/index.html", len(s))
