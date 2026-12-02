"""Per-scene timing.json -> one .srt. Each caption is one narration sentence, exactly as in the script.
python3 srt.py <timing.json> <out.srt>"""
import json, sys

t = json.load(open(sys.argv[1]))
def ts(x):
    ms = round(x * 1000)
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"
out, n, at = [], 0, 0.0
for k in sorted(t):
    for c in t[k]["cues"]:
        n += 1
        out.append(f"{n}\n{ts(at + c['start'])} --> {ts(at + c['end'])}\n{c['text']}\n")
    at += t[k]["duration"]
open(sys.argv[2], "w").write("\n".join(out))
print(n, "captions, ends", ts(at))
