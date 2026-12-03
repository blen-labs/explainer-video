"""Provisional timing from the script, in the format tts.py writes, with no voice.
Use it to build and check the picture before any recording.
python3 prov_timing.py <script.md> <out timing.json> [words per second=2.7]"""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import narration

SCRIPT, OUT = Path(sys.argv[1]), Path(sys.argv[2])
WPS = float(sys.argv[3]) if len(sys.argv) > 3 else 2.7
LEAD, GAP, TAIL = 0.4, 0.55, 0.9                  # as tts.py and tts_elevenlabs.py record

timing = {}
for sc in narration.scenes(SCRIPT):
    if not sc["sentences"]:
        timing[sc["key"]] = {"title": sc["title"], "duration": sc["hold"], "cues": []}
        continue
    t, cues = LEAD, []
    for s in sc["sentences"]:
        d = len(s.split()) / WPS
        cues.append({"text": s, "start": round(t, 3), "end": round(t + d, 3)})
        t += d + GAP
    timing[sc["key"]] = {"title": sc["title"], "duration": round(cues[-1]["end"] + TAIL, 3), "cues": cues}
OUT.write_text(json.dumps(timing, indent=1))
for k, v in timing.items():
    print(k, v["duration"], len(v["cues"]) if v["cues"] else "silent")
print("total", round(sum(v["duration"] for v in timing.values()), 1))
