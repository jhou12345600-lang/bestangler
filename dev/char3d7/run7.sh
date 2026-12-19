#!/bin/sh
# render every animation of one 2026-12-19 character: sh run7.sh CID
cd /home/claude/char3d
export CHAR7=$1
/home/claude/work/ensure_serve.sh >/dev/null
for f in H C L; do timeout 500 python3 anim_boy.py render $f 2>&1 | grep -v "TGA\|404" | tail -1; done
for f in C L; do timeout 580 python3 anim_reel.py render $f 2>&1 | grep -v "TGA\|404" | tail -1; done
timeout 500 python3 final.py 2>&1 | grep -v "TGA\|404" | tail -1
timeout 300 python3 catch_only.py 2>&1 | grep -v "TGA\|404" | tail -1
timeout 400 python3 walk2.py 2>&1 | grep -v "TGA\|404" | tail -1
echo "== $1 done"
