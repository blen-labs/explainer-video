"""The launch example: one stage, every scene, explored by a camera.
python3 build/gen.py <out page.html> <all.json> [timing.json]      (the narration is example/script.md)

Copy this file for a real video and replace the scenes. Keep start() and finish()."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from stage import *
from look import *

start()

# ---- the stage, laid out once (world coordinates): four parts in a row, 300 px apart ----
PARTS = [("app", "app", "the user's screen", "user"), ("api", "API", "keeps answers", "spark"),
         ("service", "service", "does the work", "term"), ("db", "database", "holds the data", "doc")]
for i, (k, *_) in enumerate(PARTS):
    NODES[k] = (100 + 860 * i, 900, 560, 150)

cam = world(first=(0, 600, 3700, 800), w=3700, h=2200)

# scene 1: the parts come into focus under the title
for i, (k, label, sub, ic) in enumerate(PARTS):
    x, y, w, h = NODES[k]
    card(k, x, y, label, f"1.0+{1.0 + 0.2 * i:.1f}", sub=sub, w=w, h=h, ic=ic, tout="3.1+0.3" if k == "api" else None)

# scene 2: the slow path, hop by hop; then the time it takes
cam.move("2.0", frame("app", "api", "service", "db"), d=1.6)
for (a, b), t in zip([("app", "api"), ("api", "service"), ("service", "db")], ["2.0+0.4", "2.0+1.6", "2.1+0.3"]):
    spark(beam(a, b, t), plus(t, 0.5))
stat(1500, 1250, 2, "the first lookup, an illustration", "2.2+0.4", d=1.4, suffix=" s", tout="2e")

# scene 3: the fast path stops at the API, which kept the answer
cam.move("3.0", frame("app", "api"), d=1.6)
# glass shows what is under it: the API card leaves as this one arrives
card("api2", 960, 900, "API", "3.1", sub="answer kept 15 min", w=560, h=150, ic="spark", hot=True, tout="3.2")
cam.effect("3.2-0.4", "defocus", 1.0)
cam.close()

# ---- fixed on screen ----
hud(kicker("Example", "1+0.2", "1e") + words("Why the second lookup is fast", "1+0.4", "h1", accent=("fast",), tout="1e"), top=90)
title(2, "The slow path", "First lookup")
title(3, "The fast path", "Second lookup", accent=("fast",))
chip(1340, 96, "4 hops", "2.2", tout="2e")
chip(1340, 96, "2 hops", "3.1+0.4", hot=True, tout="3.2")
hud(words("First lookup: full cost", "3.2+0.4", "h2") + words("Every one after: nearly free", "3.2+2.4", "h2", accent=("free",)), top=380)
finish("Why the second lookup is fast")
