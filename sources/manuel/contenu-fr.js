/* Manuel d'utilisation, français. Une partie : id, t le titre, s ce que l'outil permet de faire (« Outil permettant de… », deux lignes sur un téléphone), d la même chose développée, page la page qu'elle décrit, r ses rubriques. Son bandeau est bandes/<id>.webp.
   Une rubrique : [id, titre, mots pour la recherche, contenu]. Un contenu est un texte, {h:"sous-titre"}, {l:[…]} une liste, {n:[…]} des étapes, {t:[[…],…]} un tableau, {img:"nom",a:"ce que montre la capture"}.
   **gras** dans un texte ; [[id|mots]] renvoie à une autre rubrique, [[>page|mots]] à une page (liste PAGES de commun/menu.js) ; {{partager}} dessine un bouton du téléphone (commun/menu.js). Toute page modifiée met à jour ce fichier et contenu-en.js.
   Écriture (l'auteur, 25/12/2026) : de vraies phrases, avec un sujet et un verbe ; « lire l'eau », jamais « lire une rivière ». L'Aide de chaque page reprend ces textes (commun/assemblage.py). */
const FR={loc:"fr-BE",titre:"Manuel d’utilisation",sous:"Toutes les fonctions, page par page.",cherche:"Chercher dans le manuel",ex:"fosse, repère, alerte…",rien:"Rien sous ce mot. Essayez plus court : fosse, repère, débit, alerte.",trouve:n=>n+(n>1?" rubriques":" rubrique"),effacer:"Effacer la recherche",agrandir:"Agrandir",fermer:"Fermer",veux:"Je veux",ouvrir:"Ouvrir la page",
veuxL:[["ecran","ouvrir Science & Pêche comme une application"],["pas","préparer une sortie de A à Z"],["lire","apprendre à lire l’eau"],["monte","savoir où aller quand l’eau monte"],["fosses","trouver les creux et les cassures"],["distance","savoir si je peux lancer jusque-là"],["indice","savoir si la rivière monte"],["versroadbook","envoyer mes repères dans le Roadbook"],["alertes","être prévenu quand partir"],["envoyer","envoyer le programme à mes amis"],["demander","demander la 3D d’un endroit"]],
signe:["Idée, conception et direction du projet : Clément Filipp.","Code écrit avec Claude (Anthropic)."],
pied:"Ce manuel est à jour au 25 décembre 2026. Il suit chaque changement des pages.",
parties:[
{id:"debut",t:"Bien commencer",s:"À quoi servent les pages, et dans quel ordre.",d:"Science & Pêche réunit ce qu’il faut pour préparer une sortie aux carnassiers en Wallonie, et pour apprendre à lire l’eau. Cette partie vous dit par où commencer.",r:[
 ["but","À quoi sert Science & Pêche","objectif idée auteur outil",[
  "Science & Pêche vous est offert par Clément. Au bord de l’eau, vous ne voyez ni le fond, ni ce que fait le courant en dessous. Ces pages vous les montrent avant le départ, et vous aident à [[lire|lire l’eau]], c’est-à-dire à deviner où se tient le poisson.",
  {l:["**La Carte** est un outil permettant d’explorer le fond des rivières, des canaux et des lacs de Wallonie.","**Les vues 3D** sont un outil permettant de lire un poste sous l’eau, avant d’y aller.","**Débits** est un outil permettant d’analyser l’état des rivières, et de savoir si elles montent.","**Le Roadbook** est un outil permettant de planifier une sortie, avec le GPS et les alertes.","**Filon** est un hebdomadaire permettant de choisir le jour, le poste et le leurre.","**Législation** est un outil permettant de vérifier ce qui est permis, jour par jour."]},
  "Le fond est mesuré, le courant est calculé, et la place du poisson reste une hypothèse. Ces pages vous aident à choisir où lancer. Elles ne promettent pas une prise."]],
 ["ecran","Ajouter Science & Pêche à l’écran du téléphone, comme une application","installer application app icône raccourci écran d’accueil iPhone iPad Android Samsung Safari Chrome Messenger partager",[
  "**C’est la première chose à faire, et cela prend une minute.** Une icône rejoint vos autres applications, et vous ouvrez Science & Pêche d’un seul toucher, même au bord de l’eau. Vous ne chercherez plus jamais le lien dans une vieille conversation.",
  {img:"ecran",a:"Les trois gestes sur un iPhone. Le dessin est simplifié : l’aspect change un peu d’un téléphone à l’autre."},
  "Vous n’avez rien à payer, aucun compte à créer et aucune mise à jour à faire. L’icône ouvre la page en ligne : vous avez donc toujours la dernière version, mais il vous faut une connexion.",
  {h:"Sur un iPhone ou un iPad"},
  {n:["Ouvrez la [[>accueil|page d’accueil de Science & Pêche]] dans **Safari**. C’est le navigateur dont l’icône est une boussole.","Touchez le bouton **Partager** {{partager}}. S’il ne s’affiche pas, touchez d’abord les trois points {{points}} de Safari, puis « Partager ».","Une liste s’ouvre. Faites-la défiler vers le bas, puis touchez **« Sur l’écran d’accueil »** {{plus}}.","Si la ligne « Ouvrir comme app web » s’affiche, laissez-la activée. Vérifiez que le nom est bien « Science & Pêche », puis touchez **« Ajouter »**."]},
  "C’est fait. L’icône se trouve sur votre écran, avec vos autres applications.",
  {h:"Sur un téléphone Android"},
  {n:["Ouvrez la [[>accueil|page d’accueil de Science & Pêche]] dans **Chrome**.","Touchez les trois points {{points3}} de Chrome, en haut à droite.","Touchez **« Ajouter à l’écran d’accueil »**.","Validez avec « Installer » ou « Ajouter », selon ce que Chrome vous propose."]},
  "Si l’icône n’apparaît pas sur votre écran, cherchez-la dans la liste de vos applications. Gardez le doigt dessus, puis glissez-la à la place de votre choix.",
  {h:"Si vous êtes bloqué"},
  {l:["**Vous ne trouvez pas « Sur l’écran d’accueil ».** Vous n’êtes sans doute pas dans Safari. Quand un ami vous envoie le lien dans Messenger, par exemple, la page peut s’ouvrir à l’intérieur de Messenger. Copiez alors le lien, ouvrez Safari, et collez-le en haut ou en bas de l’écran, là où l’on écrit les adresses.","**Vous êtes bien dans Safari, mais la ligne manque.** Descendez tout en bas de la liste, touchez « Modifier les actions », puis ajoutez « Sur l’écran d’accueil ».","**Vous avez déjà gardé des repères.** Copiez-les d’abord avec [[reperes|« Copier mes repères »]], car l’icône peut s’ouvrir avec une liste vide. Vous les collerez ensuite.","**Vous voulez enlever l’icône.** Gardez le doigt dessus, puis touchez « Supprimer ». Copiez aussi vos repères avant, car ils peuvent partir avec elle."]},
  "Une seule icône suffit, puisque la page d’accueil mène à toutes les autres. Si vous ouvrez souvent le Roadbook ou les Débits, vous pouvez leur donner une icône de la même façon."]],
 ["pas","Une sortie, pas à pas","préparer soirée ordre étapes",[
  {n:["**Regardez l’état de la rivière.** La page [[>debits|Débits]] dit si elle monte, descend ou ne bouge pas. **Si l’eau monte, allez-y** : c’est souvent le meilleur moment, surtout pour le sandre et le silure.","**Lisez l’eau sur la Carte.** Ouvrez la [[>carte|Carte]], touchez la rivière, approchez, et cherchez les endroits intéressants. [[monte|Quand l’eau monte]], ce sont ceux où le calme touche le courant. [[basse|Quand l’eau est basse]], ce sont les creux, en bleu foncé, et les cassures, là où le bleu passe au rouge.","**Vérifiez que vous pouvez lancer jusque-là.** L’outil [[distance|Mesurer]] vous donne la distance depuis le bord.","**Regardez l’endroit en 3D.** Si le bouton « Carte 3D » s’affiche, touchez-le, puis touchez Fosses et Coupe. Passez ensuite en 3D et videz la rivière.","**Gardez les postes qui vous plaisent.** Gardez le doigt sur l’endroit, puis touchez « Garder comme repère » ou « Roadbook ».","**Faites le programme.** Dans le [[>roadbook|Roadbook]], l’outil de planification, choisissez le jour, le poisson et le départ. Cochez vos spots, ajoutez ceux que la page propose, puis touchez « Faire le programme ».","**Partagez-le.** Touchez « Envoyer le lien » pour vos amis, puis « Programmer les alertes ».","**Le jour même, laissez-vous guider.** Le Roadbook compte le temps qui reste et ouvre le GPS vers le spot suivant.","**Au retour, notez votre sortie.** Écrivez la date, le débit, l’endroit et la prise. C’est ainsi que vous saurez si vous aviez bien lu l’eau."]}]],
 ["lire","Lire l’eau","poste calme limite rapide courant île méandre darse pont barrage confluence apprendre",[
  "Lire l’eau, c’est observer la surface, le fond et le courant pour deviner où se tient le poisson. C’est difficile, et cela s’apprend toute une vie. C’est aussi ce qui fait prendre le plus de poissons, et toutes ces pages sont là pour vous y aider.",
  "Une règle vaut partout : **le poisson se tient dans le calme, à la limite du rapide**. Il se repose dans l’eau lente et regarde passer la nourriture.",
  {t:[["L’endroit","Où est le calme","Où est la limite"],["Une confluence","Au bout de la pointe, du côté de la rivière lente","Sur la bande où les deux eaux se frottent"],["Une île, vers l’amont","Juste devant la pointe","Le long des deux flancs"],["Une île, vers l’aval","Dans une zone calme en V","Là où les deux veines d’eau se rejoignent"],["Un méandre","À l’intérieur du virage","Entre l’intérieur et la veine qui file dehors"],["L’entrée d’une darse ou d’un port","Dans tout l’intérieur","Au goulet, où le courant frotte l’eau calme"],["Une cassure, le bord du chenal","Sur le haut-fond, et au pied de la marche","Le long du bord du chenal"],["Une pile de pont, une péniche, un arbre couché","Juste en aval, à l’abri","Des deux côtés de cet abri"]]},
  "Chaque page vous donne une partie de la réponse. La Carte montre le relief, les vues 3D montrent les fosses et le courant, et Débits vous dit si l’eau monte. Regardez-les avant la sortie, puis comparez avec ce que vous voyez sur place : c’est ainsi que l’œil se forme."]],
 ["monte","L’eau monte : où aller","crue montée rapide rivière carte darse noue port contre-courant bordure confluence île sandre silure amont aval",[
  "N’évitez pas une rivière qui monte. Le plein courant devient trop dur à tenir : le petit poisson le quitte pour le bord et les zones calmes, et les carnassiers le suivent. Le poisson se regroupe donc à quelques endroits. C’est le moment où savoir lire l’eau rapporte le plus, et la Carte vous aide à trouver ces endroits.",
  {h:"Ce qu’il faut chercher sur la Carte"},
  {l:["**Cherchez l’entrée d’une darse, d’un port ou d’une noue.** Pêchez d’abord le goulet, où le courant frotte l’eau calme, puis l’intérieur.","**Cherchez une confluence.** Pêchez la bande où les deux eaux se frottent, du côté de la rivière la plus lente.","**Cherchez l’aval d’une pointe, d’une île, d’une pile de pont ou d’une péniche.** L’eau y ralentit : longez la limite avec le courant.","**Cherchez un creux dans la berge.** Quelques mètres suffisent.","**Cherchez l’intérieur d’un virage.** Le courant y faiblit.","**Suivez la bordure.** Pêchez entre 2 et 5 m du bord, le long d’un mur ou d’un perré."]},
  {t:[["La rivière","Où pêcher"],["Elle commence à monter","Pêchez les bordures, les contre-courants, les sorties de darse et les confluences. C’est le meilleur moment pour le sandre et le silure."],["Elle monte vite, ou depuis deux jours","Pêchez les mêmes endroits, plus près du calme. Le silure reste actif au bord du courant fort."],["Elle est au plus haut","Pêchez les abris les plus calmes et l’extrême bordure, parfois dans moins d’un mètre d’eau."],["Elle commence à redescendre","Pêchez les bordures, puis les sorties des zones calmes."]]},
  "**Essayez les deux sens.** Lancez vers l’amont, puis vers l’aval. Vers l’amont, le leurre revient avec le courant, et vous devez ramener plus vite. Vers l’aval, il nage contre le courant et reste plus longtemps sur le poste.",
  "Le brochet et la perche se mettent au calme. Cherchez-les dans les darses, les anses et les contre-courants.",
  "**Restez en retrait du bord et gardez une sortie derrière vous** : la berge glisse, et du bois dérive. En Meuse et en Sambre, vous devez relâcher un poisson pris dans une darse, une noue ou un port ([[>loi|voir les règles]]).",
  "Ce sont des règles de pêche et des observations de l’auteur, pas des mesures."]],
 ["basse","L’eau est basse ou stable : où aller","étiage normal relief cassure fosse chenal pile de pont ombre",[
  "Le courant est faible, et le poisson se cale sur le relief. C’est là que les couleurs de la Carte vous aident le plus à lire l’eau.",
  {l:["**La rivière est basse.** Cherchez les cassures, les fosses, le bord du chenal, les piles de pont et les zones d’ombre. Quand l’eau est très froide, pêchez dans les fosses.","**Le débit est normal.** Cherchez derrière ce qui dépasse, comme une pointe, une île, une pile de pont ou une cassure."]},
  "Commencez par la bordure à vos pieds, avec un lancer le long de la berge. Si rien ne mord en 20 à 30 minutes, changez de technique avant de changer de poste. Le Roadbook vous dit [[fiche|avec quoi et comment]] pêcher chaque spot."]],
 ["accueil","La page d’accueil","quatre blocs débit normal rouge",[
  {img:"accueil",a:"La page d’accueil sur un téléphone, avec ses quatre blocs"},
  "La page d’accueil porte quatre blocs : Carte, Débits, Roadbook et Filon. Chaque bloc ouvre sa page. Le lien « Manuel d’utilisation », sous le titre, ouvre ce manuel, et les [[menu|trois points]], en haut à droite, ouvrent le reste.",
  "Le bloc Débits montre dix jours de rivière. La rivière dessinée monte et descend comme le débit, et l’eau bleue occupe les dernières 24 heures. Quand vous lisez « 0,5 fois le débit normal », la Meuse, la Sambre et l’Eau d’Heure coulent, en moyenne, à la moitié de leur débit habituel à cette date.",
  "Ce relevé se met à jour chaque matin vers 6 h 30. La page Débits, elle, lit les rivières en direct.",
  "Le bloc devient rouge dans un seul cas : quand une rivière monte très vite."]],
 ["menu","Les trois points, en haut à droite","menu langue français anglais FR EN aide manuel législation retour accueil",[
  {img:"menu",a:"Le menu des trois points, ouvert sur la page d’accueil"},
  "Chaque page porte trois points en haut à droite. Ils ouvrent partout le même menu :",
  {l:["**FR et EN** changent la langue.","**Aide** explique la page où vous êtes.","**Manuel d’utilisation** ouvre ce manuel, qui explique toutes les pages.","**Législation** vous dit ce qui est permis aujourd’hui."]},
  "La langue choisie sur la page d’accueil vous suit dans Débits, Roadbook, Filon, Demande, Législation et ce manuel. La Carte et les vues 3D retiennent chacune la leur.",
  "**Science & Pêche**, en haut à gauche, vous ramène à l’accueil. Dans une vue 3D, le bouton de retour, en haut à gauche, vous ramène d’abord à l’entrée de la vue."]],
 ["prive","Ce qui reste dans votre téléphone","données confidentialité vie privée spots secrets compte",[
  "Vous n’avez pas besoin de compte. Vos repères, vos réglages et votre langue restent dans votre navigateur, et personne ne voit vos spots tant que vous n’envoyez pas un lien.",
  "Pour travailler, les pages transmettent quelques données à d’autres services :",
  {l:["Le calcul d’itinéraire (OSRM) reçoit les points du trajet.","La météo (Open-Meteo) reçoit leur position, à un kilomètre près.","Les fonds de carte viennent d’OpenStreetMap et du Service public de Wallonie.","Les alertes passent par ntfy, sur un canal que vous seul connaissez.","Une demande de 3D envoie à l’auteur le point, le nom de l’endroit, votre prénom et votre note."]}]],
 ["sources","D’où viennent les données","SPW Copernicus OpenStreetMap licence CC BY crédits photo relief",[
  {l:["**Le fond** vient du Service public de Wallonie (SPW) : « Bathymétrie – Altitude du fond de l’eau des voies navigables wallonnes », édition du 23 mai 2023.","**Les photos aériennes** sont les orthophotos du SPW, prises au printemps 2026. Les noms de lieux viennent du PICC, et les écluses, barrages et lacs de « Voies navigables ».","**Les débits** sont les relevés horaires du SPW : Chooz, Landelies et Jamioulx pour l’accueil et Débits, et cinq autres stations pour le Roadbook.","**Les zones interdites** viennent de la carte officielle de la pêche du SPW.","**Le niveau de l’eau des vues 3D** vient du relevé laser aérien du SPW (2021-2022).","**Les limites de la Région et des communes** viennent de l’Administration générale de la documentation patrimoniale (AGDP). Seize communes sont placées d’après les secteurs de Statbel.","**Le relief des images** vient de Copernicus. La carte de la Wallonie, sur l’accueil, est tirée de l’EU-DEM (Union européenne) : les hauteurs y sont multipliées par 13. Les autres blocs de l’accueil et la page Débits sont tirés du DEM GLO-30 (© DLR e.V. 2010-2014 et © Airbus Defence and Space GmbH 2014-2018, fourni par l’Union européenne et l’ESA) : les hauteurs y sont aussi exagérées. Les rivières sont élargies partout, et celles de la page Débits sont tracées d’après OpenStreetMap.","**La météo** vient d’Open-Meteo. Les commerces, les horaires et les accès viennent d’OpenStreetMap, et OSRM (FOSSGIS) calcule les trajets."]},
  "Les données du SPW et de l’AGDP sont publiées sous la licence CC BY 4.0. L’auteur a fait les couleurs, les calculs et la mise en page."]],
 ["manuel","Se servir de ce manuel","chercher rubrique capture aide",[
  "Chaque partie décrit une page, et chaque rubrique décrit une fonction. Touchez un titre pour l’ouvrir, et touchez-le encore pour le refermer.",
  {l:["**La recherche**, tout en haut, trouve une rubrique à partir d’un mot, comme « fosse », « repère » ou « alerte ».","**« Je veux »** mène droit aux questions les plus courantes.","**Les captures** s’agrandissent quand vous les touchez.","**Les mots soulignés** ouvrent la rubrique ou la page dont ils parlent."]},
  "L’Aide de chaque page reprend la partie du manuel qui la concerne : vous lisez donc le même texte aux deux endroits. La date de la dernière mise à jour est écrite tout en bas."]]]},
{id:"carte",t:"Carte",s:"Outil permettant d’explorer le fond des rivières, des canaux et des lacs.",d:"La Carte montre le fond de l’eau vu du ciel, partout où il a été relevé en Wallonie : elle dit où il est creux, où il casse et où il remonte. Vous y cherchez un endroit, vous y mesurez une distance, vous y gardez vos repères et vous les envoyez au Roadbook.",page:"carte",r:[
 ["deplacer","Se déplacer","zoom glisser pincer toucher gestes famille cours d’eau canaux lacs",[
  {l:["**Touchez** un cours d’eau, un canal ou un lac, et la carte y va. Touchez encore l’eau pour approcher, puis une dernière fois pour voir le fond de près.","**Glissez** un doigt pour déplacer la carte. **Écartez deux doigts** pour approcher, et resserrez-les pour vous éloigner. Deux touchers rapides approchent aussi.","**Sur un ordinateur**, la molette approche et éloigne, et les quatre touches de direction déplacent la carte."]},
  "Tant que vous voyez toute la Wallonie, trois mots s’affichent en bas : « Cours d’eau », « Canaux » et « Lacs ». Touchez-en un pour n’éclairer que cette famille. Les cours d’eau sont en bleu clair, les canaux en jaune orangé et les lacs en vert.",
  "Le nom écrit sous le titre est celui du **bief** au centre de l’écran, c’est-à-dire de la partie d’une voie d’eau entre deux écluses ou deux barrages."]],
 ["couleurs","Lire les couleurs","bleu rouge blanc fond médian légende profondeur échelle",[
  {img:"carte-2",a:"La Meuse entre Anseremme et Dinant, avec le fond en couleurs"},
  "Les couleurs apparaissent quand vous approchez. Elles ne donnent pas la profondeur : elles comparent chaque endroit au **fond médian** du bief, c’est-à-dire au niveau que la moitié du fond dépasse.",
  {l:["**Le blanc** marque le niveau du fond médian.","**Le bleu** marque ce qui est plus bas, donc plus d’eau. Un bleu foncé signale un creux, une fosse ou le chenal.","**Le rouge** marque ce qui est plus haut, donc moins d’eau. Ce sont les bords, les talus et les hauts-fonds.","**Un passage rapide du bleu au rouge** marque une cassure. C’est souvent le meilleur endroit à longer."]},
  "La légende, sous le titre, donne l’échelle de l’endroit que vous regardez. Elle va jusqu’à 1,5 m de part et d’autre, et se resserre jusqu’à 50 cm quand le fond est plat et que vous êtes tout près. Elle change d’un lac à l’autre.",
  "Savoir lire ces couleurs, c’est déjà commencer à [[lire|lire l’eau]]. Pour la profondeur exacte, ouvrez les [[mesurer|vues 3D]]."]],
 ["limites","Ce que la carte ne dit pas","relevé date vase cailloux précision",[
  {l:["Le Service public de Wallonie a mesuré le fond tous les 50 cm. Tout ce qui est plus petit est dessiné pour l’œil : les cailloux, le grain et les reflets de la carte n’existent pas dans l’eau.","Le grain ne dit pas si le fond est dur ou vaseux.","Le relevé publié est daté du 23 mai 2023. Une crue a pu déplacer le fond depuis.","Un endroit sans couleur n’a pas été relevé.","La couleur peut changer d’un coup à une écluse ou à un barrage, car le bief suivant a son propre fond médian.","Le bord de l’eau est lissé, de moins d’un mètre, et les trous du relevé de moins de 2 m² sont bouchés."]}]],
 ["chercher","Chercher un endroit","ville écluse barrage coordonnées Google Maps lien",[
  {img:"carte-5",a:"La recherche du mot Dinant"},
  "Touchez **Chercher**, en bas de la Carte. La page montre d’abord la liste des cours d’eau, des canaux et des lacs, avec leur taille. Tapez ensuite une ville, un village, une écluse, un barrage, un bief ou un lac.",
  "Vous pouvez aussi coller une position :",
  {l:["Vous pouvez écrire des coordonnées : 50.3637, 4.3331 ou 50°21'49\"N 4°19'59\"E.","La page reconnaît un lien Google Maps complet. Un lien court (maps.app.goo.gl) ne contient pas les coordonnées : ouvrez-le d’abord, puis copiez l’adresse entière ou les coordonnées."]}]],
 ["distance","Mesurer une distance","mètre longueur lancer portée bord segment règle",[
  {img:"mesurer",a:"Un segment tracé de la rive à une pile de pont, à Dinant, avec sa longueur"},
  "**Mesurer** vous dit si vous pouvez atteindre un endroit depuis le bord. Le bouton se trouve en bas de la Carte, et aussi en bas de chaque vue 3D, sur la carte comme en relief.",
  {n:["Touchez **Mesurer**.","Posez le doigt sur le bord, là où vous serez, puis glissez jusqu’à l’endroit visé. Un segment de droite se trace, et sa longueur en mètres s’affiche au-dessus de votre doigt.","Levez le doigt : le segment reste en place. Glissez ensuite un de ses deux bouts pour viser juste.","Comparez cette longueur à votre distance de lancer."]},
  "De près, un petit trait coupe le segment tous les 10 m. Pendant la mesure, un doigt trace et deux doigts déplacent la carte. Vous pouvez aussi toucher le départ, puis l’arrivée, sans glisser.",
  "**Effacer** retire le segment. **Fermer** range l’outil ; dans une vue 3D, touchez Mesurer une seconde fois. La vue 3D vous donne aussi la profondeur à l’arrivée.",
  {h:"Mesurer en 3D"},
  "Touchez le départ, puis l’endroit visé : le segment se pose sur le fond et en suit le relief. Glissez un de ses bouts pour l’ajuster. Un doigt qui glisse ailleurs tourne toujours la vue, et la manette vous déplace.",
  "La longueur est la distance à plat, la même que sur la carte. Quand les deux bouts sont dans l’eau, la page vous dit aussi de combien l’arrivée est plus basse ou plus haute que le départ."]],
 ["point","Point GPS : l’appui long","coordonnées copier garder position",[
  {img:"carte-3",a:"La fiche d’un point : coordonnées, Copier, Garder comme repère, Roadbook"},
  "Gardez le doigt une seconde sur la carte. Une croix marque l’endroit, et sa fiche s’ouvre :",
  {l:["**Copier** met les coordonnées en mémoire, prêtes à coller ailleurs.","**Garder comme repère** vous demande un nom, puis range le point dans « Mes repères ».","**Roadbook** ouvre le programme avec ce point déjà coché.","**Fermer** retire la croix."]}]],
 ["reperes","Mes repères","liste renommer supprimer copier coller sauvegarder",[
  {img:"carte-4",a:"La liste des repères, avec Aller, Copier, Roadbook et Supprimer"},
  "Touchez **Mes repères**, en bas à gauche, pour voir tous les points que vous avez gardés.",
  {l:["Touchez un nom pour le changer.","**Aller** ramène la carte sur le repère, **Copier** donne ses coordonnées et **Supprimer** l’efface.","**Copier mes repères** donne toute la liste en texte, avec un repère par ligne. Gardez-la dans vos notes : c’est votre copie de secours.","**Coller des repères** remet une liste copiée, la vôtre ou celle d’un ami."]},
  "Vos repères restent dans ce navigateur, sur cet appareil. Ils disparaissent si vous effacez ses données. La Carte et les vues 3D ont chacune leur propre liste."]],
 ["versroadbook","Envoyer ses repères dans le Roadbook","spots marqués transférer programme planification",[
  "Le Roadbook, l’outil de planification, reprend vos repères comme spots de la sortie.",
  {l:["**Pour un seul repère**, touchez « Roadbook » sur la fiche du point, ou à côté du repère dans la liste.","**Pour tous vos repères**, ouvrez « Mes repères », puis touchez « Tous dans le Roadbook ». Vous pouvez en envoyer 60 à la fois.","**Depuis une vue 3D**, gardez le doigt sur le poste, puis touchez « Roadbook »."]},
  "Vos repères arrivent sous « Les spots », avec leur nom. S’ils tiennent dans la journée, la page les coche d’office ; sinon, cochez ceux de la sortie. Chaque point suit les débits de la rivière la plus proche, si elle est à moins de 400 m."]],
 ["ouvrir3d","Ouvrir la 3D, ou la demander","bouton carte 3D à venir",[
  "Quand vous êtes assez près d’un endroit qui a sa vue 3D, le bouton **Carte 3D** s’affiche en bas de l’écran. Touchez-le.",
  "Ailleurs, la page écrit « 3D à venir ». Touchez alors **Demander la 3D ici** : le [[demander|formulaire]] s’ouvre, et le point y est déjà rempli."]]]},
{id:"v3d",t:"Vues 3D",s:"Outil permettant de lire un poste sous l’eau : fosses, coupes, courant.",d:"Les vues 3D vident la rivière et montrent le fond mesuré, à plat puis en relief : les fosses, les cassures, la pente des berges. Vous vous y déplacez comme en nageant. C’est une bonne école pour lire l’eau, puisque vous voyez ce qu’elle cache. À Namur, elles montrent aussi le courant et les endroits les plus probables pour les carnassiers.",r:[
 ["ou3d","Où elles existent","Sambre Blaton Ath Péronnes Mons Namur liste biefs amont aval",[
  {l:["[[>namur|Confluence de la Sambre et de la Meuse]], à Namur. C’est la vue la plus complète : elle montre aussi le courant et les carnassiers, et elle propose une analyse automatique.","[[>sambre|Sambre]]. La page couvre ses dix-huit biefs, de la frontière à Namur.","[[>canaux|Canal Blaton-Ath]]. La page couvre ses vingt et un biefs, et une [[>blaton|vue à part]] détaille Blaton.","[[>canaux|Canal Nimy-Blaton-Péronnes]]. La page couvre ses trois biefs.","[[>canaux|Grands Larges]]. La page couvre celui de Mons et celui de Péronnes."]},
  "Le plus simple est d’y entrer par la [[>carte|Carte]], à l’endroit voulu. Les biefs longs sont coupés en parties : touchez les trois points, en haut à droite, puis **Amont** ou **Aval** pour passer à la partie voisine."]],
 ["entrer","Passer de la carte à la 3D","plonger retour",[
  "Chaque vue a deux écrans, **Carte** et **3D**, que vous choisissez en haut à droite. La 3D s’ouvre au-dessus de ce que montrait la carte, puis descend. Au retour, la carte se recentre là où vous étiez.",
  "Vous pouvez aussi toucher l’eau de la carte, puis **Plonger ici** : la 3D s’ouvre à cet endroit, à 2,5 m du fond."]],
 ["boutons","Les boutons de la carte","fosses zones couches coupe mesurer lignes de niveau œil échelle",[
  {img:"v3d-1",a:"La carte de la confluence de Namur, avec sa légende et ses boutons"},
  {l:["**Fosses** montre les endroits nettement plus creux que le reste.","**Zones** montre les endroits qui comptent, avec un mot pour chacun. Ce bouton n’existe qu’à la confluence de Namur.","**Couches** ajoute la réglementation, vos repères et les lignes de niveau, ainsi que le courant à Namur. La réglementation colore en rouge les endroits où la pêche est interdite.","**Coupe** dessine le profil du fond d’une rive à l’autre.","**Mesurer** donne la [[distance|distance]] entre deux points.","**L’œil barré** cache tous les mots pour ne laisser que la rivière. Le même bouton les ramène.","**Les quatre coins** s’affichent une fois la carte agrandie, et ramènent à la carte entière."]},
  "Une ligne de niveau sépare chaque tranche de 50 cm de profondeur. Quand les lignes se serrent, la pente est raide. Quand elles s’écartent, le fond est plat."]],
 ["niveaux","Zones ou Couches : par où commencer","débutant expert facile difficile interpréter choisir",[
  "Si vous débutez, commencez par les **Zones**. Chaque zone porte un nom simple, s’allume d’un toucher et s’explique en une phrase : vous voyez tout de suite où chercher.",
  "Les **Couches** s’adressent aux pêcheurs plus expérimentés. Elles montrent la matière brute, comme le sens et la force du courant à chaque hauteur d’eau, et c’est à vous de l’interpréter.",
  "Les zones sont le résultat de cette lecture : la page les déduit du courant et du relief du fond. Comparez les deux, et vous apprendrez peu à peu à [[lire|lire l’eau]] vous-même.",
  "Les deux boutons fonctionnent de la même façon sur la carte et en 3D."]],
 ["fosses","Fosses et creux","trou profondeur fond médian surface profil",[
  {img:"v3d-2",a:"Les fosses de la confluence, numérotées, avec leur profondeur"},
  "La page cherche elle-même les fosses dans le relevé. Elle applique partout les trois mêmes critères :",
  {l:["**La fosse est creuse.** Elle descend au moins 20 % plus bas que le fond médian, et jamais de moins de 50 cm.","**Elle est assez grande.** Elle couvre 50 m² au moins.","**Elle est fermée.** Il faut remonter de 50 cm pour en sortir, de tous les côtés. Si un côté est ouvert, la page parle d’un creux et le dessine en pointillé."]},
  "Touchez un nom, en bas ou sur la carte, pour lire la profondeur, la distance à la rive, la surface et le profil. **Plonger ici** ouvre la 3D au fond, et **GPS** donne la position. Touchez le nom une seconde fois pour revenir à toutes les fosses.",
  "La page dit où le fond est creux. Elle ne dit pas si le poisson y est : c’est à vous de [[lire|lire l’eau]]."]],
 ["coupe","Coupe d’une rive à l’autre","profil cassure largeur",[
  {img:"v3d-3",a:"Une coupe de la Meuse, avec son profil et ses mesures"},
  "Touchez **Coupe**, puis l’eau. Une ligne traverse la rivière au plus court, et le profil du fond s’affiche.",
  {l:["Tirez un des carrés blancs pour tourner la ligne. Touchez l’eau ailleurs pour couper ailleurs.","Lisez au-dessus du profil la largeur, le point le plus profond et la cassure la plus forte, avec leur distance à la rive.","Glissez le doigt sur le profil : le point suit sur la carte, et la profondeur s’affiche.","Le pointillé marque le fond médian. Le trait orange marque la cassure, c’est-à-dire les 4 m où le fond change le plus."]},
  "Les hauteurs sont étirées pour se lire sur un petit écran. Le facteur est écrit sous le profil."]],
 ["mesurer","Profondeur et point GPS","toucher appui long waze google maps plans roadbook coordonnées",[
  {img:"v3d-7",a:"La fiche Point GPS, avec Waze, Google Maps, Plans et Roadbook"},
  "**Touchez l’eau** pour lire la profondeur et l’écart avec le fond médian. Deux boutons suivent : **Plonger ici** et **Coupe ici**.",
  "**Gardez le doigt sur l’eau**, sur la carte ou en 3D, pour ouvrir la fiche Point GPS :",
  {l:["**Copier** met les coordonnées en mémoire.","**Garder comme repère** range le point sous le nom de votre choix.","**Waze**, **Google Maps** ou **Plans** vous y conduisent.","**Roadbook** ajoute le point à la sortie."]},
  "Pour revoir vos repères, touchez Couches, puis Mes repères. Touchez-en un pour le renommer ou le supprimer."]],
 ["nager","Se déplacer en 3D","manette flèches regard petite carte hauteur inverser réglages",[
  {img:"v3d-4",a:"La confluence en 3D, avec la rivière en train de se vider"},
  {l:["**La manette**, en bas à gauche, vous fait avancer, reculer et aller sur les côtés. Plus vous la poussez loin, plus vous allez vite.","**Les deux boutons de droite** vous font monter et descendre, de 40 cm du fond jusqu’à la vue aérienne.","**Un doigt qui glisse** tourne votre regard.","**Deux touchers rapides** sur un endroit vous y emmènent, à 2,5 m du fond.","**La petite carte**, en haut à droite, montre où vous êtes et où vous regardez. Touchez-la pour vous rendre ailleurs.","**Les deux nombres**, en haut à gauche, donnent la profondeur réelle sous vous, puis votre hauteur au-dessus du fond."]},
  "Le bouton **Mesurer**, en bas, donne la [[distance|distance]] entre deux points du relief.",
  "Le bouton **Réglages**, en bas, contient deux points de vue tout faits, **Vue d’ensemble** et **Au fond**. Il contient aussi la **Lampe**, ainsi que **Inverser X** et **Inverser Y** si le regard part du mauvais côté."]],
 ["eau3d","Vider la rivière, éclairer le fond","claire teintée vide lampe relief exagéré",[
  {l:["**Vide** fait descendre la rivière jusqu’à ce qu’elle disparaisse. C’est le meilleur réglage pour lire le relief : les endroits où l’eau reste en dernier sont les plus creux.","**Teintée** se rapproche de la réalité, avec 3 à 4 m de visibilité. **Claire** laisse tout voir.","**Fosses** ne garde l’eau que dans les fosses, à leur vrai niveau.","**La lampe** éclaire le fond devant vous. Elle se trouve dans Réglages."]},
  "Le relief est dessiné trois fois plus profond qu’il ne l’est, sinon un creux d’un mètre ne se verrait pas. Les chiffres affichés, eux, sont les vrais."]],
 ["visite","Visite et analyse automatique","guide film suivant précédent",[
  {img:"v3d-8",a:"L’analyse automatique arrêtée sur un endroit"},
  "**La visite** présente l’endroit toute seule, en deux à trois minutes. La rivière se vide, et les fosses passent une par une. Touchez l’écran pour prendre la main. **Reprendre la visite** repart d’où vous l’avez quittée, et **Visite depuis le début** se trouve dans Réglages.",
  "**L’analyse automatique** existe à la confluence de Namur. La page y lit l’eau devant vous : elle va aux endroits les plus probables pour les carnassiers, trois au plus par débit, et dit pourquoi en une phrase. **Précédent** et **Suivant** passent de l’un à l’autre. Étiage, Normal, Crue et Grosse crue vont droit à ce débit. La croix arrête l’analyse."]],
 ["zones","Zones et carnassiers","cisaillement calme stagnation rouge rose vert violet hypothèse règles",[
  {img:"v3d-5",a:"Les carnassiers en rouge, à la pointe et le long du cisaillement, avec le côté calme en jaune"},
  "Les zones existent à la confluence de Namur. Touchez **Zones**, puis un mot : l’endroit s’allume, et une phrase l’explique.",
  {l:["**Carnassiers** dessine un nuage rouge, plus dense là où plusieurs règles de pêche se recoupent. Touchez-le pour lire la règle.","**Cisaillement** montre en rose la bande où l’eau rapide frotte l’eau lente. La nourriture y passe, et le poisson attend du côté calme, marqué de points jaunes.","**Zones de calme** colore en vert les endroits où le poisson se repose, et **Contre-courants** colore en violet l’eau qui remonte.","**Stagnation** montre l’eau presque arrêtée, au bout de la pointe.","**Vitesse maximale** montre un passage. Le poisson se tient plutôt sur ses bords.","**Déviation** montre l’endroit où chaque rivière tourne pour laisser passer l’autre."]},
  "Les carnassiers sont une hypothèse, tirée de règles écrites et d’observations. Aucune sortie n’a encore servi à la vérifier. La page ne connaît ni la température de l’eau, ni sa couleur, ni la saison."]],
 ["courant","Couches : le courant","traits lignes surface milieu fond contre-courant tendance",[
  {img:"v3d-6",a:"La couche Courant sur la carte de la confluence"},
  "Cette couche existe à la confluence de Namur, et demande un peu d’habitude. Touchez **Couches**, puis **Courant** : des traits avancent dans le sens de l’eau. Plus ils vont vite, plus le courant tire. Un trait violet va à contresens, et signale un contre-courant.",
  "D’autres choix se trouvent sous **Simulation**, au bout de la même ligne :",
  {l:["**Hauteur** choisit la tranche d’eau : Surface, Milieu ou Fond, seules ou ensemble. Prenez celle où nage votre leurre. Près du fond, l’eau va environ deux fois moins vite qu’au milieu.","**Traits** ou **Lignes de courant** choisit le dessin. Les lignes montrent le trajet de l’eau, du violet pour la plus lente au jaune pour la plus rapide.","**Kolks** s’ajoute aux lignes. De petits éclats noirs et blancs marquent les endroits où l’eau remonte du fond en tournant, surtout en crue."]},
  "Le courant est calculé à partir du fond relevé et des débits mesurés. Vous pouvez vous fier aux directions, aux zones calmes et aux zones rapides. La page ne donne aucune vitesse, car personne ne l’a mesurée sur place."]],
 ["simulation","Simulation : essayer un autre débit","curseur jauge étiage crue aujourd’hui poissons silure égouts",[
  "Touchez **Simulation**, au bout de la ligne Couches ou Zones. La page part du débit du jour.",
  {l:["**Étiage, Normal, Crue et Grosse crue** changent le courant, les zones et les carnassiers.","**Meuse** et **Sambre** sont deux curseurs indépendants, qui s’affichent avec les lignes de courant. Ils vont jusqu’à 1 000 et 190 m³/s. La jauge dit si la journée réglée est banale ou rare, et **Aujourd’hui** revient au relevé.","**Points, Poissons ou Silure** choisit la façon de montrer les carnassiers.","**Les arrivées d’égouts et de bassins d’orage** s’affichent là où il y en a."]},
  {t:[["Situation","Sambre à Salzinnes","Meuse à Profondeville"],["Étiage","6,8 m³/s ou moins","24,9 m³/s ou moins"],["Normal","entre les deux","entre les deux"],["Crue","62,1 m³/s et plus","405,5 m³/s et plus"],["Grosse crue","131,1 m³/s et plus","700 m³/s et plus"]]},
  "Si les deux rivières ne sont pas dans la même situation, suivez celle de la Meuse : à la confluence, c’est elle qui pousse le plus fort."]],
 ["traque","La traque","jeu silure horreur cœur queue difficulté",[
  "La traque est un petit jeu d’horreur, à la confluence de Namur. Touchez le bouton rouge, en haut de l’écran : un silure de 3 m se cache dans le noir, et vous devez le trouver.",
  "Écoutez **votre** cœur : il bat plus fort et plus vite à mesure que vous approchez. Mettez un casque, car de près les battements penchent du côté où le silure se cache.",
  "Il faut ensuite lui toucher la queue, en l’approchant par derrière, bien dans l’axe. Sinon…",
  "Vous choisissez entre trois niveaux : Facile, Moyen et Difficile. Plus c’est difficile, plus il faut rester dans l’axe."]],
 ["preuve","Mesuré, calculé ou supposé","fiabilité confiance preuve mode d’emploi",[
  {t:[["Ce que vous voyez","D’où cela vient","Ce que cela vaut"],["Le fond","Le Service public de Wallonie l’a relevé au sonar.","Il est mesuré, à la date du relevé."],["Le courant","La page le calcule sur ce fond, avec les débits mesurés.","C’est une tendance."],["Les carnassiers","La page applique des règles de pêche et des observations.","C’est une hypothèse."],["La réglementation","Elle vient de la carte officielle de la pêche.","Elle est officielle, à la date indiquée."]]},
  "Chaque vue a aussi son propre mode d’emploi, plus long, avec les études et les limites de chaque calcul. Touchez les trois points, puis Aide : il vous attend tout en bas."]]]},
{id:"debits",t:"Débits",s:"Outil permettant d’analyser l’état des rivières : débit, montée, décrue.",d:"Débits lit en direct la Meuse, la Sambre et l’Eau d’Heure, et les compare au débit normal de la saison. La page vous dit en un mot si l’eau monte, descend ou ne bouge pas. C’est la première chose à regarder pour lire l’eau avant de partir. La météo de 17 h est écrite en dessous.",page:"debits",r:[
 ["indice","L’indice et la courbe","fois débit normal dix jours m3/s monte baisse",[
  {img:"debits",a:"La page Débits : l’indice, l’état, la courbe de dix jours et les trois rivières"},
  {l:["**L’indice** est le débit du moment, divisé par le débit normal à cette date. Il vaut 1 quand le débit est normal, 0,5 quand il est à la moitié et 2 quand il est au double. C’est la moyenne des trois rivières.","**L’état** tient en un mot, expliqué [[etats|juste après]].","**À droite de ce mot**, la page écrit l’écart en 24 h, ou le nom de la rivière concernée.","**La courbe** couvre dix jours. Le pointillé marque le débit normal, et le point marque le dernier relevé.","**Les trois rivières** ont chacune leur débit, en mètres cubes par seconde."]}]],
 ["etats","Ce que veut dire chaque mot","stable hausse baisse montée décrue idéal rapide rouge",[
  {t:[["Le mot","Ce qu’il veut dire"],["Stable","Le débit bouge de moins de 10 % en 24 h."],["En hausse, En baisse","Il bouge de plus de 10 %."],["Début de montée","L’eau vient de commencer à monter nettement."],["Montée","Elle monte pour le deuxième jour au moins."],["Début de décrue","Elle redescend : elle est 10 % sous son pic des dernières 24 h."],["Débit idéal","Une rivière atteint ou dépasse le débit que l’auteur préfère : 440 m³/s sur la Meuse, 49 sur la Sambre et 6,8 sur l’Eau d’Heure."],["Montée rapide","Le débit a pris plus de 50 % en 12 h. Toute la page devient rouge, et le débit de la rivière concernée s’écrit en jaune."]]},
  "Une rivière qui monte est souvent le bon moment : voyez [[monte|où aller]]. En **montée rapide**, elle peut aussi vous surprendre. Restez loin du bord et gardez une sortie derrière vous."]],
 ["meteo","La météo de 17 h","vent pression pluie soleil ressenti",[
  "Le bas de la page donne la météo de 17 h dans la région de Charleroi. C’est celle d’aujourd’hui, puis celle de demain une fois 17 h passé.",
  "Vous y lisez la température ressentie, le vent, la pression et sa tendance sur 24 h, puis les précipitations de 16 à 19 h. La page donne aussi l’heure du lever et du coucher du soleil."]],
 ["sourcesd","D’où viennent les chiffres","SPW Chooz Landelies Jamioulx actualiser panne",[
  "Le Service public de Wallonie publie les débits de la Meuse à Chooz, de la Sambre à Landelies et de l’Eau d’Heure à Jamioulx. La page les lit à l’ouverture, quand vous y revenez, puis toutes les dix minutes. Le bouton à droite de l’indice les relit tout de suite.",
  "Quand la page écrit « Relevé indisponible » ou « Prévision indisponible », c’est que le service ne répond pas. Elle réessaie toute seule."]]]},
{id:"roadbook",t:"Roadbook",s:"Outil permettant de planifier une sortie : spots, horaires, GPS, alertes.",d:"Le Roadbook est l’outil de planification : il prépare la journée la veille, seul ou à plusieurs. Il propose les spots selon les débits, calcule les horaires et les trajets, lance le GPS d’un spot à l’autre et vous prévient quand il faut partir.",page:"roadbook",r:[
 ["principe","Le principe, en une minute","planification planifier onglets préparer programme réglages",[
  {n:["Dans l’onglet **Préparer**, choisissez le jour, le poisson et le départ.","La rivière à choisir d’abord est en tête. Touchez-la, ou cadrez la carte vous-même, puis touchez « Trouver les spots ici ».","Cochez ou décochez les spots, ajoutez les vôtres, puis touchez « Faire le programme ».","L’onglet **Programme** vous donne les heures, les trajets et le GPS. Changez-y ce que vous voulez.","Touchez « Envoyer le lien » : vos amis ouvrent le même programme, sans compte."]},
  "Tout le programme tient dans le lien. Vous pouvez le rouvrir, le modifier et le renvoyer."]],
 ["jour","Le jour, les heures et le poisson","date fermeture au mieux sandre perche brochet silure leurres",[
  "Les trois boutons du haut ouvrent chacun une feuille.",
  {l:["**Le jour** règle la date, l’heure de la première ligne et celle de la fin. La feuille rappelle les heures permises ce jour-là, et signale les jours fériés.","**Le poisson** règle ce que vous cherchez. « Au mieux » choisit, spot par spot, celui que les conditions favorisent. Vous pouvez aussi choisir le sandre, la perche, le brochet ou le silure. La page refuse un poisson dont la pêche est fermée ce jour-là, et donne sa date de réouverture.","**Le départ** règle le trajet et les arrêts : voyez [[depart|la rubrique suivante]]."]},
  "Du 1er février au premier samedi de juin, un avertissement rappelle que les leurres et les poissons-appâts sont interdits. Le Roadbook ne propose alors que le silure, au ver."]],
 ["depart","Départ, pêcheurs, café, plein, repas","village position arrêt essence",[
  {img:"rb-2",a:"La feuille Départ : village, café, plein, repas, nombre de pêcheurs"},
  {l:["Tapez votre ville ou votre village. Le viseur, juste à côté, prend le village le plus proche de votre position.","Choisissez **Café**, **Plein** ou **Repas** si vous voulez vous arrêter. La page cherche l’arrêt sur votre trajet. Elle donne le vrai détour en minutes, et l’horaire du commerce quand elle le connaît.","Indiquez le nombre de **pêcheurs**, de un à neuf, pour partager les frais de route."]},
  "Vous pouvez aussi laisser le départ vide. Le programme se fait quand même, sans trajet d’approche ni café."]],
 ["eau","Choisir l’eau et la zone","rivière carte photo zones interdites conseil",[
  {img:"rb-1",a:"L’onglet Préparer : les rivières classées et la carte"},
  "La page classe les rivières à moins de 70 km du départ, selon les débits et le poisson choisi. Chacune porte son débit et son état, et une rivière qui monte très vite s’affiche sur fond rouge. Touchez une rivière, et la carte y va. Vous pouvez aussi cadrer la carte vous-même.",
  "Le bouton **Photo** montre la vue aérienne. Quand vous approchez, tous les spots connus apparaissent en petits points. Les zones interdites sont assombries et entourées d’un pointillé clair. Touchez un point pour lire sa fiche et l’ajouter."]],
 ["trouver","Trouver les spots","proposer autres cocher calculés",[
  {img:"rb-3",a:"Les spots proposés, numérotés, à cocher"},
  "**Trouver les spots ici** propose les meilleurs spots du cadre, espacés et variés. Chaque fiche dit ce qu’il y a sous l’eau, la rive, la profondeur, la distance au bord, le poisson à chercher et le temps de route. La page coche les premiers d’office, selon la durée de la sortie. **En voir d’autres** en ajoute.",
  "La page choisit parmi 1 283 spots, calculés sur le relevé du fond. Elle lit l’eau d’après les débits : elle préfère les darses et les bordures quand l’eau monte, les cassures et les fosses quand elle est basse. Ces spots n’ont pas encore été vérifiés sur place."]],
 ["messpots","Ajouter ses propres spots","coordonnées coller repères carte",[
  "Vous avez trois façons d’ajouter un spot :",
  {l:["Touchez « Roadbook » dans la Carte ou dans une vue 3D ([[versroadbook|voir comment]]).","Touchez **Ajouter mon spot**, puis collez des coordonnées, un lien Google Maps, ou plusieurs lignes « nom : latitude, longitude ».","Gardez le doigt sur la carte du Roadbook."]},
  "Un spot décoché reste dans la liste."]],
 ["programme","Lire et changer le programme","étape durée remplacer retirer plus tôt plus tard",[
  {img:"rb-4",a:"Le programme : départ, trajet, café, premier spot"},
  "Le haut de l’onglet donne l’heure de départ, le nombre de spots, les kilomètres et le coût par pêcheur, puis la carte du trajet. En dessous, chaque étape a sa case : vous lisez l’heure et la distance à gauche, et ce que vous y faites à droite.",
  {l:["**Moins** et **plus** changent la durée, par quarts d’heure. Le reste de la journée suit.","**« Accès, règles, changer »** ouvre les autres choix : un autre spot, pas d’accès, plus tôt, plus tard ou retirer.","**Un arrêt** peut être remplacé par un autre, ou durer cinq minutes de plus ou de moins.","**Proposer un spot de plus** se trouve sous la dernière étape.","**À prendre** donne la liste du matériel, selon le poisson, la météo et l’état de l’eau."]}]],
 ["fiche","Quoi faire ici","leurre technique où avec comment sinon",[
  {img:"rb-5",a:"La fiche Quoi faire ici, pour le sandre"},
  "Chaque spot porte une fiche en quatre lignes. Elle vous dit **où** lancer, **avec** quoi, **comment**, et quoi faire **sinon**. Elle change avec le poisson, le débit et la saison."]],
 ["gps","Le GPS","waze google maps plans navigation",[
  "Le bouton **GPS** de chaque étape ouvre la navigation vers l’accès du spot, et non vers le milieu de l’eau. La première fois, choisissez Waze, Google Maps ou Plans. Vous pourrez changer ce choix dans Réglages. Le bouton du bas de l’écran lance l’étape suivante."]],
 ["envoyer","Envoyer le programme","partager lien texte calendrier note équipe",[
  {img:"rb-6",a:"Partager : mot pour l’équipe, lien, texte, calendrier, alertes"},
  {l:["**Envoyer le lien** partage le programme complet. Si vos amis le changent, ils ont leur propre version, et la vôtre ne bouge pas.","**Copier le texte** donne les étapes et les heures, à coller dans une discussion.","**Mettre dans le calendrier** crée une ligne par étape, avec une alarme avant chaque départ.","**Mot pour l’équipe** sert à noter le rendez-vous et qui prend quoi. Il voyage avec le lien."]}]],
 ["alertes","Les alertes de départ","ntfy sonner téléphone notification prévenir",[
  "Votre téléphone sonne avant chaque changement de spot, même quand la page est fermée.",
  {n:["Installez l’application gratuite **ntfy**, depuis l’App Store ou Google Play.","Dans le Roadbook, copiez le nom du canal, sous « Alertes de départ ».","Dans ntfy, ajoutez un abonnement et collez ce nom.","Dans le Roadbook, touchez **Tester**. Si le téléphone reçoit le message, touchez **Programmer les alertes**."]},
  "Vos amis reçoivent les mêmes alertes s’ils s’abonnent au même canal. Si vous changez le programme, les alertes suivent. Le service ntfy les accepte trois jours à l’avance au plus."]],
 ["jourmeme","Le jour même","compte à rebours partir quart d’heure",[
  "En haut du programme, un encadré vous dit où vous en êtes. Il compte le temps avant le départ, puis avant le prochain changement de spot.",
  {l:["Touchez **15 min de plus** quand cela mord et que vous voulez rester.","Touchez **Partir** quand vous voulez vous en aller plus tôt. La suite se recale, et l’heure de fin tient."]}]],
 ["avis","Les avertissements","débit changé heure légale montée",[
  "La page vous prévient dans quatre cas :",
  {l:["**La rivière monte très vite.** L’avertissement s’affiche en rouge. C’est [[monte|le bon moment]], mais restez loin du bord et gardez une sortie derrière vous.","**Le débit a changé depuis le plan.** La page vous propose de revoir les spots.","**La fin dépasse l’heure légale, ou celle que vous avez choisie.** Touchez **Rééquilibrer les durées** pour répartir le temps.","**La journée compte trop d’étapes.** Retirez un spot, ou finissez plus tard."]}]],
 ["reglages","Réglages","consommation carburant marge rappel canal retenir",[
  {img:"rb-7",a:"L’onglet Réglages du Roadbook"},
  "L’onglet **Réglages** adapte le Roadbook à vos habitudes :",
  {l:["Choisissez l’application GPS, le rappel avant chaque départ et la marge pour ranger et charger.","Réglez la durée du café et du repas, la consommation de la voiture et le prix du carburant.","Notez votre canal ntfy.","Activez **Retenir mon départ et mon canal** pour les retrouver la prochaine fois. Ils restent sur ce téléphone."]}]],
 ["limitesrb","Ce qu’il ne sait pas","bouchons travaux accès vérifier",[
  {l:["Le Roadbook ignore les bouchons et les travaux. Les temps de route sont ceux d’une route libre.","Il ignore l’état des chemins, des barrières et des parkings. Le bouton « Pas d’accès » remplace un spot en deux touches.","Il ignore les fermetures exceptionnelles de la pêche. Consultez la [[>loi|législation]].","Il ne connaît pas la météo au-delà de deux semaines environ."]}]]]},
{id:"filon",t:"Filon",s:"Hebdomadaire permettant de choisir le jour, le poste et le leurre.",d:"Filon suit la semaine qui vient, jour par jour. Chaque numéro vous apprend à lire l’eau d’un type de poste, présente un leurre et compare quatre idées reçues à des études scientifiques. Un dossier par mois creuse un seul sujet.",page:"filon",r:[
 ["parution","Quand il paraît","dimanche numéro",[
  "Un nouveau numéro paraît chaque dimanche soir, à la même adresse. Le premier dimanche du mois, il ouvre un nouveau dossier."]],
 ["semaine","Semaine","jours débit prévu sable erreur rouge",[
  {img:"filon-2",a:"La semaine : huit jours, avec la Sambre et la Meuse dessinées à droite"},
  "La page montre huit jours, avec le temps, l’état de l’eau et le débit prévu. À droite, elle dessine les deux rivières : plus le lit est large, plus le débit est fort. L’eau montre le débit mesuré, puis estimé. Le sable montre jusqu’où il peut aller avec l’erreur habituelle.",
  "Le jour écrit en couleur sable est celui où une rivière doit se mettre à monter. Touchez un jour pour l’ouvrir dans le Roadbook. La couverture devient rouge quand une rivière monte très vite."]],
 ["conseils","Poste, Heure, Leurre","conseil eau dort monte",[
  {l:["**Poste** présente un type d’endroit, et vous explique comment le reconnaître et le pêcher.","**Heure** vous dit quand pêcher cette semaine, et rappelle les heures permises aujourd’hui.","**Leurre** présente un leurre, ses tailles et ses poids."]},
  "Poste et Leurre donnent chacun deux conseils : l’un vaut « tant que l’eau dort », l’autre « dès qu’elle monte »."]],
 ["vraifaux","Vrai ou faux","quiz idées reçues études score",[
  "Cette rubrique vous soumet quatre idées reçues. Répondez, puis lisez ce qu’en dit une étude scientifique, dont le lien est donné. Votre score s’affiche à la fin."]],
 ["dossier","Dossier et partage","mensuel lire partager",[
  "Le **dossier** du mois creuse un seul sujet. Touchez « Lire le dossier » pour le déplier. Touchez **Partager ce numéro** pour envoyer le lien."]]]},
{id:"demande",t:"Demande",s:"Formulaire permettant de demander la 3D d’un nouvel endroit.",d:"Demande sert à obtenir la carte du fond et la 3D d’un endroit qui ne les a pas encore. Un point GPS suffit, et la file d’attente vous dit où en est chaque demande.",page:"demande",r:[
 ["demander","Demander une vue 3D","formulaire point gps prénom note",[
  {img:"demande",a:"Le formulaire de demande"},
  "Le plus simple est de partir de la [[ouvrir3d|Carte]]. Approchez de l’endroit, puis touchez « Demander la 3D ici » : le point est déjà rempli. Ajoutez votre prénom, une note si vous voulez, puis envoyez.",
  "La 3D est possible sur les voies navigables et sur cinq lacs : Eau d’Heure, Gileppe, Eupen, Nisramont et Ry de Rome. La page vous prévient si le point est trop loin de l’eau, ou si la latitude et la longitude sont inversées."]],
 ["file","Suivre sa demande","attente cours prête",[
  "La file d’attente se trouve sous le formulaire. Votre demande passe par quatre états : elle est envoyée et doit être approuvée, puis elle attend, puis elle est en cours, et enfin elle est prête, avec son lien.",
  "Si vous lisez « pas de relevé », c’est que personne n’a mesuré le fond à cet endroit."]]]},
{id:"loi",t:"Législation",s:"Outil permettant de vérifier ce qui est permis, jour par jour.",d:"Législation vous dit ce qui est ouvert, limité ou fermé un jour donné, dans les trois zones de pêche de Wallonie. Les règles complètes suivent, avec leurs sources officielles.",page:"legislation",r:[
 ["etatjour","Lire l’état du jour","ouvert fermé limite couleurs heures calendrier date",[
  "La page s’ouvre sur la date d’aujourd’hui et sur les heures où la pêche est permise. Chaque poisson a ensuite sa ligne, et les leurres ont la leur. Une barre y résume toute l’année :",
  {l:["**Le bleu** veut dire que la pêche est ouverte.","**Le sable** veut dire qu’elle est ouverte avec une limite, écrite à côté.","**Le gris foncé** veut dire qu’elle est fermée."]},
  "Un trait marque le jour choisi. Touchez **Autre jour** pour vérifier une autre date, puis **Aujourd’hui** pour revenir."]],
 ["zonesloi","Choisir sa zone","eaux calmes mixtes vives meuse sambre canal ruisseau",[
  "Les dates changent d’une zone à l’autre. Choisissez la vôtre avant de lire :",
  {l:["**Les eaux calmes** regroupent la Meuse, la Sambre, l’Escaut, la Lys, les canaux et les grands lacs.","**Les eaux mixtes** regroupent notamment l’Eau d’Heure, l’Ourthe après Nisramont, la basse Lesse, la Semois et le Viroin.","**Les eaux vives** regroupent les autres rivières et les ruisseaux."]}]],
 ["regles","Trouver une règle","taille nombre leurre appât hameçon interdit permis nuit fermeture contact",[
  "Les rubriques suivent l’état du jour. Elles donnent les tailles et le nombre de poissons, les leurres et les appâts, les lieux interdits, les règles des darses, le transport, le permis, la nuit, les fermetures et les personnes à appeler.",
  "Ce résumé vous aide à vous y retrouver, mais seuls les textes officiels font foi. La date de la dernière relecture est écrite tout en bas de la page."]]]},
{id:"aide",t:"En cas de souci",s:"Ce qui peut coincer, et les mots à connaître.",r:[
 ["blanc","Une page reste blanche ou charge sans fin","bug lente recharger",[
  "Rechargez d’abord la page. Si rien ne change, ouvrez le lien dans Safari ou Chrome, plutôt que dans l’application où vous l’avez reçu. La première ouverture demande une bonne connexion, car la Carte et les vues 3D chargent de grandes images."]],
 ["perdus","Mes repères ont disparu","effacés navigation privée",[
  "Vos repères sont liés à un navigateur, sur un appareil. Vous ne les verrez pas en navigation privée, dans un autre navigateur ou sur un autre téléphone. S’ils ont été effacés avec les données du navigateur, seule une copie les ramène. Faites-en une de temps en temps avec [[reperes|« Copier mes repères »]], et gardez-la dans vos notes."]],
 ["lente","La 3D rame ou s’arrête","lent batterie ordinateur",[
  "Fermez les autres onglets, puis rouvrez la vue. Un téléphone ancien, ou en économie d’énergie, peut peiner. Sur un ordinateur, la 3D demande un navigateur récent."]],
 ["muette","L’alerte n’a pas sonné","ntfy notification silencieux",[
  "Vérifiez ces points l’un après l’autre :",
  {l:["Le nom du canal doit être le même, à la lettre près, dans le Roadbook et dans ntfy.","Les réglages du téléphone doivent permettre les notifications de ntfy.","Les modes Concentration et Ne pas déranger peuvent les couper.","Le service ntfy refuse une alerte à plus de trois jours. Programmez-la plus tard."]},
  "Vous pouvez aussi vous passer de cette application : « Mettre dans le calendrier » pose les mêmes alarmes."]],
 ["position","« Ma position » ne répond pas","gps refusé",[
  "Votre navigateur doit avoir le droit de lire la position. Si vous l’avez refusé une fois, rétablissez-le dans ses réglages, ou tapez simplement votre village."]],
 ["mots","Les mots du manuel","glossaire définition bief étiage médian darse noue perré",[
  {l:["**Lire l’eau**, c’est deviner où se tient le poisson d’après la surface, le fond et le courant.","Un **bief** est la partie d’une voie d’eau entre deux écluses ou deux barrages.","Une **cassure** est un endroit où le fond descend d’un coup.","Une **darse** est un bassin creusé à côté de la rivière, pour les bateaux.","Une **noue** est un bras calme relié à la rivière.","Une **fosse** est un endroit nettement plus creux que ce qui l’entoure.","Un **perré** est une berge couverte de pierres.","Le **débit** est l’eau qui passe chaque seconde, en mètres cubes (m³/s).","Le **débit normal** est le débit habituel à cette date, d’après les relevés depuis 2021.","L’**étiage** désigne les eaux les plus basses.","Le **fond médian** est le niveau que la moitié du fond dépasse.","Le **lit principal** est le cours de la rivière, sans les darses, les noues et les bras morts.","Le **relevé** est la mesure du fond, avec un point tous les 50 cm."]}]]]}
]};
