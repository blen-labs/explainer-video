"""The blueprint example: the lookup told on one drawing that the camera explores.
python3 build/gen.py <out page.html> <all.json> [timing.json]      (the narration is example/script.md)

Copy this file for a real video and replace the drawing and the shots. Keep start() and finish()."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from stage import *
from look import *

start()

# ---- the drawing, laid out once for the whole video (world coordinates) ----
NODES.update({"app": (400, 760, 360, 150), "api": (1100, 760, 360, 150), "service": (1800, 760, 420, 150),
              "database": (2560, 760, 460, 150), "cache": (1100, 1240, 360, 150)})
ALL = frame("app", "database", "cache")
cam = world(first=(ALL[0] - 200, ALL[1] - 620, ALL[2] + 400, ALL[3] + 700))

node("app", 400, 760, "app", "1.1+0.2", sub="the user's screen", w=360)
node("api", 1100, 760, "API", "1.1+0.5", w=360)
node("service", 1800, 760, "service", "1.1+0.8", w=420)
node("database", 2560, 760, "database", "1.1+1.1", w=460)

# scene 2: the slow path, hop by hop
cam.move("2.0", frame("app", "api", pad=120))
p1 = wire("app", "api", "2.0+0.9"); pulse(p1, "2.0+1.5")
cam.move("2.1", frame("api", "service", "database", pad=40), d=1.8)
p2 = wire("api", "service", "2.1+0.4"); pulse(p2, "2.1+0.9")
p3 = wire("service", "database", "2.1+2.1"); pulse(p3, "2.1+2.6")
cam.move("2.2", frame("app", "database", pad=160), d=1.6)
dim(400, 3020, 1100, "about 2 s · 4 hops", "2.2+0.8", "2e")
note(400, 960, "the user waits", "2.3+0.2", "2e")

# scene 3: the fast path, through the cache
cam.move("3.0", frame("app", "api", "cache", pad=40), d=1.6)
pulse(p1, "3.0+0.6")
node("cache", 1100, 1240, "cache", "3.0+1.4", sub="copy kept 15 min", w=360, hot=True)
p4 = wire("api", "cache", "3.0+1.8", hot=True)
pulse(p4, "3.1+0.2", d=0.5)
dim(400, 1460, 620, "milliseconds", "3.1+1.6", "3.2")
cam.move("3.2", (ALL[0] - 200, ALL[1] - 300, ALL[2] + 400, ALL[3] + 480), d=2.0)
dim(400, 3020, 1600, "first lookup: about 2 s", "3.2+1.2")
dim(400, 1460, 620, "every lookup after it, for 15 min: milliseconds", "3.2+3.0")
cam.close()

# ---- fixed on screen ----
e(f'<div class="hud" style="top:120px"{timing("1+0.2", "1e", "rise")}><div class="k">Example</div><h1>Why the second<br>lookup is fast</h1></div>')
title(2, "The slow path", "First lookup")
title(3, "The fast path", "Second lookup")
caveat("illustration: the times are not measured", "2.2+0.8", "3e")
titleblock("Lookup path · example")
logo(x=1700, y=968, w=124)      # the logo theme.py copied in, if there is one: the title block has the top right
finish("Why the second lookup is fast")
