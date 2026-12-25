#!/bin/sh
# copy the edited game source into the staging copy and rebuild its index (build stamp, versions)
set -e
cp /home/claude/bestangler/dev/game-source.html /tmp/stage/dev/game-source.html
cd /tmp/stage && python3 -I dev/tools/make_site.py dev/game-source.html /tmp/site_out2 firebase-config.js >/dev/null 2>&1 || true
cp /tmp/site_out2/index.html /tmp/stage/index.html && python3 -I dev/tools/version_assets.py /tmp/stage | tail -1 && python3 -I dev/tools/stamp_build.py /tmp/stage | tail -1
