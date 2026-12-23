# Essai 3D « rendu maximal » (23/12/2026)

Trois images d'exemple demandées par Clément, Meuse à Profondeville. Rien n'est publié.

- `hauteurs.py` : hauteurs du sol, des arbres et des toits (SPW, MNS laser 2021-2022, 50 cm), lues par lots de 4 000 points (`identify`, multipoint). Mesuré : 1 048 576 points en 152 s avec 3 demandes à la fois. L'export en image ne donne que des paliers de 3,8 m : inutilisable.
- `fond.py` : fenêtre du relevé du fond (50 cm) et du bord lissé, depuis le cache de la carte. `scene.py` : assemble fond et berges.
- `rendu.html` : moteur WebGL2. Rayons lancés dans la pyramide des hauteurs maximales, soleil à ombre douce, ciel, un rebond, eau (réflexion, réfraction, absorption), passes accumulées. `tire.py` : tire une image. `habille.py` : pose l'habillage de la vraie page.
- Relief du fond exagéré 2 fois (`EX`). Inventés : grain, façades, feuillage de près, couleur du fond sous l'eau, eau claire.
- Poids mesuré sur 4,2 km² : 0,66 Mo à 2 m et 25 cm de pas, soit environ 47 Mo pour 300 km² (300 m de chaque côté des 501 km).
- Pas mesuré : la vitesse sur un iPhone. Licence du MNS à lire sur sa fiche avant toute publication.
