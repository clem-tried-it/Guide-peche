window.TEXTES = {
fr: {
  titre: "Meuse", sous: "À Profondeville · page d’essai", credit: "Relevés et photo : Service public de Wallonie (SPW)",
  remettre: "Remettre l’eau", vider: "Vider la rivière", nav: { fond: "Fond", courant: "Courant", zones: "Zones", vue: "Vue", aide: "Aide" },
  bas: " m plus bas", haut: " m plus haut", median: "fond médian", lent: "plus lent", vif: "plus rapide",
  fond: { couleurs: "Couleurs", naturel: "Naturel", niveaux: "Lignes de niveau" }, aucun: "Aucun", aucune: "Aucune", lignes: "Lignes", vitesse: "Vitesse",
  jour: "{q} m³/s, {d}", choisi: "{q} m³/s, débit choisi", rang: ". Plus fort que {r} % des jours depuis {a}.", date: j => "moyenne sur 24 h, le " + j.date.slice(8, 10) + "/" + j.date.slice(5, 7) + " à " + +j.date.slice(11, 13) + " h (station de " + j.station + ")", zones: { creux: "Creux et fosses", cassures: "Cassures", hauts: "Hauts-fonds et bosses", calme: "Eau plus lente" },
  zdit: { creux: "Mesuré sur le relevé", cassures: "Mesuré sur le relevé", hauts: "Mesuré sur le relevé", calme: "Estimé d’après la forme, pas mesuré" },
  relief: "Relief du fond", heure: "Heure du soleil, du matin au soir", depart: "Vue de départ", dessus: "Vue de dessus",
  deau: " m d’eau", pareil: "au niveau du fond médian", dessous: " m sous le fond médian", auDessus: " m au-dessus du fond médian", vit: ["presque immobile", "lent", "moyen", "rapide"],
  perdu: "Le téléphone a repris la mémoire de la page. Rechargez-la.", echec: "La 3D n’a pas pu démarrer sur cet appareil.",
  mesures: "Mesures de cet appareil", mdit: "En mouvement : {v} ms par image, à {e} % de la finesse. À l’arrêt : image complète en {n} s ({p} ms par passe). Préparation : {o} s. Écran : {r} points.",
  aide: [
    ["À quoi sert cette page", "À essayer, sur un kilomètre de Meuse, une vue 3D où le fond est aussi détaillé que possible. Si elle tient sur le téléphone, le même moteur servira partout sur la carte de Wallonie."],
    ["Se déplacer", "Un doigt : avancer. Deux doigts : écarter pour zoomer, tourner pour pivoter, monter ou descendre ensemble pour pencher la vue. Toucher deux fois : s’approcher de ce point. L’image est plus simple pendant le mouvement ; dès que vous vous arrêtez, elle s’affine toute seule."],
    ["Lire la profondeur", "Touchez le fond : la hauteur d’eau s’affiche, puis la position par rapport au fond médian, c’est-à-dire le niveau qui partage le fond en deux moitiés égales. Le niveau de l’eau est celui du jour du relevé laser, pas celui d’aujourd’hui."],
    ["Fond", "Couleurs : blanc au fond médian, bleu plus bas, rouge plus haut. Naturel : une teinte de gravier, inventée. Lignes de niveau : une tous les 50 cm, plus épaisse tous les 2 m. Le relief est exagéré 2 fois pour se lire de loin ; « Vue » le remet à sa vraie hauteur."],
    ["Ce qui est mesuré, ce qui est inventé", "Le relevé du fond donne une hauteur tous les 50 cm : toutes les bosses et tous les creux plus grands viennent de là. Plus petit que 50 cm, tout est inventé pour l’œil : cailloux, grain, rides, et la surface rugueuse des blocs mesurés. Un caillou à l’écran n’existe pas dans l’eau, et le grain ne dit pas si le fond est dur ou vaseux. Le bord de l’eau est lissé, de moins d’un mètre. L’eau claire est inventée aussi : la vraie Meuse est bien plus trouble."],
    ["Les berges", "Collines, arbres et maisons viennent du relevé laser de 2021-2022, à un point par mètre, avec la photo aérienne de l’été 2023. De près, le feuillage et les façades sont inventés."],
    ["Courant", "Calculé sur la forme du fond, avec la méthode de la page de la confluence. C’est une tendance, pas une mesure. Le calcul garde le même niveau d’eau : dans ce cas, avec une seule rivière, le dessin du courant ne change pas d’un débit à l’autre, seule sa force change. En vraie crue, l’eau monte et le dessin peut changer. Lignes : l’eau suit le courant, en accéléré, plus vite quand le débit augmente. Vitesse : violet foncé, lent ; jaune, rapide. Les couleurs comparent les endroits entre eux, pas deux débits."],
    ["Zones", "Les zones d’intérêt du modèle CC, calculées pour la carte de Wallonie. Creux, cassures et hauts-fonds sont mesurés sur le relevé. L’eau plus lente est estimée d’après la forme de la rivière. Le modèle n’est pas encore validé par des prises."],
    ["Vue", "Relief × 1, × 2 ou × 3. L’heure du soleil change les ombres : une lumière rasante fait ressortir les petits reliefs."]
  ]
},
en: {
  titre: "Meuse", sous: "At Profondeville · trial page", credit: "Surveys and photo: Service public de Wallonie (SPW)",
  remettre: "Fill with water", vider: "Empty the river", nav: { fond: "Bed", courant: "Current", zones: "Areas", vue: "View", aide: "Help" },
  bas: " m lower", haut: " m higher", median: "median bed", lent: "slower", vif: "faster",
  fond: { couleurs: "Colours", naturel: "Natural", niveaux: "Contour lines" }, aucun: "None", aucune: "None", lignes: "Streamlines", vitesse: "Speed",
  jour: "{q} m³/s, {d}", choisi: "{q} m³/s, chosen flow", rang: ". Stronger than {r}% of days since {a}.", date: j => "24-hour average, " + j.date.slice(8, 10) + "/" + j.date.slice(5, 7) + " at " + j.date.slice(11, 16) + " (" + j.station + " gauge)", zones: { creux: "Hollows and pits", cassures: "Drop-offs", hauts: "Shallows and humps", calme: "Slower water" },
  zdit: { creux: "Measured on the survey", cassures: "Measured on the survey", hauts: "Measured on the survey", calme: "Estimated from the shape, not measured" },
  relief: "Bed relief", heure: "Time of day, morning to evening", depart: "Starting view", dessus: "View from above",
  deau: " m of water", pareil: "level with the median bed", dessous: " m below the median bed", auDessus: " m above the median bed", vit: ["almost still", "slow", "medium", "fast"],
  perdu: "The phone took back this page’s memory. Please reload.", echec: "3D could not start on this device.",
  mesures: "Measured on this device", mdit: "Moving: {v} ms per image, at {e}% of full detail. Still: full image in {n} s ({p} ms per pass). Preparation: {o} s. Screen: {r} pixels.",
  aide: [
    ["What this page is for", "Trying out, on one kilometre of the Meuse, a 3D view with as much bed detail as possible. If it holds up on a phone, the same engine will be used everywhere on the map of Wallonia."],
    ["Moving around", "One finger: move. Two fingers: spread to zoom, twist to turn, slide up or down together to tilt. Double tap: move closer to that point. The image is simpler while you move; as soon as you stop, it sharpens by itself."],
    ["Reading the depth", "Tap the bed: the depth of water appears, then the position relative to the median bed, the level that splits the bed into two equal halves. The water level is the one on the day of the laser survey, not today’s."],
    ["Bed", "Colours: white at the median bed, blue lower, red higher. Natural: an invented gravel tint. Contour lines: one every 50 cm, thicker every 2 m. The relief is exaggerated twofold so it reads from afar; “View” puts it back to its true height."],
    ["What is measured, what is invented", "The bed survey gives one height every 50 cm: every larger bump and hollow comes from it. Anything smaller than 50 cm is invented for the eye: stones, grain, ripples, and the rough surface of the measured blocks. A stone on screen does not exist in the water, and the grain does not tell you whether the bed is hard or silty. The water’s edge is smoothed, by less than a metre. The clear water is invented too: the real Meuse is much murkier."],
    ["The banks", "Hills, trees and houses come from the 2021-2022 laser survey, one point per metre, with the summer 2023 aerial photo. Up close, foliage and walls are invented."],
    ["Current", "Computed from the shape of the bed, with the method used on the confluence page. It is a tendency, not a measurement. The computation keeps the same water level: in that case, with a single river, the pattern of the current does not change from one flow to another, only its strength does. In a real flood the water rises and the pattern may change. Streamlines: water follows the current, sped up, faster as the flow increases. Speed: dark purple is slow, yellow is fast. Colours compare places with each other, not two flows."],
    ["Areas", "The CC model’s areas of interest, computed for the map of Wallonia. Hollows, drop-offs and shallows are measured on the survey. Slower water is estimated from the shape of the river. The model has not yet been validated by catches."],
    ["View", "Relief × 1, × 2 or × 3. The time of day changes the shadows: low light brings out small relief."]
  ]
}
};
