# Chantier « carte » : la Wallonie en 2D (23/12/2026)

Remplace le chantier « menu » de `CONTRAT.md` : **l'entrée est une carte qu'on zoome, pas une liste.** L'auteur a approuvé les rendus : « c'est parfait », « magnifique ». Les regarder avant d'écrire une ligne :
`apercu/Apercu carte de Wallonie.png`, `apercu/Rendu 1 - la carte et la 3D a demander.png`, `apercu/Rendu 2 - Chercher.png` (code : `apercu/rendu.py`, `d.py`, `fond.py`, `c.py`, `lacs.py`). Le résultat doit leur ressembler.

## Où travailler
`/home/claude/travail/biefs/carte/` : `outils/` (scripts), `cache/`, `site/` (ce qui sera publié), `vues/` (captures), `JOURNAL.md` (tenu à jour après chaque étape : fait, en cours, suite, commandes pour reprendre). Ne rien écrire ailleurs. Lecture seule partout ailleurs. Ne rien publier, ne rien pousser : c'est la session principale qui s'en charge.
Acquis à reprendre, sans refaire : `donnees/sortie/reseau.json` (33 voies, 115 biefs, noms du SPW), `donnees/commun.py` (lecture du relevé par fenêtres, axes, projection), `menu/index.html` (ossature FR/EN, carte des axes, liste : prendre ce qui est bon), `apercu/red.npy`.

