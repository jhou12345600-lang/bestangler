#!/bin/sh
# D 方案: render every set of one girl1 girl: sh run_g1.sh CID   (returns non-zero if any step failed)
cd /home/claude/char3d
export CHAR7=$1
/home/claude/work/ensure_serve.sh >/dev/null
fail=0
step() { name=$1; shift; out=$(timeout 900 "$@" 2>&1); rc=$?; echo "$out" | grep -v "TGA\|404" | tail -1; [ $rc -ne 0 ] && { echo "FAIL $name rc=$rc"; fail=1; }; }
for f in H C L; do step anim$f python3 anim_boy.py render $f; done
for f in C L; do step reel$f python3 anim_reel.py render $f; done
step final python3 final.py
step catch python3 catch_g1.py
step walk python3 walk2.py
step turn python3 turn_g1.py
echo "== $1 done fail=$fail"
exit $fail
