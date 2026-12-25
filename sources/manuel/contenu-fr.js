/* Manuel d'utilisation, français. Une partie : id, t le titre, s ce que l'outil permet de faire (« Outil permettant de… », deux lignes sur un téléphone), d la même chose développée, page la page qu'elle décrit, r ses rubriques. Son bandeau est bandes/<id>.webp.
   Une rubrique : [id, titre, mots pour la recherche, contenu]. Un contenu est un texte, {h:"sous-titre"}, {l:[…]} une liste, {n:[…]} des étapes, {t:[[…],…]} un tableau, {img:"nom",a:"ce que montre la capture"}.
   **gras** dans un texte ; [[id|mots]] renvoie à une autre rubrique, [[>page|mots]] à une page (liste PAGES de page.js). Toute page modifiée met à jour ce fichier et contenu-en.js. */
const FR={loc:"fr-BE",titre:"Manuel d’utilisation",sous:"Toutes les fonctions, page par page.",cherche:"Chercher dans le manuel",ex:"fosse, repère, alerte…",rien:"Rien sous ce mot. Essayez plus court : fosse, repère, débit, alerte.",trouve:n=>n+(n>1?" rubriques":" rubrique"),effacer:"Effacer la recherche",agrandir:"Agrandir",fermer:"Fermer",veux:"Je veux",ouvrir:"Ouvrir la page",
veuxL:[["pas","préparer une sortie de A à Z"],["monte","savoir où aller quand l’eau monte"],["fosses","trouver les creux et les cassures"],["indice","savoir si la rivière monte"],["versroadbook","envoyer mes repères dans le Roadbook"],["courant","voir où passe le courant"],["alertes","être prévenu quand partir"],["envoyer","envoyer le programme à mes amis"],["demander","demander la 3D d’un endroit"]],
pied:"Manuel à jour au 25 décembre 2026. Il suit chaque changement des pages.",
parties:[
{id:"debut",t:"Bien commencer",s:"À quoi servent les pages, et dans quel ordre.",r:[
 ["but","À quoi sert Science & Pêche","objectif idée auteur outil",[
  "Science & Pêche vous est offert par Clément. Au bord de l’eau, on ne voit ni le fond, ni ce que fait le courant en dessous. Ces pages répondent avant le départ :",
  {l:["**Carte** : outil permettant d’explorer le fond des rivières, des canaux et des lacs de Wallonie.","**Vues 3D** : outil permettant de lire un poste sous l’eau, avant d’y aller.","**Débits** : outil permettant d’analyser l’état des rivières, et de savoir si elles montent.","**Roadbook** : outil permettant de planifier une sortie, avec le GPS et les alertes.","**Filon** : hebdomadaire permettant de choisir le jour, le poste et le leurre.","**Législation** : outil permettant de vérifier ce qui est permis, jour par jour."]},
  "Le fond est mesuré. Le courant est calculé. La place du poisson est une hypothèse. C’est un outil pour choisir où lancer, pas une promesse de prise."]],
 ["pas","Une sortie, pas à pas","préparer soirée ordre étapes",[
  {n:["**Débits.** Regardez l’état de la rivière. **Si l’eau monte, allez-y** : c’est souvent le meilleur moment, surtout pour le sandre et le silure.","**Carte.** Touchez la rivière, approchez, et cherchez les endroits intéressants. [[monte|L’eau monte]] : là où le calme touche le courant. [[basse|L’eau est basse]] : les creux, en bleu foncé, et les cassures, là où le bleu passe au rouge.","**Carte 3D**, si le bouton s’affiche. Touchez Fosses, puis Coupe. Passez en 3D et videz la rivière.","**Le poste vous plaît ?** Appui long dessus, puis « Garder comme repère » ou « Roadbook ».","**Roadbook**, l’outil de planification. Choisissez le jour, le départ et le poisson. Cochez vos spots, ajoutez ceux que la page propose, puis « Faire le programme ».","**Partagez.** « Envoyer le lien » à vos amis, puis « Programmer les alertes ».","**Le jour même**, le Roadbook compte le temps qui reste et ouvre le GPS vers le spot suivant.","**Au retour**, notez la date, le débit, l’endroit et la prise. C’est ce qui dit si le poste était bon."]}]],
 ["monte","L’eau monte : où aller","crue montée rapide rivière carte darse noue port contre-courant bordure confluence île sandre silure",[
  "N’évitez pas une rivière qui monte. Le plein courant devient trop dur à tenir : le petit poisson le quitte pour le bord et les zones calmes, et les carnassiers le suivent. Le poisson se regroupe donc à quelques endroits, et la Carte aide à les trouver.",
  {h:"Ce qu’il faut chercher sur la Carte"},
  {l:["**L’entrée d’une darse, d’un port ou d’une noue.** Pêchez d’abord le goulet, où le courant frotte l’eau calme, puis l’intérieur.","**Une confluence.** La bande où les deux eaux se frottent, du côté de la rivière la plus lente.","**L’aval d’une pointe, d’une île, d’une pile de pont ou d’une péniche.** L’eau y ralentit : longez la limite avec le courant.","**Un creux dans la berge**, même de quelques mètres.","**L’intérieur d’un virage**, là où le courant faiblit.","**La bordure**, à 2 à 5 m du bord, le long d’un mur ou d’un perré."]},
  {t:[["La rivière","Où pêcher"],["Elle commence à monter","Bordures, contre-courants, sorties de darse, confluences. Le meilleur moment pour le sandre et le silure"],["Elle monte vite, ou depuis deux jours","Les mêmes endroits, plus près du calme. Le silure reste actif au bord du courant fort"],["Elle est au plus haut","Les abris les plus calmes, et l’extrême bordure, parfois dans moins d’un mètre d’eau"],["Elle commence à redescendre","Les bordures, puis les sorties des zones calmes"]]},
  "Le brochet et la perche se mettent au calme : darses, anses, contre-courants.",
  "**Restez en retrait du bord et gardez une sortie derrière vous** : la berge glisse et du bois dérive. En Meuse et en Sambre, un poisson pris dans une darse, une noue ou un port se relâche ([[>loi|règles]]).",
  "Ce sont des règles de pêche et des observations de l’auteur, pas des mesures."]],
 ["basse","L’eau est basse ou stable : où aller","étiage normal relief cassure fosse chenal pile de pont ombre",[
  "Le courant est faible : le poisson se cale sur le relief. C’est là que les couleurs de la Carte servent le plus.",
  {l:["**Rivière basse** : les cassures, les fosses, le bord du chenal, les piles de pont, les zones d’ombre. En eau très froide, dans les fosses.","**Débit normal** : derrière ce qui dépasse, comme une pointe, une île, une pile de pont ou une cassure."]},
  "Commencez par la bordure à vos pieds, avec un lancer le long de la berge. Sans touche en 20 à 30 minutes, changez de technique avant de changer de poste. Le Roadbook dit [[fiche|avec quoi et comment]], spot par spot."]],
 ["accueil","La page d’accueil","quatre blocs débit normal terre cuite sources",[
  {img:"accueil",a:"La page d’accueil sur un téléphone, avec ses quatre blocs"},
  "Chaque bloc ouvre sa page. En bas : ce manuel, la législation et les sources des données.",
  "Le bloc Débits montre dix jours de rivière. L’eau occupe les dernières 24 heures ; le lit est large quand le débit est fort. « 0,5 fois le débit normal » veut dire que la Meuse, la Sambre et l’Eau d’Heure coulent, en moyenne, à la moitié de leur débit habituel à cette date. Le relevé se met à jour chaque matin vers 6 h 30 ; la page Débits, elle, lit en direct.",
  "Le bloc devient terre cuite dans un seul cas : une rivière monte très vite."]],
 ["langue","Langue et retour à l’accueil","français anglais FR EN maison",[
  "**FR EN**, en haut à droite de chaque page, change la langue. Le choix fait à l’accueil suit dans Débits, Roadbook, Filon, Demande, Législation et ce manuel. La Carte et les vues 3D gardent chacune le leur.",
  "**Science & Pêche**, en haut à gauche, ramène à l’accueil."]],
 ["ecran","Mettre une page sur l’écran du téléphone","icône raccourci ajouter écran d’accueil iPhone Android",[
  {l:["**iPhone** : ouvrez la page dans Safari, touchez Partager, puis « Sur l’écran d’accueil ».","**Android** : ouvrez la page dans Chrome, touchez les trois points, puis « Ajouter à l’écran d’accueil »."]}]],
 ["prive","Ce qui reste dans votre téléphone","données confidentialité vie privée spots secrets",[
  "Aucun compte. Vos repères, vos réglages et la langue restent dans votre navigateur. Personne ne voit vos spots tant que vous n’envoyez pas un lien.",
  "Pour travailler, les pages demandent quelques données à d’autres services :",
  {l:["le calcul d’itinéraire (OSRM) reçoit les points du trajet ;","la météo (Open-Meteo) reçoit leur position, à un kilomètre près ;","les fonds de carte viennent d’OpenStreetMap et du Service public de Wallonie ;","les alertes passent par ntfy, sur un canal que vous seul connaissez ;","une demande de 3D envoie à l’auteur le point, le nom de l’endroit, votre prénom et votre note."]}]]]},
{id:"carte",t:"Carte",s:"Outil permettant d’explorer le fond des rivières, des canaux et des lacs.",d:"La Carte montre le fond de l’eau vu du ciel, partout où il a été relevé en Wallonie : où il est creux, où il casse, où il remonte. On y cherche un endroit, on y garde ses repères, on les envoie au Roadbook, et l’on y ouvre les vues 3D.",page:"carte",r:[
 ["deplacer","Se déplacer","zoom glisser pincer toucher gestes",[
  {l:["**Toucher** un cours d’eau, un canal ou un lac : la carte y va. Toucher l’eau encore une fois approche, puis une dernière fois montre le fond de près.","**Glisser** d’un doigt déplace la carte. **Écarter deux doigts** approche, les resserrer éloigne. Toucher deux fois de suite approche aussi.","Sur ordinateur : la molette pour approcher, les quatre touches de direction pour se déplacer."]},
  "En bas de la carte entière, « Cours d’eau », « Canaux » et « Lacs » éclairent une seule famille. Bleu clair : les cours d’eau. Orange : les canaux. Vert : les lacs.",
  "Le nom sous le titre est celui du **bief** au centre de l’écran : la partie d’une voie d’eau entre deux écluses ou deux barrages."]],
 ["couleurs","Lire les couleurs","bleu rouge blanc fond médian légende profondeur échelle",[
  {img:"carte-2",a:"La Meuse entre Anseremme et Dinant, le fond en couleurs"},
  "Les couleurs apparaissent en approchant. Elles ne donnent pas la profondeur : elles comparent chaque endroit au **fond médian** du bief, le niveau que la moitié du fond dépasse.",
  {l:["**Blanc** : au niveau du fond médian.","**Bleu** : plus bas, donc plus d’eau. Bleu foncé : un creux, une fosse, le chenal.","**Rouge** : plus haut, donc moins d’eau. Les bords, les talus, les hauts-fonds.","**Le passage rapide du bleu au rouge** : une cassure, souvent le meilleur endroit à longer."]},
  "La légende, sous le titre, donne l’échelle de l’endroit regardé : 1,5 m de part et d’autre au plus, et jusqu’à 50 cm quand le fond est plat et que vous êtes près. Elle change d’un lac à l’autre.",
  "La profondeur exacte se lit dans les [[mesurer|vues 3D]]."]],
 ["limites","Ce que la carte ne dit pas","relevé date vase cailloux précision",[
  {l:["Le relevé du Service public de Wallonie donne une mesure tous les 50 cm. Plus petit que 50 cm, tout est dessiné pour l’œil : cailloux, grain, reflets.","Le grain ne dit pas si le fond est dur ou vaseux.","Le relevé publié est daté du 23 mai 2023 : une crue a pu déplacer le fond depuis.","Sans couleur, il n’y a pas de relevé.","À une écluse ou à un barrage, la couleur change d’un coup : le bief suivant a son propre fond médian."]}]],
 ["chercher","Chercher un endroit","ville écluse barrage coordonnées Google Maps lien",[
  {img:"carte-5",a:"La recherche du mot Dinant"},
  "Touchez **Chercher**. Avant de taper, la page montre la liste des cours d’eau, des canaux et des lacs, avec leur longueur et leur nombre de biefs. Tapez ensuite une ville, un village, une écluse, un barrage, un bief ou un lac.",
  {l:["Des coordonnées marchent aussi : 50.3637, 4.3331 ou 50°21'49\"N 4°19'59\"E.","Un lien Google Maps complet marche. Un lien court (maps.app.goo.gl) ne contient pas les coordonnées : ouvrez-le, puis copiez l’adresse entière ou les coordonnées."]}]],
 ["point","Point GPS : l’appui long","coordonnées copier garder position",[
  {img:"carte-3",a:"La fiche d’un point : coordonnées, Copier, Garder comme repère, Roadbook"},
  "Appuyez une seconde sur la carte. Une croix marque l’endroit, et sa fiche s’ouvre :",
  {l:["**Copier** met les coordonnées dans le presse-papiers.","**Garder comme repère** demande un nom, puis range le point dans « Mes repères ».","**Roadbook** ouvre le programme avec ce point déjà coché.","**Fermer** retire la croix."]}]],
 ["reperes","Mes repères","liste renommer supprimer copier coller sauvegarder",[
  {img:"carte-4",a:"La liste des repères, avec Aller, Copier, Roadbook et Supprimer"},
  "**Mes repères**, en bas à gauche, montre tous les points gardés.",
  {l:["Touchez un nom pour le changer.","**Aller** y ramène la carte. **Copier** donne ses coordonnées. **Supprimer** l’efface.","**Copier mes repères** donne la liste en texte, un repère par ligne. Gardez-la dans vos notes : c’est votre copie de secours.","**Coller des repères** remet une liste copiée, la vôtre ou celle d’un ami."]},
  "Les repères vivent dans ce navigateur seulement. Ils disparaissent si vous effacez ses données. Ceux de la Carte et ceux des vues 3D sont rangés à part."]],
 ["versroadbook","Envoyer ses repères dans le Roadbook","spots marqués transférer programme planification",[
  "Le Roadbook, l’outil de planification, reprend vos repères comme spots de la sortie.",
  {l:["**Un seul** : bouton « Roadbook » sur la fiche du point, ou à côté du repère dans la liste.","**Tous** : dans « Mes repères », touchez « Tous dans le Roadbook » (60 au plus).","**Depuis une vue 3D** : appui long sur le poste, puis « Roadbook »."]},
  "Ils arrivent sous « Les spots », avec leur nom. S’ils tiennent dans la journée, ils sont cochés d’office ; sinon, cochez ceux de la sortie. Chaque point suit les débits de la rivière la plus proche, à moins de 400 m."]],
 ["ouvrir3d","Ouvrir la 3D, ou la demander","bouton carte 3D à venir",[
  "Quand vous êtes assez près d’un endroit qui a sa vue 3D, **Carte 3D** s’affiche en bas de l’écran. Ailleurs, la page écrit « 3D à venir » : **Demander la 3D ici** ouvre le formulaire, avec le point déjà rempli."]]]},
{id:"v3d",t:"Vues 3D",s:"Outil permettant de lire un poste sous l’eau : fosses, coupes, courant.",d:"Les vues 3D vident la rivière et montrent le fond mesuré, à plat puis en relief : les fosses, les cassures, la pente des berges. On s’y déplace comme en nageant. À Namur, elles montrent aussi le courant et les endroits les plus probables pour les carnassiers.",r:[
 ["ou3d","Où elles existent","Sambre Blaton Ath Péronnes Mons Namur liste biefs",[
  {l:["[[>namur|Confluence de la Sambre et de la Meuse]], à Namur : la plus complète, avec le courant, les carnassiers et l’analyse automatique.","[[>sambre|Sambre]] : ses dix-huit biefs, de la frontière à Namur.","[[>canaux|Canal Blaton-Ath]] : ses vingt et un biefs, et une [[>blaton|vue à part]] à Blaton.","[[>canaux|Canal Nimy-Blaton-Péronnes]] : ses trois biefs.","[[>canaux|Grands Larges]] de Mons et de Péronnes."]},
  "Le plus simple est d’y entrer par la [[>carte|Carte]], à l’endroit voulu. Les biefs longs sont coupés en parties : dans les trois points, **Amont** et **Aval** passent à la partie voisine."]],
 ["entrer","Passer de la carte à la 3D","plonger retour",[
  "Chaque vue a deux écrans, **Carte** et **3D**, en haut à droite. La 3D s’ouvre au-dessus de ce que montrait la carte, puis descend. Au retour, la carte se recentre là où vous étiez.",
  "Touchez l’eau de la carte, puis **Plonger ici** : la 3D s’ouvre à cet endroit, à 2,5 m du fond."]],
 ["boutons","Les boutons de la carte","fosses zones couches coupe trois points œil légende échelle",[
  {img:"v3d-1",a:"La carte de la confluence de Namur, avec sa légende et ses boutons"},
  {l:["**Fosses** : les endroits nettement plus creux que le reste.","**Zones** : les endroits qui comptent, un mot chacun (confluence de Namur).","**Couches** : le courant, la réglementation (en rouge, là où la pêche est interdite) et vos repères.","**Coupe** : le profil du fond, d’une rive à l’autre.","**Trois points** : lignes de niveau tous les 50 cm, sources et limites, mode d’emploi, réglementation, langue, et Amont ou Aval sur les vues longues.","**Œil barré** : cache tous les mots pour ne laisser que la rivière. Le même bouton les ramène.","**Quatre coins**, une fois la carte agrandie : revient à la carte entière."]},
  "Des lignes de niveau serrées : une pente raide. Des lignes écartées : un fond plat."]],
 ["fosses","Fosses et creux","trou profondeur fond médian surface profil",[
  {img:"v3d-2",a:"Les fosses de la confluence, numérotées, avec leur profondeur"},
  "La page les cherche elle-même dans le relevé. Trois critères, partout les mêmes :",
  {l:["**Creuse** : au moins 20 % plus creux que le fond médian, et jamais moins de 50 cm.","**Assez grande** : 50 m² au moins.","**Fermée** : il faut remonter de 50 cm pour en sortir, de tous les côtés. Si un côté est ouvert, la page l’appelle un creux et le dessine en pointillé."]},
  "Touchez un nom, en bas ou sur la carte : profondeur, distance à la rive, surface et profil. **Plonger ici** ouvre la 3D au fond, **GPS** donne la position. Touchez le nom une seconde fois pour revenir à toutes les fosses. La page dit où le fond est creux, pas si le poisson y est."]],
 ["coupe","Coupe d’une rive à l’autre","profil cassure largeur",[
  {img:"v3d-3",a:"Une coupe de la Meuse, avec son profil et ses mesures"},
  "Touchez **Coupe**, puis l’eau : une ligne traverse au plus court et le profil s’affiche.",
  {l:["Tirez un des carrés blancs pour tourner la ligne. Touchez l’eau ailleurs pour couper ailleurs.","Au-dessus du profil : la largeur, le point le plus profond et la cassure la plus forte, avec leur distance à la rive.","Glissez le doigt sur le profil : le point suit sur la carte et la profondeur s’affiche.","Le pointillé est le fond médian. En orange, la cassure : les 4 m où le fond change le plus."]},
  "Les hauteurs sont étirées pour se lire sur un petit écran. Le facteur est écrit sous le profil."]],
 ["mesurer","Profondeur et point GPS","toucher appui long waze google maps plans roadbook coordonnées",[
  {img:"v3d-7",a:"La fiche Point GPS, avec Waze, Google Maps, Plans et Roadbook"},
  "**Toucher l’eau** donne la profondeur et l’écart avec le fond médian, puis **Plonger ici** et **Coupe ici**.",
  "**Appuyer longuement**, sur la carte ou en 3D, ouvre la fiche Point GPS :",
  {l:["**Copier** les coordonnées ; **Garder comme repère**, avec un nom ;","**Waze**, **Google Maps** ou **Plans** pour y aller ;","**Roadbook** pour l’ajouter à la sortie."]},
  "Pour revoir vos repères : Couches, puis Mes repères. Touchez-en un pour le renommer ou le supprimer."]],
 ["nager","Se déplacer en 3D","manette flèches regard petite carte hauteur inverser",[
  {img:"v3d-4",a:"La confluence en 3D, la rivière en train de se vider"},
  {l:["**La manette**, en bas à gauche : avancer, reculer, aller sur les côtés. Plus vous la poussez loin, plus vous allez vite.","**Les deux boutons de droite** : monter et descendre, de 40 cm du fond jusqu’à la vue aérienne.","**Glisser un doigt** : regarder autour de soi.","**Toucher deux fois** un endroit : vous y allez, à 2,5 m du fond.","**La petite carte**, en haut à droite : votre place et votre regard. Touchez-la pour vous rendre ailleurs.","**Les deux nombres**, en haut à gauche : la profondeur réelle sous vous, puis votre hauteur au-dessus du fond."]},
  "Dans les trois points : **Vue d’ensemble** et **Au fond**, deux points de vue tout faits, et **Inverser X** ou **Inverser Y** si le regard part du mauvais côté."]],
 ["eau3d","Vider la rivière, éclairer le fond","claire teintée vide lampe relief exagéré",[
  {l:["**Vide** : la rivière descend et disparaît. C’est le meilleur réglage pour lire le relief. Les endroits où l’eau reste en dernier sont les plus creux.","**Teintée** : proche de la réalité, 3 à 4 m de visibilité. **Claire** : tout se voit.","**Fosses** : l’eau ne reste que dans les fosses, à leur vrai niveau.","**Lampe**, dans les trois points : éclaire le fond devant vous."]},
  "Le relief est dessiné trois fois plus profond qu’il ne l’est, sinon un creux d’un mètre ne se verrait pas. Les chiffres affichés, eux, sont les vrais."]],
 ["visite","Visite et analyse automatique","guide film suivant précédent",[
  {img:"v3d-8",a:"L’analyse automatique arrêtée sur un endroit"},
  "**Visite** : la page présente l’endroit toute seule, en deux à trois minutes. La rivière se vide, les fosses passent une par une. Touchez l’écran pour prendre la main. **Reprendre la visite** repart d’où vous l’avez quittée ; **Visite depuis le début** est dans les trois points.",
  "**Analyse automatique** (confluence de Namur) : la page va aux endroits les plus probables pour les carnassiers, trois au plus par débit, et dit pourquoi en une phrase. **Précédent** et **Suivant** passent de l’un à l’autre ; Étiage, Normal, Crue et Grosse crue vont droit à ce débit. La croix arrête l’analyse."]],
 ["courant","Couches : le courant","traits lignes surface milieu fond contre-courant tendance",[
  {img:"v3d-6",a:"La couche Courant sur la carte de la confluence"},
  "À la confluence de Namur. Touchez **Couches**, puis **Courant** : des traits avancent dans le sens de l’eau. Plus ils vont vite, plus ça tire. Un trait violet remonte : c’est un contre-courant.",
  {l:["**Hauteur** : Surface, Milieu ou Fond, seuls ou ensemble. Prenez celle où nage votre leurre. Près du fond, l’eau va environ deux fois moins vite qu’au milieu.","**Traits** ou **Lignes de courant** : les lignes montrent le trajet de l’eau, du violet (lent) au jaune (rapide).","**Kolks**, avec les lignes : de petits éclats noirs et blancs, là où l’eau remonte du fond en tournant. Surtout en crue."]},
  "Le courant est calculé à partir du fond relevé et des débits mesurés. Les directions, les zones calmes et les zones rapides sont fiables ; la page ne donne aucune vitesse, car aucune n’a été mesurée sur place."]],
 ["simulation","Simulation : essayer un autre débit","curseur jauge étiage crue aujourd’hui poissons silure égouts",[
  "Au bout de la ligne Couches ou Zones, touchez **Simulation**. La page part du débit du jour.",
  {l:["**Étiage, Normal, Crue, Grosse crue** changent le courant, les zones et les carnassiers.","**Meuse** et **Sambre**, avec les lignes de courant : deux curseurs indépendants, jusqu’à 1 000 et 190 m³/s. La jauge dit si la journée réglée est banale ou rare. **Aujourd’hui** revient au relevé.","**Points, Poissons ou Silure** : la façon de montrer les carnassiers.","**Arrivées d’égouts et de bassins d’orage**, là où il y en a."]},
  {t:[["Situation","Sambre à Salzinnes","Meuse à Profondeville"],["Étiage","6,8 m³/s ou moins","24,9 m³/s ou moins"],["Normal","entre les deux","entre les deux"],["Crue","62,1 m³/s et plus","405,5 m³/s et plus"],["Grosse crue","131,1 m³/s et plus","700 m³/s et plus"]]},
  "Si les deux rivières ne sont pas dans la même situation, suivez celle de la Meuse : à la confluence, c’est elle qui pousse le plus fort."]],
 ["zones","Zones et carnassiers","cisaillement calme stagnation rouge hypothèse règles",[
  {img:"v3d-5",a:"Les carnassiers en rouge et la bande de cisaillement en rose"},
  "À la confluence de Namur. Touchez **Zones**, puis un mot : l’endroit s’allume et une phrase l’explique.",
  {l:["**Carnassiers** : un nuage rouge, plus dense là où plusieurs règles de pêche se recoupent. Touchez-le pour lire la règle.","**Cisaillement** : la bande où l’eau rapide frotte l’eau lente. La nourriture y passe, le poisson attend du côté calme.","**Zones de calme** et **Contre-courants**.","**Stagnation** : l’eau presque arrêtée, au bout de la pointe.","**Vitesse maximale** : un passage ; le poisson se tient plutôt sur ses bords.","**Déviation** : là où chaque rivière tourne pour laisser passer l’autre."]},
  "Les carnassiers sont une hypothèse, tirée de règles écrites et d’observations. Aucune sortie n’a encore servi à la vérifier. La page ne connaît ni la température de l’eau, ni sa couleur, ni la saison."]],
 ["lire","Lire une rivière : où est le calme","poste limite rapide île méandre darse pont barrage",[
  "Une règle vaut partout : **dans le calme, à la limite du rapide**. Le poisson se repose dans l’eau lente et regarde passer la nourriture.",
  {t:[["Endroit","Le calme","La limite"],["Confluence","Au bout de la pointe, côté de la rivière lente","La bande où les deux eaux se frottent"],["Île, vers l’amont","Juste devant la pointe","Le long des deux flancs"],["Île, vers l’aval","Une zone calme en V","Là où les deux veines d’eau se rejoignent"],["Méandre","À l’intérieur du virage","Entre l’intérieur et la veine qui file dehors"],["Entrée de darse ou de port","Tout l’intérieur","Le goulet, où le courant frotte l’eau calme"],["Cassure, bord du chenal","Sur le haut-fond, et au pied de la marche","Le long du bord du chenal"],["Pile de pont, péniche, arbre couché","Juste en aval, à l’abri","Les deux côtés de cet abri"]]}]],
 ["traque","La traque","jeu silure horreur cœur difficulté",[
  "Un petit jeu d’horreur, à la confluence de Namur : bouton rouge, en haut de l’écran. Un silure de 3 m se cache. Trouvez-le au son de son cœur, puis touchez-lui la queue.",
  "Trois niveaux : Facile, Moyen, Difficile. Plus c’est difficile, plus il faut viser juste. Mettez un casque."]],
 ["preuve","Mesuré, calculé ou supposé","fiabilité confiance preuve",[
  {t:[["Ce que vous voyez","D’où ça vient","Ce que ça vaut"],["Le fond","Relevé du Service public de Wallonie, au sonar","Mesuré, à la date du relevé"],["Le courant","Calcul sur ce fond, avec les débits mesurés","Tendance"],["Les carnassiers","Règles de pêche et observations","Hypothèse"],["La réglementation","Carte officielle de la pêche","Officiel, à la date indiquée"]]},
  "Chaque vue a aussi son propre mode d’emploi, plus long, avec les études et les limites de chaque calcul : trois points, puis Mode d’emploi."]]]},
{id:"debits",t:"Débits",s:"Outil permettant d’analyser l’état des rivières : débit, montée, décrue.",d:"Débits lit en direct la Meuse, la Sambre et l’Eau d’Heure, les compare au débit normal de la saison et dit en un mot si l’eau monte, descend ou ne bouge pas. La météo de 17 h est en dessous.",page:"debits",r:[
 ["indice","L’indice et la courbe","fois débit normal dix jours m3/s monte baisse",[
  {img:"debits",a:"La page Débits : l’indice, l’état, la courbe de dix jours et les trois rivières"},
  {l:["**L’indice** : le débit du moment, divisé par le débit normal à cette date. 1 : normal. 0,5 : la moitié. 2 : le double. C’est la moyenne des trois rivières.","**L’état** : un mot, expliqué [[etats|juste après]].","**À droite du mot** : l’écart en 24 h, ou la rivière concernée.","**La courbe** : dix jours. Le pointillé est le débit normal, le point est le dernier relevé.","**Les trois rivières**, en mètres cubes par seconde."]}]],
 ["etats","Ce que veut dire chaque mot","stable hausse baisse montée décrue idéal rapide",[
  {t:[["Mot","Ce qui se passe"],["Stable","Le débit bouge de moins de 10 % en 24 h"],["En hausse, En baisse","Il bouge de plus de 10 %"],["Début de montée","L’eau vient de commencer à monter nettement"],["Montée","Elle monte pour le deuxième jour au moins"],["Début de décrue","Elle redescend : 10 % de moins que son pic des dernières 24 h"],["Débit idéal","Une rivière atteint ou dépasse le débit que l’auteur préfère : 440 m³/s sur la Meuse, 49 sur la Sambre, 6,8 sur l’Eau d’Heure"],["Montée rapide","Plus de 50 % en 12 h : la page change de couleur"]]},
  "Une rivière qui monte est souvent le bon moment : voir [[monte|où aller]]. En **montée rapide**, elle peut aussi surprendre : restez loin du bord et gardez une sortie derrière vous."]],
 ["meteo","La météo de 17 h","vent pression pluie soleil ressenti",[
  "Le bas de la page donne le créneau de 17 h, aujourd’hui, ou demain si 17 h est passé, dans la région de Charleroi : la température ressentie, le vent, la pression et sa tendance sur 24 h, les précipitations de 16 à 19 h, le lever et le coucher du soleil."]],
 ["sourcesd","D’où viennent les chiffres","SPW Chooz Landelies Jamioulx actualiser panne",[
  "Le Service public de Wallonie publie les débits de la Meuse à Chooz, de la Sambre à Landelies et de l’Eau d’Heure à Jamioulx. La page les lit à l’ouverture, au retour et toutes les dix minutes. Le bouton à droite de l’indice relit tout de suite.",
  "« Relevé indisponible » ou « Prévision indisponible » : le service ne répond pas. La page réessaie toute seule."]]]},
{id:"roadbook",t:"Roadbook",s:"Outil permettant de planifier une sortie : spots, horaires, GPS, alertes.",d:"Le Roadbook est l’outil de planification : il prépare la journée la veille, seul ou à plusieurs. Il propose les spots selon les débits, calcule les horaires et les trajets, lance le GPS d’un spot à l’autre et prévient quand il faut partir.",page:"roadbook",r:[
 ["principe","Le principe, en une minute","planification planifier onglets préparer programme réglages",[
  {n:["Onglet **Préparer** : le jour, le poisson, le départ.","La rivière à choisir d’abord est en tête. Cadrez la carte, puis « Trouver les spots ici ».","Cochez, décochez, ajoutez les vôtres, puis « Faire le programme ».","Onglet **Programme** : les heures, les trajets, le GPS. Changez ce que vous voulez.","« Envoyer le lien » : vos amis ouvrent le même programme, sans compte."]},
  "Tout le programme tient dans le lien. Rouvrez-le, modifiez-le, renvoyez-le."]],
 ["jour","Le jour, les heures et le poisson","date fermeture au mieux sandre perche brochet silure leurres",[
  "Les trois boutons du haut ouvrent chacun une feuille.",
  {l:["**Le jour** : la date, la première ligne et la fin. La feuille rappelle les heures permises ce jour-là et prévient les jours fériés.","**Le poisson** : « Au mieux » vise, spot par spot, celui que les conditions favorisent. Ou choisissez sandre, perche, brochet ou silure. Un poisson fermé ce jour-là ne se choisit pas, et la page donne sa réouverture.","**Le départ** : voir [[depart|la rubrique suivante]]."]},
  "Du 1er février au premier samedi de juin, un avertissement rappelle que les leurres et les poissons-appâts sont interdits. Le Roadbook ne propose alors que le silure, au ver."]],
 ["depart","Départ, pêcheurs, café, plein, repas","village position arrêt essence",[
  {img:"rb-2",a:"La feuille Départ : village, café, plein, repas, nombre de pêcheurs"},
  {l:["Tapez votre ville ou votre village. Le viseur, à côté, prend le village le plus proche de votre position.","**Café**, **Plein** et **Repas** : la page choisit l’arrêt sur votre trajet, avec le vrai détour en minutes et l’horaire du commerce quand il est connu.","**Pêcheurs** : de un à neuf, pour partager les frais de route."]},
  "Sans départ, le programme se fait quand même, sans trajet d’approche ni café."]],
 ["eau","Choisir l’eau et la zone","rivière carte photo zones interdites conseil",[
  {img:"rb-1",a:"L’onglet Préparer : les rivières classées et la carte"},
  "Les rivières à moins de 70 km du départ sont classées selon les débits et le poisson choisi. Chacune porte son débit et son état. Touchez-en une : la carte y va. Vous pouvez aussi cadrer la carte vous-même.",
  "**Photo** montre la vue aérienne. En approchant, tous les spots connus apparaissent en petits points, et les zones interdites en hachures sombres. Touchez un point pour lire sa fiche et l’ajouter."]],
 ["trouver","Trouver les spots","proposer autres cocher calculés",[
  {img:"rb-3",a:"Les spots proposés, numérotés, à cocher"},
  "**Trouver les spots ici** propose les meilleurs du cadre, espacés et variés. Chaque fiche dit ce qu’il y a sous l’eau, la rive, la profondeur, la distance au bord, le poisson à chercher et le temps de route. Les premiers sont cochés d’office, selon la durée de la sortie. **En voir d’autres** en ajoute.",
  "La page choisit parmi 1 283 spots calculés sur le relevé du fond. Le choix dépend du débit : darses et bordures quand l’eau monte, cassures et fosses quand elle est basse. Ils n’ont pas encore été vérifiés sur place."]],
 ["messpots","Ajouter ses propres spots","coordonnées coller repères carte",[
  {l:["Depuis la Carte ou une vue 3D : le bouton « Roadbook » ([[versroadbook|détails]]).","**Ajouter mon spot** : des coordonnées, un lien Google Maps, ou plusieurs lignes « nom : latitude, longitude ».","Un appui long sur la carte du Roadbook."]},
  "Un spot décoché reste dans la liste."]],
 ["programme","Lire et changer le programme","étape durée remplacer retirer plus tôt plus tard",[
  {img:"rb-4",a:"Le programme : départ, trajet, café, premier spot"},
  "En haut : l’heure de départ, le nombre de spots, les kilomètres et le coût par pêcheur, puis la carte du trajet. En dessous, une case par étape : l’heure et la distance à gauche, ce qu’on y fait à droite.",
  {l:["**Moins** et **plus** changent la durée, par quarts d’heure. Le reste de la journée suit.","« Accès, règles, changer » : **Un autre spot**, **Pas d’accès**, **Plus tôt**, **Plus tard**, **Retirer**.","Pour un arrêt : **Un autre**, ou cinq minutes de plus ou de moins.","**Proposer un spot de plus**, sous la dernière étape.","**À prendre** : la liste du matériel, selon le poisson, la météo et l’état de l’eau."]}]],
 ["fiche","Quoi faire ici","leurre technique où avec comment sinon",[
  {img:"rb-5",a:"La fiche Quoi faire ici, pour le sandre"},
  "Sous chaque spot, une fiche en quatre lignes : **où** lancer, **avec** quoi, **comment**, et **sinon**. Elle change avec le poisson, le débit et la saison."]],
 ["gps","Le GPS","waze google maps plans navigation",[
  "Le bouton **GPS** de chaque étape ouvre la navigation vers l’accès du spot, pas vers le milieu de l’eau. La première fois, choisissez Waze, Google Maps ou Plans ; le choix se change dans Réglages. Le bouton du bas de l’écran lance l’étape suivante."]],
 ["envoyer","Envoyer le programme","partager lien texte calendrier note équipe",[
  {img:"rb-6",a:"Partager : mot pour l’équipe, lien, texte, calendrier, alertes"},
  {l:["**Envoyer le lien** : vos amis ouvrent le programme complet. S’ils le changent, ils ont leur propre version ; le vôtre ne bouge pas.","**Copier le texte** : les étapes et les heures, à coller dans une discussion.","**Mettre dans le calendrier** : une ligne par étape, avec une alarme avant chaque départ.","**Mot pour l’équipe** : le rendez-vous, qui prend quoi. Il voyage avec le lien."]}]],
 ["alertes","Les alertes de départ","ntfy sonner téléphone notification prévenir",[
  "Le téléphone sonne avant chaque changement de spot, même page fermée.",
  {n:["Installez l’application gratuite **ntfy** (App Store ou Google Play).","Dans le Roadbook, copiez le nom du canal, sous « Alertes de départ ».","Dans ntfy, ajoutez un abonnement et collez ce nom.","Dans le Roadbook, touchez **Tester**. Si le téléphone reçoit le message, touchez **Programmer les alertes**."]},
  "Vos amis reçoivent les mêmes alertes s’ils s’abonnent au même canal. Si vous changez le programme, les alertes suivent. ntfy les accepte trois jours à l’avance au plus."]],
 ["jourmeme","Le jour même","compte à rebours partir quart d’heure",[
  "En haut du programme, un encadré dit où vous en êtes : le temps avant le départ, puis avant le prochain changement de spot.",
  {l:["**15 min de plus** : ça mord, on reste.","**Partir** : on s’en va plus tôt. La suite se recale, et l’heure de fin tient."]}]],
 ["avis","Les avertissements","débit changé heure légale montée",[
  {l:["**Montée rapide** : [[monte|le bon moment]], mais restez loin du bord et gardez une sortie derrière vous.","**Le débit a changé** depuis le plan : la page propose de revoir les spots.","**La fin dépasse l’heure légale**, ou votre heure de fin : **Rééquilibrer les durées** répartit le temps.","**Trop d’étapes** : retirez un spot, ou finissez plus tard."]}]],
 ["reglages","Réglages","consommation carburant marge rappel canal retenir",[
  {img:"rb-7",a:"L’onglet Réglages du Roadbook"},
  {l:["L’application GPS, le rappel avant chaque départ, la marge pour ranger et charger.","La durée du café et du repas, la consommation de la voiture, le prix du carburant.","Le canal ntfy.","**Retenir mon départ et mon canal** : sur ce téléphone seulement, si vous l’activez."]}]],
 ["limitesrb","Ce qu’il ne sait pas","bouchons travaux accès vérifier",[
  {l:["Les bouchons et les travaux : les temps de route sont ceux d’une route libre.","L’état des chemins, des barrières et des parkings. « Pas d’accès » remplace un spot en deux touches.","Une fermeture exceptionnelle de la pêche : voir la [[>loi|législation]].","La météo, au-delà de deux semaines environ."]}]]]},
{id:"filon",t:"Filon",s:"Hebdomadaire permettant de choisir le jour, le poste et le leurre.",d:"Filon suit la semaine qui vient, jour par jour. Chaque numéro explique un type de poste et un leurre, et compare quatre idées reçues à des études scientifiques. Un dossier par mois creuse un seul sujet.",page:"filon",r:[
 ["parution","Quand il paraît","dimanche numéro",[
  "Un nouveau numéro chaque dimanche soir, à la même adresse. Le premier dimanche du mois, il ouvre un nouveau dossier."]],
 ["semaine","Semaine","jours débit prévu sable erreur",[
  {img:"filon-2",a:"La semaine : huit jours, avec la Sambre et la Meuse dessinées à droite"},
  "Huit jours, avec le temps, l’état de l’eau et le débit prévu. À droite, les deux rivières : plus le lit est large, plus le débit est fort. L’eau est le débit mesuré, puis estimé ; le sable montre jusqu’où il peut aller avec l’erreur habituelle. Le jour écrit en couleur sable est celui où une rivière doit se mettre à monter.",
  "Touchez un jour : il s’ouvre dans le Roadbook."]],
 ["conseils","Poste, Heure, Leurre","conseil eau dort monte",[
  "**Poste** : un type d’endroit, comment le reconnaître et le pêcher. **Heure** : quand pêcher cette semaine, avec les heures permises jour par jour. **Leurre** : un leurre, ses tailles et ses poids.",
  "Chaque conseil a deux versions : « Tant que l’eau dort » et « Dès qu’elle monte »."]],
 ["vraifaux","Vrai ou faux","quiz idées reçues études score",[
  "Quatre idées reçues. Répondez, puis lisez ce qu’en dit une étude scientifique, dont le lien est donné. Le score s’affiche à la fin."]],
 ["dossier","Dossier et partage","mensuel lire partager",[
  "Le **dossier** du mois creuse un seul sujet. « Lire le dossier » le déplie. **Partager ce numéro** envoie le lien."]]]},
{id:"demande",t:"Demande",s:"Formulaire permettant de demander la 3D d’un nouvel endroit.",d:"Demande sert à obtenir la carte du fond et la 3D d’un endroit qui ne les a pas encore. Un point GPS suffit. La file d’attente dit où en est chaque demande.",page:"demande",r:[
 ["demander","Demander une vue 3D","formulaire point gps prénom note",[
  {img:"demande",a:"Le formulaire de demande"},
  "Le plus simple : sur la [[ouvrir3d|Carte]], approchez de l’endroit, puis « Demander la 3D ici ». Le point est déjà rempli. Ajoutez votre prénom, une note si vous voulez, puis envoyez.",
  "C’est possible sur les voies navigables et sur cinq lacs : Eau d’Heure, Gileppe, Eupen, Nisramont et Ry de Rome. La page prévient si le point est trop loin de l’eau, ou si la latitude et la longitude sont inversées."]],
 ["file","Suivre sa demande","attente cours prête",[
  "La file d’attente est sous le formulaire. Votre demande y passe par ces états : envoyée, à approuver ; en attente ; en cours ; prête, avec son lien. « Pas de relevé » : personne n’a mesuré le fond à cet endroit."]]]},
{id:"aide",t:"En cas de souci",s:"Ce qui peut coincer, et les mots à connaître.",r:[
 ["blanc","Une page reste blanche ou charge sans fin","bug lente recharger",[
  "Rechargez-la. Si rien ne change, ouvrez le lien dans Safari ou Chrome plutôt que dans l’application où vous l’avez reçu. La première ouverture demande une bonne connexion : la Carte et les vues 3D chargent de grandes images."]],
 ["perdus","Mes repères ont disparu","effacés navigation privée",[
  "Ils sont liés à un navigateur, sur un appareil. Vous ne les verrez pas en navigation privée, dans un autre navigateur ou sur un autre téléphone. S’ils ont été effacés avec les données du navigateur, seule une copie les ramène : « Copier mes repères », dans la Carte, se garde dans vos notes."]],
 ["lente","La 3D rame ou s’arrête","lent batterie ordinateur",[
  "Fermez les autres onglets, puis rouvrez la vue. Un téléphone ancien ou en économie d’énergie peut peiner. Sur ordinateur, la 3D demande un navigateur récent."]],
 ["muette","L’alerte n’a pas sonné","ntfy notification silencieux",[
  {l:["Le nom du canal doit être le même, à la lettre, dans le Roadbook et dans ntfy.","Les notifications de ntfy doivent être permises dans les réglages du téléphone.","Le mode Concentration ou Ne pas déranger peut les couper.","Au-delà de trois jours, ntfy refuse : programmez-les plus tard."]},
  "Autre solution, sans application : « Mettre dans le calendrier » pose les mêmes alarmes."]],
 ["position","« Ma position » ne répond pas","gps refusé",[
  "Le navigateur doit avoir le droit de lire la position. S’il l’a refusé une fois, rétablissez-le dans ses réglages, ou tapez simplement votre village."]],
 ["mots","Les mots du manuel","glossaire définition bief étiage médian darse noue",[
  {l:["**Bief** : la partie d’une voie d’eau entre deux écluses ou deux barrages.","**Cassure** : l’endroit où le fond descend d’un coup.","**Darse** : un bassin creusé à côté de la rivière, pour les bateaux.","**Débit** : l’eau qui passe chaque seconde, en mètres cubes (m³/s).","**Débit normal** : le débit habituel à cette date, d’après les relevés depuis 2021.","**Étiage** : les eaux les plus basses.","**Fond médian** : le niveau que la moitié du fond dépasse.","**Fosse** : un endroit nettement plus creux que ce qui l’entoure.","**Lit principal** : le cours de la rivière, sans les darses, les noues et les bras morts.","**Noue** : un bras calme relié à la rivière.","**Relevé** : la mesure du fond, un point tous les 50 cm."]}]]]},
{id:"loi",t:"Législation",s:"Outil permettant de vérifier ce qui est permis, jour par jour.",page:"legislation"}
]};
