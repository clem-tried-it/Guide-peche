#!/bin/bash
# étape « page » de tous les biefs déjà fabriqués d'un site : pages.sh ath|sambre
cd /home/claude/travail/biefs/bief3d/depot
for b in $(for d in ../../prod/$1/lieu/*/; do [ -f $d/relief.js ] && [ -f $d/photo.js ] && [ -f $d/accueil.js ] && basename $d; done | sed -E 's/^((blaton-ath|sambre|nimy-blaton-peronnes|grand-large-mons|grand-large-peronnes)-[0-9]+).*/\1/' | sort -u); do
  python3 -I outils/scene_bief.py $b ../../prod/$1 --cache ../cache --etape page > /tmp/page-$b.txt 2>&1 || { echo "$b ÉCHEC"; tail -2 /tmp/page-$b.txt | cut -c1-200; }
done
