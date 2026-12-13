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
non recontrôlé au pixel près ce jour-là).

## 2. Page « carte zoomable + 3D » — `scene_spot.py`

    python3 -I scene_spot.py DOSSIER_TIF 4.8710 50.4612 260 220 SITE --titre "Sambre–Meuse confluence" --lieu "Namur, Belgium" \
        --titre-carte "Sambre – Meuse at Namur: depth differences" --cache CACHE --apercu-3d apercu.jpg \
        --arrets "The Meuse channel, downstream of the point|Off the point of the confluence|The pit along the left bank of the Meuse"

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
- `scene_spot/gabarit.html` est la page (anglais). `--apercu-3d` est une capture de la page elle-même : générer
  une première fois sans, capturer, puis relancer.

## 3. Captures et contrôles — `scene_spot/captures.py`, `scene_spot/examen.py`

Chrome sans écran, rendu logiciel, aucune requête extérieure. Préparer un dossier `vendor` :

    mkdir -p vendor/fonts
    curl -o vendor/three.r128.min.js https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js
    curl -A "Mozilla/5.0 Chrome/130" -o vendor/fonts/fonts.css "https://fonts.googleapis.com/css2?family=Barlow:wght@400;500;600&family=Barlow+Condensed:wght@500;600&display=swap"
    (cd vendor/fonts && for u in $(grep -o "https://fonts.gstatic.com[^)]*" fonts.css | sort -u); do curl -sO "$u"; done)

    python3 -I scene_spot/captures.py SITE plan.json SORTIE vendor
    python3 -I scene_spot/examen.py SITE FICHIER_TIF analyse.json vendor examen.json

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
