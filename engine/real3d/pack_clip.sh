#!/bin/bash
# pack_clip.sh NAME FRAMES_DIR [fps of the frames, 30 = final] -> drama/assets/real/clips/NAME.mp4 + .json (sound marks)
set -e; cd "$(dirname "$0")"; C=../drama/assets/real/clips; F=${3:-30}; mkdir -p $C; V="scale=1080:1920:flags=lanczos,format=yuv420p"; [ "$F" = 30 ] || V="minterpolate=fps=30:mi_mode=blend,tpad=stop_mode=clone:stop=3,$V"
ffmpeg -y -v error -framerate $F -pattern_type glob -i "$2/f*.png" -vf "$V" -c:v libx264 -crf 14 -preset slow $C/$1.mp4
python3 - "$C/$1" "$1" <<'P'
import sys, json, cv2
json.dump(dict(frames=int(cv2.VideoCapture(sys.argv[1] + '.mp4').get(7)), marks={'off': {'clink': 0.0, 'clunk': 2.6, 'tick': 2.6}}.get(sys.argv[2], {})), open(sys.argv[1] + '.json', 'w'))
P
cat $C/$1.json; echo
