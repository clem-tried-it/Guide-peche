# Tableau de bord Claude — widget Scriptable

Widget iPhone, écran d'accueil et écran verrouillé : compte à rebours avant la remise à zéro
hebdomadaire des limites Claude, crédit restant (session 5 h et semaine), prochaines tâches planifiées,
dernière alerte ntfy.

Cette branche ne contient que le widget. Elle n'a aucun lien avec les relevés de débits de `main`
et ne déclenche aucun workflow.

## Fichiers

- `claude-dashboard.js` : le module (dessin et calculs). Aucune donnée personnelle.
- `chargeur-modele.js` : le chargeur à coller une fois dans Scriptable, après avoir rempli `CONFIG`.
  Il télécharge le module, en garde une copie et le lance.
- `essais/` : simulation stricte de l'API Scriptable et essais.

## Règles

1. Rien de personnel dans cette branche : ni nom de canal ntfy, ni horaires réels. Un nom de canal
   ntfy vaut un mot de passe ; il reste dans le chargeur, sur l'iPhone.
2. Pas de lecture automatique de claude.ai. En attendant une source officielle, le crédit peut
   être recopié depuis le menu du script dans l'app ; le widget calcule le reste.
3. Avant toute modification : `node essais/essais.js .` doit rester au vert. Un nom d'API absent de
   la documentation de Scriptable fait échouer les essais.
4. Le chargeur exécute le code de cette branche : qui peut y écrire peut modifier le widget.

## Regarder le widget sans iPhone

Le widget entier, en page puis en image (Chrome et Playwright ; polices Inter au lieu de SF,
donc proche d'iOS sans être identique) :

    node essais/rendu.js . /tmp/rendu.html
    python3 essais/capture.py /tmp/rendu.html /tmp/rendu.png

Les dessins seuls (anneau, cadrans) :

    node essais/apercu.js . essais/dessins.json
    python3 essais/apercu.py essais/dessins.json essais/planche.png
