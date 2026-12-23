#!/bin/sh
# Construit la page (données + index.html). Avec « seule » : index.html seulement.
cd /home/claude/travail/rik
S=""; [ "$1" = seule ] && S="--page-seule"
python3 -I depot/outils/scene_spot.py /home/claude/spw/tif 3.658591925716172 50.49186812075171 260 220 site $S \
 --titre "Blaton–Ath canal" --titre-fr "Canal Blaton-Ath" --lieu "Blaton, Belgium" --lieu-fr "Blaton, Belgique" \
 --titre-carte "Blaton–Ath canal: depth differences" --titre-carte-fr "Canal Blaton-Ath : écarts de profondeur" --cache cache --couches couches/regl --spot spot.json
