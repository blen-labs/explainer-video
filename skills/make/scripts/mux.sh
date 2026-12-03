#!/usr/bin/env bash
# Joins the silent picture, the narration, and the captions into the final files.
#   mux.sh <video.mp4> <audio dir with s01.wav ...> <captions.srt> <out base name, no extension> [sound dir]
# Writes <out>.mp4 (the picture's own size, 4K from render.mjs; soft captions, one chapter for each
# scene), <out>-small.mp4 (1080p from a 4K picture, the copy most people share; 720p from a 1080p draft),
# <out>.srt, and <out>-poster.png (the title frame), then prints the duration, the chapters, the
# sound level, and the caption stream it extracted back from the file (<out>.from-mp4.srt).
# Chapters and the poster time come from <audio dir>/timing.json. With a sound dir (sound.py), its
# music.wav goes under the voice, lower while the voice speaks, and its sfx.wav is added as it is.
set -eu
VIDEO="$1"; AUDIO="$2"; SRT="$3"; OUT="$4"; SOUND="${5:-}"
TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT
# the concat list quotes each path; a quote inside a path is written as '\'' (ffmpeg's own escape)
for f in "$AUDIO"/s[0-9][0-9].wav; do
  p="$(cd "$(dirname "$f")" && pwd)/$(basename "$f")"; echo "file '$(printf %s "$p" | sed "s/'/'\\\\''/g")'"
done > "$TMP/wavs.txt"
ffmpeg -loglevel error -y -f concat -safe 0 -i "$TMP/wavs.txt" -c copy "$TMP/narration.wav"
ffmpeg -loglevel error -y -i "$TMP/narration.wav" -af loudnorm=I=-16:TP=-1.5:LRA=11 -ar 48000 "$TMP/narration-norm.wav"
if [ -n "$SOUND" ] && { [ -f "$SOUND/music.wav" ] || [ -f "$SOUND/sfx.wav" ]; }; then
  IN=(-i "$TMP/narration-norm.wav"); F="[0:a]aresample=48000,aformat=channel_layouts=mono,asplit=2[v][key];"; MIX="[v]"; N=1
  if [ -f "$SOUND/music.wav" ]; then
    # the bed sits about 13 LU under the voice, and goes down about 6 dB more while the voice speaks
    # (loudnorm works at 192 kHz: back to 48 kHz before the voice keys it)
    IN+=(-i "$SOUND/music.wav"); F+="[$N:a]loudnorm=I=-29:TP=-8:LRA=7,aresample=48000,aformat=channel_layouts=mono[m0];[m0][key]sidechaincompress=threshold=0.06:ratio=2.5:attack=80:release=700[m];"; MIX+="[m]"; N=$((N + 1))
  else F+="[key]anullsink;"; fi
  if [ -f "$SOUND/sfx.wav" ]; then IN+=(-i "$SOUND/sfx.wav"); F+="[$N:a]aresample=48000,aformat=channel_layouts=mono[s];"; MIX+="[s]"; N=$((N + 1)); fi
  ffmpeg -loglevel error -y "${IN[@]}" -filter_complex "${F}${MIX}amix=inputs=$N:normalize=0:duration=first,alimiter=limit=0.84:level=false[out]" \
    -map "[out]" -ar 48000 "$TMP/mixed.wav"
  mv "$TMP/mixed.wav" "$TMP/narration-norm.wav"
fi
CH=(); POSTER_AT=2
if [ -f "$AUDIO/timing.json" ]; then
  python3 - "$AUDIO/timing.json" "$TMP/meta.txt" > "$TMP/poster_at.txt" <<'PY2'
import json, re, sys
t = json.load(open(sys.argv[1])); at = 0.0; out = [";FFMETADATA1"]
for k in sorted(t):
    d = t[k]["duration"]; title = re.sub(r"([=;#\\\n])", r"\\\1", t[k]["title"])
    out.append(f"[CHAPTER]\nTIMEBASE=1/1000\nSTART={round(at * 1000)}\nEND={round((at + d) * 1000)}\ntitle={title}")
    at += d
open(sys.argv[2], "w").write("\n".join(out) + "\n")
print(max(0.5, t[sorted(t)[0]]["duration"] - 0.9))
PY2
  POSTER_AT="$(cat "$TMP/poster_at.txt")"
  CH=(-i "$TMP/meta.txt" -map_metadata 3 -map_chapters 3)
fi
ffmpeg -loglevel error -y -i "$VIDEO" -i "$TMP/narration-norm.wav" -i "$SRT" ${CH[@]+"${CH[@]}"} -map 0:v -map 1:a -map 2:s \
  -c:v copy -c:a aac -b:a 160k -c:s mov_text -metadata:s:s:0 language=eng -movflags +faststart "$OUT.mp4"
SMALL=720; [ "$(ffprobe -v error -select_streams v:0 -show_entries stream=height -of csv=p=0 "$VIDEO")" -gt 1080 ] && SMALL=1080
ffmpeg -loglevel error -y -i "$OUT.mp4" -map 0:v -map 0:a -map 0:s -vf "scale=-2:$SMALL:flags=lanczos" \
  -c:v libx264 -preset medium -crf 23 -c:a aac -b:a 128k -c:s mov_text -movflags +faststart "$OUT-small.mp4"
cp "$SRT" "$OUT.srt"
ffmpeg -loglevel error -y -ss "$POSTER_AT" -i "$OUT.mp4" -frames:v 1 "$OUT-poster.png"
ffmpeg -loglevel error -y -i "$OUT.mp4" -map 0:s:0 "$OUT.from-mp4.srt"
ffprobe -v error -show_entries format=duration,size -of compact "$OUT.mp4"
echo "chapters: $(ffprobe -v error -show_chapters -of csv=p=0 "$OUT.mp4" | wc -l | tr -d " ")"
ffmpeg -hide_banner -i "$OUT.mp4" -af volumedetect -vn -f null - 2>&1 | grep -E 'mean_volume|max_volume'
