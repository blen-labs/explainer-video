"""Prints the check times of a video: the middle of every scene, a moment just before its end, and,
when the page is given, the moment after each camera move comes to rest.
python3 times.py <all.json> [seconds before the end=0.9] [page.html]   -> "t1,t2,..." for render.mjs stills and check.mjs"""
import html, json, re, sys
back = float(sys.argv[2]) if len(sys.argv) > 2 else 0.9
s = json.load(open(sys.argv[1]))["video"]["scenes"]
T = [t for x in s for t in (x["start"] + x["dur"] * 0.5, x["start"] + x["dur"] - back)]


def at(expr):
    m = re.match(r"^(\d+)(?:\.(\d+)|(e))?([+-][\d.]+)?$", str(expr))
    sc = s[int(m.group(1)) - 1]
    t = sc["cues"][int(m.group(2))] if m.group(2) is not None else sc["start"] + sc["dur"] if m.group(3) else sc["start"]
    return t + (float(m.group(4)) if m.group(4) else 0)


if len(sys.argv) > 3:
    # a shot is judged where the camera stops, not only at the middle of a sentence
    for m in re.finditer(r"<div class=\"world\"[^>]*data-moves='([^']+)'", open(sys.argv[3]).read()):
        for cue, _name, d, *_ in json.loads(html.unescape(m.group(1))):
            T.append(at(cue) + (1 if d is None else d) + 0.3)
end = s[-1]["start"] + s[-1]["dur"]
print(",".join(f"{t:.1f}" for t in sorted(set(round(t, 1) for t in T if 0 <= t < end))))
