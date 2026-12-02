"""Writes page.html for the example: one page, every scene, on one persistent picture.
python3 gen_example.py <out page.html> <all.json> [timing.json]
The third argument prints the cue table: each sentence-indexed cue beside the sentence it resolves to.
Read that table after every wording change, because a new sentence shifts the indexes after it.

Copy this file for a real video and replace the scenes. Keep the helpers and the validation."""
import html, json, re, sys
from pathlib import Path

OUT, TIMING = sys.argv[1], sys.argv[2]
T = json.load(open(TIMING))["video"]["scenes"]
H = []
def e(s): H.append(s)

# ---- helpers: every element is absolutely placed on the 1920x1080 stage and timed by data-in / data-out ----
def esc(s):
    """Text copied from source material goes through esc(), so it can never become markup on the page."""
    return html.escape(str(s))

def txt(x, y, s, tin, tout=None, style="", cls="", a="fade", d=None):
    o = f' data-out="{tout}"' if tout else ""
    dd = f' data-d="{d}"' if d else ""
    e(f'<p class="abs {cls}" style="left:{x:.0f}px;top:{y}px;{style}" data-in="{tin}" data-a="{a}"{dd}{o}>{s}</p>')

def bar(x, y, w, h, color, tin, d=0.7, lin=False, tout=None):
    o = f' data-out="{tout}"' if tout else ""
    l = ' data-lin="1"' if lin else ""
    e(f'<div class="abs" style="left:{x:.0f}px;top:{y}px;width:{w:.0f}px;height:{h}px;background:{color};transform-origin:left" data-in="{tin}" data-a="grow" data-d="{d:.2f}"{l}{o}></div>')

def plus(expr, off):
    """A cue moved by `off` seconds: plus("2.1+0.3", -0.4) -> "2.1-0.10"."""
    m = re.match(r'^(.*?)([+-][\d.]+)?$', expr)
    v = float(m.group(2) or 0) + off
    return f"{m.group(1)}{v:+.2f}" if v else m.group(1)

def header(n, eyebrow, title):
    e(f'<div class="abs" style="left:128px;top:84px" data-in="{n}" data-a="rise" data-out="{n}e"><p class="eyebrow">{n} · {eyebrow}</p><h2 style="margin-top:14px">{title}</h2></div>')

def card(x, y, w, tag, items, tout, hot=False):
    """items = [(cue, text)]: each line rises at its own cue; the card rises just before the first."""
    rows = "".join(f'<div class="item" data-in="{t}" data-a="rise"><span class="dot"></span><p style="font-size:30px;line-height:1.3;color:var(--ink)">{s}</p></div>' for t, s in items)
    e(f'<div class="card{" hot" if hot else ""} abs" style="left:{x}px;top:{y}px;width:{w}px;gap:16px" data-in="{plus(items[0][0], -0.4)}" data-a="rise" data-out="{tout}"><p class="tag">{tag}</p>{rows}</div>')

def progress():
    """One segment for each scene along the bottom edge; a segment fills when its scene starts."""
    n, gap = len(T), 6
    w = (1920 - gap * (n - 1)) / n
    for i in range(n):
        x = i * (w + gap)
        e(f'<div class="abs" style="left:{x:.1f}px;top:1068px;width:{w:.1f}px;height:12px;background:var(--rule)"></div>')
        e(f'<div class="abs" style="left:{x:.1f}px;top:1068px;width:{w:.1f}px;height:12px;background:var(--accent);transform-origin:left" data-in="{i + 1}" data-a="grow" data-d="0.60"></div>')

def logo(x=1668, y=84, w=124):
    """The logo that theme.py copied into the scenes folder, if there is one."""
    for f in sorted(Path(OUT).parent.glob("logo.*")):
        e(f'<img class="abs" src="{f.name}" alt="" style="left:{x}px;top:{y}px;width:{w}px;height:auto">')
        return

def cover(tin, tout, top=250, height=680):
    """A panel in the page colour over the persistent picture, for a scene that needs the whole stage."""
    o = f' data-out="{tout}"' if tout else ""
    e(f'<div class="abs" style="left:0;top:{top}px;width:1920px;height:{height}px;background:var(--paper)" data-in="{tin}" data-a="fade" data-d="0.6"{o}></div>')

e('<!doctype html>\n<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=1920">\n<title>Explainer</title>\n'
  '<link rel="stylesheet" href="style.css">\n<link rel="stylesheet" href="theme.css">\n</head><body data-scene="video">\n<section>')

# ================= scene 1: title =================
e('<div class="abs" style="left:128px;top:300px;width:1500px" data-in="1+0.2" data-a="rise" data-out="1e"><p class="eyebrow">Example</p>'
  '<h1 style="margin-top:22px">Why the second lookup is fast</h1></div>')
e('<div class="abs rule" style="left:128px;top:570px" data-in="1+0.6" data-a="grow" data-out="1e"></div>')
for k, (t, s) in enumerate([("1.1+0.2", "The slow path"), ("1.1+1.6", "The fast path")]):
    e(f'<div class="abs" style="left:128px;top:{630 + k * 64}px" data-in="{t}" data-a="rise" data-out="1e"><div class="item"><span class="dot"></span><p class="say">{s}</p></div></div>')

# ================= headers =================
header(2, "First lookup", "The slow path")
header(3, "Second lookup", "The fast path")

