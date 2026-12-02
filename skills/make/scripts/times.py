"""Prints the check times of a video: the middle of every scene and a moment just before its end.
python3 times.py <all.json> [seconds before the end=0.9]     -> "t1,t2,..." for render.js stills and check.js"""
import json, sys
back = float(sys.argv[2]) if len(sys.argv) > 2 else 0.9
s = json.load(open(sys.argv[1]))["video"]["scenes"]
print(",".join(f"{x['start'] + x['dur'] * 0.5:.1f},{x['start'] + x['dur'] - back:.1f}" for x in s))
