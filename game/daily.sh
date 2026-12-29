#!/bin/bash
# game/daily.sh <spec> <out.mp4>: assets, voice, film, checks. Any problem ends with an error, then daily-shorts.yml makes a normal map Short.
set -e
cd "$(dirname "$0")/.."; R=$PWD; export GAME_SPEC=$R/$1; OUT=$R/$2; export MUSIC_DIR=$R/music
pip install -q edge-tts fonttools brotli opencv-python-headless mido
cp fonts/Poppins-*.ttf live/
if [ ! -f live/Barlow-800.ttf ]; then
  mkdir -p /tmp/n; cd /tmp/n
  for i in 1 2 3 4; do timeout 90 npm pack three-globe@2.45.7 @fontsource/barlow-condensed >/dev/null && break; sleep 6; done
  mkdir -p x; for f in *.tgz; do tar xzf "$f" -C x; done
  cp x/package/example/img/earth-topology.png $R/live/topo.png; cp x/package/example/img/earth-blue-marble.jpg $R/live/marble.jpg
  R=$R python - <<'E'
import os
from fontTools.ttLib import TTFont
for w in (600, 700, 800):
    t = TTFont('/tmp/n/x/package/files/barlow-condensed-latin-%d-normal.woff2' % w); t.flavor = None; t.save(os.environ['R'] + '/live/Barlow-%d.ttf' % w)
E
  cd $R
fi
python game/say.py; mkdir -p /tmp/gw; cd /tmp/gw; python $R/game/guess.py
S=$(ffprobe -v error -show_entries format=duration -of csv=p=0 guess.mp4 | cut -d. -f1); echo "game $S s"; [ "$S" -ge 30 ] && [ "$S" -le 35 ]
mkdir -p "$(dirname "$OUT")"; cp guess.mp4 "$OUT"; cp "$GAME_SPEC" "$(dirname "$OUT")/script.json"
