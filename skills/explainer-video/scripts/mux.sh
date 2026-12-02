#!/usr/bin/env bash
# Joins the silent picture, the narration, and the captions into the final files.
#   mux.sh <video.mp4> <audio dir with s01.wav ...> <captions.srt> <out base name, no extension>
# Writes <out>.mp4 (1080p, soft captions), <out>-small.mp4 (720p), and <out>.srt, then prints the
# duration, the sound level, and the caption stream it extracted back from the file (<out>.from-mp4.srt).
set -eu
VIDEO="$1"; AUDIO="$2"; SRT="$3"; OUT="$4"
TMP="$(mktemp -d)"
for f in "$AUDIO"/s[0-9][0-9].wav; do echo "file '$(cd "$(dirname "$f")" && pwd)/$(basename "$f")'"; done > "$TMP/wavs.txt"
ffmpeg -loglevel error -y -f concat -safe 0 -i "$TMP/wavs.txt" -c copy "$TMP/narration.wav"
ffmpeg -loglevel error -y -i "$TMP/narration.wav" -af loudnorm=I=-16:TP=-1.5:LRA=11 -ar 48000 "$TMP/narration-norm.wav"
ffmpeg -loglevel error -y -i "$VIDEO" -i "$TMP/narration-norm.wav" -i "$SRT" -map 0:v -map 1:a -map 2:s \
  -c:v copy -c:a aac -b:a 160k -c:s mov_text -metadata:s:s:0 language=eng -movflags +faststart "$OUT.mp4"
ffmpeg -loglevel error -y -i "$OUT.mp4" -map 0:v -map 0:a -map 0:s -vf scale=1280:720 \
  -c:v libx264 -preset medium -crf 23 -c:a aac -b:a 128k -c:s mov_text -movflags +faststart "$OUT-small.mp4"
cp "$SRT" "$OUT.srt"
ffmpeg -loglevel error -y -i "$OUT.mp4" -map 0:s:0 "$OUT.from-mp4.srt"
ffprobe -v error -show_entries format=duration,size -of compact "$OUT.mp4"
ffmpeg -hide_banner -i "$OUT.mp4" -af volumedetect -vn -f null - 2>&1 | grep -E 'mean_volume|max_volume'
rm -r "$TMP"
