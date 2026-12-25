# Fabriquer les pages de Science & Pêche

Tout ce qu'il faut pour refaire les pages publiques qui sont à la racine de la branche `debits`.
Chaque page est un seul fichier (les captures du manuel, dans `manuel/`, sont les seules images à part), servi à l'adresse
`https://htmlpreview.github.io/?https://github.com/clem-tried-it/Guide-peche/blob/debits/<page>.html`.

| Page | Sources | Commande (depuis la racine du dépôt) |
|---|---|---|
| `filon.html`, l'hebdomadaire | `sources/filon/` | `python3 sources/filon/assembler.py` |
| `roadbook.html`, le programme d'une sortie | `sources/roadbook/` | `python3 sources/roadbook/assembler.py` |
| `debits.html`, les débits en direct | `sources/debits/` | `python3 sources/debits/assembler.py` |
| `manuel.html`, le manuel d'utilisation | `sources/manuel/` | `python3 sources/manuel/assembler.py` |
| `legislation.html`, les règles de pêche | `sources/legislation/` | `python3 sources/legislation/assembler.py` |

Ne jamais corriger une page directement : corriger la source, puis assembler. Le Filon reprend les calculs de
`sources/roadbook/moteur.js` (heures, saisons, stations, état de la rivière), la Législation aussi (heures, dates) : les changer là, puis réassembler les trois.
Le manuel et la Législation partagent `sources/commun/page.css`.

## Le manuel suit chaque changement

Toute page modifiée (accueil, Carte, vues 3D, Débits, Roadbook, Filon, Demande) met à jour le manuel dans le même envoi :

