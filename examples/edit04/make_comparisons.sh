#!/usr/bin/env bash
set -euo pipefail
# Run at repository root after generating each MediaPipe mask to work/{id}.mkv.
for id in green room stairs shadow neon; do
 ffmpeg -v error -threads 2 -i examples/edit04/source/$id.mp4 -i work/$id.mkv -i examples/edit04/mattes/$id.mkv -filter_complex_threads 2 -filter_complex "[0:v]split=3[v0][v1][v2];[v0]scale=400:224:force_original_aspect_ratio=increase,crop=400:224[o];[v1]scale=400:224:force_original_aspect_ratio=increase,crop=400:224[a];[v2]scale=400:224:force_original_aspect_ratio=increase,crop=400:224[b];[1:v]scale=400:224:force_original_aspect_ratio=increase,crop=400:224,format=gray[m];[2:v]scale=400:224:force_original_aspect_ratio=increase,crop=400:224,format=gray[n];[a][m]alphamerge[f1];[b][n]alphamerge[f2];color=c=0x26374c:s=400x224:r=24:d=6[bg1];color=c=0x26374c:s=400x224:r=24:d=6[bg2];[bg1][f1]overlay=shortest=1[p];[bg2][f2]overlay=shortest=1[q];[o][p][q]hstack=inputs=3,pad=1200:268:0:0:color=0x161b20,drawtext=text=ORIGINAL:fontcolor=white:fontsize=17:x=14:y=240,drawtext=text=MEDIAPIPE:fontcolor=white:fontsize=17:x=414:y=240,drawtext=text=RVM:fontcolor=white:fontsize=17:x=814:y=240" -an -t 6 -c:v libx264 -threads 2 -crf 25 -movflags +faststart -pix_fmt yuv420p -y site/typography/matte-$id.mp4
 ffmpeg -v error -ss 1.5 -i site/typography/matte-$id.mp4 -frames:v 1 -q:v 3 -y site/typography/matte-$id.jpg
done