# ================= the persistent picture: it enters in scene 2 and stays to the end =================
NAMES = ["app", "API", "service", "database"]
def BX(i): return 128 + 250 * i
X0, PX, AXIS_Y = 128, 600, 760                      # one seconds-to-pixels rule for every bar: 600 px per second
def X(s): return X0 + s * PX
e('<p class="tag abs" style="left:128px;top:290px" data-in="2+0.3">The path of a lookup</p>')
for i, n in enumerate(NAMES):
    e(f'<div class="box" style="left:{BX(i)}px;top:340px" data-in="2+{0.4 + i * 0.12:.2f}" data-a="pop" data-d="0.35">{n}</div>')
e(f'<div class="abs" style="left:{X0}px;top:{AXIS_Y}px;width:1500px;height:3px;background:var(--rule);transform-origin:left" data-in="2+0.6" data-a="grow" data-d="1.0"></div>')
for s in (0, 1, 2):
    e(f'<p class="abs tick" style="left:{X(s):.0f}px;top:{AXIS_Y + 14}px" data-in="2+1.2">{s} s</p>')

# ================= scene 2: the slow path =================
for i, (n, t) in enumerate(zip(NAMES, ["2.0+0.4", "2.0+1.6", "2.1+0.3", "2.1+1.6"])):
    e(f'<div class="box lit" style="left:{BX(i)}px;top:340px" data-in="{t}" data-a="pop" data-d="0.3" data-out="2e">{n}</div>')
bar(X0, 690, 2 * PX, 40, "var(--ink)", "2.2+0.6", 2.0, lin=True, tout="2e")
txt(X(2) + 16, 692, "about 2 s", "2.2+2.4", "2e", "font-size:28px;font-weight:800;color:var(--ink);white-space:nowrap")
txt(X0, 800, "illustration", "2.2+0.6", "2e", cls="small")
card(1200, 330, 592, "First lookup", [("2.2", "4 hops"), ("2.2+1.4", "about 2 s"), ("2.3", "the user waits")], "2e")

# ================= scene 3: the fast path =================
for i, (n, t) in enumerate(zip(NAMES[:2], ["3.0+0.4", "3.0+1.2"])):
    e(f'<div class="box lit" style="left:{BX(i)}px;top:340px" data-in="{t}" data-a="pop" data-d="0.3" data-out="3.2">{n}</div>')
bar(X0, 690, 12, 40, "var(--accent)", "3.1+1.6", 0.3, tout="3.2")
txt(X0 + 28, 692, "a few milliseconds", "3.1+2.0", "3.2", "font-size:28px;font-weight:800;color:var(--accent-ink);white-space:nowrap")
card(1200, 330, 592, "Second lookup", [("3.1", "the answer is kept for 15 minutes"), ("3.1+1.8", "back in a few milliseconds")], "3.2", hot=True)
cover("3.2-0.3", None)
for k, s in enumerate(["The first lookup pays the full cost.", "Every lookup after it is nearly free."]):
    e(f'<div class="abs" style="left:128px;top:{360 + k * 80}px" data-in="3.2+{0.4 + k * 2.2:.1f}" data-a="rise"><div class="item"><span class="dot" style="margin-top:20px"></span><p class="say" style="font-size:44px">{s}</p></div></div>')

progress()
logo()

e('</section>\n<script src="cue.js"></script>\n</body></html>\n')
html = "\n".join(H)

# ---- validation: every cue must exist, and nothing may leave before it has arrived ----
def at(expr):
    m = re.match(r'^(\d+)(?:\.(\d+)|(e))?([+-][\d.]+)?$', expr)
    assert m, f"bad cue {expr}"
    assert int(m.group(1)) <= len(T), f"no scene for cue {expr}"
    sc = T[int(m.group(1)) - 1]
    if m.group(2) is not None:
        assert int(m.group(2)) < len(sc["cues"]), f"no sentence for cue {expr}"
        t = sc["cues"][int(m.group(2))]
    elif m.group(3): t = sc["start"] + sc["dur"]
    else: t = sc["start"]
    return t + (float(m.group(4)) if m.group(4) else 0)
bad = 0
for m in re.finditer(r'<[^>]*data-in="([^"]+)"[^>]*>', html):
    tag = m.group(0); tin = at(m.group(1))
    d = float((re.search(r'data-d="([\d.]+)"', tag) or [0, 0.7])[1])
    o = re.search(r'data-out="([^"]+)"', tag)
    if o and at(o.group(1)) - 0.5 < tin + d - 1e-6:
        bad += 1; print("LEAVES BEFORE IT HAS ARRIVED:", m.group(1), o.group(1), tag[:100])
print("elements", html.count("data-in="), "bad", bad)
open(OUT, "w").write(html)

# ---- the cue table: read it after every wording change ----
if len(sys.argv) > 3:
    C = json.load(open(sys.argv[3]))
    refs = sorted({m.group(1) for m in re.finditer(r'data-(?:in|out)="(\d+\.\d+)(?![\d.])', html)}, key=lambda r: tuple(map(int, r.split("."))))
    for r in refs:
        n, k = map(int, r.split("."))
        print(f"{r:>6} => {C[f's{n:02d}']['cues'][k]['text'][:60]}")
sys.exit(1 if bad else 0)
