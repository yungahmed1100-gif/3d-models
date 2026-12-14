#!/bin/sh
# source GLB -> web GLB (meshopt + WebP). Node names are kept.
set -e
G=./node_modules/.bin/gltf-transform; T=$(mktemp -d)
$G dedup ../model/tower-source.glb $T/a.glb
$G weld $T/a.glb $T/b.glb
$G webp $T/b.glb $T/c.glb --quality 88
$G meshopt $T/c.glb ../model/tower.glb --level high
mkdir -p ../public/models && cp ../model/tower.glb ../public/models/tower.glb
ls -la ../public/models
