# Science & Pêche – débits Sambre-Meuse

Relevé horaire des débits de la Sambre et de la Meuse (SPW Hydrométrie), journal en CSV et alertes
crue / décrue en notification ntfy avec graphiques et estimation du débit à 14 jours.

- `debits.py` : le programme (relevé, alertes, graphiques, modèles d'estimation).
- `config/seuils.json` : règles d'alerte, modifiables directement ici.
- `data/releves.csv` (horaire), `data/historique.csv` (journalier depuis nov. 2021), `data/alertes.csv`.
- `data/previsions.csv` : estimations notées (à chaque alerte et une fois par jour, type « quotidien »), complétées par le débit réel.
- `data/controle_estimations.md` : estimation de la veille contre débit mesuré + erreur sur 30 jours (lu par le bulletin pêche).
- `data/verification.md` : bilan des estimations émises avec les alertes.
- `state.json` : mémoire des dernières alertes (ne pas modifier).
- `opportunites.py` (04/12/2026) : appelé à chaque relevé. Deux alertes ntfy, sur le même canal que les crues,
  silencieuses quand il n'y a rien :
  - **confluence** Sambre / Eau d'Heure (silure) : seuils 49 m³/s (Landelies US) et 6,8 m³/s (Jamioulx),
    franchissement confirmé sur 2 h, une alerte par passage au-dessus ;
  - **congé** : crue estimée (même règle que les alertes crue) touchant un jour ouvrable dans 2 à 7 jours,
    une alerte par épisode et par rivière.
- `weekend.py` (04/12/2026) : le mercredi vers 17 h 47 (workflow *données du week-end*), écrit `data/weekend.md` :
  phase projetée de la Sambre et de la Meuse, météo des fenêtres aube et soir, notes sandre (grille v1) et
  silure (grille v0) sur 90, lune, fiabilité. La tâche planifiée « Bulletin week-end pêche » le lit à 19 h 36,
  ajoute la note du spot (/10) et le conseil, et ne l'envoie que si Clément n'a pas sa fille ce week-end-là.
- `collecte.py` (04/12/2026) : collecte d'une sortie pour le skill « guide de pêche » (débits, phase, alertes,
  retex, météo au spot, notes /90, lune), en un appel :
  `python collecte.py --lat 50.355 --lon 4.32 --jour 2026-12-05 [--ts 299978010]`. Aucune règle propre.
- `rejeu.py` : lancement à la main seulement depuis le 04/12/2026.


Lancement : chaque heure par GitHub Actions. À la main : onglet *Actions* > *Guide pêche – débits Sambre-Meuse* >
*Run workflow* (`run`, `test` ou `bootstrap`).

Le canal ntfy est stocké dans le secret `NTFY_TOPIC` (Settings > Secrets and variables > Actions).

Données : SPW Hydrométrie (KiWIS) ; pluie, évaporation et prévisions : Open-Meteo (usage non commercial).
