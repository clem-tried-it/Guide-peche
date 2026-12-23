# Données propres à un bief (`<id>.json`) — format, version 1

Un fichier par page 3D : le bief entier (`sambre-09.json`) ou une part (`sambre-14-3.json`). `index.json` : la liste dans l'ordre de chaque voie.
Tout est en Lambert 72 (EPSG:31370), mètres ; altitudes en m DNG ; profondeurs en m sous l'eau du bief. Une valeur absente vaut `null` : rien n'est deviné.

    python3 prepare.py sambre-14          un bief (toutes ses parts), relançable ; services du SPW en cache
    python3 prepare.py voie sambre        toute une voie, puis le contrôle de la voie
    python3 prepare.py controle sambre    contrôle de la voie seul (niveaux, longueurs, voisins)

## À lire d'abord (trois pièges)
1. **Appartenance : `prep/carte/id1.npy`, pas celui de `carte/cache/`.** L'original coupe chaque sas d'écluse en deux et donne au bief voisin de l'eau des bras de barrage
   (jusqu'à 6 700 m² sur la Sambre, 2 à 5 m trop haut ou trop bas). Même rangement, mêmes numéros ; **255 = sas** : à aucun bief (son eau monte et descend), à traiter comme « autre eau ».
   `scene_bief.py --carte /home/claude/travail/biefs/prep/carte` suffit.
2. **Une part = les mailles du bief dont l'abscisse est dans [pk0, pk1[** ; abscisse = celle du point le plus proche de l'axe du SPW (`axe`, un point par mètre). `from prepare import mailles` :
   `mailles("sambre-14-3")` rend altitudes, masque de la part, autre eau et cadre, prêts à l'emploi.
3. **`fond.median` = le médian propre du bief entier**, le même pour toutes ses parts (décision du 23/12/2026). À mettre dans `META.usual` ; fosses, seuil, lieux et phrases « sous le fond médian »
   en partent. Quand le bief partage son eau avec une autre voie (`fond.plan`), la carte 2D garde un médian commun à tout ce plan d'eau : il est dans `fond.median_carte` et ne sert qu'à elle
   (à blaton-ath-01, il est 90 cm plus bas que le fond du bief : tout serait rouge et sans fosse). Biefs concernés : blaton-ath-01, nimy-blaton-peronnes-01 à 03, les deux Grands Larges, sambre-11, sambre-18.

## Clés
| clé | contenu |
|---|---|
| `id`, `bief`, `voie`, `partie` | `partie` = [n, sur] ou `null` ; n croît avec l'abscisse du SPW |
| `nom`, `nom_bief`, `nom_voie` | {fr, en}. Une part porte le nom des repères du SPW (pont, localité) les plus proches de ses deux bouts ; `bouts` dit lesquels et à quelle distance |
| `pk0`, `pk1`, `longueur_m` | abscisses du SPW (m depuis le début de la voie) |
| `sens` | 1 : l'abscisse croît vers l'aval ; -1 : vers l'amont ; 0 : bief de partage (plus haut que ses deux voisins) ; `null` : pas de voisin mesuré |
| `precedent`, `suivant` | {id, par} dans l'ordre des abscisses ; `par` = « coupure » (même eau) ou « ouvrage » (écluse ou barrage) ; `null` au bout |
| `jonctions` | autres voies de la même eau : [{id, bief, x, y, contact_m}] |
| `emprise`, `mailles`, `cadre` | eau de la part [xmin, ymin, xmax, ymax] ; mailles de 50 cm ; `cadre` = {col0, lig0, w, h} du fichier du SPW (marge et arrondi de `scene_bief.py`) |
| `axe` | points de l'axe de pk0 à pk1, simplifiés à 0,5 m |
| `niveau` | `eau` (à mettre dans `META.water`), `bas` (le laser ne se trompe que vers le haut : le vrai niveau est entre `bas` et `eau`), `n` lectures, `pres` (à 5 cm près), `bief` (niveau du bief entier), `pente_cm` (du début à la fin du bief, + = l'eau monte avec l'abscisse ; 0 = moins de 3 cm ; `null` = pas mesurable), `troncons` [{pk, n, niveau}], `plus_haut_fond`, `au_dessus` {mailles, max_cm} |
| `fond` | `median` (propre au bief), `median_carte` (carte 2D), `plan`, `median_bief` et `median_part` (mesurés ici, mailles de 50 cm), `profondeur_mediane` = eau - median, `profondeur_mediane_part`, `profondeur_max`, `seuil_fosse` (m sous le médian) |
| `fosses` | critères de la page, règle du 23/12/2026 (commit 526918b, portée dans `fosses.c`) : le reste d'une zone qui descend plus bas que ses fosses fermées est listé aussi, comme creux (`fermee` = false) ; `sortie_m` = hauteur à remonter pour en sortir (seuil 20 % de la profondeur médiane, 50 cm au moins ; 50 m² au moins) : [{n, fermee, sortie_m, x, y, pk, profondeur, sous_median, surface_m2, long_m, large_m, rive_m, cote, coupee, contour}] par `sous_median` décroissant ; `coupee` = touche le bout d'une part |
| `lieux` | 4 à 8 lieux de la visite, dans l'ordre : [{cle, type, nom, ou, dit, x, y, pk, zone, surface_m2, fosse, mesures}]. `type` : fosse, creux, marche, bord, haut-fond, large, etroit, seuil. `zone` = contour Lambert 72 ; `fosse` = n de la fosse ou `null` |
| `reglementation` | `regles` (texte officiel du SPW par tronçon, avec sa part de l'eau en %), `interdites` [{raison, lieu, anneaux}], `ponts` [{nom, genre, anneaux}] (pêche interdite du haut des ponts et passerelles), `phrase` {fr, en}, `sans_indication_pct`, `date_lecture` |
| `reperes` | [{genre, nom, nom_spw, x, y, pk, axe_m, source}] ; genre : ecluse, barrage, pont, passerelle, porte de garde, confluent, commune, localite, hameau… |
| `controle` | ce qui a été vérifié et `anomalies` (phrases) |

Position -> maille du cadre : `i = (x - gx) / px - 0.5 - col0`, `j = (gy - y) / py - 0.5 - lig0` (gx, gy, px, py : en-tête du fichier du SPW).
Les fosses sont celles que la page trouvera avec le même `cadre`, le même niveau et le même fond médian.
Source : Service public de Wallonie (SPW). **Fichiers internes, à ne pas publier tels quels** : `axe`, les `reperes` de source « voies hydrauliques » et les abscisses (`pk`) viennent du service VOIESNAVIGABLES, dont les tracés ne doivent apparaître dans aucun fichier publié.
