"""The code example: the lookup told with the code and a terminal, and a camera over them.
python3 build/gen.py <out page.html> <all.json> [timing.json]      (the narration is example/script.md)

Copy this file for a real video and replace the desk. Keep start() and finish(). In a real video the
code and the output are copied from the repository and the terminal, verbatim."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from stage import *
from look import *

start()

# ---- the desk, laid out once (desk coordinates) ----
EDITORS.update({"api": (120, 120, 1150), "svc": (1380, 120, 900), "t": (120, 760, 1150)})
TERM = (120, 760, 1150, 300)
cam = desk(2400, 1200, first=(TERM[0] - 300, TERM[1] - 120, TERM[2] + 600, TERM[3] + 240))

RUNS = [("$ lookup 42", "1.0+0.6"), ("answer in about 2 s", "1.0+2.0"), ("$ lookup 42", "1.1+0.4"), ("answer in milliseconds", "1.1+1.6")]
terminal("t", 120, 760, 1150, RUNS, "1", "2.0+0.8")             # leaves while the camera is on the code
terminal("t", 120, 760, 1150, RUNS, "2.3+0.2", "3.0+0.8")       # back for the shot that shows it
terminal("t", 120, 760, 1150, RUNS, "3.2")

# scene 2: the slow path
editor("api", 120, 120, 1150, "api.py", '''
def lookup(key):
    answer = service.fetch(key)
    return answer
''', "2.0+0.2", "2e")
editor("svc", 1380, 120, 900, "service.py", '''
def fetch(key):
    return db.get(key)
''', "2.1+0.8", "2.3+0.4")
cam.move("2.0", lines("api", 1, 3, pad=90), d=1.4)
focus("api", 2, "2.1+0.3")
cam.move("2.1+0.6", union(lines("api", 1, 3, pad=60), lines("svc", 1, 2, pad=60)), d=1.4)
focus("svc", 2, "2.1+1.8")
callout(1380, 330, "4 hops · about 2 s", "2.2+0.4", "2.3+0.4")
cam.move("2.3+0.5", union(lines("api", 1, 3, pad=60), TERM), d=1.4)

# scene 3: the fast path, the same function with a cache
diff("api2", 120, 120, 1150, "api.py", [
    (" ", "def lookup(key):"),
    ("+", "    hit = cache.get(key)", "3.0+0.5"),
    ("+", "    if hit and hit.age < 15 * 60:", "3.0+0.9"),
    ("+", "        return hit.answer", "3.0+1.3"),
    (" ", "    answer = service.fetch(key)"),
    ("+", "    cache.put(key, answer)", "3.0+1.7"),
    (" ", "    return answer")], "3")
cam.move("3.0", lines("api2", 1, 7, pad=80), d=1.2)
cam.move("3.1", lines("api2", 2, 4, pad=50), d=1.2)
focus("api2", 3, "3.1+0.4", until="3.2")
# early enough that the shot rests before the scene ends
cam.move("3.2-0.6", union(lines("api2", 1, 7, pad=60), TERM), d=1.2)
cam.close()

# ---- fixed on screen ----
e(f'<div class="hud"{timing("1+0.2", "1e", "rise")}><div class="k">Example</div><h1>Why the second<br>lookup is fast</h1></div>')
title(2, "The slow path", "First lookup")
title(3, "The fast path", "Second lookup")
caveat("Example code and output, written for this example", "1+0.5", "1e")
logo()      # the logo theme.py copied in, if there is one
finish("Why the second lookup is fast")
