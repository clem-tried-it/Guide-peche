# Carte de Wallonie en 2D (23/12/2026)

Page d'entrée du réseau : toute la Wallonie vue du ciel, le fond relevé par le SPW en couleurs, Chercher, repères, lien vers les 3D.
`CONSIGNE.md` dit ce que la page doit faire ; `JOURNAL.md` dit comment elle a été faite et contrôlée ; `page/` porte les fichiers écrits à la main (les autres sont fabriqués).

    python3 photo.py 16 32 8 4 2 1       # photo aérienne du SPW, tout en cache
    python3 relief.py lire               # relevé -> altitudes à 1 m par bief et par lac
    python3 relief.py plans              # un seul fond médian pour les voies qui se rejoignent sans écluse ni barrage
    python3 atlas.py fond && python3 atlas.py photo
    python3 axes.py                     # lignes des voies tirées du relevé (CC BY 4.0), pas du service VOIESNAVIGABLES
    python3 donnees.py && python3 essais_carte.py

- Une version publiée tient 512 fichiers au plus, et un envoi 256 chemins (ajouts et retraits confondus) : d'où les planches de `atlas.py`.
- Ajouter une 3D : une ligne dans `page/lieux3d.js`.
- `axes.py` : les tracés du service VOIESNAVIGABLES du SPW servent seulement à savoir où chercher ; ils ne sont ni publiés ni gardés ici. La ligne affichée passe au milieu de l'eau relevée (`donnees/lignes_releve.json`).
- `relief.py plans` : sans lui, chaque voie a son fond médian et la couleur invente une marche à l'embouchure (vu à Blaton et à Namur). Avec lui, le bief de Namur retrouve 73,93 m, contre 73,92 m sur la page de la confluence.
