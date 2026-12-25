#!/bin/sh
cd /home/claude/work
T=/home/claude/bestangler/dev/tests/accept_newplayer.py
run() { [ -f /home/claude/work/dplan/$3.json ] && { echo "$3 have"; return; }; timeout 1200 python3 $T "$1" $2 /home/claude/work/dplan/$3 $4 $5 12 > /tmp/m_$(basename $3).log 2>&1; echo "$3 rc=$?"; }
S=http://localhost:8773/index.html
for c in giloria ruolan kaori heroine; do
  case $c in giloria|kaori) hp=1;; *) hp=2;; esac
  run $S $c after/${c}_H 12feet $hp
  run $S $c after/${c}_C C300 4
  run $S $c after/${c}_L UL 3
done
run $S johnson after/johnson_H 12feet 1
run http://localhost:8772/index.html heroine before/heroine_H 12feet 2
echo MATRIX DONE
