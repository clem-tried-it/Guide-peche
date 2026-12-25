# Outils « carte et 3D d'un spot »

À partir de la bathymétrie du SPW (GeoTIFF 50 cm, altitudes en m DNG, CC BY 4.0). Rien n'est inventé dans le relief :
la carte et la 3D partent des mêmes mailles, lues une seule fois par `carte_ecarts.py`.

Le relevé (518 Mo, 7 Go une fois extrait) se télécharge depuis le géoportail de Wallonie, fiche
`0a544b42-0b30-4c8e-85e7-38149b99eae0`. L'extraire dans un dossier à part (sans le fichier `.ovr`).

## 1. Carte en image — `carte_ecarts.py`

    # carte d'origine (français, 1 360 px, mailles au plus proche voisin)
    python3 -I carte_ecarts.py DOSSIER_TIF 4.8710 50.4612 260 220 "Sambre – Meuse à Namur : écarts de profondeur" carte.png

    # carte anglaise nette, 4 080 px, et analyse en JSON (cercles, étiquettes, calage)
    python3 -I carte_ecarts.py DOSSIER_TIF 4.8710 50.4612 260 220 "Sambre – Meuse at Namur: depth differences" \
        "Depth differences - Sambre-Meuse confluence.png" --langue en --largeur 4080 --json analyse.json

Arguments : dossier du GeoTIFF, longitude, latitude, demi-largeur et demi-hauteur du cadre en mètres, titre, image.
`--langue fr|en` change les textes et le séparateur décimal ; `--largeur` la taille. Au-delà de 1 360 px le rendu est
« net » : couleur interpolée entre les centres des mailles, bord de l'eau lissé (une demi-maille au plus sur une berge droite).
Depuis le 13/12/2026 la carte sort sans cercles ; `--cercles` les remet, avec leur ligne de sous-titre (même tracé qu'avant,
non recontrôlé au pixel près ce jour-là). Depuis le 14/12/2026 elle sort aussi sans étiquettes de profondeur (« −1,7 m ») ;
`--etiquettes` les remet. Sans ces deux options, la carte ne porte que ses couleurs, son échelle et sa légende.

## 2. Page « carte zoomable + 3D » — `scene_spot.py`

    python3 -I scene_spot.py DOSSIER_TIF 4.8710 50.4612 260 220 SITE --titre "Sambre–Meuse confluence" --lieu "Namur, Belgium" \
        --titre-carte "Sambre – Meuse at Namur: depth differences" --cache CACHE --apercu-3d apercu.jpg \
        --arrets "The Meuse channel, downstream of the point|Off the point of the confluence|The pit along the left bank of the Meuse" \
        --titre-fr "Confluence Sambre–Meuse" --lieu-fr "Namur, Belgique" --titre-carte-fr "Sambre – Meuse à Namur : écarts de profondeur" \
        --arrets-fr "Le chenal de la Meuse, en aval de la pointe|Devant la pointe de la confluence|La fosse le long de la rive gauche de la Meuse"

Écrit dans `SITE` les 7 fichiers à publier : `index.html`, `bed.png`, `light.png`, `around.png`, `photo.jpg`,
`home-map.jpg`, `home-3d.jpg`. Besoins : `gcc`, numpy, scipy, scikit-image, opencv, rasterio, matplotlib, Pillow.

