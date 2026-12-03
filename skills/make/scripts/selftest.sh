#!/usr/bin/env bash
# Builds every style's example with provisional timing (no voice, no download) and checks it:
# the generator's cue validation, check.mjs (layout), slopcheck.py, and sound.py. Exit 1 on any finding.
#   bash selftest.sh [--previews]      --previews also writes styles/<name>/preview.jpg
# Needs python3, node, ffmpeg, and Takumi (TAKUMI_PATH or the working folder; see references/commands.md).
set -u
S="$(cd "$(dirname "$0")/.." && pwd)"
PREV=0; [ "${1:-}" = "--previews" ] && PREV=1
TMP="$(mktemp -d)"; FAIL=0
python3 "$S/scripts/prov_timing.py" "$S/example/script.md" "$TMP/prov.json" >/dev/null || { echo "FAIL prov_timing.py"; exit 1; }
for ST in $(python3 "$S/scripts/style.py" list | awk '/^[a-z]/{print $1}'); do
  P="$TMP/$ST"
  if ! python3 "$S/scripts/style.py" apply "$ST" "$P" --force >/dev/null || ! python3 "$S/scripts/combine.py" "$TMP/prov.json" "$P/all.json" >/dev/null; then
    echo "$ST: FAIL style.py or combine.py"; FAIL=1; continue
  fi
  if ! python3 "$P/build/gen.py" "$P/scenes/page.html" "$P/all.json" > "$P/gen.log" 2>&1; then
    echo "$ST: FAIL generator"; sed -n '1,5p' "$P/gen.log"; FAIL=1; continue
  fi
  T="$(python3 "$S/scripts/times.py" "$P/all.json" 0.9 "$P/scenes/page.html")"
  LAYOUT="$(node "$S/scripts/check.mjs" "$P/scenes/page.html" "$P/all.json" "$T" 2>&1 | grep -v ' ok$')"
  SLOP="$(python3 "$S/scripts/slopcheck.py" "$S/example/script.md" "$P/scenes/page.html")"; SLOPRC=$?
  SOUND="$(python3 "$S/scripts/sound.py" "$P" 2>&1)" || { echo "$ST: FAIL sound.py"; echo "$SOUND" | tail -3; FAIL=1; }
  if [ -n "$LAYOUT" ] || [ $SLOPRC -ne 0 ] || echo "$SLOP" | grep -q "^WALL\|^NUMBERED\|^LOOKS"; then
    echo "$ST: FAIL"; [ -n "$LAYOUT" ] && echo "$LAYOUT"; echo "$SLOP" | grep -v "timed texts\|^look:"; FAIL=1
  else
    echo "$ST: ok ($(head -1 "$P/gen.log"); layout clean; $(echo "$SLOP" | tail -1); $(echo "$SOUND" | grep -E '^(sounds|music|no sound)' | tr '\n' ' '))"
  fi
  if [ $PREV -eq 1 ]; then
    # the end of scene 1 and the end of scene 2, side by side
    A="$(python3 - "$P/all.json" <<'PY'
import json, sys
s = json.load(open(sys.argv[1]))["video"]["scenes"]
print(",".join(f"{x['start'] + x['dur'] - 0.9:.1f}" for x in s[:2]))
PY
)"
    node "$S/scripts/render.mjs" "$P/scenes/page.html" "$P/all.json" "$P/prev" stills "$A" >/dev/null 2>&1
    IFS=, read -r T1 T2 <<< "$A"
    ffmpeg -loglevel error -y -i "$P/prev/frame_$T1.png" -i "$P/prev/frame_$T2.png" -filter_complex "[0]scale=640:360[a];[1]scale=640:360[b];[a][b]hstack" -q:v 4 "$S/styles/$ST/preview.jpg"
  fi
done
rm -rf "$TMP"
[ $FAIL -eq 0 ] && echo "all styles pass" || echo "some styles fail"
exit $FAIL
