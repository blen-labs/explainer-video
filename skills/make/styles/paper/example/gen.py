"""The paper example: the reader's own notes on lookup times. Sheets land on a desk; the highlighter
follows the voice down a table, the pen rings the figures that matter, strikes the hops the second
lookup skips, and the bars are drawn from the same numbers.
python3 build/gen.py <out page.html> <all.json> [timing.json]      (the narration is example/script.md)

Copy this file for a real video and replace the scenes. Keep start() and finish()."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from stage import *
from look import *

start()

# ---- the desk, laid out once (world coordinates) ----
FOOT = "Illustration: the times are not measured."
HEAD = ("Hop", "Time")
cam = desk(first=(200, 200, 1100, 1400), h=3000)

# scene 1: a note lands; the highlighter finds the question, then the two parts
sheet("cover", 200, 200, 1100, 1400, "1+0.1", kicker="Note · lookup speed", title=["Why the second", "lookup is fast"],
      text=["First lookup: about 2 s.", "Second lookup: a few ms."])
mark("cover.t0", "1.0+1.0")
push(cam, "1.1-0.3", union(BOX["cover.t0"], BOX["cover.x1"], (290, 340, 920, 10)), d=1.0, pad=60)
mark("cover.x0", "1.1+0.4")
mark("cover.x1", "1.1+1.7")

# scene 2: the first lookup, hop by hop, down the table
sheet("first", 2600, 200, 1100, 1400, "2-0.6", kicker="Lookup times", title=["The first lookup"], head=HEAD,
      rows=[("App to API", "40 ms"), ("API to service", "300 ms"), ("Service to database", "1,500 ms"), ("Answer back", "160 ms")],
      total=("Total", "about 2 s"), foot=FOOT)
cut(cam, "2.0-0.3", BOX["first"], pad=60)
push(cam, "2.0+0.1", union(BOX["first.kick"], BOX["first.total"]), d=1.0, pad=50)
mark("first.r0", "2.0+0.9")
mark("first.r1", "2.1+0.3")
mark("first.r2", "2.1+1.7")
mark("first.r3", "2.2+0.3")
circle("first.total.v", "2.2+1.5")
note(3760, 1000, "the user waits", "2.3+0.6", to="first.total.v")
push(cam, "2.3", union(BOX["first.kick"], BOX["first.total"], BOX["note@3760,1000"]), d=1.1, pad=60)

# scene 3: the second lookup stops at the API; the pen strikes the hops it skips; a chart from the same numbers
sheet("second", 5400, 200, 1100, 1400, "3-0.6", kicker="Lookup times", title=["The second lookup"], head=HEAD,
      rows=[("App to API", "40 ms"), ("API has a copy", "5 ms"), ("API to service", "skipped"), ("Service to database", "skipped")],
      total=("Total", "a few ms"), foot=FOOT)
sheet("chart", 5200, 1950, 1500, 720, "3.2-0.9", title=["Time to answer"],
      bars=[("First lookup", 2000, "about 2 s", "3.2+0.4"), ("Second lookup", 45, "a few ms", "3.2+2.4")], foot=FOOT)
cut(cam, "3.0-0.3", BOX["second"], pad=60)
push(cam, "3.0+0.1", union(BOX["second.kick"], BOX["second.total"]), d=1.0, pad=50)
mark("second.r0", "3.0+0.7")
mark("second.r1", "3.0+1.7")
strike("second.r2", "3.1+0.3")
strike("second.r3", "3.1+0.8")
circle("second.total.v", "3.1+2.1")
push(cam, "3.2-0.6", BOX["chart"], d=1.0, pad=50)
cam.close()

# ---- fixed on screen ----
chapter("2-0.5", "The slow path", "2.0+0.6", d=0.3)
chapter("3-0.5", "The fast path", "3.0+0.6", d=0.3)
logo()      # the logo theme.py copied in, if there is one
finish("Why the second lookup is fast")
