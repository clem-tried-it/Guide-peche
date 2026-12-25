# Carte de Wallonie en 2D (23/12/2026)

Page d'entrée du réseau : toute la Wallonie vue du ciel, le fond relevé par le SPW en couleurs, Chercher, repères, lien vers les 3D.
`CONSIGNE.md` dit ce que la page doit faire ; `JOURNAL.md` dit comment elle a été faite et contrôlée ; `page/` porte les fichiers écrits à la main (les autres sont fabriqués).

    python3 photo.py 16 32 8 4 2 1       # photo aérienne du SPW, tout en cache
    python3 relief.py lire               # relevé -> altitudes à 1 m par bief et par lac
    python3 relief.py plans              # un seul fond médian pour les voies qui se rejoignent sans écluse ni barrage
    python3 atlas.py fond && python3 atlas.py photo
    python3 fins.py lire paves           # fond à 50 cm (la maille du relevé) et choix des pavés de photo
    python3 bords.py                    # contour lissé de l'eau (compile un peu de C : il faut gcc)
    python3 fins.py relief photo planches  # hauteurs, bord et relief d'ensemble (r06), photo à 25 cm le long de l'eau (p025)
    python3 serre.py                    # échelle des couleurs de près, par bief
    python3 atlas.py index
    python3 axes.py                     # lignes des voies tirées du relevé (CC BY 4.0), pas du service VOIESNAVIGABLES
    python3 donnees.py && python3 essais_carte.py

- Une version publiée tient 512 fichiers au plus, et un envoi 256 chemins (ajouts et retraits confondus) : d'où les planches de `atlas.py`.
- Ajouter une 3D : une ligne dans `page/lieux3d.js`.
- `menu.css`, `menu.js`, `aide.js` et `mesurer.js` (menu à trois points, aide, outil Mesurer) sont communs à toutes les pages : ils se fabriquent sur la branche `debits`
  (`python3 sources/commun/artefacts.py DOSSIER`) et se publient avec la page, qui ne démarre pas sans eux.
- `axes.py` : les tracés du service VOIESNAVIGABLES du SPW servent seulement à savoir où chercher ; ils ne sont ni publiés ni gardés ici. La ligne affichée passe au milieu de l'eau relevée (`donnees/lignes_releve.json`).
- `relief.py plans` : sans lui, chaque voie a son fond médian et la couleur invente une marche à l'embouchure (vu à Blaton et à Namur). Avec lui, le bief de Namur retrouve 73,93 m, contre 73,92 m sur la page de la confluence.

## Le fond de près (23/12/2026, après-midi)

- Demande de Clément : zoomer beaucoup plus et affiner le fond partout, « même de manière synthétique » ; la carte était presque inutilisable sur les canaux.
- Sous 1,2 m par px environ, le fond n'est plus une image. Les planches `r06` (WebP sans perte) portent, tous les 50 cm : la hauteur par rapport au fond médian, à 1 cm près, et l'échelle des couleurs (R, G) ; la distance au bord lissé de l'eau, ou, loin du bord, le relief d'ensemble mesuré à 1,5, 4 et 10 m, une valeur par carré de 2 m (B). Codage exact : `fins.py relief`. `page/relief.js` calcule sur la carte graphique une surface continue entre les mesures (Catmull-Rom, qui passe par elles), sa pente et sa courbure.
- **Matière inventée** (demande de Clément, 23/12 au soir : « quitte à les inventer », effet « télé de magasin ») : sous 50 cm, cailloux, grain, rides et reflets sont du dessin. Ils ne changent ni une couleur au sens de la légende, ni une bosse, ni un creux ; un contour bouge de 10 cm au plus. Sur la photo, au-delà de ses 25 cm : bords resserrés, feuillage et grain inventés. Un détail n'est dessiné que s'il fait plusieurs points à l'écran. Le mode d'emploi le dit en français et en anglais : garder cette phrase.
- **Bord de l'eau lissé** (`bords.py`) : le masque du relevé est un escalier de mailles ; le contour est suivi d'un bout à l'autre et lissé, à moins d'un mètre des mailles mesurées ; trous de moins de 2 m² bouchés.
- Échelle des couleurs en rivière et en canal : ±1,5 m, resserrée de près selon le relief du bief regardé (70 % des mailles dans l'échelle, entre ±0,5 et ±1,5 m ; `cache/serre.json`, puis `serre` dans `carreaux.js`) ; la légende suit. Les lacs gardent la leur.
- **Limites d'une version de page** : 512 fichiers et 256 Mio (268 435 456 octets). Au 23/12 au soir : 504 fichiers, 248 Mio. Au centimètre et au carré de 50 cm, les planches `r06` faisaient dépasser.
- Contrôle : `fins.py relief` compare chaque maille au relevé et s'arrête au-delà de 1 cm (l'arrondi). Une somme de contrôle vérifie dans la page que le navigateur n'a pas modifié les pixels.
- Repli : sans WebGL, ou page ouverte en `file://` (pixels illisibles), la carte garde les images à 1 m. Pour la copie hors ligne, il faut donc un petit serveur local.
- Zoom maximal : 0,04 m par px, soit environ 16 m de large sur un téléphone. Toucher l'eau approche en deux fois ; la largeur moyenne de chaque bief (`larg` dans `carreaux.js`) donne le zoom qui convient.
- Gouttière des planches avec perte : 8 px, pour des pavés de 144 px (9 blocs WebP de 16 px). Avec 1 px, la couleur d'un pavé déteint sur le voisin de planche et la jointure se voit de près.
- `relief.py ouvrages` : l'étape des sas d'écluse manquait dans le dépôt, elle est réécrite ici. Elle met chaque sas à part, puis rend chaque nappe à un seul bief jusqu'au barrage. Le fond médian du bief de Namur passe à 73,82 m (73,92 m sur la page de la confluence).
- 504 fichiers en ligne sur 512 : regrouper `p1`, `p2` et `p4` avant d'ajouter un niveau. Le nom d'une planche change quand son rangement change (suffixe « b »).

## Biefs entiers en 3D (23/12/2026, 19 h)
`lieux3d.py` écrit `lieux3d.js` : `window.BIEFS3D = {pages: {nom: adresse}, biefs: {id: [nom de page, [noms des parts]]}}`. Le bouton « Carte 3D » ouvre `adresse#<bief>[-<part>]-3d` ; la carte choisit la part d'après la position (parts égales). Un endroit de `LIEUX3D` (Namur, Blaton) passe avant.

    python3 outils/lieux3d.py "canaux=https://claude.ai/artifact/NKBsgPz75KMVjkNFXrnPd4=DOSSIER" "sambre=https://claude.ai/artifact/WfHTcYe6B44iWXphfpzYyg=DOSSIER"

Pour ajouter une autre page (Meuse, lacs) : compléter `pages` et `biefs`, sans toucher à `carte.js`.
