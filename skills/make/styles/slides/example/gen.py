"""The slides example: one page, every scene, on one persistent picture.
python3 build/gen.py <out page.html> <all.json> [timing.json]      (the narration is example/script.md)

Copy this file for a real video and replace the scenes. Keep start() and finish()."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from stage import *
from look import *

start()

# ================= scene 1: title =================
e(f'<div class="abs" style="left:128px;top:300px;width:1500px"{timing("1+0.2", "1e", "rise")}><p class="kicker">Example</p>'
  '<h1 style="margin-top:22px">Why the second lookup is fast</h1></div>')
e(f'<div class="abs rule" style="left:128px;top:570px"{timing("1+0.6", "1e", "grow")}></div>')
for k, (t, s) in enumerate([("1.1+0.2", "The slow path"), ("1.1+1.6", "The fast path")]):
    e(f'<div class="abs" style="left:128px;top:{630 + k * 64}px"{timing(t, "1e", "rise")}><div class="item"><span class="dot"></span><p class="say">{s}</p></div></div>')

# ================= headings =================
heading(2, "The slow path", "First lookup")
heading(3, "The fast path", "Second lookup")

# ================= the persistent picture: it enters in scene 2 and stays to the end =================
NAMES = ["app", "API", "service", "database"]
def BX(i): return 128 + 250 * i
X0, PX, AXIS_Y = 128, 600, 760                      # one seconds-to-pixels rule for every bar: 600 px per second
def X(s): return X0 + s * PX
txt(128, 290, "The path of a lookup", "2+0.3", cls="tag")
for i, n in enumerate(NAMES):
    box(BX(i), 340, n, f"2+{0.4 + i * 0.12:.2f}")
e(f'<div class="abs" style="left:{X0}px;top:{AXIS_Y}px;width:1500px;height:3px;background:var(--rule);transform-origin:left"{timing("2+0.6", None, "grow", 1.0)}></div>')
for s in (0, 1, 2):
    txt(X(s), AXIS_Y + 14, f"{s} s", "2+1.2", cls="tick")

# ================= scene 2: the slow path =================
for i, (n, t) in enumerate(zip(NAMES, ["2.0+0.4", "2.0+1.6", "2.1+0.3", "2.1+1.6"])):
    box(BX(i), 340, n, t, lit=True, tout="2e", d=0.3)
bar(X0, 690, 2 * PX, 40, "var(--ink)", "2.2+0.6", 2.0, lin=True, tout="2e")
txt(X(2) + 16, 692, "about 2 s", "2.2+2.4", "2e", "font-size:28px;font-weight:800;color:var(--ink);white-space:nowrap")
txt(X0, 820, "illustration", "2.2+0.6", "2e", cls="small")
card(1200, 330, 592, "First lookup", [("2.2", "4 hops"), ("2.2+1.4", "about 2 s"), ("2.3", "the user waits")], "2e")

# ================= scene 3: the fast path =================
for i, (n, t) in enumerate(zip(NAMES[:2], ["3.0+0.4", "3.0+1.2"])):
    box(BX(i), 340, n, t, lit=True, tout="3.2", d=0.3)
bar(X0, 690, 12, 40, "var(--accent)", "3.1+1.6", 0.3, tout="3.2")
txt(X0 + 28, 692, "milliseconds", "3.1+2.0", "3.2", "font-size:28px;font-weight:800;color:var(--accent-ink);white-space:nowrap")
card(1200, 330, 592, "Second lookup", [("3.1", "2 hops, answered by the API"), ("3.1+1.8", "copy kept 15 min")], "3.2", hot=True)
cover("3.2-0.3", None, top=250, height=680)
for k, (s, w, c) in enumerate([("first lookup", 2 * PX, "var(--ink)"), ("every one after, for 15 min", 12, "var(--accent)")]):
    txt(128, 380 + k * 150, s, f"3.2+{0.4 + k * 2.2:.1f}", None, "font-size:30px;font-weight:600;color:var(--ink)")
    bar(128, 430 + k * 150, w, 40, c, f"3.2+{0.6 + k * 2.2:.1f}", 0.8)

progress()
logo()
finish("Why the second lookup is fast")
