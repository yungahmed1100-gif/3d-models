#!/bin/sh
# rendered frames -> scrubbable film. Usage: sh film-encode.sh <frames folder> <plan.web.json> <name> [crf]
set -e
O=../public/film; mkdir -p $O
# no B-frames and short GOPs: quick to decode in order, and quick to seek where a browser needs to
ffmpeg -v error -y -framerate 24 -i "$1/f%04d.png" -c:v libx264 -preset slow -crf "${4:-21}" -g 12 -bf 0 -pix_fmt yuv420p -color_primaries bt709 -color_trc bt709 -colorspace bt709 -movflags +faststart "$O/$3.mp4"
cp "$2" "$O/$3.json"
P=poster; [ "$3" = tower ] || P=poster-tall
ffmpeg -v error -y -i "$1/f0000.png" -q:v 3 "$O/$P.jpg"
ls -la $O
