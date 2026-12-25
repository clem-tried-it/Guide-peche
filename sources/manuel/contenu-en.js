/* Manuel d'utilisation, anglais. Même plan et mêmes repères que contenu-fr.js : les deux se modifient ensemble. « Lire l'eau » se dit « reading the water ». */
const EN={loc:"en-GB",titre:"User manual",sous:"Every function, page by page.",cherche:"Search the manual",ex:"hole, mark, alert…",rien:"Nothing under that word. Try something shorter: hole, mark, flow, alert.",trouve:n=>n+(n>1?" topics":" topic"),effacer:"Clear the search",agrandir:"Enlarge",fermer:"Close",veux:"I want to",ouvrir:"Open the page",
veuxL:[["ecran","open Science & Pêche like an app"],["pas","plan a trip from A to Z"],["lire","learn to read the water"],["monte","know where to go when the water rises"],["fosses","find the holes and the drop-offs"],["distance","know whether I can cast that far"],["indice","know whether the river is rising"],["versroadbook","send my marks to the Roadbook"],["alertes","be told when to leave"],["envoyer","send the programme to my friends"],["demander","request the 3D of a place"]],
signe:["Idea, design and project direction: Clément Filipp.","Code written with Claude (Anthropic)."],
pied:"This manual is up to date on 25 December 2026. It follows every change to the pages.",
parties:[
{id:"debut",t:"Getting started",s:"What the pages are for, and in which order.",d:"Science & Pêche brings together what you need to plan a trip for predators in Wallonia, and to learn to read the water. This part tells you where to start.",r:[
 ["but","What Science & Pêche is for","purpose idea author tool",[
  "Science & Pêche is offered to you by Clément. From the bank you see neither the bed nor what the current does below. These pages show you both before you leave, and help you to [[lire|read the water]], that is, to work out where the fish are holding.",
  {l:["**The Map** is a tool for exploring the bed of Wallonia’s rivers, canals and lakes.","**The 3D views** are a tool for reading a spot underwater, before you go there.","**Flows** is a tool for analysing the state of the rivers, and knowing whether they are rising.","**The Roadbook** is a tool for planning a trip, with GPS and alerts.","**Filon** is a weekly for choosing the day, the place and the lure.","**Regulations** is a tool for checking what is allowed, day by day."]},
  "The bed is measured, the current is computed, and where the fish are remains a hypothesis. These pages help you choose where to cast. They do not promise a catch."]],
 ["ecran","Adding Science & Pêche to your phone’s screen, like an app","install app application icon shortcut home screen iPhone iPad Android Samsung Safari Chrome Messenger share",[
  "**This is the first thing to do, and it takes a minute.** An icon joins your other apps, and you open Science & Pêche with a single tap, even at the water’s edge. You will never have to look for the link in an old conversation again.",
  {img:"ecran",a:"The three steps on an iPhone. The drawing is simplified: the look varies a little from phone to phone."},
  "You have nothing to pay, no account to create and no update to install. The icon opens the page online: you always have the latest version, but you do need a connection.",
  {h:"On an iPhone or an iPad"},
  {n:["Open the [[>accueil|Science & Pêche home page]] in **Safari**. It is the browser whose icon is a compass.","Tap the **Share** button {{partager}}. If it does not show, first tap Safari’s three dots {{points}}, then “Share”.","A list opens. Scroll down, then tap **“Add to Home Screen”** {{plus}}.","If the line “Open as Web App” appears, leave it switched on. Check that the name is “Science & Pêche”, then tap **“Add”**."]},
  "That is it. The icon is on your screen, with your other apps.",
  {h:"On an Android phone"},
  {n:["Open the [[>accueil|Science & Pêche home page]] in **Chrome**.","Tap Chrome’s three dots {{points3}}, at the top right.","Tap **“Add to Home screen”**.","Confirm with “Install” or “Add”, whichever Chrome offers you."]},
  "If the icon does not appear on your screen, look for it in the list of your apps. Hold your finger on it, then drag it wherever you like.",
  {h:"If you are stuck"},
  {l:["**You cannot find “Add to Home Screen”.** You are probably not in Safari. When a friend sends you the link in Messenger, for instance, the page may open inside Messenger. In that case copy the link, open Safari, and paste it at the top or bottom of the screen, where addresses are typed.","**You are in Safari, but the line is missing.** Scroll to the very bottom of the list, tap “Edit Actions”, then add “Add to Home Screen”.","**You have already kept some marks.** Copy them first with [[reperes|“Copy my marks”]], because the icon may open with an empty list. You can paste them afterwards.","**You want to remove the icon.** Hold your finger on it, then tap “Delete”. Copy your marks beforehand here too, because they may go with it."]},
  "One icon is enough, since the home page leads to all the others. If you often open the Roadbook or Flows, you can give them an icon in the same way."]],
 ["pas","A trip, step by step","plan evening order steps",[
  {n:["**Look at the state of the river.** The [[>debits|Flows]] page says whether it is rising, falling or steady. **If the water is rising, go**: it is often the best moment, above all for zander and catfish.","**Read the water on the Map.** Open the [[>carte|Map]], tap the river, move closer, and look for the interesting places. [[monte|When the water rises]], they are where the slack touches the current. [[basse|When the water is low]], they are the holes, in dark blue, and the drop-offs, where blue turns to red.","**Check that you can cast that far.** The [[distance|Measure]] tool gives you the distance from the bank.","**Look at the place in 3D.** If the “3D map” button shows, tap it, then tap Pits and Section. Then switch to 3D and empty the river.","**Keep the places you like.** Hold your finger on the place, then tap “Keep as a mark” or “Roadbook”.","**Make the programme.** In the [[>roadbook|Roadbook]], the planning tool, choose the day, the fish and the start. Tick your spots, add those the page suggests, then tap “Make the programme”.","**Share it.** Tap “Send the link” for your friends, then “Schedule the alerts”.","**On the day, let it guide you.** The Roadbook counts down the time left and opens the GPS to the next spot.","**Back home, note your trip.** Write down the date, the flow, the place and the catch. That is how you will know whether you had read the water well."]}]],
 ["lire","Reading the water","spot slack edge fast current island bend basin bridge weir confluence learn",[
  "Reading the water means watching the surface, the bed and the current to work out where the fish are holding. It is difficult, and it takes a lifetime to learn. It is also what catches the most fish, and all these pages are there to help you do it.",
  "One rule holds everywhere: **the fish hold in the slack, at the edge of the fast**. They rest in slow water and watch the food go by.",
  {t:[["The place","Where the slack is","Where the edge is"],["A confluence","At the tip of the point, on the slower river’s side","Along the band where the two waters rub"],["An island, upstream end","Right in front of the point","Along both flanks"],["An island, downstream end","In a V-shaped slack area","Where the two streams of water meet"],["A bend","On the inside","Between the inside and the stream that runs outside"],["The mouth of a basin or a harbour","In the whole inside","At the narrows, where the current rubs the still water"],["A drop-off, the edge of the channel","On the shallow, and at the foot of the step","Along the edge of the channel"],["A bridge pier, a barge, a fallen tree","Just downstream, in shelter","On both sides of that shelter"]]},
  "Each page gives you part of the answer. The Map shows the relief, the 3D views show the pits and the current, and Flows tells you whether the water is rising. Look at them before the trip, then compare with what you see on site: that is how you train your eye."]],
 ["monte","The water is rising: where to go","flood rise fast river map basin backwater harbour back eddy edge confluence island zander catfish upstream downstream",[
  "Do not avoid a rising river. The main current becomes too hard to hold in: small fish leave it for the edge and the slack areas, and predators follow them. So the fish gather in a few places. This is when knowing how to read the water pays most, and the Map helps you find those places.",
  {h:"What to look for on the Map"},
  {l:["**Look for the mouth of a basin, a harbour or a backwater.** Fish the narrows first, where the current rubs the still water, then the inside.","**Look for a confluence.** Fish the band where the two waters rub, on the slower river’s side.","**Look downstream of a point, an island, a bridge pier or a barge.** The water slows there: work along the edge of the current.","**Look for a hollow in the bank.** A few metres are enough.","**Look for the inside of a bend.** The current eases there.","**Follow the edge.** Fish between 2 and 5 m from the bank, along a wall or a stone facing."]},
  {t:[["The river","Where to fish"],["It is starting to rise","Fish the edges, the back eddies, the basin mouths and the confluences. It is the best moment for zander and catfish."],["It is rising fast, or for the second day","Fish the same places, closer to the slack. Catfish stay active beside the strong current."],["It is at its highest","Fish the calmest shelters and the very edge, sometimes in less than a metre of water."],["It is starting to drop","Fish the edges, then the ways out of the slack areas."]]},
  "**Try both ways.** Cast upstream, then downstream. Upstream, the lure comes back with the current, and you have to retrieve faster. Downstream, it swims against the current and stays longer over the spot.",
  "Pike and perch move into the slack. Look for them in basins, coves and back eddies.",
  "**Stay well back from the edge and keep a way out behind you**: the bank is slippery, and timber drifts by. On the Meuse and the Sambre, you must release a fish caught in a basin, a backwater or a harbour ([[>loi|see the rules]]).",
  "These are fishing rules and the author’s observations, not measurements."]],
 ["basse","The water is low or steady: where to go","low water normal relief drop-off hole channel bridge pier shade",[
  "The current is weak, and the fish settle on the relief. This is when the colours of the Map help you most to read the water.",
  {l:["**The river is low.** Look for drop-offs, holes, the edge of the channel, bridge piers and shaded areas. When the water is very cold, fish inside the holes.","**The flow is normal.** Look behind whatever sticks out, such as a point, an island, a bridge pier or a drop-off."]},
  "Start with the edge at your feet, casting along the bank. If nothing bites in 20 to 30 minutes, change technique before you change place. The Roadbook tells you [[fiche|with what and how]] to fish each spot."]],
 ["accueil","The home page","four blocks normal flow red",[
  {img:"accueil",a:"The home page on a phone, with its four blocks"},
  "The home page carries four blocks: Map, Flows, Roadbook and Filon. Each block opens its page. The “User manual” link, under the title, opens this manual, and the [[menu|three dots]], at the top right, open the rest.",
  "The Flows block shows ten days of river. The river drawn there rises and falls like the flow, and the blue water fills the last 24 hours. When you read “0.5 times normal flow”, the Meuse, the Sambre and the Eau d’Heure run, on average, at half their usual flow for this date.",
  "This reading is updated every morning around 6:30. The Flows page itself reads the rivers live.",
  "The block turns red in one case only: when a river is rising very fast."]],
 ["menu","The three dots, at the top right","menu language french english FR EN help manual regulations back home",[
  {img:"menu",a:"The three-dot menu, open on the home page"},
  "Every page carries three dots at the top right. They open the same menu everywhere:",
  {l:["**FR and EN** change the language.","**Help** explains the page you are on.","**User manual** opens this manual, which explains every page.","**Regulations** tells you what is allowed today."]},
  "The language you choose on the home page follows you into Flows, Roadbook, Filon, Request, Regulations and this manual. The Map and the 3D views each remember their own.",
  "**Science & Pêche**, at the top left, takes you back to the home page. In a 3D view, the back button, at the top left, first takes you back to the entrance of the view."]],
 ["prive","What stays on your phone","data privacy private secret spots account",[
  "You do not need an account. Your marks, your settings and your language stay in your browser, and nobody sees your spots until you send a link.",
  "To do their work, the pages pass some data to other services:",
  {l:["The route service (OSRM) receives the points of the drive.","The weather service (Open-Meteo) receives their position, to within a kilometre.","The base maps come from OpenStreetMap and the Service public de Wallonie.","The alerts go through ntfy, on a channel only you know.","A 3D request sends the author the point, the name of the place, your first name and your note."]}]],
 ["sources","Where the data come from","SPW Copernicus OpenStreetMap licence CC BY credits photo relief",[
  {l:["**The bed** comes from the Service public de Wallonie (SPW): “Bathymétrie – Altitude du fond de l’eau des voies navigables wallonnes”, edition of 23 May 2023.","**The aerial photos** are the SPW orthophotos, taken in spring 2026. Place names come from the PICC, and the locks, weirs and lakes from “Voies navigables”.","**The flows** are the hourly readings of the SPW: Chooz, Landelies and Jamioulx for the home page and Flows, and five more stations for the Roadbook.","**The no-fishing areas** come from the official fishing map of the SPW.","**The water level of the 3D views** comes from the airborne laser survey of the SPW (2021–2022).","**The boundaries of the Region and the municipalities** come from the Administration générale de la documentation patrimoniale (AGDP). Sixteen municipalities are placed from Statbel’s sectors.","**The relief of the pictures** comes from Copernicus. The map of Wallonia, on the home page, is drawn from EU-DEM (European Union): heights are multiplied by 13 there. The other blocks of the home page and the Flows page are drawn from DEM GLO-30 (© DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018, provided by the European Union and ESA): heights are exaggerated there too. Rivers are widened everywhere, and those of the Flows page are traced from OpenStreetMap.","**The weather** comes from Open-Meteo. Shops, opening hours and access points come from OpenStreetMap, and OSRM (FOSSGIS) computes the drives."]},
  "The data of the SPW and the AGDP are published under the CC BY 4.0 licence. The author made the colours, the computations and the layout."]],
 ["manuel","Using this manual","search topic screenshot help",[
  "Each part describes a page, and each topic describes a function. Tap a title to open it, and tap it again to close it.",
  {l:["**The search**, at the very top, finds a topic from a word, such as “hole”, “mark” or “alert”.","**“I want to”** leads straight to the most common questions.","**The screenshots** get larger when you tap them.","**The underlined words** open the topic or the page they are about."]},
  "The Help of each page takes up the part of the manual that concerns it, so you read the same text in both places. The date of the last update is written at the very bottom."]]]},
{id:"carte",t:"Map",s:"A tool for exploring the bed of rivers, canals and lakes.",d:"The Map shows the bed seen from the sky, everywhere it has been surveyed in Wallonia: it tells you where it is deep, where it drops and where it comes up. You look for a place there, measure a distance, keep your marks and send them to the Roadbook.",page:"carte",r:[
 ["deplacer","Moving around","zoom drag pinch tap gestures family rivers canals lakes",[
  {l:["**Tap** a river, a canal or a lake, and the map goes there. Tap the water again to come closer, then once more to see the bed up close.","**Drag** with one finger to move the map. **Spread two fingers** to come closer, and pinch them to move away. Two quick taps also bring you closer.","**On a computer**, the wheel moves you closer and further, and the four arrow keys move the map."]},
  "As long as you can see the whole of Wallonia, three words show at the bottom: “Rivers”, “Canals” and “Lakes”. Tap one to light up that family alone. Rivers are in light blue, canals in orange-yellow and lakes in green.",
  "The name written under the title is that of the **reach** at the centre of the screen, that is, of the part of a waterway between two locks or two weirs."]],
 ["couleurs","Reading the colours","blue red white median bed legend depth scale",[
  {img:"carte-2",a:"The Meuse between Anseremme and Dinant, with the bed in colour"},
  "The colours appear as you come closer. They do not give the depth: they compare each place with the **median bed** of the reach, that is, the level that half of the bed rises above.",
  {l:["**White** marks the level of the median bed.","**Blue** marks what is lower, so more water. A dark blue shows a hollow, a hole or the channel.","**Red** marks what is higher, so less water. These are the edges, the slopes and the shallows.","**A quick change from blue to red** marks a drop-off. It is often the best place to work along."]},
  "The legend, under the title, gives the scale of the place you are looking at. It goes up to 1.5 m either side, and tightens down to 50 cm when the bed is flat and you are very close. It differs from lake to lake.",
  "Knowing how to read these colours is already a start in [[lire|reading the water]]. For the exact depth, open the [[mesurer|3D views]]."]],
 ["limites","What the map does not say","survey date silt stones accuracy",[
  {l:["The Service public de Wallonie measured the bed every 50 cm. Anything smaller is drawn for the eye: the stones, grain and glints of the map do not exist in the water.","The grain does not tell you whether the bed is hard or silty.","The published survey is dated 23 May 2023. A flood may have moved the bed since.","A place with no colour has not been surveyed.","The colour may change abruptly at a lock or a weir, because the next reach has its own median bed.","The water’s edge is smoothed, by less than a metre, and gaps in the survey smaller than 2 m² are filled."]}]],
 ["chercher","Finding a place","town lock weir coordinates Google Maps link",[
  {img:"carte-5",a:"Searching for the word Dinant"},
  "Tap **Search**, at the bottom of the Map. The page first shows the list of rivers, canals and lakes, with their size. Then type a town, a village, a lock, a weir, a reach or a lake.",
  "You can also paste a position:",
  {l:["You can write coordinates: 50.3637, 4.3331 or 50°21'49\"N 4°19'59\"E.","The page recognises a full Google Maps link. A short link (maps.app.goo.gl) does not contain the coordinates: open it first, then copy the full address or the coordinates."]}]],
 ["distance","Measuring a distance","metre length cast range bank line ruler",[
  {img:"mesurer",a:"A line drawn from the bank to a bridge pier, in Dinant, with its length"},
  "**Measure** tells you whether you can reach a place from the bank. The button is at the bottom of the Map, and also at the bottom of every 3D view, on the map and in relief.",
  {n:["Tap **Measure**.","Put your finger on the bank, where you will be standing, then drag to the place you are aiming at. A straight line is drawn, and its length in metres shows above your finger.","Lift your finger: the line stays in place. Then drag either of its two ends to aim precisely.","Compare this length with your casting distance."]},
  "Up close, a small tick crosses the line every 10 m. While you measure, one finger draws and two fingers move the map. You can also tap the start, then the end, without dragging.",
  "**Clear** removes the line. **Close** puts the tool away; in a 3D view, tap Measure a second time. The 3D view also gives you the depth at the far end.",
  {h:"Measuring in 3D"},
  "Tap the start, then the place you are aiming at: the line lies on the bed and follows its relief. Drag either end to adjust it. A finger dragged anywhere else still turns the view, and the stick moves you.",
  "The length is the flat distance, the same as on the map. When both ends are in the water, the page also tells you how much lower or higher the far end is than the start."]],
 ["point","GPS point: press and hold","coordinates copy keep position",[
  {img:"carte-3",a:"The card of a point: coordinates, Copy, Keep as a mark, Roadbook"},
  "Hold your finger on the map for a second. A cross marks the place, and its card opens:",
  {l:["**Copy** puts the coordinates in memory, ready to paste elsewhere.","**Keep as a mark** asks you for a name, then files the point under “My marks”.","**Roadbook** opens the programme with this point already ticked.","**Close** removes the cross."]}]],
 ["reperes","My marks","list rename delete copy paste save",[
  {img:"carte-4",a:"The list of marks, with Go, Copy, Roadbook and Delete"},
  "Tap **My marks**, at the bottom left, to see every point you have kept.",
  {l:["Tap a name to change it.","**Go** takes the map back to the mark, **Copy** gives its coordinates and **Delete** removes it.","**Copy my marks** gives the whole list as text, with one mark per line. Keep it in your notes: it is your backup.","**Paste marks** brings back a copied list, yours or a friend’s."]},
  "Your marks stay in this browser, on this device. They disappear if you clear its data. The Map and the 3D views each have their own list."]],
 ["versroadbook","Sending your marks to the Roadbook","marked spots transfer programme planning",[
  "The Roadbook, the planning tool, takes your marks as spots for the trip.",
  {l:["**For a single mark**, tap “Roadbook” on the card of the point, or next to the mark in the list.","**For all your marks**, open “My marks”, then tap “All into the Roadbook”. You can send 60 at a time.","**From a 3D view**, hold your finger on the place, then tap “Roadbook”."]},
  "Your marks arrive under “The spots”, with their names. If they fit in the day, the page ticks them for you; if not, tick the ones for this trip. Each point follows the flow of the nearest river, if it is less than 400 m away."]],
 ["ouvrir3d","Opening the 3D, or requesting it","button 3D map to come",[
  "When you are close enough to a place that has its 3D view, the **3D map** button shows at the bottom of the screen. Tap it.",
  "Elsewhere, the page says “3D to come”. In that case tap **Request 3D here**: the [[demander|form]] opens, and the point is already filled in."]]]},
{id:"v3d",t:"3D views",s:"A tool for reading a spot underwater: pits, sections, current.",d:"The 3D views empty the river and show the measured bed, flat then in relief: the pits, the drop-offs, the slope of the banks. You move through them as if swimming. They are a good school for reading the water, since you see what it hides. In Namur, they also show the current and the most likely places for predators.",r:[
 ["ou3d","Where they exist","Sambre Blaton Ath Péronnes Mons Namur list reaches upstream downstream",[
  {l:["[[>namur|The confluence of the Sambre and the Meuse]], in Namur. It is the most complete view: it also shows the current and the predators, and it offers an automatic analysis.","[[>sambre|Sambre]]. The page covers its eighteen reaches, from the border to Namur.","[[>canaux|Blaton–Ath canal]]. The page covers its twenty-one reaches, and a [[>blaton|separate view]] shows Blaton in detail.","[[>canaux|Nimy–Blaton–Péronnes canal]]. The page covers its three reaches.","[[>canaux|Grands Larges]]. The page covers the one in Mons and the one in Péronnes."]},
  "The easiest way in is through the [[>carte|Map]], at the place you want. Long reaches are cut into parts: tap the three dots, at the top right, then **Upstream** or **Downstream** to go to the next part."]],
 ["entrer","From the map to the 3D","dive back",[
  "Each view has two screens, **Map** and **3D**, which you choose at the top right. The 3D opens above what the map was showing, then goes down. When you come back, the map centres on where you were.",
  "You can also tap the water on the map, then **Dive here**: the 3D opens at that place, 2.5 m above the bed."]],
 ["boutons","The buttons of the map","pits zones layers section measure contour lines eye scale",[
  {img:"v3d-1",a:"The map of the Namur confluence, with its legend and buttons"},
  {l:["**Pits** shows the places clearly deeper than the rest.","**Zones** shows the places that matter, with one word for each. This button only exists at the Namur confluence.","**Layers** adds the fishing rules, your waypoints and the contour lines, as well as the current in Namur. The fishing rules colour in red the places where fishing is banned.","**Section** draws the profile of the bed from bank to bank.","**Measure** gives the [[distance|distance]] between two points.","**The crossed-out eye** hides every word and leaves only the river. The same button brings them back.","**The four corners** show once the map is enlarged, and take you back to the full map."]},
  "A contour line separates each 50 cm of depth. When the lines are close together, the slope is steep. When they are far apart, the bed is flat."]],
 ["niveaux","Zones or Layers: where to start","beginner expert easy difficult interpret choose",[
  "If you are a beginner, start with the **Zones**. Each zone has a simple name, lights up with a tap and explains itself in one sentence: you see at once where to look.",
  "The **Layers** are for more experienced anglers. They show the raw material, such as the direction and strength of the current at each height in the water, and it is up to you to interpret it.",
  "The zones are the result of that reading: the page works them out from the current and the relief of the bed. Compare the two, and little by little you will learn to [[lire|read the water]] yourself.",
  "Both buttons work in the same way on the map and in 3D."]],
 ["fosses","Pits and hollows","hole depth median bed area profile",[
  {img:"v3d-2",a:"The pits of the confluence, numbered, with their depth"},
  "The page finds the pits by itself in the survey. It applies the same three criteria everywhere:",
  {l:["**The pit is deep.** It goes at least 20% deeper than the median bed, and never by less than 50 cm.","**It is large enough.** It covers 50 m² or more.","**It is closed.** You have to climb 50 cm to get out, on every side. If one side is open, the page calls it a hollow and draws it with a dotted line."]},
  "Tap a name, at the bottom or on the map, to read the depth, the distance to the bank, the area and the profile. **Dive here** opens the 3D at the bottom, and **GPS** gives the position. Tap the name a second time to go back to all the pits.",
  "The page says where the bed is deep. It does not say whether the fish are there: it is up to you to [[lire|read the water]]."]],
 ["coupe","Section from bank to bank","profile drop-off width",[
  {img:"v3d-3",a:"A section across the Meuse, with its profile and measurements"},
  "Tap **Section**, then the water. A line crosses the river by the shortest way, and the profile of the bed appears.",
  {l:["Pull one of the white squares to turn the line. Tap the water elsewhere to cut elsewhere.","Above the profile, read the width, the deepest point and the steepest drop-off, with their distance to the bank.","Slide your finger along the profile: the point follows on the map, and the depth is shown.","The dotted line marks the median bed. The orange line marks the drop-off, that is, the 4 m where the bed changes most."]},
  "Heights are stretched so that they can be read on a small screen. The factor is written under the profile."]],
 ["mesurer","Depth and GPS point","tap press hold waze google maps apple roadbook coordinates",[
  {img:"v3d-7",a:"The GPS point card, with Waze, Google Maps, Apple Maps and Roadbook"},
  "**Tap the water** to read the depth and the difference from the median bed. Two buttons follow: **Dive here** and **Section here**.",
  "**Hold your finger on the water**, on the map or in 3D, to open the GPS point card:",
  {l:["**Copy** puts the coordinates in memory.","**Keep as waypoint** files the point under the name you choose.","**Waze**, **Google Maps** or **Apple Maps** take you there.","**Roadbook** adds the point to the trip."]},
  "To see your waypoints again, tap Layers, then My waypoints. Tap one to rename or delete it."]],
 ["nager","Moving in 3D","joystick arrows look mini-map height invert settings",[
  {img:"v3d-4",a:"The confluence in 3D, with the river being emptied"},
  {l:["**The joystick**, at the bottom left, moves you forwards, backwards and sideways. The further you push it, the faster you go.","**The two buttons on the right** take you up and down, from 40 cm above the bed to the aerial view.","**Dragging a finger** turns your gaze.","**Two quick taps** on a place take you there, 2.5 m above the bed.","**The mini-map**, at the top right, shows where you are and where you are looking. Tap it to go elsewhere.","**The two numbers**, at the top left, give the true depth below you, then your height above the bed."]},
  "The **Measure** button, at the bottom, gives the [[distance|distance]] between two points of the relief.",
  "The **Settings** button, at the bottom, holds two ready-made viewpoints, **Overview** and **On the bed**. It also holds the **Lamp**, as well as **Invert X** and **Invert Y** if the view turns the wrong way."]],
 ["eau3d","Emptying the river, lighting the bed","clear tinted empty lamp relief exaggerated",[
  {l:["**Empty** lowers the river until it disappears. It is the best setting for reading the relief: the places where water stays last are the deepest.","**Tinted** is close to reality, with 3 to 4 m of visibility. **Clear** lets you see everything.","**Pits** keeps water only in the pits, at its true level.","**The lamp** lights the bed ahead of you. You will find it in Settings."]},
  "The relief is drawn three times deeper than it is, otherwise a one-metre hollow would not show. The figures displayed are the true ones."]],
 ["visite","Tour and automatic analysis","guide film next previous",[
  {img:"v3d-8",a:"The automatic analysis stopped at a place"},
  "**The tour** shows the place by itself, in two to three minutes. The river empties, and the pits go by one at a time. Touch the screen to take over. **Resume the tour** starts again from where you left it, and **Tour from the start** is in Settings.",
  "**The automatic analysis** exists at the Namur confluence. There the page reads the water in front of you: it goes to the most likely places for predators, three at most per flow, and says why in one sentence. **Previous** and **Next** move from one to the other. Low, Normal, Flood and Major flood go straight to that flow. The cross ends the analysis."]],
 ["zones","Zones and predators","shear slack stagnation red pink green purple hypothesis rules",[
  {img:"v3d-5",a:"The predators in red, at the point and along the shear layer, with the slack side in yellow"},
  "The zones exist at the Namur confluence. Tap **Zones**, then a word: the place lights up, and a sentence explains it.",
  {l:["**Predators** draws a red cloud, denser where several fishing rules overlap. Tap it to read the rule.","**Shear layer** shows in pink the band where fast water rubs against slow water. Food passes there, and the fish wait on the slack side, marked with yellow dots.","**Slack water** colours in green the places where the fish rest, and **Back eddies** colours in purple the water that runs back upstream.","**Stagnation** shows water almost at a standstill, at the tip of the point.","**Maximum velocity** shows a passage. The fish hold rather on its edges.","**Deflection** shows where each river turns to let the other through."]},
  "The predators are a hypothesis, drawn from written rules and observations. No trip has yet been used to check it. The page knows neither the water temperature, nor its colour, nor the season."]],
 ["courant","Layers: the current","streaks lines surface middle bottom back eddy trend",[
  {img:"v3d-6",a:"The Current layer on the map of the confluence"},
  "This layer exists at the Namur confluence, and takes a little practice. Tap **Layers**, then **Current**: streaks move the way the water does. The faster they go, the harder the current pulls. A purple streak goes the wrong way, and shows a back eddy.",
  "Other choices are under **Simulation**, at the end of the same line:",
  {l:["**Height** picks the slice of water: Surface, Middle or Bottom, alone or together. Take the one where your lure swims. Near the bed, the water runs about half as fast as at mid-depth.","**Streaks** or **Streamlines** picks the drawing. The lines show the path of the water, from purple for the slowest to yellow for the fastest.","**Kolks** goes with the lines. Small black and white bursts mark the places where water rises from the bed in a spin, mostly in a flood."]},
  "The current is computed from the surveyed bed and the measured flows. You can trust the directions, the slack areas and the fast areas. The page gives no speed, because nobody has measured it on site."]],
 ["simulation","Simulation: trying another flow","slider gauge low water flood today fish catfish sewers",[
  "Tap **Simulation**, at the end of the Layers or Zones line. The page starts from today’s flow.",
  {l:["**Low, Normal, Flood and Major flood** change the current, the zones and the predators.","**Meuse** and **Sambre** are two separate sliders, which show with the streamlines. They go up to 1,000 and 190 m³/s. The gauge tells you whether the day you set is ordinary or rare, and **Today** goes back to the reading.","**Dots, Fish or Catfish** picks how the predators are shown.","**The sewer and storm basin outlets** show where there are any."]},
  {t:[["Situation","Sambre at Salzinnes","Meuse at Profondeville"],["Low water","6.8 m³/s or less","24.9 m³/s or less"],["Normal","in between","in between"],["Flood","62.1 m³/s or more","405.5 m³/s or more"],["Major flood","131.1 m³/s or more","700 m³/s or more"]]},
  "If the two rivers are not in the same situation, follow that of the Meuse: at the confluence it pushes the harder."]],
 ["traque","The hunt","game catfish horror heart tail difficulty",[
  "The hunt is a small horror game, at the Namur confluence. Tap the red button, at the top of the screen: a 3 m catfish is hiding in the dark, and you have to find it.",
  "Listen to **your** heart: it beats louder and faster as you get closer. Wear headphones, because up close the beats lean towards the side where the catfish is hiding.",
  "Then you have to touch its tail, coming from behind, right along its axis. Otherwise…",
  "You choose between three levels: Easy, Medium and Hard. The harder it is, the closer you have to stay to the axis."]],
 ["preuve","Measured, computed or assumed","reliability confidence proof guide",[
  {t:[["What you see","Where it comes from","What it is worth"],["The bed","The Service public de Wallonie surveyed it by sonar.","It is measured, on the date of the survey."],["The current","The page computes it on that bed, with the measured flows.","It is a trend."],["The predators","The page applies fishing rules and observations.","It is a hypothesis."],["The fishing rules","They come from the official fishing map.","They are official, on the date shown."]]},
  "Each view also has its own, longer guide, with the studies and the limits of each computation. Tap the three dots, then Help: it is waiting at the very bottom."]]]},
{id:"debits",t:"Flows",s:"A tool for analysing the state of the rivers: flow, rise, fall.",d:"Flows reads the Meuse, the Sambre and the Eau d’Heure live, and compares them with the normal flow for the season. The page tells you in one word whether the water is rising, falling or steady. It is the first thing to look at to read the water before you leave. The weather at 17:00 is written underneath.",page:"debits",r:[
 ["indice","The index and the curve","times normal flow ten days m3/s rising falling",[
  {img:"debits",a:"The Flows page: the index, the state, the ten-day curve and the three rivers"},
  {l:["**The index** is the flow right now, divided by the normal flow for this date. It is 1 when the flow is normal, 0.5 when it is at half and 2 when it is double. It is the average of the three rivers.","**The state** is a single word, explained [[etats|just below]].","**To the right of that word**, the page writes the change in 24 h, or the name of the river concerned.","**The curve** covers ten days. The dotted line marks the normal flow, and the dot marks the latest reading.","**The three rivers** each have their flow, in cubic metres per second."]}]],
 ["etats","What each word means","steady rising falling starting drop ideal fast red",[
  {t:[["The word","What it means"],["Steady","The flow moves by less than 10% in 24 h."],["Rising, Falling","It moves by more than 10%."],["Starting to rise","The water has just begun to rise clearly."],["Still rising","It has been rising for two days or more."],["Starting to drop","It is coming down: it is 10% below its peak of the last 24 h."],["Ideal flow","A river reaches or exceeds the flow the author prefers: 440 m³/s on the Meuse, 49 on the Sambre and 6.8 on the Eau d’Heure."],["Rising fast","The flow has gained more than 50% in 12 h. The whole page turns red, and the flow of the river concerned is written in yellow."]]},
  "A rising river is often the right moment: see [[monte|where to go]]. When it is **rising fast**, it can also catch you out. Stay well back from the edge and keep a way out behind you."]],
 ["meteo","The weather at 17:00","wind pressure rain sun feels like",[
  "The bottom of the page gives the weather at 17:00 in the Charleroi area. It is today’s, then tomorrow’s once 17:00 has passed.",
  "You can read the feels-like temperature, the wind, the pressure and its 24 h trend, then the rain or snow from 16:00 to 19:00. The page also gives the times of sunrise and sunset."]],
 ["sourcesd","Where the figures come from","SPW Chooz Landelies Jamioulx refresh failure",[
  "The Service public de Wallonie publishes the flows of the Meuse at Chooz, the Sambre at Landelies and the Eau d’Heure at Jamioulx. The page reads them when it opens, when you come back to it, then every ten minutes. The button to the right of the index reads them again at once.",
  "When the page says “No reading available” or “No forecast available”, the service is not answering. It tries again by itself."]]]},
{id:"roadbook",t:"Roadbook",s:"A tool for planning a trip: spots, times, GPS, alerts.",d:"The Roadbook is the planning tool: it prepares the day the night before, alone or with friends. It suggests spots to suit the flows, works out the times and the drives, starts the GPS from one spot to the next and tells you when to leave.",page:"roadbook",r:[
 ["principe","How it works, in a minute","planning plan trip tabs programme settings",[
  {n:["In the **Plan** tab, choose the day, the fish and the start.","The river to try first is at the top. Tap it, or frame the map yourself, then tap “Find spots here”.","Tick or untick the spots, add your own, then tap “Make the programme”.","The **Programme** tab gives you the times, the drives and the GPS. Change whatever you like there.","Tap “Send the link”: your friends open the same programme, with no account."]},
  "The whole programme is in the link. You can open it again, change it and send it again."]],
 ["jour","The day, the times and the fish","date closed season best bet zander perch pike catfish lures",[
  "The three buttons at the top each open a sheet.",
  {l:["**The day** sets the date, the time of the first cast and that of the end. The sheet recalls the hours allowed that day, and points out public holidays.","**The fish** sets what you are after. “Best bet” picks, spot by spot, the one that conditions favour. You can also choose zander, perch, pike or catfish. The page refuses a fish that is closed that day, and says when it opens again.","**The start** sets the drive and the stops: see [[depart|the next topic]]."]},
  "From 1 February to the first Saturday in June, a notice recalls that lures and fish baits are banned. The Roadbook then suggests only catfish, on worms."]],
 ["depart","Start, anglers, coffee, fuel, meal","village position stop petrol",[
  {img:"rb-2",a:"The Start sheet: village, coffee, fuel, meal, number of anglers"},
  {l:["Type your town or your village. The target, right next to it, takes the village nearest to where you are.","Choose **Coffee**, **Fuel** or **Meal** if you want to stop. The page looks for the stop on your route. It gives the real detour in minutes, and the opening hours when it knows them.","Enter the number of **anglers**, from one to nine, to share the cost of the drive."]},
  "You can also leave the start empty. The programme is still made, without the drive there or the coffee."]],
 ["eau","Choosing the water and the area","river map photo no fishing areas advice",[
  {img:"rb-1",a:"The Plan tab: the rivers in order and the map"},
  "The page ranks the rivers less than 70 km from the start, by the flows and the fish you chose. Each shows its flow and its state, and a river that is rising very fast shows on a red background. Tap a river, and the map goes there. You can also frame the map yourself.",
  "The **Photo** button shows the aerial view. As you come closer, every known spot appears as a small dot. The no-fishing areas are darkened, with a light dotted outline. Tap a dot to read its card and add it."]],
 ["trouver","Finding the spots","suggest more tick computed",[
  {img:"rb-3",a:"The suggested spots, numbered, to tick"},
  "**Find spots here** suggests the best spots in the frame, spread out and varied. Each card says what is under the water, the bank, the depth, the distance to the edge, the fish to look for and the driving time. The page ticks the first ones for you, according to the length of the trip. **Show more** adds others.",
  "The page chooses among 1,283 spots, computed from the survey of the bed. It reads the water from the flows: it prefers basins and edges when the water rises, drop-offs and holes when it is low. These spots have not yet been checked on site."]],
 ["messpots","Adding your own spots","coordinates paste marks map",[
  "You have three ways to add a spot:",
  {l:["Tap “Roadbook” in the Map or in a 3D view ([[versroadbook|see how]]).","Tap **Add my own spot**, then paste coordinates, a Google Maps link, or several lines “name: latitude, longitude”.","Hold your finger on the map in the Roadbook."]},
  "A spot you untick stays in the list."]],
 ["programme","Reading and changing the programme","stop duration replace remove earlier later",[
  {img:"rb-4",a:"The programme: start, drive, coffee, first spot"},
  "The top of the tab gives the departure time, the number of spots, the kilometres and the cost per angler, then the map of the route. Below, each stop has its box: you read the time and the distance on the left, and what you do there on the right.",
  {l:["**Minus** and **plus** change the duration, a quarter of an hour at a time. The rest of the day follows.","**“Access, rules, change”** opens the other choices: another spot, no access, earlier, later or remove.","**A stop** can be replaced by another, or last five minutes more or less.","**Suggest one more spot** is under the last stop.","**To pack** gives the list of gear, according to the fish, the weather and the state of the water."]}]],
 ["fiche","What to do here","lure technique where with how or else",[
  {img:"rb-5",a:"The What to do here sheet, for zander"},
  "Each spot carries a sheet in four lines. It tells you **where** to cast, **with** what, **how**, and what to do **or else**. It changes with the fish, the flow and the season."]],
 ["gps","The GPS","waze google maps apple navigation",[
  "The **GPS** button of each stop opens navigation to the access of the spot, not to the middle of the water. The first time, choose Waze, Google Maps or Apple Maps. You can change this choice in Settings. The button at the bottom of the screen starts the next stop."]],
 ["envoyer","Sending the programme","share link text calendar note team",[
  {img:"rb-6",a:"Share: note for the team, link, text, calendar, alerts"},
  {l:["**Send the link** shares the whole programme. If your friends change it, they get their own version, and yours does not move.","**Copy the text** gives the stops and the times, to paste into a chat.","**Add to calendar** creates one line per stop, with an alarm before each departure.","**Note for the team** is for writing down the meeting point and who brings what. It travels with the link."]}]],
 ["alertes","Departure alerts","ntfy ring phone notification warn",[
  "Your phone rings before each change of spot, even when the page is closed.",
  {n:["Install the free **ntfy** app, from the App Store or Google Play.","In the Roadbook, copy the name of the channel, under “Departure alerts”.","In ntfy, add a subscription and paste that name.","In the Roadbook, tap **Test**. If the phone gets the message, tap **Schedule the alerts**."]},
  "Your friends get the same alerts if they subscribe to the same channel. If you change the programme, the alerts follow. The ntfy service takes them three days ahead at most."]],
 ["jourmeme","On the day","countdown leave quarter of an hour",[
  "At the top of the programme, a box tells you where you stand. It counts the time before you leave, then before the next change of spot.",
  {l:["Tap **15 more min** when they are biting and you want to stay.","Tap **Move now** when you want to leave earlier. The rest adjusts, and the end time holds."]}]],
 ["avis","The warnings","flow changed legal time rising",[
  "The page warns you in four cases:",
  {l:["**The river is rising very fast.** The warning shows in red. It is [[monte|the right moment]], but stay well back from the edge and keep a way out behind you.","**The flow has changed since you planned.** The page offers to review the spots.","**The end is past the legal time, or past the one you chose.** Tap **Even out the times** to share out the time.","**The day has too many stops.** Remove a spot, or finish later."]}]],
 ["reglages","Settings","consumption fuel margin reminder channel remember",[
  {img:"rb-7",a:"The Settings tab of the Roadbook"},
  "The **Settings** tab fits the Roadbook to your habits:",
  {l:["Choose the GPS app, the reminder before each departure and the margin for packing and loading.","Set the length of the coffee and the meal, the car’s fuel use and the price of fuel.","Write down your ntfy channel.","Turn on **Remember my start and channel** to find them again next time. They stay on this phone."]}]],
 ["limitesrb","What it does not know","traffic roadworks access check",[
  {l:["The Roadbook ignores traffic and roadworks. Drive times are those of a clear road.","It ignores the state of tracks, gates and car parks. The “No access” button replaces a spot in two taps.","It ignores exceptional bans on fishing. Check the [[>loi|regulations]].","It does not know the weather more than about two weeks ahead."]}]]]},
{id:"filon",t:"Filon",s:"A weekly for choosing the day, the place and the lure.",d:"Filon follows the week ahead, day by day. Each issue teaches you to read the water of one type of place, presents a lure and compares four common beliefs with scientific studies. One report a month digs into a single subject.",page:"filon",r:[
 ["parution","When it comes out","sunday issue",[
  "A new issue comes out every Sunday evening, at the same address. On the first Sunday of the month, it opens a new report."]],
 ["semaine","Week","days expected flow sand error red",[
  {img:"filon-2",a:"The week: eight days, with the Sambre and the Meuse drawn on the right"},
  "The page shows eight days, with the weather, the state of the water and the expected flow. On the right, it draws the two rivers: the wider the bed, the stronger the flow. The water shows the measured, then the expected flow. The sand shows how far it may go with the usual error.",
  "The day written in sand colour is the one when a river should start to rise. Tap a day to open it in the Roadbook. The cover turns red when a river is rising very fast."]],
 ["conseils","Place, Hour, Lure","advice water sleeps rises",[
  {l:["**Place** presents a type of spot, and explains how to recognise it and fish it.","**Hour** tells you when to fish this week, and recalls the hours allowed today.","**Lure** presents one lure, its sizes and its weights."]},
  "Place and Lure each give two pieces of advice: one holds “while the water sleeps”, the other “as soon as it rises”."]],
 ["vraifaux","True or false","quiz beliefs studies score",[
  "This section puts four common beliefs to you. Answer, then read what a scientific study says about them, with its link. Your score shows at the end."]],
 ["dossier","Report and sharing","monthly read share",[
  "The **report** of the month digs into a single subject. Tap “Read the report” to unfold it. Tap **Share this issue** to send the link."]]]},
{id:"demande",t:"Request",s:"A form for requesting the 3D of a new place.",d:"Request is for getting the map of the bed and the 3D of a place that does not have them yet. A GPS point is enough, and the waiting list tells you how far each request has got.",page:"demande",r:[
 ["demander","Requesting a 3D view","form gps point first name note",[
  {img:"demande",a:"The request form"},
  "The easiest way is to start from the [[ouvrir3d|Map]]. Move close to the place, then tap “Request 3D here”: the point is already filled in. Add your first name, a note if you like, then send.",
  "The 3D is possible on the navigable waterways and on five lakes: Eau d’Heure, Gileppe, Eupen, Nisramont and Ry de Rome. The page warns you if the point is too far from the water, or if latitude and longitude are swapped."]],
 ["file","Following your request","waiting progress ready",[
  "The waiting list is under the form. Your request goes through four states: it is sent and has to be approved, then it waits, then it is in progress, and finally it is ready, with its link.",
  "If you read “no survey”, nobody has measured the bed at that place."]]]},
{id:"loi",t:"Regulations",s:"A tool for checking what is allowed, day by day.",d:"Regulations tells you what is open, limited or closed on a given day, in the three fishing zones of Wallonia. The full rules follow, with their official sources.",page:"legislation",r:[
 ["etatjour","Reading the state of the day","open closed limit colours hours calendar date",[
  "The page opens on today’s date and on the hours when fishing is allowed. Each fish then has its line, and lures have theirs. A bar sums up the whole year:",
  {l:["**Blue** means that fishing is open.","**Sand** means that it is open with a limit, written beside it.","**Dark grey** means that it is closed."]},
  "A line marks the chosen day. Tap **Another day** to check another date, then **Today** to come back."]],
 ["zonesloi","Choosing your zone","calm mixed fast waters meuse sambre canal stream",[
  "The dates change from one zone to another. Choose yours before you read:",
  {l:["**Calm waters** cover the Meuse, the Sambre, the Scheldt, the Lys, the canals and the large lakes.","**Mixed waters** include the Eau d’Heure, the Ourthe below Nisramont, the lower Lesse, the Semois and the Viroin.","**Fast waters** cover the other rivers and the streams."]}]],
 ["regles","Finding a rule","size number lure bait hook banned permit night closure contact",[
  "The topics follow the state of the day. They give the sizes and the number of fish, the lures and baits, the no-fishing places, the rules for basins, transport, the permit, night fishing, the closures and whom to call.",
  "This summary helps you find your way, but only the official texts are binding. The date of the last review is written at the very bottom of the page."]]]},
{id:"aide",t:"If something goes wrong",s:"What may get stuck, and the words to know.",r:[
 ["blanc","A page stays blank or never stops loading","bug slow reload",[
  "Reload the page first. If nothing changes, open the link in Safari or Chrome, rather than in the app where you received it. The first opening needs a good connection, because the Map and the 3D views load large pictures."]],
 ["perdus","My marks have disappeared","deleted private browsing",[
  "Your marks belong to one browser, on one device. You will not see them in private browsing, in another browser or on another phone. If they were cleared with the browser’s data, only a copy brings them back. Make one from time to time with [[reperes|“Copy my marks”]], and keep it in your notes."]],
 ["lente","The 3D is slow or stops","slow battery computer",[
  "Close the other tabs, then open the view again. An old phone, or one saving power, may struggle. On a computer, the 3D needs a recent browser."]],
 ["muette","The alert did not ring","ntfy notification silent",[
  "Check these points one after the other:",
  {l:["The channel name must be the same, to the letter, in the Roadbook and in ntfy.","The phone’s settings must allow notifications from ntfy.","Focus modes and Do Not Disturb can silence them.","The ntfy service refuses an alert more than three days ahead. Schedule it later."]},
  "You can also do without this app: “Add to calendar” sets the same alarms."]],
 ["position","“My position” does not answer","gps refused",[
  "Your browser must be allowed to read the position. If you refused it once, allow it again in its settings, or simply type your village."]],
 ["mots","The words of the manual","glossary definition reach low water median basin backwater facing",[
  {l:["**Reading the water** means working out where the fish are holding from the surface, the bed and the current.","A **reach** is the part of a waterway between two locks or two weirs.","A **drop-off** is a place where the bed falls away sharply.","A **basin** (darse) is a dock dug beside the river, for boats.","A **backwater** (noue) is a calm arm connected to the river.","A **pit** or **hole** is a place clearly deeper than what surrounds it.","A **stone facing** (perré) is a bank covered with stones.","The **flow** is the water that passes every second, in cubic metres (m³/s).","The **normal flow** is the usual flow for this date, from readings since 2021.","**Low water** means the lowest flows.","The **median bed** is the level that half of the bed rises above.","The **main channel** is the course of the river, without basins, backwaters and side arms.","The **survey** is the measurement of the bed, with one point every 50 cm."]}]]]}
]};
