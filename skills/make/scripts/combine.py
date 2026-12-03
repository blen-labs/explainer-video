"""Per-scene timing.json -> {"video": {duration, scenes: [{key, start, dur, cues: [absolute sentence starts]}]}}
for cue.js, engine.mjs (render.mjs, check.mjs), and the scene generator.
python3 combine.py <timing.json> <all.json>"""
import json, sys

t = json.load(open(sys.argv[1]))
scenes, at = [], 0.0
for k in sorted(t):
    v = t[k]
    scenes.append({"key": k, "start": round(at, 3), "dur": v["duration"], "cues": [round(at + c["start"], 3) for c in v["cues"]]})
    at += v["duration"]
json.dump({"video": {"duration": round(at, 3), "scenes": scenes}}, open(sys.argv[2], "w"), indent=1)
print("total", round(at, 2), "scene ends", [round(s["start"] + s["dur"], 1) for s in scenes])
