"""The studio example: a product video on one desk. A line drawing grows into the first window, the
cursor asks for something, and lists tick off each step while the camera pushes in on them.
python3 build/gen.py <out page.html> <all.json> [timing.json]      (the narration is example/script.md)

Copy this file for a real video and replace the scenes. Keep start() and finish()."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from stage import *
from look import *

start()

# ---- the desk, laid out once (world coordinates) ----
DX = 300                             # room on the desk left of the window, so the opening shot stays on it
WIN = (300 + DX, 520, 1500, 860)
BAR = (300 + DX, 520, 600, 66)            # the window's title: a shot of the window keeps it whole
cam = desk(first=(200 + DX, 440, 1700, 1020), w=4800 + DX)   # wide enough for the second lookup at x 3700 to 4520

# scene 1: the drawing grows into the app; we ask for an order
lands = opening(1050 + DX, 950, "search", "1.0+0.3", WIN)
window("app", *WIN, lands, title="orders")
typed = prompt("ask", 420 + DX, 640, "Find order 1042", "1.1-0.6", button="Search", placeholder="Search orders")
cur = Cursor(1500 + DX, 1250, "1.1-0.2")
push(cam, "1.1", union(BOX["ask"], BAR), d=1.0, pad=30)
x, y = SPOT["ask"]
cur.to(plus(typed, 0.1), x + 8, y + 6, d=0.7)
cur.click(plus(typed, 0.9), "ask")

# scene 2: the first lookup, hop by hop, on a list beside the app
end1 = checklist("first", 2400 + DX, 560, 820, [("App to API", "2.0+0.2"), ("API to service", "2.1+0.3"), ("Service to database", "2.1+2.2"),
                                          ("Answer back", "2.2-0.6")], "2.0-0.2", title="First lookup")
cut(cam, "2.0-0.3", frame("first", pad=40))
chip(2400 + DX, 1000, "4 hops", "2.2+0.2")
chip(2590 + DX, 1000, "about 2 s", "2.2+1.4", hot=True)
push(cam, "2.2", union(BOX["first"], (2400 + DX, 1000, 820, 80)), d=0.9, pad=60)

# scene 3: the second lookup stops at the API, which kept a copy
end2 = checklist("second", 3400 + DX, 560, 820, [("App to API", "3.0+0.2"), ("API has a copy, kept 15 min", "3.1+0.2")], "3.0-0.2", title="Second lookup")
chip(3400 + DX, 900, "a few ms", "3.1+2.0", hot=True)
cut(cam, "3.0-0.3", frame("second", pad=40))
push(cam, "3.2", union(BOX["first"], BOX["second"], (2400 + DX, 1000, 820, 80)), d=1.2, pad=40)
cam.close()

# ---- fixed on screen ----
chapter("2-0.5", "The slow path", "2.0+0.6", d=0.3)
chapter("3-0.5", "The fast path", "3.0+0.6", d=0.3)
finish("Why the second lookup is fast")
