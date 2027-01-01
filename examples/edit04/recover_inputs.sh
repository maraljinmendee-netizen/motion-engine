#!/usr/bin/env bash
set -euo pipefail
# Run in repository root in a free cloud runtime; check Pexels terms before retrieving stock.
# https://www.pexels.com/license/
# Keep fetched source clips and model weights private. Never put these on a public branch.
mkdir -p work/stock examples/edit04/source examples/edit04/mattes
for pair in '8377779 room 3' '4761721 green 7' '5320207 shadow 3' '8059683 neon 2' '10265184 stairs 3'; do
 set -- $pair
 if [ ! -s examples/edit04/source/"$2.mp4" ]; then
  curl -fL --retry 2 "https://www.pexels.com/download/video/$1/" -o work/stock/"$1.mp4"
  ffmpeg -v error -ss "$3" -i work/stock/"$1.mp4" -an -t 6 -vf 'fps=24,scale=960:540:force_original_aspect_ratio=increase,crop=960:540' -c:v libx264 -threads 2 -crf 21 -preset fast -pix_fmt yuv420p -movflags +faststart -y examples/edit04/source/"$2.mp4"
 fi
done
if [ ! -s work/rvm.onnx ]; then
 curl -fL --retry 2 https://github.com/PeterL1n/RobustVideoMatting/releases/download/v1.0.0/rvm_mobilenetv3_fp32.onnx -o work/rvm.onnx
fi
for id in green room stairs shadow neon; do
 if [ ! -s examples/edit04/mattes/"$id.mkv" ]; then
  python scripts/matte.py examples/edit04/source/"$id.mp4" examples/edit04/mattes/"$id.mkv" --rvm-onnx work/rvm.onnx --stabilize 0
 fi
done