## Ce que voit la personne
1. **Ouverture** : « Où pêchez-vous ? », toute la Wallonie vue du ciel (assombrie comme dans les rendus), les grandes villes, les voies d'eau nommées. Bleu = cours d'eau, orange = canaux, vert = lacs. Vraie frontière de la Région (pas les bords en escalier de l'aperçu). Trois mots en bas, « Cours d'eau · Canaux · Lacs », qui éclairent une famille ; puis « Mes repères · Chercher · Aide ».
2. **Zoom** au doigt, continu et fluide : plus de villes et de villages, petits canaux et bras, puis **le fond en couleurs** (écart au fond médian, avec relief ombré), sur la photo aérienne. Double toucher : zoome. Toucher une voie d'eau de loin : la carte y va.
3. **Titre en haut** : la voie, et dessous le nom du bief au centre de l'écran (« De l'abbaye d'Aulne à Landelies · 2,6 km »). Le bief n'est qu'un nom affiché.
4. **« Carte 3D »** en grand quand la 3D existe à l'endroit regardé et qu'on est assez zoomé. Sinon « 3D à venir », et dessous « Demander la 3D ici ». Les endroits 3D sont dans `site/lieux3d.js` : `[{id, nom:{fr,en}, lat, lon, rayon_m, lien}]`. Aujourd'hui un seul : la confluence de Namur, https://claude.ai/artifact/RsBfkHDnHRJpjii7AioagA (50.4612 N, 4.8710 E, environ 300 m). D'autres s'ajouteront en une ligne (le canal de Blaton arrive). Lien par `<a href target=_blank rel=noopener>`, jamais window.open.
   « Demander la 3D ici » ouvre le formulaire existant, point prérempli : voir comment la page Confluence et `demande-spot.html` (branche `formulaire` du dépôt GitHub clem-tried-it/Guide-peche, à lire avec git) passent les données. Ne jamais recopier le jeton du bot dans nos fichiers.
5. **Chercher** (rendu 2) : trois familles avec la silhouette réelle de chaque voie, longueur, nombre de biefs ; puis les résultats pendant qu'on tape (ville ou village, écluse ou barrage, voie, bief, lac), sans tenir compte des accents ni des majuscules. Toucher un résultat : la carte y vole. **Accepte aussi des coordonnées collées** (décimales avec point ou virgule, degrés-minutes-secondes, ordre inversé reconnu grâce aux limites de la Wallonie) **et un lien Google Maps** (`@lat,lon`, `q=`, `ll=`, `!3d…!4d…`). Un lien court (`maps.app.goo.gl`) ne contient pas les coordonnées et la page n'a pas le droit d'aller les lire : le dire en une phrase et demander de coller les coordonnées. Point hors de Wallonie : le dire.
6. **Mes repères** : appui long (0,6 s) sur la carte → coordonnées, « Copier », « Garder comme repère », nom modifiable. Liste, aller au repère, supprimer, « Copier mes repères » (texte lisible, que « Coller des repères » relit). Gardés dans l'appareil seulement (localStorage, try/catch), le dire. Un repère s'affiche par une croix fine avec son nom.
7. **Aide** : un vrai mode d'emploi court, FR et EN.
8. FR et EN partout, langue de l'appareil par défaut. Pas de bouton « Autour de moi ».

## Règles
- Vouvoiement. Style de la page Confluence : aucun cadre, des mots posés sur l'image, Schibsted Grotesk. Ni cercle ni épingle. « Fond médian », jamais « habituel ». « L'auteur », jamais un prénom.
- Rien d'inventé : noms, longueurs et formes viennent des données. Le fond n'est jamais lissé ni complété.
- Échelle des couleurs : ± 1,5 m autour du médian du bief pour les cours d'eau et canaux ; étirée lac par lac pour les lacs. La légende affichée dit toujours l'échelle de l'endroit regardé.
- Niveau, profondeur, fosses : ne donner que ce qui est mesuré.
- Crédit visible : « Service public de Wallonie (SPW), CC BY 4.0 ». Vérifier et citer la source et la licence des noms de lieux.
- **Exportable et utilisable hors ligne** : le dossier `site/` doit marcher ouvert depuis un disque (`file://`). Donc aucun fetch : données dans des fichiers `.js` (`window.X = …`), images par `<img>`. Aucune bibliothèque extérieure ; polices Google avec repli correct.

## Images (l'hébergement interdit toute image extérieure)
- Pyramide en Lambert 72, carreaux de 1 024 px en WebP (JPEG si plus sûr), échelles 512, 256, 128, 64, 32 m/px sur toute la Wallonie (selon besoin), puis 16, 8, 4 et 2 m/px seulement le long des voies relevées et des lacs (500 m de chaque côté). Photo : `IMAGERIE/ORTHO_2026_PRINTEMPS/MapServer/export` du SPW, 4 096 px au plus par demande, 2 demandes à la fois au plus, tout en cache.
- Fond en couleurs : carreaux transparents, 1 ou 2 m/px au plus fin et niveaux réduits au-dessus (réduire les altitudes, puis colorer).
- Limites de publication : 256 fichiers et 64 Mo par envoi, 32 Mo par fichier. Viser 700 fichiers et 130 Mo au total au plus. Une photo de moins près plutôt qu'un dépassement.
- iPhone 14 Pro Max : mémoire des images plafonnée (carreaux oubliés les plus anciens d'abord), canvas ≤ 16 Mpx, zoom fluide. Ne charger que ce qui est visible.

## Ordre
1. Moteur de la carte avec la Sambre seule, captures. 2. Tout le réseau et les 5 lacs. 3. Chercher, repères, 3D à venir, aide, EN. 4. Contrôles.
À chaque étape, `site/` doit rester une page qui marche : une coupure de crédit peut arriver à tout moment.

## Contrôles avant de dire « fait »
- 30 mailles tirées au hasard (cours d'eau, canaux, lacs) : couleur du carreau = couleur attendue d'après le relevé.
- Position : 10 points connus (ouvrages du SPW) tombent sur la bonne eau à moins de 5 m.
- Recherche : 25 requêtes, dont coordonnées et liens Google Maps, et 5 qui doivent échouer proprement.
- Aucun texte coupé ni superposé à 390×844, 320×568, 844×390, 1280×800, FR et EN. Captures REGARDÉES une par une.
- Console vide. Page ouverte en `file://` : marche. Nombre de fichiers et poids total.
- Essais automatiques dans `outils/essais_carte.py`.

## Machine
2 processeurs, 8 Go, partagés avec un autre agent. Un seul navigateur à la fois, jamais de `pkill` sur ce qui n'est pas à vous, relevé toujours lu par fenêtres. Boucles lourdes en numpy ou en C. Python de confiance : `python3`. Navigateur : playwright/chromium, modèle de prise de vue dans `/home/claude/travail/verif/regardv.py`.
