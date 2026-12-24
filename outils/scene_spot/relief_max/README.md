# 3D au rendu maximal pour la confluence de Namur

Demande de Clément (24/12/2026) : le vrai terrain, les effets de lumière et l'heure du soleil réglable sur le démonstrateur de la confluence, et là seulement. Page privée, à part ; la page Confluence en ligne n'est pas modifiée.

## Principe
- `relief3d.js` dessine le sol, l'eau et le ciel par lancer de rayons (WebGL 2), dans la même toile et la même carte graphique que three.js. three.js dessine ensuite les couches de la page (courant, carnassiers, cisaillement, repères…) par-dessus, à la bonne profondeur. Les teintes (zones, réglementation) sont posées sur le fond à la mise à l'écran.
- En mouvement : une image simple, dont la finesse suit l'appareil. À l'arrêt : 48 passes qui affinent l'image. Image finie et rien qui bouge : la carte graphique se repose.
- Sans WebGL 2, ou si un fichier manque : l'ancienne 3D de la page s'ouvre toute seule (essayé, `fidele.py`).
- `adapte.py` prend la page en ligne (`live/index.html`) et y applique les changements. Chaque remplacement doit trouver son texte exactement une fois, sinon il s'arrête : on repart donc toujours de la dernière version en ligne.

## Refaire
1. `live/` : fichiers de la page en ligne ; `meta_live.json` : son bloc META.
2. `telecharge.py` : photo d'été 2023 et relevé laser 2021-2022 (50 cm sur 1 km, 2 m sur 4 km) ; environ 16 minutes.
3. `donnees.py` : `terrain-*.webp` et `terrain.js`. A besoin du cache de la carte de Wallonie (`outils/carte_wallonie`) pour le lit. Compare chaque maille à `bed.png`.
4. `adapte.py`, puis `guide3d.py` pour les images du mode d'emploi.

## Contrôles du 24/12/2026
- 311 553 mailles d'eau : relevé identique à celui de la page en ligne. Fond dessiné : écart moyen 3 mm, 99 % des mailles à moins de 5 cm ; le reste est au pied des murs de berge, adoucis.
- Niveau de l'eau dans le relevé laser : médiane 78,72 m, contre 78,71 m retenus par la page.
- Place du soleil : comparée à un second calcul, 0,3° d'écart au plus.
- Suite d'essais de la page (`essais.py`) : voir l'état dans le projet.

## Limites
- Tout ce qui est plus petit que 50 cm est inventé, comme les façades, les fenêtres et le feuillage de près.
- Ponts, bateaux et grues retirés. Arbres et bâtiments de 2021-2022.
- Couches, fosses et profondeurs : seulement dans le cadre de la page (520 × 440 m). Au-delà, le lit est dessiné, sans plus.

Données : Service public de Wallonie (SPW), CC BY 4.0, modifiées.
