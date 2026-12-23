#!/bin/bash
# bash go.sh phone <percent> <samples> <scene …>   -> $OUT/phone-*.exr. Models and captures come from .design/appstore-kit (not in git).
H=$(cd "$(dirname "$0")"; pwd); K=$H/../../../.design/appstore-kit
blender -b -P $H/shots.py -- "$K/models/mac/source/MacBook Pro PROLED 16inch.glb" "$K/models/phone/source/iPhone 18 Pro Max 8.glb" $K/caps "$OUT" "$@" </dev/null >$OUT/blender.log 2>&1; grep -E 'Error|Traceback|line ' $OUT/blender.log; echo rendered
