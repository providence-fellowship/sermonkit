#!/usr/bin/env bash
# make_video.sh AUDIO SLIDE.png OUT.mp4
# Levels AUDIO to -16 LUFS (two-pass loudnorm, TP -1.5, LRA 11) and renders a still-image MP4
# (H.264 -tune stillimage, 30 fps, keyframe every 10 s (Spotify requires <15 s, and warns on low fps), yuv420p, AAC 192k 48kHz, +faststart). Prints measured loudness at the end.
set -euo pipefail
if [ $# -ne 3 ]; then echo "usage: $0 AUDIO SLIDE.png OUT.mp4" >&2; exit 2; fi
AUDIO=$1; SLIDE=$2; OUT=$3
I=${TARGET_I:--16}; TP=${TARGET_TP:--1.5}; LRA=${TARGET_LRA:-11}
FPS=${FPS:-30}
KEYINT_SEC=${KEYINT_SEC:-10}
GOP=$((FPS*KEYINT_SEC))
[ -f "$AUDIO" ] || { echo "audio not found: $AUDIO" >&2; exit 1; }
[ -f "$SLIDE" ] || { echo "slide not found: $SLIDE" >&2; exit 1; }
for c in ffmpeg jq; do command -v $c >/dev/null || { echo "$c is required" >&2; exit 1; }; done

echo "== Pass 1: measuring $AUDIO"
# -map 0:a:0 uses the first audio stream, so m4a/mp3/wav/mp4/mov/etc. all work.
P1=$(ffmpeg -hide_banner -nostats -i "$AUDIO" -map 0:a:0 -af "loudnorm=I=$I:TP=$TP:LRA=$LRA:print_format=json" -f null - 2>&1)
JSON=$(printf '%s\n' "$P1" | awk '/^\{/{f=1} f{print} /^\}/{f=0}' | tail -n 12)
[ -n "$JSON" ] || { echo "could not parse loudnorm output" >&2; printf '%s\n' "$P1" | tail -20 >&2; exit 1; }
g() { printf '%s' "$JSON" | jq -r ".$1"; }
MI=$(g input_i); MTP=$(g input_tp); MLRA=$(g input_lra); MTH=$(g input_thresh); MOFF=$(g target_offset)
echo "   input: I=$MI LUFS  TP=$MTP dBTP  LRA=$MLRA LU"

ADUR=$(ffprobe -v error -select_streams a:0 -show_entries format=duration -of csv=p=0 "$AUDIO")
echo "== Pass 2: leveling to $I LUFS and rendering $OUT"
AF="loudnorm=I=$I:TP=$TP:LRA=$LRA:measured_I=$MI:measured_TP=$MTP:measured_LRA=$MLRA:measured_thresh=$MTH:offset=$MOFF:linear=true,aresample=48000"
ffmpeg -hide_banner -nostats -loglevel warning -y \
  -loop 1 -framerate "$FPS" -i "$SLIDE" \
  -i "$AUDIO" -map 0:v:0 -map 1:a:0 \
  -vf "scale=1920:1080:flags=lanczos,format=yuv420p" -r "$FPS" \
  -c:v libx264 -preset slow -tune stillimage -crf 19 -g $GOP -keyint_min $GOP -x264-params keyint=$GOP:min-keyint=$GOP:scenecut=0 -pix_fmt yuv420p \
  -af "$AF" -c:a aac -b:a 192k -ar 48000 -ac 2 \
  -t "$ADUR" -shortest -movflags +faststart "$OUT"

echo "== Verifying output loudness"
M=$(ffmpeg -hide_banner -nostats -i "$OUT" -vn -af ebur128=peak=true -f null - 2>&1 | awk '/Summary:/{f=1} f')
OI=$(printf '%s\n' "$M" | awk '/^ *I:/{print $2}')
OLRA=$(printf '%s\n' "$M" | awk '/^ *LRA:/{print $2}' | head -1)
OTP=$(printf '%s\n' "$M" | awk '/Peak:/{print $2}')
DUR=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$OUT")
echo "   output: I=$OI LUFS  TP=$OTP dBFS  LRA=$OLRA LU  duration=${DUR}s"
awk -v i="$OI" -v t="$I" 'BEGIN{d=i-t; if(d<0)d=-d; if(d>1.0){print "   WARNING: integrated loudness is more than 1 LU off target"; exit 1} else print "   OK: within 1 LU of " t " LUFS"}'
ls -lh "$OUT" | awk '{print "   file: "$9"  "$5}'
