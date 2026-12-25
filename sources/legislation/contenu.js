/* Législation : tous les textes, en français et en anglais. Chaque règle a été relue le 25 décembre 2026 sur les textes cités en bas de page.
   Une rubrique : [id, titre, contenu]. Un contenu est un texte, {h:"sous-titre"}, {l:[…]} une liste, {t:[[…],…]} un tableau (première ligne : en-têtes), {b:[[texte, adresse],…]} des boutons. **gras** dans un texte. */
const LIENS={carte:"https://portalarcgis.spw.wallonie.be/portail/apps/webappviewer/index.html?id=49f3afa6301b4457a3c6d4e7c3f6e808",permis:"https://permisdepeche.be/fr",avis:"https://www.maisondelapeche.be/fr/blog/site-des-permis-de-peche-indisponible",societe:"https://cartedepeche.be/fr",mwp:"https://www.maisondelapeche.be/fr/les-sous-bassin",actu:"https://www.maisondelapeche.be/fr/actualites",brochure:"https://www.maisondelapeche.be/ressources/78",texte:"https://wallex.wallonie.be/eli/arrete/2016/12/08/2016027335",a2024:"https://etaamb.openjustice.be/fr/arrete-du-gouvernement-wallon-du-19-avril-2024_n2024203784.html",a2022:"https://etaamb.openjustice.be/fr/arrete-du-gouvernement-wallon-du-06-octobre-2022_n2022206606.html",bateau:"https://www.maisondelapeche.be/fr/pecher-en-embarcation"};
const T={
fr:{loc:"fr-BE",titre:"Législation",sous:"Ce qui est permis aujourd’hui en Wallonie, puis toutes les règles.",
 heures:"Pêche permise",hAide:"D’une heure avant le lever officiel du soleil à une heure après son coucher.",a:"à",autre:"Autre jour",retour:"Aujourd’hui",
 zones:{c:"Eaux calmes",m:"Eaux mixtes",v:"Eaux vives"},ou:{c:"Meuse, Sambre, Escaut, Lys, canaux, grands lacs.",m:"Eau d’Heure, Ourthe après Nisramont, basse Lesse, Semois, Viroin…",v:"Les autres rivières et les ruisseaux."},
 rangs:{sp:"Sandre, perche",br:"Brochet",si:"Silure",le:"Leurres",tr:"Truites",ca:"Carpe, gardon, brème",ba:"Barbeau, chevaine, hotu"},
 etat:{o:"ouvert",f:"fermé",lo:"permis",lf:"interdits",an:"toute l’année",jusque:d=>"jusqu’au "+d,relacher:"à relâcher",lacs:"en lac ou étang seulement",sept:"7 cm au plus",mouche:"sauf à la mouche"},
 mois:"JFMAMJJASOND",leg:{o:"Ouvert",l:"Avec une limite",f:"Fermé"},
 perime:"Cette page décrit les règles de 2026 et de 2027. Vérifiez celles de l’année en cours auprès de la Maison wallonne de la pêche.",
 rub:[
 ["tailles","Tailles et nombre",[
  {t:[["Poisson","Taille min.","Par jour"],["Sandre","50 cm","2"],["Perche","24 cm","5"],["Brochet","60 cm","**Aucun** en eaux calmes, 1 en lac, en étang et ailleurs"],["Silure","Aucune","Pas de limite"],["Truites fario et arc-en-ciel","24 cm","5 en tout"],["Carpe commune","30 cm **au plus**","Voir le total"],["Barbeau","50 cm","Voir le total"],["Chevaine, hotu, ide, tanche, vandoise","30 cm","Voir le total"],["Goujon, vairon, spirlin","Aucune","20 par espèce"],["Ombre, corégone","","**Aucun**, partout"]]},
  "**Total par pêcheur et par jour**, toutes espèces ensemble : 5 poissons de plus de 15 cm et 20 poissons de 15 cm ou moins. Le silure, la perche soleil et les gobies ne comptent pas.",
  "Brochet : en Meuse, en Sambre, dans l’Escaut et les canaux, il se relâche toujours, du 1er janvier 2025 au 31 décembre 2027. Truite fario : 50 cm au plus en eaux calmes et mixtes, sauf en lac et en étang.",
  "Le poisson se mesure en ligne droite, du bout de la bouche au bout de la queue. Il garde sa tête et sa queue jusqu’à la maison, et ne se mange pas sur place.",
  "Au lac de la Plate Taille, toute truite fario se relâche, comme tout poisson pris d’une barque. En eaux vives, le brochet se relâche du premier samedi de mars au vendredi avant le premier samedi de juin.",
  "Un poisson trop petit, trop grand, en trop ou pris hors saison repart à l’eau tout de suite, là où il a été pris."]],
 ["leurres","Leurres, appâts et hameçons",[
  {h:"Pendant la fermeture du brochet"},
  "Du 1er février au vendredi qui précède le premier samedi de juin, **les leurres sont interdits**, comme les poissons employés comme appâts, vivants ou morts, entiers ou en morceaux. Deux exceptions :",
  {l:["**Eaux calmes** : un leurre de 7 cm au plus, avec un seul hameçon simple, lancé avec un matériel de pêche à la mouche.","**Eaux mixtes**, dès le premier samedi de mars : un leurre de 7 cm au plus, hameçons compris, ou un vairon ou un goujon mort manié, sur une monture de 7 cm au plus."]},
  "Le silure reste ouvert en eaux calmes à cette période, mais ni au leurre ni au poisson. En eaux vives, le brochet et les leurres ouvrent dès le premier samedi de mars.",
  {h:"Toute l’année"},
  {l:["Deux lignes au plus par pêcheur, une seule avec le permis J, trois pour la carpe avec le permis C.","Trois hameçons au plus par ligne, simples ou multiples.","Eaux mixtes et vives : hameçons sans ardillon, ou à ardillon écrasé.","Un poisson piqué ailleurs que par la bouche se relâche.","Vifs permis : ablette commune, spirlin, carassin commun, chevaine, gardon, goujon, rotengle, vairon, jamais leurs variétés colorées. Le gobie ne sert que mort.","Interdits comme appâts ou dans l’amorce : le sang, la moelle, la cervelle, les abats, les œufs de poisson. Interdits aussi : un oiseau, un batracien ou un mammifère entier.","Remuer le fond avec les pieds pour attirer le poisson : seulement du premier samedi de juin au 30 septembre.","Pas de pêche sous la glace, ni à la main."]}]],
 ["lieux","Lieux interdits",[
  "La pêche y est interdite toute l’année, même sans panneau :",
  {l:["dans les écluses ;","sur les barrages et les déversoirs, et à moins de 50 m en aval, en eaux calmes ;","dans les passes à poissons, les rivières de contournement et les exutoires de dévalaison, et à moins de 50 m autour, sur toute la largeur du cours d’eau ;","du haut des ponts et des passerelles, au-dessus des voies navigables ;","dans les noues, sauf celles de la Sambre et celle du Hemlot ;","dans les lacs de la Gileppe, d’Eupen et du Ry de Rome ;","à moins de 50 m d’un concours, pendant le concours et les deux heures qui le précèdent ;","dans les frayères signalées, et partout où un panneau l’interdit."]},
  {h:"Endroits nommés par le règlement"},
  {l:["**Meuse** : en aval du barrage de Lixhe, rive droite jusqu’à la Flandre, rive gauche jusqu’au croisement de la rue de Halle et du quai du barrage ; depuis l’île Monsin, sauf au bord de l’esplanade Albert Ier.","**Ourthe** : entre le barrage et le pont de Nisramont ; en aval du barrage des Grosses Battes, à Angleur, jusqu’au pont du même nom.","**Amblève** : à moins de 50 m en aval de la cascade de Coo.","**Semois** : à Bouillon, de la Vanne des Bains au pont de France, puis sur le barrage à aiguilles et 50 m en aval ; à Cugnon, de 20 m en amont de la noue des Ilions au pont de la N832. Du premier samedi de mars au vendredi avant le premier samedi de juin, ne pas entrer dans l’eau.","**Ruisseau et lac de Neufchâteau** : en aval du moulin Klepper et dans la partie amont du lac.","**Eaux vives** : là où la rivière traverse un bois public, sauf les tronçons autorisés."]},
  "Dans nos vues 3D, ces endroits sont en rouge : bouton Couches, puis Réglementation.",
  {b:[["Carte officielle des zones interdites","carte"]]}]],
 ["darses","Darses, noues et ports",[
  "En Meuse, en Sambre et dans l’Escaut, **tout poisson pris hors du lit principal est relâché** aussitôt : dans une darse, une noue, un port ou un bras mort.",
  {l:["La pêche au vif et la bourriche y sont interdites.","La carpe de nuit y est interdite.","Dans un port de plaisance, la pêche est permise du bord, sauf panneau contraire. Ni barque, ni kayak, ni float tube."]},
  "Dans la Meuse en aval du barrage de Lixhe, aucun poisson ne se garde non plus."]],
 ["garder","Garder et transporter",[
  {l:["**Jamais vivants** dans une bourriche, un panier ou un autre contenant : sandre, brochet, truite fario.","**Jamais vivants** du tout : silure, perche soleil, gobies, écrevisses exotiques.","Pas de bourriche métallique. Pas de bourriche pour la carpe de nuit.","Transport vivant : interdit, sauf les vifs, 20 de 15 cm ou moins et 5 de plus de 15 cm.","Transport mort : 20 poissons de 15 cm ou moins et 5 de plus de 15 cm. Pas de limite pour le silure, la perche soleil et les gobies.","Vendre un poisson pêché dans ces eaux est interdit toute l’année."]},
  {h:"Espèces dont la pêche est interdite"},
  "Anguille, bouvière, chabot, able de Heckel, aloses, bondelle, écrevisse à pieds rouges, épinochette, esturgeon, flet, lamproies, loche de rivière, loche d’étang, lote, saumon atlantique, truite de mer. Prises par accident, elles repartent à l’eau aussitôt."]],
 ["permis","Permis",[
  "Il est obligatoire, personnel, et vaut pour l’année civile : **un nouveau permis chaque 1er janvier**. On le porte sur soi avec une pièce d’identité. Il ne se vend qu’en ligne.",
  "**Au 25 décembre 2026, les deux sites de vente sont fermés** pour maintenance, depuis le 22 octobre. En attendant, la Maison wallonne de la pêche répond au 081 41 15 70.",
  {t:[["Permis","Pour quoi","Prix 2026"],["A","Du bord, deux lignes","20 €"],["B","Aussi hors du bord : dans l’eau, en barque, en float tube, d’un ponton","45 €"],["C","Comme B, et la carpe jour et nuit, trois lignes","110 €"],["T","Comme B, quatorze jours de suite","25 €"],["L","Une journée en barque sur la Plate Taille, deux par barque, tout à relâcher","15 €"],["J","Moins de 15 ans, seul : du bord, une ligne, un hameçon simple sans ardillon","Gratuit"]]},
  "Les prix sont indexés chaque année à partir du 1er janvier 2027 : le montant exact est sur le site des permis.",
  "Avec un adulte qui a son permis, les moins de 15 ans pêchent sans permis, aux mêmes conditions que lui, à quatre enfants au plus.",
  {h:"Où ce permis suffit"},
  "La Meuse, la Dérivation à Liège, la Sambre, l’Escaut, la Lys, la Haine canalisée, la Dendre en aval d’Ath, tous les canaux, les Grands Larges de Mons et de Péronnes, les lacs de l’Eau d’Heure et de Nisramont, l’Ourthe en aval de Nisramont, l’Amblève en aval du pont de Remouchamps, la Lesse en aval du premier barrage fixe, la Semois en aval du moulin Deleau à Herbeumont.",
  "Ailleurs, par exemple dans la rivière Eau d’Heure, il faut aussi la carte de la société de pêche ou l’accord du propriétaire de la rive.",
  {b:[["Acheter un permis","permis"],["Carte de société","societe"],["Avis de fermeture","avis"]]}]],
 ["nuit","La nuit",[
  "Seule la **carpe commune** se pêche la nuit, toute l’année, avec le permis C.",
  {l:["Du bord seulement, en eaux calmes, dans le cours principal.","Trois lignes au plus, avec des appâts végétaux ou des farines.","Pas de bourriche. Pas depuis les îles de la Meuse.","Interdite aux lacs et étangs suivants : Nisramont, étang du Bocq à Scy, étangs de Happe à Ciney, à Habay la Trapperie, le pont d’Oyes, le Châtelet, la Fabrique et Remy, étang de Poix à Poix-Saint-Hubert."]}]],
 ["zones","Eaux calmes, mixtes ou vives",[
  {h:"Eaux calmes"},
  "La Meuse, la Sambre et ses bras morts, l’Escaut et ses coupures, la Lys, les canaux avec leurs bassins et leurs coupures, la Dendre en aval d’Ath. Les lacs de Bütgenbach, de l’Eau d’Heure, d’Eupen, de la Gileppe, de Neufchâteau, de Nisramont, de Robertville, du Ry de Rome, de Suxy et de Warfaaz. Quelques étangs, à Habay surtout.",
  {h:"Eaux mixtes"},
  "L’Amblève en aval du pont de Sougné-Remouchamps, la Chiers, la Dendre en amont d’Ath et ses affluents, la Dyle en aval de la Cala, les affluents de l’Escaut et de la Lys, l’Eau d’Heure, le Geer, la Hantes en aval de la frontière, la Lesse en aval de la Lhomme, la Mehaigne et la Soile, l’Orneau en aval d’Onoz, l’Ourthe en aval du barrage de Nisramont, la Rulles en aval de l’étang de la Fabrique, le ruisseau de Neufchâteau en aval du lac, la Semois, la Senne, la Vesdre en aval de la Hoëgne, la Vierre en aval du ruisseau de Neufchâteau, la Vire du Fond du Haza au Ton, le Viroin.",
  {h:"Eaux vives"},
  "Toutes les autres rivières et tous les ruisseaux, dont l’Amblève en amont du pont de Sougné, la Vesdre en amont de la Hoëgne et la Lesse en amont de la Lhomme. La pêche y ferme entièrement du 1er octobre au vendredi avant le premier samedi de mars."]],
 ["fermetures","Fermetures exceptionnelles",[
  "La Région peut fermer la pêche pendant quelques jours ou quelques semaines, sur une rivière ou partout, en cas de sécheresse ou de pollution par exemple. Cette page ne le sait pas. Un coup d’œil aux actualités avant de partir évite la surprise.",
  {b:[["Actualités de la pêche en Wallonie","actu"]]}]],
 ["appeler","Qui appeler",[
  {l:["**1718** : pollution ou braconnage. Numéro gratuit du Service public de Wallonie. En allemand : 1719.","**081 41 15 70** : Maison wallonne de la pêche, pour une question sur le permis ou sur une règle.","**081 33 59 00** : Service de la pêche, à Jambes."]},
  "En barque ou en float tube, d’autres règles s’ajoutent, comme l’immatriculation.",
  {b:[["Pêcher en embarcation","bateau"]]}]]],
 pied:["Ce résumé aide à s’y retrouver ; seuls les textes officiels font foi. Relu le 25 décembre 2026. Le Roadbook applique ces saisons et ces heures.","Sources : ",". Heures : lever et coucher à Uccle, à une ou deux minutes près."],
 src:[["arrêté du Gouvernement wallon du 8 décembre 2016","texte"],["arrêté du 6 octobre 2022","a2022"],["arrêté du 19 avril 2024","a2024"],["Maison wallonne de la pêche, règles et brochure 2026","brochure"]]},
en:{loc:"en-GB",titre:"Regulations",sous:"What you may do today in Wallonia, then all the rules.",
 heures:"Fishing allowed",hAide:"From one hour before official sunrise to one hour after sunset.",a:"to",autre:"Another day",retour:"Today",
 zones:{c:"Calm waters",m:"Mixed waters",v:"Fast waters"},ou:{c:"Meuse, Sambre, Escaut, Lys, canals, large lakes.",m:"Eau d’Heure, Ourthe below Nisramont, lower Lesse, Semois, Viroin…",v:"All other rivers and streams."},
 rangs:{sp:"Zander, perch",br:"Pike",si:"Catfish",le:"Lures",tr:"Trout",ca:"Carp, roach, bream",ba:"Barbel, chub, nase"},
 etat:{o:"open",f:"closed",lo:"allowed",lf:"banned",an:"all year",jusque:d=>"until "+d,relacher:"release only",lacs:"in lakes and ponds only",sept:"7 cm at most",mouche:"except with fly tackle"},
 mois:"JFMAMJJASOND",leg:{o:"Open",l:"With a limit",f:"Closed"},
 perime:"This page describes the rules for 2026 and 2027. Check this year’s rules with the Maison wallonne de la pêche.",
 rub:[
 ["tailles","Sizes and numbers",[
  {t:[["Fish","Min. size","Per day"],["Zander","50 cm","2"],["Perch","24 cm","5"],["Pike","60 cm","**None** in calm waters, 1 in lakes, ponds and elsewhere"],["Catfish","None","No limit"],["Brown and rainbow trout","24 cm","5 in all"],["Common carp","30 cm **at most**","See the total"],["Barbel","50 cm","See the total"],["Chub, nase, ide, tench, dace","30 cm","See the total"],["Gudgeon, minnow, spirlin","None","20 per species"],["Grayling, whitefish","","**None**, anywhere"]]},
  "**Total per angler per day**, all species together: 5 fish over 15 cm and 20 fish of 15 cm or less. Catfish, pumpkinseed and gobies do not count.",
  "Pike: on the Meuse, the Sambre, the Escaut and the canals, always released, from 1 January 2025 to 31 December 2027. Brown trout: 50 cm at most in calm and mixed waters, except in lakes and ponds.",
  "A fish is measured in a straight line, from the tip of the mouth to the tip of the tail. It keeps its head and tail until you are home, and is not eaten on the spot.",
  "On Lake Plate Taille, every brown trout is released, and so is any fish caught from a boat. In fast waters, pike are released from the first Saturday in March to the Friday before the first Saturday in June.",
  "A fish that is too small, too big, over the limit or out of season goes straight back, where it was caught."]],
 ["leurres","Lures, baits and hooks",[
  {h:"While pike are closed"},
  "From 1 February to the Friday before the first Saturday in June, **lures are banned**, and so are fish used as bait, alive or dead, whole or in pieces. Two exceptions:",
  {l:["**Calm waters**: a lure of 7 cm at most, with one single hook, cast with fly-fishing tackle.","**Mixed waters**, from the first Saturday in March: a lure of 7 cm at most, hooks included, or a dead minnow or gudgeon worked on a mount of 7 cm at most."]},
  "Catfish stay open in calm waters during that time, but not on lures or fish baits. In fast waters, pike and lures open from the first Saturday in March.",
  {h:"All year round"},
  {l:["Two lines at most per angler, one with permit J, three for carp with permit C.","Three hooks at most per line, single or multiple.","Mixed and fast waters: barbless hooks, or crushed barbs.","A fish hooked anywhere but in the mouth is released.","Live baits allowed: bleak, spirlin, crucian carp, chub, roach, gudgeon, rudd, minnow, never their coloured varieties. Goby may only be used dead.","Banned as bait or groundbait: blood, marrow, brains, offal, fish eggs. Also banned: a whole bird, amphibian or mammal.","Stirring the bed with your feet to draw fish: only from the first Saturday in June to 30 September.","No fishing under ice, and none by hand."]}]],
 ["lieux","Where fishing is banned",[
  "Fishing is banned there all year, even with no sign:",
  {l:["in locks;","on weirs and spillways, and within 50 m downstream, in calm waters;","in fish passes, bypass channels and downstream-migration outlets, and within 50 m of them, across the whole width of the river;","from bridges and footbridges over navigable waterways;","in backwaters called “noues”, except those of the Sambre and the Hemlot;","in the lakes of La Gileppe, Eupen and Ry de Rome;","within 50 m of a match, during the match and for two hours before it;","in marked spawning grounds, and wherever a sign says so."]},
  {h:"Places named in the rules"},
  {l:["**Meuse**: below the Lixhe weir, on the right bank to Flanders, on the left bank to the crossing of Rue de Halle and Quai du Barrage; from Île Monsin, except along Esplanade Albert Ier.","**Ourthe**: between the weir and the bridge at Nisramont; below the Grosses Battes weir in Angleur, down to the bridge of the same name.","**Amblève**: within 50 m downstream of the Coo waterfall.","**Semois**: in Bouillon, from Vanne des Bains to Pont de France, then on the needle weir and 50 m below; in Cugnon, from 20 m above the Noue des Ilions to the N832 bridge. From the first Saturday in March to the Friday before the first Saturday in June, no wading.","**Neufchâteau stream and lake**: below the Klepper mill and in the upper part of the lake.","**Fast waters**: where the river crosses a public forest, except on authorised stretches."]},
  "In our 3D views these places are red: tap Layers, then Fishing rules.",
  {b:[["Official map of banned areas (in French)","carte"]]}]],
 ["darses","Basins, backwaters and marinas",[
  "On the Meuse, the Sambre and the Escaut, **any fish caught outside the main channel is released** at once: in a basin, a backwater, a marina or a dead arm.",
  {l:["Live baits and keepnets are banned there.","Night fishing for carp is banned there.","In a marina, fishing from the bank is allowed unless a sign says otherwise. No boat, kayak or float tube."]},
  "On the Meuse below the Lixhe weir, no fish may be kept either."]],
 ["garder","Keeping and carrying fish",[
  {l:["**Never kept alive** in a keepnet, basket or other container: zander, pike, brown trout.","**Never kept alive** at all: catfish, pumpkinseed, gobies, non-native crayfish.","No metal keepnets. No keepnet for carp at night.","Carrying live fish: banned, except live baits, 20 of 15 cm or less and 5 over 15 cm.","Carrying dead fish: 20 of 15 cm or less and 5 over 15 cm. No limit for catfish, pumpkinseed and gobies.","Selling fish caught in these waters is banned all year."]},
  {h:"Species you may not fish for"},
  "Eel, bitterling, bullhead, sunbleak, shads, whitefish (bondelle), noble crayfish, ninespine stickleback, sturgeon, flounder, lampreys, spined loach, weatherfish, burbot, Atlantic salmon, sea trout. Caught by accident, they go straight back."]],
 ["permis","Permits",[
  "A permit is compulsory, personal, and valid for the calendar year: **a new one every 1 January**. Carry it with proof of identity. It is only sold online.",
  "**As of 25 December 2026, both sales sites are closed** for maintenance, since 22 October. In the meantime, the Maison wallonne de la pêche answers on 081 41 15 70.",
  {t:[["Permit","What it covers","2026 price"],["A","From the bank, two lines","€20"],["B","Also away from the bank: wading, boat, float tube, jetty","€45"],["C","As B, plus carp day and night, three lines","€110"],["T","As B, for fourteen days in a row","€25"],["L","One day by boat on La Plate Taille, two per boat, release only","€15"],["J","Under 15, alone: from the bank, one line, one single barbless hook","Free"]]},
  "Prices are indexed every year from 1 January 2027: the permit website gives the exact amount.",
  "With an adult who holds a permit, children under 15 fish without one, on the same terms, four children at most.",
  {h:"Where this permit is enough"},
  "The Meuse, the Dérivation in Liège, the Sambre, the Escaut, the Lys, the canalised Haine, the Dendre below Ath, all canals, the Grands Larges of Mons and Péronnes, the Eau d’Heure lakes and Lake Nisramont, the Ourthe below Nisramont, the Amblève below the bridge at Remouchamps, the Lesse below its first fixed weir, the Semois below the Deleau mill at Herbeumont.",
  "Elsewhere, for instance on the river Eau d’Heure, you also need the local club’s card or the bank owner’s consent.",
  {b:[["Buy a permit","permis"],["Club card","societe"],["Closure notice","avis"]]}]],
 ["nuit","At night",[
  "Only **common carp** may be fished for at night, all year, with permit C.",
  {l:["From the bank only, in calm waters, in the main channel.","Three lines at most, with plant baits or paste.","No keepnet. Not from the islands of the Meuse.","Banned on these lakes and ponds: Nisramont, Bocq pond at Scy, Happe ponds at Ciney, at Habay the Trapperie, Pont d’Oyes, Châtelet, Fabrique and Remy ponds, Poix pond at Poix-Saint-Hubert."]}]],
 ["zones","Calm, mixed or fast waters",[
  {h:"Calm waters"},
  "The Meuse, the Sambre and its dead arms, the Escaut and its cut-offs, the Lys, the canals with their basins and cut-offs, the Dendre below Ath. The lakes of Bütgenbach, Eau d’Heure, Eupen, La Gileppe, Neufchâteau, Nisramont, Robertville, Ry de Rome, Suxy and Warfaaz. A few ponds, mostly at Habay.",
  {h:"Mixed waters"},
  "The Amblève below the bridge at Sougné-Remouchamps, the Chiers, the Dendre above Ath and its tributaries, the Dyle below the Cala, the tributaries of the Escaut and the Lys, the Eau d’Heure, the Geer, the Hantes below the border, the Lesse below the Lhomme, the Mehaigne and the Soile, the Orneau below Onoz, the Ourthe below the Nisramont weir, the Rulles below the Fabrique pond, the Neufchâteau stream below the lake, the Semois, the Senne, the Vesdre below the Hoëgne, the Vierre below the Neufchâteau stream, the Vire from Fond du Haza to the Ton, the Viroin.",
  {h:"Fast waters"},
  "All other rivers and streams, including the Amblève above the bridge at Sougné, the Vesdre above the Hoëgne and the Lesse above the Lhomme. Fishing there closes completely from 1 October to the Friday before the first Saturday in March."]],
 ["fermetures","Special closures",[
  "The Region can close fishing for a few days or weeks, on one river or everywhere, for instance after a drought or pollution. This page does not know about it. A look at the news before you leave saves a surprise.",
  {b:[["Fishing news in Wallonia (in French)","actu"]]}]],
 ["appeler","Who to call",[
  {l:["**1718**: pollution or poaching. Free number of the Service public de Wallonie. In German: 1719.","**+32 81 41 15 70**: Maison wallonne de la pêche, for a question about the permit or a rule.","**+32 81 33 59 00**: fisheries service, in Jambes."]},
  "Boats and float tubes come with extra rules, such as registration.",
  {b:[["Fishing from a boat (in French)","bateau"]]}]]],
 pied:["This summary helps you find your way; only the official texts are binding. Checked on 25 December 2026. The Roadbook follows these seasons and hours.","Sources: ",". Times: sunrise and sunset at Uccle, to within a minute or two."],
 src:[["Walloon Government decree of 8 December 2016","texte"],["decree of 6 October 2022","a2022"],["decree of 19 April 2024","a2024"],["Maison wallonne de la pêche, rules and 2026 booklet","brochure"]]}};