1. `sources/manuel/contenu-fr.js` et `contenu-en.js`, les deux ensemble : même plan, mêmes renvois (l'assemblage le vérifie). Reprendre
   mot pour mot les noms des boutons, dans chaque langue. La date du bas de page (`pied`) change aussi.
2. Si l'écran a changé, sa capture, en français et en anglais : 400 × 780 points à l'échelle 2, PNG de 800 × 1560, sans donnée
   personnelle. Les scripts de `sources/essais/captures/` les refont à partir de copies locales des pages (dossier `SITES`), sans rien envoyer.
   Puis `python3 sources/manuel/images.py <dossier>`. **Commiter `manuel/` avant d'assembler** : la page demande chaque
   capture à l'adresse du commit qui l'a apportée (jsDelivr, sinon GitHub).
3. Assembler, essayer sur téléphone et sur ordinateur, dans les deux langues.

## La législation, à relire chaque année

`contenu.js` porte les règles, `page.js` les périodes des trois zones (tableau `P`), `moteur.js` les dates mobiles et les heures.
Les textes à relire : l'arrêté du Gouvernement wallon du 8 décembre 2016 et ses modifications, la brochure et les pages de la Maison
wallonne de la pêche. Chaque chiffre vient d'un de ces textes ; ce qui n'y est pas confirmé n'est pas écrit. À refaire :

- dès que permisdepeche.be rouvre (fermé depuis le 22 octobre 2026) : retirer la phrase datée et le bouton « Avis de fermeture » de la
  rubrique Permis, et mettre les prix de 2027, indexés à partir du 1er janvier (la page donne ceux de 2026 et le dit) ;
- avant le 31 décembre 2027 : le brochet à relâcher en eaux calmes prend fin ce jour-là, et la page prévient qu'elle est périmée après ;
- dès qu'un nouvel arrêté paraît. Changer la date « Relu le… » dans `contenu.js`.

## Le numéro du dimanche, pas à pas

1. **Lire la semaine.** `python3 sources/filon/assembler.py` prend les débits, les estimations et la météo du moment ;
   `python3 sources/essais/essai.py` écrit ensuite les huit jours tels que la page les dit, puis ses contrôles.
   Si un import manque : `pip install --break-system-packages -q playwright opencv-python-headless numpy scipy`.
2. **Ne rien répéter.** Lire tous les fichiers de `sources/filon/numeros/` : un poste, un leurre, une idée reçue ou une étude
   déjà utilisés ne reviennent pas avant trois mois.
   Exception, le numéro 1 (27 décembre 2026) : la section `leurre` du numéro 0 reste, avec le grub, son image et la phrase de
   l'auteur, « Rien de tel qu’un grub animé lentement le long d’une cassure ». Le leurre change à partir du numéro 2.
3. **Choisir** ce qui aide vraiment à pêcher cette semaine-là : un poste, une idée sur l'heure, un leurre, quatre idées reçues.
   Rivières basses et claires, crue annoncée, gel, redoux : le choix en découle, et il se voit dans les textes.
4. **Vérifier.** Chaque étude citée a été ouverte et lue (résumé au moins, en le disant dans `lues`). Chaque chiffre est dans
   l'étude. Le DOI s'ouvre. Une étude faite ailleurs (lac, bassin, autre espèce) est présentée comme telle.
5. **Écrire** `sources/filon/contenu.js`, le français puis l'anglais. Le reste de la page ne change pas.
6. **Dessiner** ou choisir les images (voir plus bas).
7. **Assembler, essayer, regarder.** Relancer les deux commandes du point 1. Aucun « A CORRIGER ». Regarder chaque capture
   `iphone-*.png`, puis `reponses.png`, `en.png` et `pc.png`. Relire la page entière comme quelqu'un qui la découvre.
8. **Archiver** : copier `contenu.js` sous `sources/filon/numeros/NNN.js` (001, 002…).
9. **Mettre en ligne** : un seul commit sur `debits` avec `filon.html` et `sources/filon/`, puis `git push origin debits`.
   Contrôler que `https://raw.githubusercontent.com/clem-tried-it/Guide-peche/debits/filon.html` a la même empreinte que le
   fichier local (jusqu'à cinq minutes d'attente). Auteur des commits : le même que le dernier commit de la branche.

## `contenu.js`

Un objet `NUMERO`. Les débits, la météo, les heures de pêche, la phrase de couverture et les jours restants avant la fermeture
se calculent à l'ouverture de la page : ne jamais les écrire dans les textes.

- `n`, `beta`, `le` : le numéro, `false` à partir du numéro 1, la date du dimanche (`AAAA-MM-JJ`).
- `lues` : la phrase qui dit ce qui a été lu, et où (résumé ou texte complet).
- `poste` : `sur` (au-dessus du titre, 62 caractères au plus), `p` (un paragraphe, 60 mots au plus), `dort` (l'eau est basse),
  `monte` (elle monte), `note` (ce que montre l'image). `{carte}` devient le lien vers la Carte.
- `heure` : `sur`, `p`, `apres`. Entre les deux, la page écrit elle-même les heures de la semaine.
- `leurre` : `sur`, `p` (peut rester vide), `dort`, `monte`. Tailles en cm, poids en g.
- `vf` : `sur`, quatre questions `q` (`d` l'idée reçue, `v` vraie ou fausse, `r` le verdict en cinq mots, `t` l'explication en
  50 mots au plus, `s` le rang de l'étude dans `etudes`), `fin` (cinq phrases, de zéro à quatre bonnes réponses).
  Mélanger le vrai et le faux.
- `dossier` : `sur`, `h` le titre, `p` l'accroche toujours visible (deux ou trois paragraphes), `suite` le dossier complet, caché
  sous « Lire le dossier », `note`. Un morceau de `p` ou de `suite` est un texte (un paragraphe), `{h:"…"}` (un sous-titre),
  `{l:["…"]}` (une liste) ou `{img:"nom",note:"…"}` (une image de `img/`, 1290 × 840 ou de même largeur).
- `etudes` : `["Auteurs, revue, année", "DOI"]`. Les quatre premières servent aux quatre questions, dans l'ordre.

## Le dossier du mois

Il paraît le premier dimanche du mois et reste en place, inchangé, jusqu'au dernier dimanche du même mois. Les numéros sans
nouveau dossier ne changent que `poste`, `heure`, `leurre` et `vf`. Le dernier dimanche du mois, `sur` annonce le suivant.

- Janvier 2027 (numéro du 3 janvier) : **les darses en hiver**. Point de départ : l'étude de la Severn (Nolan et al., 2024) et
  `sources/filon/dossiers/darses.json`, dix-neuf bassins mesurés sur le relevé du fond du SPW, avec leur contour à l'échelle.
  Lire ses champs `lecture` et `a_verifier` avant d'en publier un chiffre. Le dossier choisit et compare, il ne recopie pas la liste.
- Février 2027 : à choisir le 31 janvier (sandre, perche et brochet ferment ce soir-là).

## Images

- **Le grand sandre** au fond de la rivière vidée est l'image du Filon : couverture, page d'accueil, icône (`dessins/fossile.py`).
  Elle ne change pas d'un numéro à l'autre. L'ancienne croix se redessine avec `dessins.py couverture`.
- **Réserve** : `img/banque/` contient des images prêtes. Copier celle qui convient sous le nom attendu, puis la retirer de la réserve.

| Réserve | Pour | Ce qu'elle montre |
|---|---|---|
| `ile.webp` | `poste.webp` | une île, le calme qui la suit et la limite avec le courant |
| `elargissement.webp` | `poste.webp` | le lit s'élargit d'un coup (sortie d'écluse, de pont étroit), l'eau dort dans les coins |
| `shad.webp` | `leurre.webp` | un shad |
| `lame.webp` | `leurre.webp` | une lame vibrante |
| `dropshot.webp` | `leurre.webp` | le montage drop shot |
| `crank.webp` | `leurre.webp` | un poisson nageur à bavette |
| `flocon.webp`, `goutte.webp` | `vraifaux.webp` | le froid ; la pluie ou l'eau trouble |

- **Un leurre se dessine désormais comme le grub du numéro 0** : sculpté, nageant dans une rivière dont le courant est calculé
  autour de lui (`dessins/leurre.py`, trois minutes). C'est le style préféré : partir de `grub()` pour les suivants.
- **Nouvelle image** : `python3 sources/filon/dessins/dessins.py <nom>` dessine un essai `img/essai-<nom>.webp`. Les fonctions déjà
  écrites servent de modèles. Une simulation de courant dure environ cinq minutes.
- **La fenêtre** (`dessins/fenetre.py`) : la confluence de Namur, relief et courant réels, avec un carré d'où l'eau a été retirée. C'est
  l'image de la page Demande (branche `formulaire`).
- Semaine et heure gardent leur image. La note du poste décrit toujours l'image réellement montrée.
- Regarder chaque image en grand avant de la garder : une forme qu'on ne reconnaît pas tout de suite est refaite ou abandonnée.
- Ni flèche, ni texte, ni logo dans une image, et rien qui puisse passer pour une flèche.

## Règles d'écriture

- Vouvoiement, ton professionnel, phrases courtes. Aucun mot familier, aucune abréviation de message, aucun clin d'œil forcé.
- Titres sans article, en un mot quand c'est possible : Carte, Débits, Roadbook, Filon, Législation ; Semaine, Poste, Heure, Leurre, Vrai ou faux, Dossier.
- Aucune flèche, nulle part.
- « Science & Pêche », en haut à gauche de chaque page, ramène à la page d'accueil.
- FR EN, en haut à droite de chaque page : le bloc `.langues` est le même partout (accueil, Carte, Débits, Roadbook, Filon, vues 3D,
  formulaire), à la même place au point près. Le changer sur une page, c'est le changer sur toutes. Le choix est gardé sous `langue`
  pour les pages de ce dépôt ; `#lang=en` dans un lien l'emporte.
- Dire ce qu'il faut faire, où et avec quoi. Pas de généralité qui vaudrait pour n'importe quelle semaine.
- Dire « on ne sait pas » quand c'est le cas, et ce qui reste à vérifier dans nos rivières.
- La terre cuite `#d97757` est réservée à la montée très rapide de l'eau.
- Le français et l'anglais disent la même chose, chacun dans une langue naturelle.

## Règles de fond

- Page publique : aucun prénom, sauf une fois, au tout début du manuel (« Science & Pêche vous est offert par… »). Aucun nom de personne, aucun spot personnel, aucune sortie, rien sur la vie privée de l'auteur.
- Sandre, perche et brochet sont fermés du 1er février au premier samedi de juin (`ouverture` dans `moteur.js`). Pendant la
  fermeture (en 2027 : du 1er février au 4 juin), aucun conseil pour les chercher ni pour les attirer. En eaux calmes (Meuse, Sambre, canaux),
  **les leurres et les poissons-appâts sont alors interdits pour toutes les espèces**, sauf un leurre de 7 cm au plus lancé à la mouche :
  aucun conseil au leurre. Le silure reste ouvert, au ver par exemple. Parler des espèces ouvertes, du repérage, de la lecture de
  l'eau, du matériel. Vérifier chaque année le règlement sur le site officiel de la Wallonie.
- Sécurité : quand la rivière monte très vite, la page dit de rester loin du bord. Aucun conseil ne pousse à s'approcher.
- Aucun nom de vidéaste, aucune phrase recopiée d'une étude, d'un livre ou d'une vidéo.
- Aucune marque, aucun lien marchand.

## Liens entre les pages

- `roadbook.html#jour=AAAA-MM-JJ` ouvre une sortie ce jour-là ; `#spots=50.36371,4.33310,Nom;…` y dépose des spots (60 au plus). La Carte
  (fiche d'un point, « Mes repères ») et les vues 3D (fiche « Point GPS ») s'en servent. Le lien porte tout : rien n'est envoyé.
- `manuel.html#voir=carte` ouvre une partie, `manuel.html#voir=fosses` une rubrique ; `legislation.html#voir=darses` de même.
- `#lang=fr` ou `#lang=en` impose la langue ; les autres paramètres suivent avec `&`.

## Pièges déjà rencontrés

- `htmlpreview` réécrit les balises `<script` et `<head` : ne pas les écrire dans une chaîne de caractères.
- Safari ne connaît pas `filter` sur un canevas : les lueurs passent par `shadowBlur`.
- Open-Meteo refuse souvent l'adresse partagée d'une session. La page lit la météo en direct chez le lecteur : sans météo de
  secours, elle reste juste.
- Les images de `dessins/` se calculent avec `relief.c` et `courant.c`, compilés au premier emploi (gcc). Ne pas enregistrer les
  exécutables ni les images d'essai (`.gitignore`).
- Un guillemet droit dans un texte de `contenu.js` casse la page : utiliser « », “ ” et l'apostrophe ’.
