# Formulaire « Demander un spot »

Page publique servie par htmlpreview.github.io depuis cette branche (https://htmlpreview.github.io/?https://github.com/clem-tried-it/Guide-peche/blob/formulaire/demande-spot.html) : l ami remplit le formulaire, un seul bouton envoie la demande au bot Telegram « Guide pêche demandes » de Clément (ntfy.sh refuse tout envoi venant d une page web).
Ne pas fusionner dans main.

## Fabriquer la page

`sources/gabarit.html` et les images de `sources/`, puis `python3 sources/assembler.py` depuis la racine de la branche : tout tient dans
`demande-spot.html`. L'adresse du bot n'est écrite que dans cette page ; l'assemblage la reprend de la version en place.
L'image du haut se dessine avec `sources/filon/dessins/fenetre.py` de la branche `debits`, à partir des fichiers de la page Confluence.
FR EN et « Science & Pêche » : même place et même dessin que sur toutes les autres pages.
