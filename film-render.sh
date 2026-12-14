#!/bin/sh
# Renders the film at final quality, then builds the page. Safe to stop (Ctrl+C) and run again: finished frames are kept.
# Usage: sh film-render.sh [wide|tall]
set -e
cd "$(dirname "$0")"; KIND=${1:-wide}; B=${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}
[ -d blender/assets/tex ] || python3 blender/fetch_assets.py
if [ "$KIND" = tall ]; then N=360; RES=720x1280; SPP=12; ASPECT=0.5625; NAME=tower-tall; else N=480; RES=1600x900; SPP=12; ASPECT=1.778; NAME=tower; fi
mkdir -p "film/$KIND"
# a changed camera plan must not be mixed with frames from the old one
(cd web && node film-plan.mjs $N "../film/$KIND.new.json" $ASPECT)
if [ -f "film/$KIND.json" ] && ! cmp -s "film/$KIND.new.json" "film/$KIND.json" && [ -n "$(ls film/$KIND)" ]; then echo "The camera plan changed. Move or delete film/$KIND first."; exit 1; fi
mv "film/$KIND.new.json" "film/$KIND.json"; mv "film/$KIND.new.web.json" "film/$KIND.web.json"
# fine to work when plugged in, or while the battery is above 40%
plugged() { pmset -g batt | head -1 | grep -q "AC Power" || [ "$(pmset -g batt | grep -oE '[0-9]+%' | tr -d %)" -gt 40 ]; }
count() { ls "film/$KIND" | wc -l | tr -d ' '; }
while [ "$(count)" -lt $N ]; do
  plugged || echo "$(date +%H:%M) battery low, waiting for the charger ($(count) of $N frames done)"
  until plugged; do sleep 15; done
  echo "$(date +%H:%M) rendering $KIND ($(count) of $N frames done)"
  FRAMES="film/$KIND.json" OUT="film/$KIND" RES=$RES SPP=$SPP caffeinate -is "$B" --background --factory-startup --disable-autoexec --python-exit-code 1 --python blender/film.py > "film/$KIND.log" 2>&1 &
  JOB=$!; trap 'pkill -P $JOB 2>/dev/null; exit 1' INT TERM
  while kill -0 $JOB 2>/dev/null; do
    sleep 15
    if ! plugged && kill -0 $JOB 2>/dev/null; then
      pkill -P $JOB 2>/dev/null || true; wait $JOB 2>/dev/null || true
      L=$(ls -t "film/$KIND"/*.png 2>/dev/null | head -1); [ -z "$L" ] || rm -f "$L"   # it may have been half written
      break
    fi
  done
  if plugged; then wait $JOB || { [ "$(count)" -ge $N ] || { tail -5 "film/$KIND.log"; exit 1; }; }; fi
done
# distance maps, so the page can draw the moments between frames (about 1.5 s each)
if [ "$KIND" = tall ]; then MAP=216x384; DIV=2; else MAP=384x216; DIV=1; fi
DEPTH=1 FRAMES="film/$KIND.json" OUT="film/$KIND-depth" RES=$MAP "$B" --background --factory-startup --disable-autoexec --python-exit-code 1 --python blender/film.py > "film/$KIND-depth.log" 2>&1
"$B" --background --factory-startup --python-exit-code 1 --python web/film-depth.py -- "film/$KIND-depth" $N "public/film/$NAME.bin" $DIV | grep PACKED
cd web && sh film-encode.sh "../film/$KIND" "../film/$KIND.web.json" $NAME && npm run build
