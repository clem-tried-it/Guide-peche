# Journal de la carte de Wallonie
## Fait
- `outils/base.py` grille, axes ; `outils/spw.py` lecture en cache ; `outils/photo.py` photo assombrie ; `outils/relief.py lire` relevé à 1 m.
- Contrôlé : longueurs et continuité des 33 voies (axes du SPW = reseau.json) ; fonds médians qui baissent vers l'aval sur Sambre, Meuse, Escaut, Dendre, Lys.
- Ajout : Ourthe (relevée sur 4,2 km à Liège, absente de reseau.json).
- Licences lues dans Metawal (SPW) : PICC (noms de lieux) et limites administratives en CC BY 4.0.
## Commandes pour refaire (dans carte/)
    python3 outils/photo.py 16 8 4 2          # photos (cache/ortho, relançable)
    python3 outils/relief.py lire             # relevé -> cache/z1.npy, id1.npy, fonds.json (3 min)
- `outils/atlas.py` (fond | photo | index) : planches site/c/*.webp + site/carreaux.js. `outils/donnees.py` : site/donnees.js + site/lieuxdits.js.
- Page écrite : site/index.html (style), carte.js (moteur), chercher.js (recherche, coordonnées), textes.js (FR/EN), lieux3d.js.
- Fond : à une embouchure, le lit appartient à la voie la plus large ; les biefs sans maille sont dits « fond non relevé ».
- Essais : `python3 outils/essais_carte.py [couleurs positions recherche gestes mise poids]` ; vues : `python3 outils/voir.py NOM 390x844 fr 'va(50.37,4.34,1.7); photo("1")'`.
## Refaire tout (dans carte/)
    python3 outils/photo.py 16 32 8 4 2       # cache/ortho garde les images du SPW
    python3 outils/relief.py lire             # 3 min
    python3 outils/atlas.py fond && python3 outils/atlas.py photo
    python3 outils/donnees.py
Ajouter une carte 3D : une ligne dans site/lieux3d.js.
## État
- Tout est fait et essayé : dernier passage dans cache/essais.txt (`python3 outils/essais_carte.py`), aucun raté. Rien n'est publié.
- Pour essayer : ouvrir site/index.html dans un navigateur (aucun serveur nécessaire). `index.html#sambre-09` ou `#lac-eupen` ouvre directement un bief ou un lac.
- cache/ (2,9 Go) ne sert qu'à refaire les images : à garder pour éviter de redemander les photos au SPW.
## Reste possible
- Essai sur un vrai iPhone (fluidité, appui long, copie).
- Photo à 1 m/px le long de l'eau : +360 planches environ, dépasserait la limite de 700 fichiers.
