# Essai 3D « rendu maximal » (23/12/2026)

Trois images d'exemple demandées par Clément, Meuse à Profondeville. Rien n'est publié.

- `hauteurs.py` : hauteurs du sol, des arbres et des toits (SPW, MNS laser 2021-2022, 50 cm), lues par lots de 4 000 points (`identify`, multipoint). Mesuré : 1 048 576 points en 152 s avec 3 demandes à la fois. L'export en image ne donne que des paliers de 3,8 m : inutilisable.
- `fond.py` : fenêtre du relevé du fond (50 cm) et du bord lissé, depuis le cache de la carte. `scene.py` : assemble fond et berges.
- `rendu.html` : moteur WebGL2. Rayons lancés dans la pyramide des hauteurs maximales, soleil à ombre douce, ciel, un rebond, eau (réflexion, réfraction, absorption), passes accumulées. `tire.py` : tire une image. `habille.py` : pose l'habillage de la vraie page.
- Relief du fond exagéré 2 fois (`EX`). Inventés : grain, façades, feuillage de près, couleur du fond sous l'eau, eau claire.
- Poids mesuré sur 4,2 km² : 0,66 Mo à 2 m et 25 cm de pas, soit environ 47 Mo pour 300 km² (300 m de chaque côté des 501 km).
- Pas mesuré : la vitesse sur un iPhone. Licence du MNS à lire sur sa fiche avant toute publication.

## Page d'essai (23/12/2026, soir)

Demande de Clément : essayer ce rendu dans une page privée, au même endroit, avec le fond en priorité, puis couleurs, débit et couches.

- `page/` : `nuanceurs.js` (programmes de la carte graphique), `moteur.js` (hauteurs, caméra, dessin), `page.js` (gestes, couches, courant), `textes.js` (français et anglais). Les images se refont avec `donnees_page.py` et `courant_page.py`.
- **Trois couches de hauteurs** : 50 cm sur 1 km (le relevé), 2 m sur 4 km (collines), et une couche fine refaite autour du regard, de 25 cm à 1,6 cm. La couche fine passe exactement par les mesures ; cailloux, rides et surface des blocs y sont de vrais petits reliefs, inventés, avec leur ombre.
- **En mouvement** : un rayon par point, une ombre, finesse réglée d'après la durée mesurée. **À l'arrêt** : 48 passes de lumière, par bandes d'environ 26 ms.
- L'iPhone n'accepte sûrement que le rendu sur 16 bits : tout est prévu pour. Au démarrage, la page compare trois hauteurs rangées par la carte graphique au calcul du processeur, et change de méthode si elles diffèrent.
- **Courant** : `courant/calcul.py`, même calcul que la confluence. Vérifié : à niveau d'eau fixe et avec une seule rivière, les champs à 80 et 200 m³/s sont proportionnels (écart relatif 1e-7). Un seul champ suffit ; le débit ne change que la force. Pour un dessin propre à la crue, il faudrait le niveau d'eau mesuré à ce débit.
- **Zones** : modèle CC de la page « zones d'intérêt CC », lues telles quelles.
- « Aide », tout en bas : durées mesurées sur l'appareil.
