#!/bin/bash
# From the scan ZIP, extracted to dl/drl/x/, to the four posed hands in cache/. Neither folder may be committed.
set -e; cd "$(dirname "$0")"; P=${PYTHON:-python3}; mkdir -p cache
[ -f cache/v.npy ] || $P load_scan.py dl/drl/x/Sample_Hand_CleanScan.OBJ cache
[ -f cache/cage.npz ] || $P cage.py
[ -f cache/rig.npz ] || blender -b -P rig.py </dev/null
[ -f cache/color.png ] || { $P maps.py; $P naildir.py; }
for n in spaces scroll grip-spaces grip-scroll; do $P pose.py $n; done
