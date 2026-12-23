#!/bin/bash
# usage : serie.sh DOSSIER id id id…   (un à la fois ; saute ce qui est déjà contrôlé bon)
S=/home/claude/travail/biefs/prod/$1; shift; L=/home/claude/travail/biefs/prod/log; cd /home/claude/travail/biefs/bief3d/depot
for b in "$@"; do
  grep -q "TOUT EST BON" $L/$b.txt 2>/dev/null && continue
  python3 -I outils/scene_bief.py $b $S --cache ../cache > $L/$b.txt 2>&1; echo "$(date +%H:%M:%S) $b code $? $(grep -c '^  RATÉ\|^  raté' $L/$b.txt) $(grep 'total' $L/$b.txt | tail -1 | grep -o 'total.*')" >> $L/serie.txt
done
echo "$(date +%H:%M:%S) fin de série" >> $L/serie.txt
