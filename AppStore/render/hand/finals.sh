#!/bin/bash
# bash finals.sh <work dir> [samples]: the five phone scenes, lit by the screens, then the lens (film.py) and the headlines.
# The two hand scenes need cache/ from prepare-hand.sh. Set PLAYWRIGHT_FROM for compose.mjs. PYTHON needs numpy, OpenEXR, opencv.
set -e; mkdir -p "$1"; W=$(cd "$1"; pwd); cd "$(dirname "$0")"
for n in spaces scroll control remote find; do
  rm -f $W/phone-$n.*
  for try in 1 2; do OUT=$W bash go.sh phone 100 ${2:-256} $n; [ -f $W/phone-$n.exr ] && break; done     # Metal's shader compiler sometimes aborts
  ${PYTHON:-python3} film.py $W/phone-$n.exr $W/phone-$n.png
done
node ../compose.mjs $W $W/words phone </dev/null
