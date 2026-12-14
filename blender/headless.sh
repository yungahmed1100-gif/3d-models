#!/bin/sh
# run one or more pipeline scripts in a background Blender: ./headless.sh build.py export.py
cd "$(dirname "$0")/.." || exit 1
B=${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}
PY="import bpy; R='$PWD'"
for f in "$@"; do PY="$PY
exec(compile(open(R+'/blender/$f').read(), '$f', 'exec'), {'ROOT': R, '__name__': 'run'})"; done
exec "$B" --background blender/parametric-tower.blend --python-exit-code 1 --python-expr "$PY"
