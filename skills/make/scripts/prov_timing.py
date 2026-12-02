"""Provisional timing from the script, in the format tts.py writes, with no voice.
Use it to build and check the picture before any recording.
python3 prov_timing.py <script.md> <out timing.json> [words per second=2.7]"""
import json, re, sys
from pathlib import Path

SCRIPT, OUT = Path(sys.argv[1]), Path(sys.argv[2])
WPS = float(sys.argv[3]) if len(sys.argv) > 3 else 2.7
LEAD, GAP, TAIL = 0.7, 0.55, 1.8
SPLIT = r"(?<=[.?!])\s+(?=[A-Z\"])"

scenes, cur = [], None
for line in SCRIPT.read_text().splitlines():
    m = re.match(r"^## (\d+)\. (.*)", line)
    if m:
        cur = {"n": int(m.group(1)), "title": m.group(2), "text": ""}
        scenes.append(cur)
    elif cur and line and not line.startswith("**On screen") and not line.startswith("---"):
        cur["text"] += " " + line.strip()

timing = {}
for sc in scenes:
    t, cues = LEAD, []
    for s in re.split(SPLIT, sc["text"].strip()):
        d = len(s.split()) / WPS
        cues.append({"text": s, "start": round(t, 3), "end": round(t + d, 3)})
        t += d + GAP
    timing[f"s{sc['n']:02d}"] = {"title": sc["title"], "duration": round(cues[-1]["end"] + TAIL, 3), "cues": cues}
OUT.write_text(json.dumps(timing, indent=1))
for k, v in timing.items():
    print(k, v["duration"], len(v["cues"]))
print("total", round(sum(v["duration"] for v in timing.values()), 1))
