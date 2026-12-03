"""Measures the pacing of a recording from its timing file: the part of "does it sound natural"
that can be measured without hearing it.
python3 pacing.py <audio/timing.json>
Prints words per minute, the pauses between sentences, and the sentences most likely to sound read."""
import json, statistics as st, sys

t = json.load(open(sys.argv[1]))
rows, gaps, at = [], [], 0.0
for k in sorted(t):
    c = t[k]["cues"]
    for i, x in enumerate(c):
        rows.append((at + x["start"], x["end"] - x["start"], len(x["text"].split()), x["text"], k))
        if i: gaps.append((round(x["start"] - c[i - 1]["end"], 2), at + x["start"], k))
    at += t[k]["duration"]
clock = lambda s: f"{int(s // 60)}:{int(s % 60):02d}"
speech = sum(r[1] for r in rows); words = sum(r[2] for r in rows)
print(f"{len(rows)} sentences, {words} words, {clock(at)} total, {speech / at if at else 0:.0%} of it speech")
if not rows:
    print("no narrated sentences yet: only silent scenes, so there is no pace to measure"); sys.exit(0)
spans = sum(v["cues"][-1]["end"] - v["cues"][0]["start"] for v in t.values() if v["cues"])
print(f"pace: {words / spans * 60:.0f} words per minute with the pauses, {words / speech * 60:.0f} without them (compare with the last recording)")
if gaps:
    g = [x[0] for x in gaps]
    print(f"pauses between sentences: median {st.median(g):.2f} s, shortest {min(g):.2f} s, longest {max(g):.2f} s")
    long_gaps = [x for x in gaps if x[0] > 0.9]
    print(f"pauses over 0.9 s: {len(long_gaps)}" + "".join(f"\n  {clock(x[1])} {x[2]} {x[0]:.2f} s" for x in long_gaps[:8]))
long_s = sorted((r for r in rows if r[2] > 25), key=lambda r: -r[2])
print(f"sentences over 25 words: {len(long_s)}" + "".join(f"\n  {clock(r[0])} {r[4]} {r[2]} words: {r[3][:70]}" for r in long_s[:8]))
per = {}
for r in rows: per.setdefault(r[4], []).append(r)
slow = [(k, sum(x[2] for x in v) / sum(x[1] for x in v) * 60) for k, v in per.items()]
print("pace by scene: " + ", ".join(f"{k} {w:.0f}" for k, w in slow))
