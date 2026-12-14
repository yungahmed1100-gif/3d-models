#!/bin/sh
# source GLB -> web GLB (meshopt + WebP). Node names are kept.
set -e
G=./node_modules/.bin/gltf-transform; T=$(mktemp -d)
$G dedup ../model/tower-source.glb $T/a.glb
$G weld $T/a.glb $T/b.glb
$G webp $T/b.glb $T/c.glb --quality 88
$G meshopt $T/c.glb ../model/tower.glb --level high
mkdir -p ../public/models && cp ../model/tower.glb ../public/models/tower.glb
# interiors: full size for desktop, 2048 px textures for phones
for v in "interiors 4096 82" "interiors-small 2048 80"; do
  set -- $v
  $G weld ../model/interiors-source.glb $T/d.glb
  $G resize $T/d.glb $T/e.glb --width $2 --height $2
  $G webp $T/e.glb $T/f.glb --quality $3
  $G meshopt $T/f.glb ../public/models/$1.glb --level high
done
ls -la ../public/models
