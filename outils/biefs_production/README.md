# Produire la carte et la 3D d'un bief (mis à jour le 23/12/2026, 8 h 45)

## La commande (une par bief, toutes ses parts d'un coup ; la même pour une rivière et un canal)
    cd /home/claude/travail/biefs/bief3d/depot && python3 -I outils/scene_bief.py BIEF SITE --cache ../cache
`BIEF` : identifiant de `reseau.json` (`sambre-09`, `blaton-ath-11` et non `blaton-ath-11-2`). `SITE` : dossier à publier (`../../prod/ath`…).
Code de sortie 0 = tous les contrôles sont bons ; 1 = lire la ligne « ÉCHEC » ou « À REFAIRE ».

| option | ce qui est refait | durée |
|---|---|---|
| (rien) | relief, photo, accueil, page | 35 à 60 s par page (photo en ligne, puis en cache) |
| `--etape accueil` | images d'accueil et page | 25 s par page |
| `--etape page` | mots, lieux, réglementation dite, noms, voisins, mode d'emploi | moins de 1 s |

À la fin d'une série : `--etape page` sur CHAQUE bief (la page d'avant peut avoir d'anciens mots, ou l'ancien axe du SPW, à ne pas publier),
puis copier les 20 images du mode d'emploi : `cp ../site/guide-*.jpg SITE/`.
Depuis le 25/12/2026, la page a aussi besoin de `menu.css`, `menu.js`, `aide.js` et `mesurer.js` à côté d'elle (voir `outils/README.md`, changements du 25/12/2026).

## Entrées
- Relevé `/home/claude/spw/tif/BATHY_50CM_ALTITUDE_DNG.tif`.
- `prep/<id>.json` et `prep/carte/id1.npy` (prep/FORMAT.md) : découpage, niveau, fond médian, noms, voisins, lieux de la visite, réglementation. Fiche absente : la commande marche, avec un niveau PROVISOIRE, sans lieux ni réglementation ; ne pas publier.
- `depot/outils/carte_wallonie/donnees/lignes_releve.json` : ligne de chaque bief, tirée du relevé.
- En ligne, si le cache est vide : lectures du relevé laser et une photo par page.

## Sorties
- `SITE/lieu/<id>/` : `meta.js`, `relief.js`, `photo.js`, `accueil.js` (4 fichiers, 2 à 6 Mo). `SITE/index.html`, `SITE/lieux.js`, 20 images `guide-*.jpg`.
- Adresses : `#<id>`, `#<id>-map`, `#<id>-3d` ; sans adresse, le premier bief ; adresse inconnue, un écran avec le lien vers la carte de Wallonie. Marche aussi ouverte depuis un disque.

## Contrôles
1. `outils/controle_bief.py SITE ID` : lancé par la commande (relief contre relevé, eau d'un autre bief, fond médian, tailles, fichiers).
2. `python3 -I outils/scene_spot/essais_biefs.py SITE /home/claude/vendor ID` : 14 essais dans un navigateur (adresses, voisins, ouverture depuis un disque, fosses contre la fiche, eau, coupe, GPS, visite, mots, réglementation, licence). 30 s environ par page. Un seul navigateur à la fois.
3. À l'œil : `bief3d/ecrans.sh SITE ID 390x844 fr-BE NOM` écrit `vues/NOM-1.jpg` et `NOM-2.jpg` (SITE relatif à bief3d/).

## Quand refaire quoi
- Niveau d'eau changé dans la fiche : la commande dit « À REFAIRE » ; relancer sans option.
- Endroits interdits ou ponts changés dans la fiche : rien ne le signale ; relancer sans option.
- Reste (noms, lieux, fond médian, phrase) : `--etape page`.
- Le gabarit commun est `outils/scene_spot/gabarit.html` : on le modifie là, puis `pages.sh` refait toutes les pages (moins d'une seconde par bief).

## Plusieurs agents à la fois
Un dossier de cache et de sortie par bief : pas de conflit. `index.html` et `lieux.js` sont réécrits par chacun à partir du disque : finir par un `--etape page`.

## Règles ajoutées le 23/12/2026 (soir)
- **Fosse coupée** : `META.coupees` (étape « page ») donne les fosses où l'eau continue au même niveau, suite du bief ou jonction (`fond.plan` de la fiche). Elles seules sont des « creux ». Un sas d'écluse ou un barrage ferme la fosse : avant, toute fosse au pied d'une écluse était dite « ouverte » (23 pages corrigées).
- `pitsFind` reprend la correction du commit 526918b ; sur les 100 pages, elle ne change aucune liste. `fosses_pages.py` compare la page, l'ancien détecteur et la fiche.
- **Coupe** : la profondeur est toujours dite aussi par rapport au fond médian.
- Les fiches (`<id>.json`) et `id1.npy` contiennent des tracés du service VOIESNAVIGABLES du SPW : à garder en interne, jamais dans ce dépôt ni dans une page.
- Les chemins `/home/claude/travail/…` sont ceux de l'atelier : à adapter ailleurs.