- **Niveau de l'eau** : niveau le plus fréquent du MNT laser 2021-2022 sur 220 points d'eau, recoupé avec le point
  le plus haut sondé. Un point isolé ne vaut rien (interpolations sur l'eau, ponts).
- **Photo des berges** : orthophotos 2026 du SPW (CC BY 4.0, licence vérifiée sur la fiche de la donnée
  `0757bc5d-d918-47f4-8e70-8600c9286be5`), 25 cm, cadre élargi à 2 fois le cadre dans la limite de 4 096 px.
  Le soleil de la 3D est celui du jour de vol (lu dans le maillage de la campagne).
- **Éclairage** : `scene_spot/lumiere.c` calcule hors ligne le ciel visible et les ombres portées pour le relief x1, x2, x3.
- **Tour** : du creux le plus marqué au groupe de reliefs le plus fourni, puis au second creux, au large des berges.
  `--arrets` donne un nom à chaque arrêt ; les chiffres des légendes viennent toujours des données.
- `scene_spot/gabarit.html` est la page, en anglais et en français (tous les textes sont dans le bloc `TEXT` du gabarit ;
  les noms propres au spot viennent des arguments, ceux en `-fr` vont dans `META.fr`). `--apercu-3d` est une capture de la
  page elle-même : générer une première fois sans, capturer, puis relancer.

**Accueil « Rivière vidée » (style choisi par l'auteur le 22/12/2026, à garder tel quel).** Le gabarit reprend la page de la
confluence en ligne ce jour-là : accueil, photo aérienne assombrie sur la carte (`photo.jpg`) et en 3D. L'accueil a besoin de trois
images propres à chaque spot, à refaire après `scene_spot.py` et avant de publier, puis à regarder (`vendor` : section 3) :

    python3 -I scene_spot/accueil.py SITE vendor

Il écrit `accueil-riviere.jpg`, `accueil-3d.jpg` et `accueil-carte.jpg`. La caméra se pose seule ; `--riviere`, `--vue3d` et `--carte`
imposent un cadrage. `home-map.jpg` et `home-3d.jpg` ne sont plus affichées par l'accueil. Pour la confluence et Thuin, ne jamais
republier depuis le gabarit : repartir de la page en ligne, dont les images d'accueil ont été cadrées à la main.

## 3. Captures, essais et contrôles — `scene_spot/captures.py`, `scene_spot/essais.py`, `scene_spot/examen.py`

Chrome sans écran, rendu logiciel, aucune requête extérieure. Préparer un dossier `vendor` :

    mkdir -p vendor/fonts
    curl -o vendor/three.r128.min.js https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js
    curl -A "Mozilla/5.0 Chrome/130" -o vendor/fonts/fonts.css "https://fonts.googleapis.com/css2?family=Schibsted+Grotesk:wght@400;600;800&display=swap"
    (cd vendor/fonts && for u in $(grep -o "https://fonts.gstatic.com[^)]*" fonts.css | sort -u); do curl -sO "$u"; done)

    python3 -I scene_spot/captures.py SITE plan.json SORTIE vendor
    python3 -I scene_spot/essais.py SITE vendor [mot ...]
    python3 -I scene_spot/examen.py SITE FICHIER_TIF analyse.json vendor examen.json

`captures.py` : dans le plan, `"locale": "fr-BE"` ouvre la page en français (anglais sans cela).

`essais.py` : 124 essais de comportement avec de vrais gestes (souris, clavier, clics), horloge avancée à la main. Un bouton rangé
dans un tiroir fermé se clique comme les autres : `Page.clic` ouvre d'abord le tiroir.
Manette (vitesse à petite et à pleine course, quais), regard (chaque axe s'inverse seul), visite (eau retirable, durée,
arrêts), « Tout cacher » (3D, carte, navigation gardée), langues (langue de l'appareil, boutons, nombres,
aucun mot anglais en français), mise en page sur téléphone (390 x 844 debout, 844 x 390 couché, 320 x 568 pour les petits écrans).
Les points d'essai en tête de fichier sont ceux de la confluence : les rechoisir pour un autre spot. Avant de toucher
aux textes : `essais.py SITE vendor --textes reference.json` relève tous les textes anglais, puis
`REFERENCE_EN=reference.json` les compare après la modification. Tout changement de la page commence par un essai
qui échoue.

**Mode d'emploi (depuis le 17/12/2026).** La page porte un mode d'emploi en français et en anglais, entre les
commentaires `MODE D'EMPLOI : début` et `MODE D'EMPLOI : fin` du gabarit (vue `#guide`, lien sur l'accueil). Règle :
toute nouvelle version de la page le met à jour dans la même publication. Ses captures annotées (`guide-*-fr.jpg`,
`guide-*-en.jpg`, à publier avec la page) se refont après chaque changement visible :

    python3 -I scene_spot/captures_guide.py SITE vendor [carte fosses coupe 3d-fosses couches crue zones gps 3d 3d-couches lignes couche-courant couche-cisaillement
        couche-carnassiers couche-reglementation couche-reperes]

Les numéros posés sur les captures doivent suivre les listes numérotées du mode d'emploi. Les chiffres du texte
(seuils de débit, règles, parts du nuage) viennent de `META.layers` et des rapports des couches : les relire quand
les couches changent. Pour reconstruire seulement `index.html` après un changement du gabarit, sans toucher au reste :
remplacer `/*META*/` par le `meta.json` du cache et `%%TITLE%%` par le titre (c'est ce que fait `ecrire_page`).

`examen.py` vérifie : 20 mailles tirées au hasard contre le GeoTIFF, la somme de contrôle, chaque sommet du fond
contre sa maille, les repères contre les cercles de la carte, les lignes de niveau, le Tour, le poids des fichiers.

## Pièges connus

- Le MNT renvoie la cote dans « Stretch.Pixel Value », pas « Pixel Value ».
- Le pixel du relevé mesure 0,5 m en x et 0,49995 m en y : le calage est écrit tel quel dans `META`.
- Dans les shaders, les bruits doivent rester précis à plusieurs centaines de mètres du centre : la fonction `hash`
  réduit les coordonnées avant de les multiplier.
- Le grain décoratif du fond reste plus petit que la maille (longueur d'onde maximale 30 cm) et ne déplace aucun sommet.

## Changements du 13/12/2026 (demandes de Clément)

- **Carte en image** : plus de cercles par défaut (`--cercles` pour les remettre).
- **Page** (`scene_spot/gabarit.html`, déjà publié pour la confluence) :
  - carte zoomable sans cercles ; 3D sans marqueurs, ni sur la mini-carte (les reliefs restent dans `META.markers`, le Tour s'en sert) ;
  - relief fixé à x3, bouton « Relief » retiré ; une ligne du cadre le rappelle, la profondeur affichée reste la vraie ;
  - bouton « Invert Y » : inverse le regard haut/bas, retenu dans le navigateur (`riverbed.invertY`) ;
  - double-tap sur la scène : on se rend à l'endroit touché (rayon lancé contre le relief étiré, arrêt 4 m avant, à 2,5 m du fond dans l'eau) ;
  - un tap ne fait plus bouger la vue (zone morte de 8 px avant de tourner le regard).
- `scene_spot/examen.py` relève les valeurs sans les juger : il affichera 0 cercle et la nouvelle liste de commandes.
- Constat : à x3, vu du dessus, l'eau « clear » cache davantage le fond (trois fois plus d'eau traversée). Non corrigé.


## Changements du 13 au 14/12/2026 (demandes de Clément, soir du 13)

- **Manette progressive** : douce près du centre, 3 fois l'ancienne vitesse maximale à fond (gain 0,5 + 2,5 x course au carré).
  Le clavier garde son ancienne vitesse.
- **Visite** : le bouton de l'eau (et celui de la langue) ne rend plus la main ; lancée sans eau, elle reste sans eau
  (titre « Going down » au lieu de « Going under ») ; allure x 1,3 (61 s au lieu de 79 s pour la confluence).
- **Regard** : bouton « Invert X » à côté de « Invert Y », chacun retenu (`riverbed.invertX`, `riverbed.invertY`).
  Constat : Y inversé seul donne un effet miroir au doigt (le haut-bas suit le doigt, le gauche-droite part à l'opposé).
- **Deux langues** : anglais et français dans la même page. Au premier lancement, langue de l'appareil ; bouton FR / EN
  sur l'accueil, bouton « EN » ou « FR » dans la carte et dans la 3D ; choix retenu (`riverbed.lang`). En français,
  nombres à virgule. Le texte anglais est resté le même, sauf la ligne de la manette de la carte d'accueil de la 3D.
- **Mise en page** : le français est plus long. Sur un téléphone couché, le cadre d'infos est limité à 300 px et les
  réglages lui laissent 324 px ; la ligne de crédit rétrécit sur les écrans étroits.
- Piège : une étiquette de la carte ne se mesure pas quand la carte est cachée (largeur nulle). Après un changement de
  langue fait ailleurs, la carte ne se redessine qu'à son retour à l'écran.
- **14/12, plus d'étiquettes de profondeur** (« retire toute note du genre −1,3 m et −1,7 ») : `carte_ecarts.py` n'en écrit plus
  sans `--etiquettes` ; `scene_spot.py` laisse `META.labels` vide sans `--etiquettes`, et la carte zoomable n'affiche alors
  aucune étiquette (le code du gabarit est inchangé). Les creux restent dans l'analyse : le Tour s'y arrête et les annonce.
- **14/12, bouton « … » qui cache tout** (l'ami de Clément a un petit téléphone, les indications prennent toute la place).
  Dans la 3D : trois points au-dessus des flèches Haut / Bas, en bas à droite ; il cache le cadre d'infos, la mini-carte,
  les réglages, la légende de la visite et le crédit, et garde la manette et les flèches pour continuer à naviguer ; le même
  bouton fait tout revenir ; la visite continue. Sur la carte : même bouton en bas à droite, qui reste en place ; la carte
  prend alors tout l'écran. (Première version, le matin même : bouton « Tout cacher » dans la colonne, qui cachait aussi la
  manette et les flèches. Remplacée à la demande de Clément.)
- **14/12, petits écrans (320 px)** : les boutons du cadre d'infos passent à la ligne et le cadre s'arrête avant la
  mini-carte ; sur la carte, la colonne de boutons passe au-dessus de la barre d'échelle.
- Piège des essais : la carte peut se cadrer avant l'arrivée des polices. Pour comparer deux cadrages, attendre
  `document.fonts.ready` puis déclencher un `resize`.


## Changements du 18/12/2026 — grosse crue (décisions de Clément)

- **Seuil de grosse crue** (`couches/situations.py`, `GROSSE_CRUE`) : Meuse ≥ 700 m³/s au lieu du centile 99 (768,4) ;
  Sambre ≥ 131,14 m³/s, le débit mesuré dépassé le même nombre de jours (29 sur 1 855 depuis nov. 2021, environ 1 jour
  sur 64). Contrôle : les 29 jours où la Meuse dépasse 700, la Sambre est à 128,6 m³/s en médiane.
- **Débits calculés** (`DEBITS_CHOISIS`) : grosse crue à 750 m³/s pour la Meuse (« ça met vraiment en évidence les
  tourbillons »), Sambre par règle de trois sur la paire de seuils (131,14 x 750 / 700 = 140,51) ; crue gardée aux
  débits d'avant (Meuse 522,68, Sambre 80,58). Étiage et normal : médianes, inchangées.
- **Recalcul** : `hydro.py` puis `carnassiers.py` (commandes du haut de chaque fichier ; `donnees.py` pour `ponts.geojson`).
  Étiage, normal et crue retombent sur les mêmes champs (zones, cisaillement et carnassiers identiques au pixel) ; seule
  l'échelle commune des vitesses change (v_max 2,48 -> 2,08 m/s), puisque la grosse crue est plus faible qu'avant.
- **Le soir même** : grosse crue calculée à 1 000 m³/s (Meuse ; Sambre 131,14 x 1000 / 700 = 187,34). v_max 2,78 m/s.
- **Lignes de courant** : toucher une situation place ses débits calculés sur les deux curseurs (`META.layers.lignes.situations`,
  écrit par `lignes_page.py`) ; « Aujourd'hui » ramène au relevé. Grille étendue à Sambre 190 et Meuse 1 000 m³/s (30 couples) :
  `couches/grille_debits.py` pour les 10 couples nouveaux seulement, puis `scene_spot/lignes_etendre.py`, qui garde au pixel
  près les 20 tuiles déjà publiées. Les couples Sambre 190 + Meuse basse sont longs (Meuse 20 : environ 40 min).
- Essai `v3_bouillons_plus_forts_sur_la_ligne_de_cisaillement` : à 1 000 m³/s, le contraste est à la limite (une fois sur
  trois 1,43 au lieu de 1,5) : tout est plus agité, la ligne de cisaillement ressort moins.
- **Page** : mot écrit sous la jauge des lignes de courant tiré des mêmes seuils (`META.layers.lignes.seuils`, écrit par
  `scene_spot/lignes_page.py`) ; tableau des situations du mode d'emploi à jour.

## Changements du 17/12/2026, nuit — lignes de courant et débit du jour (oracle validé par Clément à 22 h 59)

- **Aucune couche nouvelle.** La couche Courant gagne un troisième dessin, « Lignes de courant » / « Streamlines », à côté de
  « Traits » et « Flèches », sur la carte et dans la 3D. Les traits et les flèches restent tels quels.
- **Grille de débits** — `couches/grille_debits.py` : le même modèle k-epsilon que la couche Courant, lancé pour 20 couples
  Sambre {5, 15, 45, 140} x Meuse {20, 60, 180, 450, 900} m³/s, sans les cas de sensibilité. Il écrit `grille.npz` (direction,
  vitesse à mi-hauteur, vitesse verticale due au fond, rythme des tourbillons 0,3 k/eps, cisaillement). De 4 à 20 min
  par couple ; les 20 couples en 1 h 40 sur 2 coeurs (deux calculs en parallèle).

      python3 -I outils/couches/grille_debits.py DOSSIER_TIF 4.8710 50.4612 260 220 SORTIE --hist data/historique.csv

- **Page** — `scene_spot/lignes_page.py` range la grille dans `lignes.png` (5 couples par rangée, deux panneaux par couple)
  et ajoute `META.layers.lignes` (débits de la grille, échelles, débits habituels = médianes, quantiles mesurés pour la jauge) :

      python3 -I scene_spot/lignes_page.py grille.npz data/historique.csv data/releves_10j.csv meta.json SITE \
          --gabarit scene_spot/gabarit.html --titre "Sambre–Meuse confluence"

  La page mélange les 4 couples les plus proches (en log du débit), lâche 360 gouttes à l'amont du cadre et les fait
  avancer pas à pas (un point tous les 2,5 m) avec l'agitation de la couche Courant (Nezu et Nakagawa 1993, renfort sur la
  ligne de cisaillement, supposé). Arrivée vite en surface, l'eau part sur le côté : le chapeau du champignon (supposé).
  Couleur = vitesse seule (palette plasma), étirée sur les débits affichés. Kolks : 4 au plus, sur la ligne de cisaillement
  au pied d'une cassure du fond (score cisaillement x (1 + 8 x cassure)), à plus de 40 m des bords du cadre, et seulement là où
  l'eau peut monter à plus de 12 cm/s (même seuil que les champignons : aucun en étiage) ; dessinés exagérés ; sur la carte,
  en éclatement de traits, jamais en cercle. Jauge « force du courant » : position du plus haut des deux débits dans l'historique mesuré.
- **Débit du jour** — `scene_spot/today.py` écrit `today.js` (`window.TODAY`) : moyenne des 24 dernières heures de la
  série horaire du SPW (`data/releves_10j.csv` en secours), Sambre à Salzinnes, Meuse à Profondeville, au moins 18 heures sur 24.
  Si Profondeville n'a pas assez de relevés, la Meuse est prise à Lustin, puis Waulsort, Chooz, Tailfer (ordre de leur accord
  mesuré avec Profondeville, détaillé dans le script), sans correction, et le texte affiché nomme la station. Pour la
  Sambre, le secours est Châtelet (choix de Clément, environ 40 % sous Salzinnes en médiane : nommée aussi). Une station
  muette garde sa dernière valeur, avec sa date dans le texte affiché.
  La page ne peut rien télécharger d'ailleurs (sécurité de l'artefact) : une tâche planifiée du matin relance `today.py`
  et republie seulement `today.js` (mode patch). Sans relevé utilisable, la page prend les débits habituels et le dit.
- **Essais** : `essais.py lignes_` (15 essais, dont continuité du débit à 15 % sur les bords du cadre). L'essai
  `v2_traits_ou_lignes...` (ancien `v2_traits_ou_fleches...`) attend les deux choix Traits et Lignes de courant ; l'essai de l'onglet Réglementation
  attend l'onglet rempli. Deux essais tirent leurs traits au hasard et échouent parfois, sur la page publiée avant comme après :
  `v3_nappes_cases_surface...` et `v3_bouillons_s_etalent...` (les relancer seuls).
- **Mode d'emploi** : paragraphe « Lignes de courant (carte et 3D) » / « Streamlines (map and 3D) » et capture
  `guide-lignes-fr.jpg` / `guide-lignes-en.jpg` (`captures_guide.py SITE vendor lignes`). Onglet Réglementation rempli :
  seulement les endroits où la pêche est interdite (source Maison wallonne de la pêche, mise à jour du 24/06/2026).
- **18/12/2026, vers 4 h 40 — « Flèches » retiré** (Clément, « c'est déjà très très très bien ainsi ») : quand la page a des
  lignes de courant, le choix est « Traits · Lignes de courant ». Sans lignes (autres spots), « Traits · Flèches » comme avant.
  Un ancien choix « fleches » retenu dans l'appareil revient aux traits. Le code des flèches reste dans le gabarit.
- **18/12/2026, vers 5 h** (Clément) : onglet Réglementation général, sans partie « ici, à la confluence » (la page couvrira
  ensuite toute la carte) ; mode d'emploi écrit pour tout coin de rivière, la confluence de Namur servant d'exemple ; une image par
  couche (`guide-couche-*.jpg`, 780 x 940) ; lignes de courant : débits du jour par défaut, réglables à la main, mis en avant.

## Changements du 19/12/2026 — couche Carnassiers : « Points / Poissons » (Rik, via Clément)

Sous l'interrupteur Carnassiers, un choix « Points / Poissons » (« Dots / Fish »), gardé sur l'appareil
(`riverbed.poissons`). « Poissons » cache le nuage rouge et montre 7 grands montages différents (100 à 180 px à l'écran, quel que soit le
zoom), posés aux endroits les plus denses du nuage ; chacun reste 25 à 40 s puis va ailleurs. Carte : canvas ;
3D : 7 sprites face à la caméra, dessinés par-dessus tout (version 2, même jour : « beaucoup trop petits »).
La planche `poissons.png` (6 × 4 cases de 128 px, 23 montages avec le visage d'un ami, accord donné le 19/12/2026)
n'est **pas** dans ce dépôt public : pour une nouvelle page, la copier depuis les fichiers de la page de la confluence
(outil Artifact, `files: {"poissons.png": {"artifact": "<adresse de la confluence>", "path": "poissons.png"}}`).
Sans ce fichier, le choix « Poissons » garde simplement les points.

## Changements du 22/12/2026, soir (demandes de Clément)

- **Un seul style, moitié moins de boutons.** Carte, 3D, tiroirs, fiche GPS, mode d'emploi et réglementation portent l'habillage de
  l'accueil « Rivière vidée » : une police (Schibsted Grotesk), un accent (`--accent`), des aplats sans arrondi. Une barre en haut
  (retour, titre, Carte | 3D), un bandeau en bas (`.dock`), un tiroir posé dessus (`.laypanel`, un seul ouvert à la fois, `layOpen`).
  Carte : Fosses, Coupe, Couches, Plus. 3D : Fosses, Visite, Couches, Plus, et la rangée de l'eau. Les réglages rares (lignes de niveau,
  tout cacher, lampe, inverser X et Y, vue d'ensemble, au fond, sources, mode d'emploi, langue) sont dans « Plus » ; « Zones » est dans
  « Couches ». Un réglage propre à une couche n'apparaît que quand elle est allumée (`data-si`). « … » ne sert plus qu'à revenir de
  « Tout cacher ». Les identifiants des boutons gardés n'ont pas changé.
- **L'eau en trois boutons, avec une descente** (section 7a du gabarit) : Claire, Teintée, Vide. La surface descend de l'eau pleine
  jusque sous le point le plus creux en 2,5 s (`WATER_T`), et remonte de même. Seule la hauteur de la surface change (`uLevel`), jamais
  le relief. État : `S.want` (bouton), `S.tone` (couleur), `S.level` (mètres descendus), `S.water` (0, 1, ou 2 une fois à sec, comme avant).
  Un script qui veut l'eau vide tout de suite : `S.want = 2; __scene__.waterRest(); __scene__.setWater();` (et non plus `S.water = 2`).
  Aux bouts du cadre, un mur d'eau (`wallMesh`) ferme la vue quand le lit est vide.
- **Carte ↔ 3D** (section 7b) : la 3D s'ouvre à la verticale de ce que montre la carte, au même cadrage (`mapCam`), la carte fond
  par-dessus, puis la caméra tombe : au point choisi (fosse, coupe, point touché, milieu de l'écran si la carte est zoomée sur l'eau), à
  2,5 m du fond, ou penchée sur la rivière si toute la carte est montrée. Au retour, la carte se centre là où on était, avec une flèche.
- **Détecteur de fosses** (section 16, `pitsFind`) : calculé dans la page à partir de `bed.png`, donc sans rien à préparer pour un nouveau
  spot. Trois règles (`PITR`) : au moins 20 % plus creux que le fond habituel du cadre et jamais moins de 50 cm ; au moins 50 m² ; fermée, il
  faut remonter d'au moins 50 cm pour en sortir. Ouverte d'un côté : « creux », gardé dans la liste (choix de Clément). Depuis le 23/12/2026 : si une zone
  contient de petites fosses fermées mais descend plus bas ailleurs, ce reste est listé aussi, comme « creux » (avant, le point le plus profond pouvait être tu). Contrôles :
  l'essai `fosses_memes_que_celles_refaites_a_part_sur_le_releve` les refait avec scipy ; lancé sur le relevé entier, il retrouve la
  fosse de Huy (46 m de la rive, 4,0 m sous le fond habituel), celle d'Yvoir (53 m de la rive), et les creux connus de Thuin et de Blaton.
  Sur la carte : le vrai contour (trait plein, pointillé pour un creux), numéro et profondeur, ni cercle ni marqueur. En 3D : la rivière se
  vide et l'eau ne reste que dans les fosses, chacune à son vrai niveau.
- **Coupe d'une rive à l'autre** (`cutBest`, `cutMake`) : la traversée la plus courte par le point touché, bouts à tirer, profil lu tous
  les 25 cm entre des mailles mesurées, point le plus profond, plus forte cassure sur 4 m, distances à la rive (bord du relevé).
- **Mode d'emploi** à jour en français et en anglais, avec quatre captures nouvelles : `fosses`, `fosse`, `coupe`, `3d-fosses`.
- **Bout de la rivière en 3D** : une bande pâle marquait la fin du relevé (défaut d'origine : on voyait le ciel à travers l'eau, là où le
  fond s'arrête). Le mur d'eau du bord du cadre est maintenant toujours là ; plein, il a exactement la teinte de l'eau d'à côté.
- **Essais** : suite complète relancée. Restent en échec, comme avant ce soir : `accueil_onglet_reglementation_ou...` (l'onglet cite « zone
  d'eaux vives », une règle vraie : c'est l'essai ou le texte qu'il faudra trancher) et, une fois sur trois environ,
  `v3_bouillons_plus_forts_sur_la_ligne_de_cisaillement...` et `v3_nappes_cases_surface...` (tirages au hasard).
- Un gros îlot sec de moins de 400 m² au milieu de l'eau (pile, trou du relevé) ne compte pas comme une rive (`landOf`).

## Changements du 22/12/2026, 20 h 50 à 21 h 10 (Clément, en essayant la page sur son iPhone)

- **La visite part à l'ouverture de la 3D** (`tourAuto`), sauf si un endroit est choisi sur la carte ou si les fosses sont affichées ; l'eau descend, tout
  le reste de l'écran disparaît (classe `visite`), un toucher rend la main. Relancée par « Plus », « Visite ». Le cadre d'entrée ne s'affiche plus.
  Dans les essais (`__TEST__`), elle ne part seule que si `window.__VISITE__` est posé.
- **Œil barré** toujours à l'écran (`#mapHide`, `#bHide`) : cache tout, puis ramène tout. Remplace « … » et « Tout cacher » dans « Plus ».
- « Zones de confluence » devient « Zones d'intérêt » ; l'interrupteur Carnassiers y est rangé (il reste dans « Couches » s'il n'y a pas de zones).
- Fiche d'une fosse : sa profondeur sous le fond habituel, cotée sur le profil. « Fond sous vous » devient « Fond » ; « Bouger » retiré.
- Accueil : mode d'emploi, réglementation et demande de spot entre la description et les deux cartes.
- **Bande vide dans le courant en 3D** : le masque des encadrés (`uiMask`) comptait un encadré invisible. Il ignore maintenant ce qui est transparent.

## Changements du 22/12/2026, 21 h 40 à 22 h 50 — la visite présente les lieux, l'analyse rejoue les débits (décisions de Clément)

- **La visite remplace une vidéo de présentation** (`visite.js` dans la section 8 du gabarit). Tout est tiré des données de la page (`META`, images des
  couches, relevé) : aucun parcours écrit à la main, `META.tour.path` ne sert plus. Ordre : lieu, fosses fermées (cinq au plus, sinon deux creux), zones
  présentes, carnassiers, courant avec l'eau qui revient. À Namur : 90 s. Une page sans couche présente seulement ses fosses (28 s).
- **Chaque fosse se vide seule**, quand la caméra est devant (`poolSet`, `LOW`, uniformes `uPoolSel` et `uPoolLow` ; le numéro de la fosse est dans le canal alpha
  de `uPool`), puis reprend son eau au départ. Le bleu du fond vidé suit la profondeur mesurée (`pitDepths`).
- **Zones et débits** : la page compare la zone en débit normal, en crue et en grosse crue. Recouvrement de plus de 70 % : une seule vue, et « au même endroit en grosse
  crue ». Sinon : débit par débit. À Namur, 98 à 100 % en crue et 83 à 90 % en grosse crue pour les quatre zones de Best.
- **Où se place la caméra** (`aimAt`) : au plus près, tout le lieu dans l'image au-dessus du nom, sans berge devant, sans demi-tour inutile. Même calcul en
  portrait et en paysage.
- **Les noms** (`#titre`) apparaissent en fondu, sans cadre, et disparaissent environ une seconde avant le suivant.
- **Analyse automatique** (menu « Plus ») : pour chaque débit, les trois places les plus fortes de la couche Carnassiers (une par règle, la plus grande tache), et la
  phrase `explique` de la règle. Ces phrases sont dans `couches/regles.json` ; elles redisent le passage cité, rien de plus. Bouton caché sans couche Carnassiers.
- Les couches, le débit et la zone choisis par l'utilisateur sont remis comme avant à la fin ou au premier toucher.
- Essais : huit nouveaux (`visite_…`, `analyse_…`), dont un qui relit les zones dans l'image sans passer par la page.

## Changements du 25/12/2026 — trois points en haut à droite, Mesurer, Réglages (demandes de Clément)

- **Quatre fichiers communs** à toutes les pages de Science & Pêche, à publier à côté de `index.html` : `menu.css`, `menu.js`, `aide.js`, `mesurer.js`. Leur source est
  sur la branche `debits` (`sources/commun/`) ; `python3 sources/commun/artefacts.py DOSSIER` les écrit pour la Carte, la confluence, la Sambre, les canaux et Blaton.
  L'aide vient du manuel : la refaire après chaque changement du manuel. Sans ces fichiers, la page ne démarre pas.
- **Les trois points**, en haut à droite de chaque écran (`SP.poser`, un bouton par `.langues`) : FR EN, Aide, Manuel d'utilisation, Législation, et Amont ou Aval sur les biefs.
  Sous l'Aide : le mode d'emploi détaillé de la vue, où la pêche est interdite, sources et limites. Les anciens tiroirs `#mapMoreP` et `#bInfo`, `#bGuide`… n'existent plus.
- **Carte** : le cinquième bouton du bas est **Mesurer** (`#mapMes`, `#mapMesP`, `MES`) ; les lignes de niveau sont le dernier mot de Couches (`#mapLines`).
  **3D** : le dernier bouton est **Réglages** (`#bMore`, `#diveMoreP`) : Vue d'ensemble, Au fond, Lampe, Inverser X et Y, Visite depuis le début.
- Essais : `langue(p)` change de langue par les trois points, `infos(p)` ouvre Sources et limites. Les captures numérotées ont deux repères de plus.

## Changements du 23/12/2026 — plus aucun cadre, deux niveaux, un seul débit (décisions de Clément)

- **Plus aucun cadre** sur la carte et dans la 3D : des mots et des signes posés sur la rivière, une ombre pour les lire, deux voiles en haut et en bas
  (`.voile`). Seules les fiches à lire ou à remplir (Sources et limites, Point GPS) gardent un verre sombre. Essai : `aucun_cadre_a_l_ecran_et_le_courant_passe_partout`.
- **Deux niveaux.** En bas : Fosses, Zones, Couches (et Coupe sur la carte), trois points. Chaque bouton pose une ligne de mots (`.file`) et une phrase (`.laykey`).
  Le dernier mot, « Simulation » (`.simu`), ouvre le second niveau (`.opt`) : débit, dessin, hauteur, arrivées, curseurs. `sheetFit` mesure la ligne et remonte la manette.
- **Zones** réunit les carnassiers, le cisaillement (bande et ligne ensemble), les zones de calme, les contre-courants et les zones de Best. Une zone absente au débit choisi
  n'est pas proposée. Dans la 3D, la vue s'y rend (`placeShow`). Les teintes ne viennent plus avec la couche Courant ; un trait de contre-courant reste violet.
- **Un seul débit pour toute la page** : celui du jour à l'ouverture (`todaySit`, la plus haute des deux rivières) ; les curseurs entraînent aussi les zones (`ligFollow`).
- **Visite** : `TOUR_SLOW` règle son allure (2 = deux fois plus lente que la première, environ 2 min 45 à Namur). Nom une seconde après le départ de la caméra. Fosses vides en une
  seconde, sans teinte. Une visite coupée reprend au même lieu.
- **Analyse** : rien n'avance seul ; Précédent, Suivant, compteur, accès direct aux quatre débits. Glisser le doigt laisse la phrase à l'écran. Un spot peut avoir ses propres phrases
  dans `META.recit` (situation → « intro » ou numéro de règle → fr, en) ; sans elles, la phrase `explique` de la règle. Celles de Namur : `scene_spot/recit_confluence.json`,
  à ne jamais reprendre pour un autre spot.
- **Vocabulaire** : « médian » remplace « habituel » à l'écran et dans le mode d'emploi (les noms `usual`, `habituel` restent dans le code et les données).
- Essais : 132, dont cinq nouveaux. Échoue toujours, comme avant : `accueil_onglet_reglementation_ou_la_peche_est_interdite`.

## Changements du 23/12/2026, nuit — un canal sans débit mesuré (premier cas : Blaton-Ath)

- `scene_spot.py --spot FICHIER.json` : ce qui est propre au spot. Clés : `eau` (« canal »), `mots` ({en, fr} : phrases qui remplacent celles de `TEXT`, plus
  `guideLead`, `waterMore`, `reglIci`, `reglDate`), `lieux` (nom, phrase, contour en mailles), `exemple` (une maille lue sur la carte), `recherche` (la balise
  `claude:search`). Sans `--spot`, rien ne change : dix essais de la page du premier spot, relancés avec ce gabarit, passent.
- **`eau: "canal"`** : les mots qui parlent de rivière, de crue ou de barrage changent, « Sources et limites » dit qu'aucun débit n'est mesuré, la vue d'ensemble cadre toute
  l'eau (`PLACES.top`), et `scene_spot/guide_canal.py` tire le mode d'emploi et la réglementation de ceux du gabarit. Si une phrase du gabarit change, la construction
  s'arrête et la nomme : corriger `guide_canal.py`.
- **`META.lieux`** (`tourPlaces`) : la visite d'un spot sans fosse présente des lieux mesurés sur le relevé, éclairés doucement, puis l'eau revient. À Blaton, aucune fosse selon les trois règles.
- `lightHD.png` et `light2.png` (Blender) ne sont demandés par la page que s'ils sont dans `SITE` : plus d'erreur 404 en console.
- `captures_guide.py` renumérote les commandes présentes ; `VISITE_S` choisit la seconde de la visite à photographier. `essais.py` : `POINTS=points.json` donne les points d'essai d'un autre spot.
