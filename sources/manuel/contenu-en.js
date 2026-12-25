/* Manuel d'utilisation, anglais. Même plan et mêmes repères que contenu-fr.js : les deux se modifient ensemble. */
const EN={loc:"en-GB",titre:"User manual",sous:"Every function, page by page.",cherche:"Search the manual",ex:"hole, mark, alert…",rien:"Nothing under that word. Try something shorter: hole, mark, flow, alert.",trouve:n=>n+(n>1?" topics":" topic"),effacer:"Clear the search",agrandir:"Enlarge",fermer:"Close",veux:"I want to",ouvrir:"Open the page",
veuxL:[["pas","plan a trip from A to Z"],["monte","know where to go when the water rises"],["fosses","find the holes and the drop-offs"],["indice","know whether the river is rising"],["versroadbook","send my marks to the Roadbook"],["courant","see where the current runs"],["alertes","be told when to leave"],["envoyer","send the programme to my friends"],["demander","request the 3D of a place"]],
pied:"Manual up to date on 25 December 2026. It follows every change to the pages.",
parties:[
{id:"debut",t:"Getting started",s:"What the pages are for, and in which order.",r:[
 ["but","What Science & Pêche is for","purpose idea author tool",[
  "Science & Pêche is offered to you by Clément. From the bank you see neither the bed nor what the current does below. These pages answer before you leave:",
  {l:["**Map**: a tool for exploring the bed of Wallonia’s rivers, canals and lakes.","**3D views**: a tool for reading a spot underwater, before you go.","**Flows**: a tool for analysing the state of the rivers, and knowing whether they are rising.","**Roadbook**: a tool for planning a trip, with GPS and alerts.","**Filon**: a weekly for choosing the day, the place and the lure.","**Regulations**: a tool for checking what is allowed, day by day."]},
  "The bed is measured. The current is computed. Where the fish are is a hypothesis. It is a tool for choosing where to cast, not a promise of a catch."]],
 ["pas","A trip, step by step","plan evening order steps",[
  {n:["**Flows.** Look at the state of the river. **If the water is rising, go**: it is often the best moment, above all for zander and catfish.","**Map.** Tap the river, move closer, and look for the interesting places. [[monte|The water is rising]]: where the slack touches the current. [[basse|The water is low]]: the holes, in dark blue, and the drop-offs, where blue turns to red.","**3D map**, if the button shows. Tap Pits, then Section. Switch to 3D and empty the river.","**You like the place?** Press and hold it, then “Keep as a mark” or “Roadbook”.","**Roadbook**, the planning tool. Choose the day, the start and the fish. Tick your spots, add those the page suggests, then “Make the programme”.","**Share.** “Send the link” to your friends, then “Schedule the alerts”.","**On the day**, the Roadbook counts down the time left and opens the GPS to the next spot.","**Back home**, note the date, the flow, the place and the catch. That is what tells you whether the spot was good."]}]],
 ["monte","The water is rising: where to go","flood rise fast river map basin backwater harbour back eddy edge confluence island zander catfish",[
  "Do not avoid a rising river. The main current becomes too hard to hold in: small fish leave it for the edge and the slack areas, and predators follow them. So the fish gather in a few places, and the Map helps you find them.",
  {h:"What to look for on the Map"},
  {l:["**The mouth of a basin, a harbour or a backwater.** Fish the narrows first, where the current rubs the still water, then the inside.","**A confluence.** The band where the two waters rub, on the slower river’s side.","**Downstream of a point, an island, a bridge pier or a barge.** The water slows there: work along the edge of the current.","**A hollow in the bank**, even a few metres wide.","**The inside of a bend**, where the current eases.","**The edge**, 2 to 5 m from the bank, along a wall or a stone facing."]},
  {t:[["The river","Where to fish"],["It is starting to rise","Edges, back eddies, basin mouths, confluences. The best moment for zander and catfish"],["It is rising fast, or for the second day","The same places, closer to the slack. Catfish stay active beside the strong current"],["It is at its highest","The calmest shelters, and the very edge, sometimes in less than a metre of water"],["It is starting to drop","The edges, then the ways out of the slack areas"]]},
  "Pike and perch move into the slack: basins, coves, back eddies.",
  "**Stay well back from the edge and keep a way out behind you**: the bank is slippery and timber drifts by. On the Meuse and the Sambre, a fish caught in a basin, a backwater or a harbour must be released ([[>loi|rules]]).",
  "These are fishing rules and the author’s observations, not measurements."]],
 ["basse","The water is low or steady: where to go","low water normal relief drop-off hole channel bridge pier shade",[
  "The current is weak: the fish settle on the relief. This is when the colours of the Map help most.",
  {l:["**Low river**: drop-offs, holes, the edge of the channel, bridge piers, shaded areas. In very cold water, inside the holes.","**Normal flow**: behind whatever sticks out, such as a point, an island, a bridge pier or a drop-off."]},
  "Start with the edge at your feet, casting along the bank. No take in 20 to 30 minutes? Change technique before you change place. The Roadbook says [[fiche|with what and how]], spot by spot."]],
 ["accueil","The home page","four blocks normal flow terracotta sources",[
  {img:"accueil",a:"The home page on a phone, with its four blocks"},
  "Each block opens its page. At the bottom: this manual, the regulations and the sources of the data.",
  "The Flows block shows ten days of river. The water fills the last 24 hours; the bed is wide when the flow is strong. “0.5 times the normal flow” means that the Meuse, the Sambre and the Eau d’Heure run, on average, at half their usual flow for this date. The reading is updated every morning around 6:30; the Flows page itself reads live.",
  "The block turns terracotta in one case only: a river is rising very fast."]],
 ["langue","Language and back to home","french english FR EN house",[
  "**FR EN**, at the top right of every page, changes the language. The choice made on the home page follows you into Flows, Roadbook, Filon, Request, Regulations and this manual. The Map and the 3D views each keep their own.",
  "**Science & Pêche**, at the top left, takes you back to the home page."]],
 ["ecran","Put a page on your phone’s screen","icon shortcut add home screen iPhone Android",[
  {l:["**iPhone**: open the page in Safari, tap Share, then “Add to Home Screen”.","**Android**: open the page in Chrome, tap the three dots, then “Add to Home screen”."]}]],
 ["prive","What stays on your phone","data privacy private secret spots",[
  "No account. Your marks, your settings and the language stay in your browser. Nobody sees your spots until you send a link.",
  "To work, the pages ask other services for some data:",
  {l:["the route service (OSRM) receives the points of the drive;","the weather service (Open-Meteo) receives their position, to within a kilometre;","the base maps come from OpenStreetMap and the Service public de Wallonie;","the alerts go through ntfy, on a channel only you know;","a 3D request sends the author the point, the name of the place, your first name and your note."]}]]]},
{id:"carte",t:"Map",s:"A tool for exploring the bed of rivers, canals and lakes.",d:"The Map shows the bed seen from the sky, everywhere it has been surveyed in Wallonia: where it is deep, where it drops, where it comes up. You look for a place, keep your marks, send them to the Roadbook, and open the 3D views from there.",page:"carte",r:[
 ["deplacer","Moving around","zoom drag pinch tap gestures",[
  {l:["**Tap** a river, a canal or a lake: the map goes there. Tap the water again to come closer, then once more to see the bed up close.","**Drag** with one finger to move the map. **Spread two fingers** to come closer, pinch to move away. Tapping twice also comes closer.","On a computer: the wheel to zoom, the four arrow keys to move."]},
  "At the bottom of the full map, “Rivers”, “Canals” and “Lakes” light up a single family. Light blue: rivers. Orange: canals. Green: lakes.",
  "The name under the title is that of the **reach** at the centre of the screen: the part of a waterway between two locks or two weirs."]],
 ["couleurs","Reading the colours","blue red white median bed legend depth scale",[
  {img:"carte-2",a:"The Meuse between Anseremme and Dinant, the bed in colour"},
  "The colours appear as you come closer. They do not give the depth: they compare each place with the **median bed** of the reach, the level that half of the bed rises above.",
  {l:["**White**: level with the median bed.","**Blue**: lower, so more water. Dark blue: a hollow, a hole, the channel.","**Red**: higher, so less water. The edges, the slopes, the shallows.","**A quick change from blue to red**: a drop-off, often the best place to work along."]},
  "The legend, under the title, gives the scale of the place on screen: 1.5 m either side at most, and down to 50 cm when the bed is flat and you are close. It differs from lake to lake.",
  "For the exact depth, use the [[mesurer|3D views]]."]],
 ["limites","What the map does not say","survey date silt stones accuracy",[
  {l:["The survey by the Service public de Wallonie gives one measurement every 50 cm. Anything smaller is drawn for the eye: stones, grain, glints.","The grain does not tell you whether the bed is hard or silty.","The published survey is dated 23 May 2023: a flood may have moved the bed since.","No colour means no survey.","At a lock or a weir the colour changes abruptly: the next reach has its own median bed."]}]],
 ["chercher","Finding a place","town lock weir coordinates Google Maps link",[
  {img:"carte-5",a:"Searching for the word Dinant"},
  "Tap **Search**. Before you type, the page lists the rivers, canals and lakes, with their length and number of reaches. Then type a town, a village, a lock, a weir, a reach or a lake.",
  {l:["Coordinates work too: 50.3637, 4.3331 or 50°21'49\"N 4°19'59\"E.","A full Google Maps link works. A short link (maps.app.goo.gl) does not contain the coordinates: open it, then copy the full address or the coordinates."]}]],
 ["point","GPS point: press and hold","coordinates copy keep position",[
  {img:"carte-3",a:"The card of a point: coordinates, Copy, Keep as a mark, Roadbook"},
  "Press the map for a second. A cross marks the place, and its card opens:",
  {l:["**Copy** puts the coordinates on the clipboard.","**Keep as a mark** asks for a name, then files the point under “My marks”.","**Roadbook** opens the programme with this point already ticked.","**Close** removes the cross."]}]],
 ["reperes","My marks","list rename delete copy paste save",[
  {img:"carte-4",a:"The list of marks, with Go, Copy, Roadbook and Delete"},
  "**My marks**, at the bottom left, shows every point you kept.",
  {l:["Tap a name to change it.","**Go** takes the map there. **Copy** gives its coordinates. **Delete** removes it.","**Copy my marks** gives the list as text, one mark per line. Keep it in your notes: it is your backup.","**Paste marks** brings back a copied list, yours or a friend’s."]},
  "The marks live in this browser only. They disappear if you clear its data. Those of the Map and those of the 3D views are kept apart."]],
 ["versroadbook","Sending your marks to the Roadbook","marked spots transfer programme planning",[
  "The Roadbook, the planning tool, takes your marks as spots for the trip.",
  {l:["**One**: the “Roadbook” button on the card of the point, or next to the mark in the list.","**All**: in “My marks”, tap “All into the Roadbook” (60 at most).","**From a 3D view**: press and hold the place, then “Roadbook”."]},
  "They arrive under “The spots”, with their names. If they fit in the day, they are ticked for you; if not, tick the ones for this trip. Each point follows the flow of the nearest river, less than 400 m away."]],
 ["ouvrir3d","Opening the 3D, or requesting it","button 3D map to come",[
  "When you are close enough to a place that has its 3D view, **3D map** shows at the bottom of the screen. Elsewhere the page says “3D to come”: **Request 3D here** opens the form, with the point already filled in."]]]},
{id:"v3d",t:"3D views",s:"A tool for reading a spot underwater: pits, sections, current.",d:"The 3D views empty the river and show the measured bed, flat then in relief: the pits, the drop-offs, the slope of the banks. You move through them as if swimming. In Namur, they also show the current and the most likely places for predators.",r:[
 ["ou3d","Where they exist","Sambre Blaton Ath Péronnes Mons Namur list reaches",[
  {l:["[[>namur|The confluence of the Sambre and the Meuse]], in Namur: the most complete, with the current, the predators and the automatic analysis.","[[>sambre|Sambre]]: its eighteen reaches, from the border to Namur.","[[>canaux|Blaton–Ath canal]]: its twenty-one reaches, and a [[>blaton|separate view]] at Blaton.","[[>canaux|Nimy–Blaton–Péronnes canal]]: its three reaches.","[[>canaux|Grands Larges]] of Mons and Péronnes."]},
  "The easiest way in is the [[>carte|Map]], at the place you want. Long reaches are cut into parts: in the three dots, **Upstream** and **Downstream** go to the next part."]],
 ["entrer","From the map to the 3D","dive back",[
  "Each view has two screens, **Map** and **3D**, at the top right. The 3D opens above what the map was showing, then goes down. When you come back, the map centres on where you were.",
  "Tap the water on the map, then **Dive here**: the 3D opens at that place, 2.5 m above the bed."]],
 ["boutons","The buttons of the map","pits zones layers section three dots eye legend scale",[
  {img:"v3d-1",a:"The map of the Namur confluence, with its legend and buttons"},
  {l:["**Pits**: the places clearly deeper than the rest.","**Zones**: the places that matter, one word each (Namur confluence).","**Layers**: the current, the fishing rules (in red, where fishing is banned) and your waypoints.","**Section**: the profile of the bed, from bank to bank.","**Three dots**: contour lines every 50 cm, sources and limits, how to use this page, fishing rules, language, and Upstream or Downstream on the long views.","**Crossed-out eye**: hides every word and leaves only the river. The same button brings them back.","**Four corners**, once the map is enlarged: goes back to the full map."]},
  "Contour lines close together: a steep slope. Far apart: a flat bed."]],
 ["fosses","Pits and hollows","hole depth median bed area profile",[
  {img:"v3d-2",a:"The pits of the confluence, numbered, with their depth"},
  "The page finds them by itself in the survey. Three criteria, the same everywhere:",
  {l:["**Deep**: at least 20% deeper than the median bed, and never less than 50 cm.","**Large enough**: 50 m² or more.","**Closed**: you have to climb 50 cm to get out, on every side. If one side is open, the page calls it a hollow and draws it with a dotted line."]},
  "Tap a name, at the bottom or on the map: depth, distance to the bank, area and profile. **Dive here** opens the 3D at the bottom, **GPS** gives the position. Tap the name a second time to go back to all the pits. The page says where the bed is deep, not whether the fish are there."]],
 ["coupe","Section from bank to bank","profile drop-off width",[
  {img:"v3d-3",a:"A section across the Meuse, with its profile and measurements"},
  "Tap **Section**, then the water: a line crosses by the shortest way and the profile appears.",
  {l:["Pull one of the white squares to turn the line. Tap the water elsewhere to cut elsewhere.","Above the profile: the width, the deepest point and the steepest drop-off, with their distance to the bank.","Slide your finger along the profile: the point follows on the map and the depth is shown.","The dotted line is the median bed. In orange, the drop-off: the 4 m where the bed changes most."]},
  "Heights are stretched so that they can be read on a small screen. The factor is written under the profile."]],
 ["mesurer","Depth and GPS point","tap press hold waze google maps apple roadbook coordinates",[
  {img:"v3d-7",a:"The GPS point card, with Waze, Google Maps, Apple Maps and Roadbook"},
  "**Tapping the water** gives the depth and the difference from the median bed, then **Dive here** and **Section here**.",
  "**Pressing and holding**, on the map or in 3D, opens the GPS point card:",
  {l:["**Copy** the coordinates; **Keep as waypoint**, with a name;","**Waze**, **Google Maps** or **Apple Maps** to get there;","**Roadbook** to add it to the trip."]},
  "To see your waypoints again: Layers, then My waypoints. Tap one to rename or delete it."]],
 ["nager","Moving in 3D","joystick arrows look mini-map height invert",[
  {img:"v3d-4",a:"The confluence in 3D, the river being emptied"},
  {l:["**The joystick**, at the bottom left: forwards, backwards, sideways. The further you push it, the faster you go.","**The two buttons on the right**: up and down, from 40 cm above the bed to the aerial view.","**Dragging a finger**: looking around.","**Tapping a place twice**: you go there, 2.5 m above the bed.","**The mini-map**, at the top right: where you are and where you look. Tap it to go elsewhere.","**The two numbers**, at the top left: the true depth below you, then your height above the bed."]},
  "In the three dots: **Overview** and **On the bed**, two ready-made viewpoints, and **Invert X** or **Invert Y** if the view turns the wrong way."]],
 ["eau3d","Emptying the river, lighting the bed","clear tinted empty lamp relief exaggerated",[
  {l:["**Empty**: the river goes down and disappears. It is the best setting for reading the relief. The places where water stays last are the deepest.","**Tinted**: close to reality, 3 to 4 m of visibility. **Clear**: everything shows.","**Pits**: water stays only in the pits, at its true level.","**Lamp**, in the three dots: lights the bed ahead of you."]},
  "The relief is drawn three times deeper than it is, otherwise a one-metre hollow would not show. The figures displayed are the true ones."]],
 ["visite","Tour and automatic analysis","guide film next previous",[
  {img:"v3d-8",a:"The automatic analysis stopped at a place"},
  "**Tour**: the page shows the place by itself, in two to three minutes. The river empties, the pits go by one at a time. Touch the screen to take over. **Resume the tour** starts again from where you left it; **Tour from the start** is in the three dots.",
  "**Automatic analysis** (Namur confluence): the page goes to the most likely places for predators, three at most per flow, and says why in one sentence. **Previous** and **Next** move from one to the other; Low, Normal, Flood and Major flood go straight to that flow. The cross ends the analysis."]],
 ["courant","Layers: the current","streaks lines surface middle bottom back eddy trend",[
  {img:"v3d-6",a:"The Current layer on the map of the confluence"},
  "At the Namur confluence. Tap **Layers**, then **Current**: streaks move the way the water does. The faster they go, the harder it pulls. A purple streak goes upstream: that is a back eddy.",
  {l:["**Height**: Surface, Middle or Bottom, alone or together. Pick the one where your lure swims. Near the bed, the water runs about half as fast as at mid-depth.","**Streaks** or **Streamlines**: the lines show the path of the water, from purple (slow) to yellow (fast).","**Kolks**, with the lines: small black and white bursts, where water rises from the bed in a spin. Mostly in a flood."]},
  "The current is computed from the surveyed bed and the measured flows. Directions, slack areas and fast areas are reliable; the page gives no speed, because none has been measured on site."]],
 ["simulation","Simulation: trying another flow","slider gauge low water flood today fish catfish sewers",[
  "At the end of the Layers or Zones line, tap **Simulation**. The page starts from today’s flow.",
  {l:["**Low, Normal, Flood, Major flood** change the current, the zones and the predators.","**Meuse** and **Sambre**, with the streamlines: two separate sliders, up to 1,000 and 190 m³/s. The gauge tells you whether the day you set is ordinary or rare. **Today** goes back to the reading.","**Dots, Fish or Catfish**: how the predators are shown.","**Sewer and storm basin outlets**, where there are any."]},
  {t:[["Situation","Sambre at Salzinnes","Meuse at Profondeville"],["Low water","6.8 m³/s or less","24.9 m³/s or less"],["Normal","in between","in between"],["Flood","62.1 m³/s or more","405.5 m³/s or more"],["Major flood","131.1 m³/s or more","700 m³/s or more"]]},
  "If the two rivers are not in the same situation, follow that of the Meuse: at the confluence it pushes the harder."]],
 ["zones","Zones and predators","shear slack stagnation red hypothesis rules",[
  {img:"v3d-5",a:"The predators in red and the shear band in pink"},
  "At the Namur confluence. Tap **Zones**, then a word: the place lights up and a sentence explains it.",
  {l:["**Predators**: a red cloud, denser where several fishing rules overlap. Tap it to read the rule.","**Shear layer**: the band where fast water rubs against slow water. Food passes there, the fish wait on the slack side.","**Slack water** and **Back eddies**.","**Stagnation**: water almost at a standstill, at the tip of the point.","**Maximum velocity**: a passage; the fish hold rather on its edges.","**Deflection**: where each river turns to let the other through."]},
  "The predators are a hypothesis, drawn from written rules and observations. No trip has yet been used to check it. The page knows neither the water temperature, nor its colour, nor the season."]],
 ["lire","Reading a river: where the slack is","edge fast island bend basin bridge weir",[
  "One rule holds everywhere: **in the slack, at the edge of the fast**. The fish rest in slow water and watch the food go by.",
  {t:[["Place","The slack","The edge"],["Confluence","At the tip of the point, on the slower river’s side","The band where the two waters rub"],["Island, upstream end","Right in front of the point","Along both flanks"],["Island, downstream end","A V-shaped slack area","Where the two streams of water meet"],["Bend","On the inside","Between the inside and the stream that runs outside"],["Mouth of a basin or harbour","The whole inside","The narrows, where the current rubs the still water"],["Drop-off, edge of the channel","On the shallow, and at the foot of the step","Along the edge of the channel"],["Bridge pier, barge, fallen tree","Just downstream, in shelter","Both sides of that shelter"]]}]],
 ["traque","The hunt","game catfish horror heart difficulty",[
  "A small horror game, at the Namur confluence: red button, at the top of the screen. A 3 m catfish is hiding. Find it by the sound of its heart, then touch its tail.",
  "Three levels: Easy, Medium, Hard. The harder it is, the more precisely you have to aim. Wear headphones."]],
 ["preuve","Measured, computed or assumed","reliability confidence proof",[
  {t:[["What you see","Where it comes from","What it is worth"],["The bed","Sonar survey by the Service public de Wallonie","Measured, on the date of the survey"],["The current","Computed on that bed, with the measured flows","Trend"],["The predators","Fishing rules and observations","Hypothesis"],["The fishing rules","Official fishing map","Official, on the date shown"]]},
  "Each view also has its own, longer guide, with the studies and the limits of each computation: three dots, then How to use this page."]]]},
{id:"debits",t:"Flows",s:"A tool for analysing the state of the rivers: flow, rise, fall.",d:"Flows reads the Meuse, the Sambre and the Eau d’Heure live, compares them with the normal flow for the season, and says in one word whether the water is rising, falling or steady. The weather at 17:00 is underneath.",page:"debits",r:[
 ["indice","The index and the curve","times normal flow ten days m3/s rising falling",[
  {img:"debits",a:"The Flows page: the index, the state, the ten-day curve and the three rivers"},
  {l:["**The index**: the flow right now, divided by the normal flow for this date. 1: normal. 0.5: half. 2: double. It is the average of the three rivers.","**The state**: one word, explained [[etats|just below]].","**To the right of the word**: the change in 24 h, or the river concerned.","**The curve**: ten days. The dotted line is the normal flow, the dot is the latest reading.","**The three rivers**, in cubic metres per second."]}]],
 ["etats","What each word means","steady rising falling starting drop ideal fast",[
  {t:[["Word","What is happening"],["Steady","The flow moves by less than 10% in 24 h"],["Rising, Falling","It moves by more than 10%"],["Starting to rise","The water has just begun to rise clearly"],["Still rising","It has been rising for two days or more"],["Starting to drop","It is coming down: 10% below its peak of the last 24 h"],["Ideal flow","A river reaches or exceeds the flow the author prefers: 440 m³/s on the Meuse, 49 on the Sambre, 6.8 on the Eau d’Heure"],["Rising fast","More than 50% in 12 h: the page changes colour"]]},
  "A rising river is often the right moment: see [[monte|where to go]]. When it is **rising fast**, it can also catch you out: stay well back from the edge and keep a way out behind you."]],
 ["meteo","The weather at 17:00","wind pressure rain sun feels like",[
  "The bottom of the page gives the 17:00 slot, today, or tomorrow once 17:00 has passed, in the Charleroi area: the feels-like temperature, the wind, the pressure and its 24 h trend, the rain or snow from 16:00 to 19:00, sunrise and sunset."]],
 ["sourcesd","Where the figures come from","SPW Chooz Landelies Jamioulx refresh failure",[
  "The Service public de Wallonie publishes the flows of the Meuse at Chooz, the Sambre at Landelies and the Eau d’Heure at Jamioulx. The page reads them when it opens, when you come back to it and every ten minutes. The button to the right of the index reads again at once.",
  "“No reading available” or “No forecast available”: the service is not answering. The page tries again by itself."]]]},
{id:"roadbook",t:"Roadbook",s:"A tool for planning a trip: spots, times, GPS, alerts.",d:"The Roadbook is the planning tool: it prepares the day the night before, alone or with friends. It suggests spots to suit the flows, works out the times and the drives, starts the GPS from one spot to the next and tells you when to leave.",page:"roadbook",r:[
 ["principe","How it works, in a minute","planning plan trip tabs programme settings",[
  {n:["**Plan** tab: the day, the fish, the start.","The river to try first is at the top. Frame the map, then “Find spots here”.","Tick, untick, add your own, then “Make the programme”.","**Programme** tab: the times, the drives, the GPS. Change whatever you like.","“Send the link”: your friends open the same programme, no account needed."]},
  "The whole programme is in the link. Open it again, change it, send it again."]],
 ["jour","The day, the times and the fish","date closed season best bet zander perch pike catfish lures",[
  "The three buttons at the top each open a sheet.",
  {l:["**The day**: the date, the first cast and the end. The sheet recalls the hours allowed that day and warns you of public holidays.","**The fish**: “Best bet” aims, spot by spot, for the one that conditions favour. Or choose zander, perch, pike or catfish. A fish that is closed that day cannot be chosen, and the page says when it opens again.","**The start**: see [[depart|the next topic]]."]},
  "From 1 February to the first Saturday in June, a notice recalls that lures and fish baits are banned. The Roadbook then suggests only catfish, on worms."]],
 ["depart","Start, anglers, coffee, fuel, meal","village position stop petrol",[
  {img:"rb-2",a:"The Start sheet: village, coffee, fuel, meal, number of anglers"},
  {l:["Type your town or your village. The target, next to it, takes the village nearest to where you are.","**Coffee**, **Fuel** and **Meal**: the page picks the stop on your route, with the real detour in minutes and the opening hours when they are known.","**Anglers**: from one to nine, to share the cost of the drive."]},
  "With no start, the programme is still made, without the drive there or the coffee."]],
 ["eau","Choosing the water and the area","river map photo no fishing areas advice",[
  {img:"rb-1",a:"The Plan tab: the rivers in order and the map"},
  "The rivers less than 70 km from the start are ranked by the flows and the fish you chose. Each shows its flow and its state. Tap one: the map goes there. You can also frame the map yourself.",
  "**Photo** shows the aerial view. As you come closer, every known spot appears as a small dot, and the no-fishing areas as dark hatching. Tap a dot to read its card and add it."]],
 ["trouver","Finding the spots","suggest more tick computed",[
  {img:"rb-3",a:"The suggested spots, numbered, to tick"},
  "**Find spots here** suggests the best in the frame, spread out and varied. Each card says what is under the water, the bank, the depth, the distance to the edge, the fish to look for and the driving time. The first ones are ticked for you, according to the length of the trip. **Show more** adds others.",
  "The page chooses among 1,283 spots computed from the survey of the bed. The choice depends on the flow: basins and edges when the water rises, drop-offs and holes when it is low. They have not yet been checked on site."]],
 ["messpots","Adding your own spots","coordinates paste marks map",[
  {l:["From the Map or a 3D view: the “Roadbook” button ([[versroadbook|details]]).","**Add my own spot**: coordinates, a Google Maps link, or several lines “name: latitude, longitude”.","Pressing and holding the map in the Roadbook."]},
  "A spot you untick stays in the list."]],
 ["programme","Reading and changing the programme","stop duration replace remove earlier later",[
  {img:"rb-4",a:"The programme: start, drive, coffee, first spot"},
  "At the top: the departure time, the number of spots, the kilometres and the cost per angler, then the map of the route. Below, one box per stop: the time and the distance on the left, what you do there on the right.",
  {l:["**Minus** and **plus** change the duration, a quarter of an hour at a time. The rest of the day follows.","“Access, rules, change”: **Another spot**, **No access**, **Earlier**, **Later**, **Remove**.","For a stop: **Another one**, or five minutes more or less.","**Suggest one more spot**, under the last stop.","**To pack**: the list of gear, according to the fish, the weather and the state of the water."]}]],
 ["fiche","What to do here","lure technique where with how or else",[
  {img:"rb-5",a:"The What to do here sheet, for zander"},
  "Under each spot, a sheet in four lines: **where** to cast, **with** what, **how**, and **or else**. It changes with the fish, the flow and the season."]],
 ["gps","The GPS","waze google maps apple navigation",[
  "The **GPS** button of each stop opens navigation to the access of the spot, not to the middle of the water. The first time, choose Waze, Google Maps or Apple Maps; you can change it in Settings. The button at the bottom of the screen starts the next stop."]],
 ["envoyer","Sending the programme","share link text calendar note team",[
  {img:"rb-6",a:"Share: note for the team, link, text, calendar, alerts"},
  {l:["**Send the link**: your friends open the whole programme. If they change it, they get their own version; yours does not move.","**Copy the text**: the stops and the times, to paste into a chat.","**Add to calendar**: one line per stop, with an alarm before each departure.","**Note for the team**: the meeting point, who brings what. It travels with the link."]}]],
 ["alertes","Departure alerts","ntfy ring phone notification warn",[
  "The phone rings before each change of spot, even with the page closed.",
  {n:["Install the free **ntfy** app (App Store or Google Play).","In the Roadbook, copy the name of the channel, under “Departure alerts”.","In ntfy, add a subscription and paste that name.","In the Roadbook, tap **Test**. If the phone gets the message, tap **Schedule the alerts**."]},
  "Your friends get the same alerts if they subscribe to the same channel. If you change the programme, the alerts follow. ntfy takes them three days ahead at most."]],
 ["jourmeme","On the day","countdown leave quarter of an hour",[
  "At the top of the programme, a box says where you stand: the time before you leave, then before the next change of spot.",
  {l:["**15 more min**: they are biting, we stay.","**Move now**: we leave earlier. The rest adjusts, and the end time holds."]}]],
 ["avis","The warnings","flow changed legal time rising",[
  {l:["**Rising fast**: [[monte|the right moment]], but stay well back from the edge and keep a way out behind you.","**The flow has changed** since you planned: the page offers to review the spots.","**The end is past the legal time**, or past the end you chose: **Even out the times** shares out the time.","**Too many stops**: remove a spot, or finish later."]}]],
 ["reglages","Settings","consumption fuel margin reminder channel remember",[
  {img:"rb-7",a:"The Settings tab of the Roadbook"},
  {l:["The GPS app, the reminder before each departure, the margin for packing and loading.","The length of the coffee and the meal, the car’s fuel use, the price of fuel.","The ntfy channel.","**Remember my start and channel**: on this phone only, if you turn it on."]}]],
 ["limitesrb","What it does not know","traffic roadworks access check",[
  {l:["Traffic and roadworks: drive times are those of a clear road.","The state of tracks, gates and car parks. “No access” replaces a spot in two taps.","An exceptional ban on fishing: see the [[>loi|regulations]].","The weather, more than about two weeks ahead."]}]]]},
{id:"filon",t:"Filon",s:"A weekly for choosing the day, the place and the lure.",d:"Filon follows the week ahead, day by day. Each issue explains a type of place and a lure, and compares four common beliefs with scientific studies. One report a month digs into a single subject.",page:"filon",r:[
 ["parution","When it comes out","sunday issue",[
  "A new issue every Sunday evening, at the same address. On the first Sunday of the month it opens a new report."]],
 ["semaine","Week","days expected flow sand error",[
  {img:"filon-2",a:"The week: eight days, with the Sambre and the Meuse drawn on the right"},
  "Eight days, with the weather, the state of the water and the expected flow. On the right, the two rivers: the wider the bed, the stronger the flow. The water is the measured, then the expected flow; the sand shows how far it may go with the usual error. The day written in sand colour is the one when a river should start to rise.",
  "Tap a day: it opens in the Roadbook."]],
 ["conseils","Place, Hour, Lure","advice water sleeps rises",[
  "**Place**: a type of spot, how to recognise it and fish it. **Hour**: when to fish this week, with the hours allowed day by day. **Lure**: one lure, its sizes and weights.",
  "Each piece of advice has two versions: “While the water sleeps” and “As soon as it rises”."]],
 ["vraifaux","True or false","quiz beliefs studies score",[
  "Four common beliefs. Answer, then read what a scientific study says about them, with its link. The score shows at the end."]],
 ["dossier","Report and sharing","monthly read share",[
  "The **report** of the month digs into a single subject. “Read the report” unfolds it. **Share this issue** sends the link."]]]},
{id:"demande",t:"Request",s:"A form for requesting the 3D of a new place.",d:"Request is for getting the map of the bed and the 3D of a place that does not have them yet. A GPS point is enough. The waiting list says how far each request has got.",page:"demande",r:[
 ["demander","Requesting a 3D view","form gps point first name note",[
  {img:"demande",a:"The request form"},
  "The easiest way: on the [[ouvrir3d|Map]], move close to the place, then “Request 3D here”. The point is already filled in. Add your first name, a note if you like, then send.",
  "It works on the navigable waterways and on five lakes: Eau d’Heure, Gileppe, Eupen, Nisramont and Ry de Rome. The page warns you if the point is too far from the water, or if latitude and longitude are swapped."]],
 ["file","Following your request","waiting progress ready",[
  "The waiting list is under the form. Your request goes through these states: sent, awaiting approval; waiting; in progress; ready, with its link. “No survey”: nobody has measured the bed at that place."]]]},
{id:"aide",t:"If something goes wrong",s:"What may get stuck, and the words to know.",r:[
 ["blanc","A page stays blank or never stops loading","bug slow reload",[
  "Reload it. If nothing changes, open the link in Safari or Chrome rather than in the app where you received it. The first opening needs a good connection: the Map and the 3D views load large pictures."]],
 ["perdus","My marks have disappeared","deleted private browsing",[
  "They belong to one browser, on one device. You will not see them in private browsing, in another browser or on another phone. If they were cleared with the browser’s data, only a copy brings them back: “Copy my marks”, in the Map, can be kept in your notes."]],
 ["lente","The 3D is slow or stops","slow battery computer",[
  "Close the other tabs, then open the view again. An old phone, or one saving power, may struggle. On a computer, the 3D needs a recent browser."]],
 ["muette","The alert did not ring","ntfy notification silent",[
  {l:["The channel name must be the same, to the letter, in the Roadbook and in ntfy.","Notifications from ntfy must be allowed in the phone’s settings.","A Focus mode or Do Not Disturb can silence them.","More than three days ahead, ntfy refuses: schedule them later."]},
  "Another way, with no app: “Add to calendar” sets the same alarms."]],
 ["position","“My position” does not answer","gps refused",[
  "The browser must be allowed to read the position. If it was refused once, allow it again in the browser’s settings, or simply type your village."]],
 ["mots","The words of the manual","glossary definition reach low water median basin backwater",[
  {l:["**Reach**: the part of a waterway between two locks or two weirs.","**Drop-off**: a place where the bed falls away sharply.","**Basin** (darse): a dock dug beside the river, for boats.","**Flow**: the water that passes every second, in cubic metres (m³/s).","**Normal flow**: the usual flow for this date, from readings since 2021.","**Low water**: the lowest flows.","**Median bed**: the level that half of the bed rises above.","**Pit, hole**: a place clearly deeper than what surrounds it.","**Main channel**: the course of the river, without basins, backwaters and side arms.","**Backwater** (noue): a calm arm connected to the river.","**Survey**: the measurement of the bed, one point every 50 cm."]}]]]},
{id:"loi",t:"Regulations",s:"A tool for checking what is allowed, day by day.",page:"legislation"}
]};
