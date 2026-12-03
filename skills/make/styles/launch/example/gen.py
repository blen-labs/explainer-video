"""The launch example: one stage, every scene, explored by a camera.
python3 build/gen.py <out page.html> <all.json> [timing.json]      (the narration is example/script.md)

Copy this file for a real video and replace the scenes. Keep start() and finish()."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from stage import *
from look import *

start()

# ---- the stage, laid out once (world coordinates): four parts in a row, 200 px apart ----
PARTS = [("app", "app", "user"), ("api", "API", "spark"), ("service", "service", "term"), ("db", "database", "doc")]
for i, (k, *_) in enumerate(PARTS):
    NODES[k] = (100 + 760 * i, 900, 560, 130)

cam = world(first=(100, 640, 2840, 560), w=3100, h=2000)

# scene 1: the parts come into focus under the title
for i, (k, label, ic) in enumerate(PARTS):
    x, y, w, h = NODES[k]
    card(k, x, y, label, f"1.0+{1.0 + 0.2 * i:.1f}", w=w, h=h, ic=ic, idx=f"0{i + 1}", tout="3.1+0.3" if k == "api" else None)

# scene 2: the slow path, hop by hop; then the time it takes
cam.move("2.0", frame("app", "api", "service", "db"), d=1.6)
for (a, b), t in zip([("app", "api"), ("api", "service"), ("service", "db")], ["2.0+0.4", "2.0+1.6", "2.1+0.3"]):
    packet(wire(a, b, t), plus(t, 0.5))

# scene 3: the fast path stops at the API, which kept the answer
cam.move("3.0", frame("app", "api"), d=1.6)
# the API card leaves as this one, which kept the answer, takes its place
card("api2", 860, 900, "API", "3.1", w=560, h=130, ic="spark", idx="02", hot=True, tout="3.2")
cam.effect("3.2-0.4", "defocus", 1.0)
cam.close()

# ---- fixed on screen ----
hud(kicker("Example", "1+0.2", "1e") + words("Why the second lookup is fast", "1+0.4", "h1", accent=("fast",), tout="1e"), top=90)
title(2, "The slow path", "First lookup")
title(3, "The fast path", "Second lookup", accent=("fast",))
chip(1340, 96, "4 hops", "2.2", tout="2e")
stat(100, 660, 2, "the first lookup, an illustration", "2.2+0.4", d=1.4, suffix=" s", tout="2e")
chip(1340, 96, "2 hops", "3.1+0.4", hot=True, tout="3.2")
note(100, 700, "answer kept 15 min", "3.1+0.6", tout="3.2")
hud(words("First lookup: full cost", "3.2+0.4", "h2") + words("Every one after: nearly free", "3.2+2.4", "h2", accent=("free",)), top=380)
slate("3.0-0.7", hold=0.25)   # a hard cut in the signal colour into the second lookup
logo()      # the logo theme.py copied in, if there is one
finish("Why the second lookup is fast")
