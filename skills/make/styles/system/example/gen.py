"""The system example: one order lookup through four parts. A request travels from the app to the
database and back while a timer counts; the second time, the API answers from its copy, its code opens
to show where the copy is kept, and the parts the request no longer needs go dim.
python3 build/gen.py <out page.html> <all.json> [timing.json]      (the narration is example/script.md)

Copy this file for a real video and replace the scenes. Keep start() and finish()."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from stage import *
from look import *

start()

# ---- the desk, laid out once (world coordinates): the timers on the left, the parts in a square ----
WIDE = (300, 300, 2340, 860)
cam = desk(first=WIDE)
PARTS = [("app", 1060, 300, "app", "user"), ("api", 2000, 300, "API", "term"),
         ("service", 2000, 880, "service", "list"), ("db", 1060, 880, "database", "doc")]
for i, (id, x, y, name, ic) in enumerate(PARTS):
    node(id, x, y, name, f"1+{0.3 + 0.25 * i:.2f}", ic=ic)
for i, (a, b) in enumerate([("app", "api"), ("api", "service"), ("service", "db")]):
    wire(a, b, f"1.0+{1.4 + 0.25 * i:.2f}")

# scene 1: the system, and the two timers the film will fill
timer("t1", 300, 300, "first lookup", "1.1+0.2")
timer("t2", 300, 940, "second lookup", "1.1+1.4")
count("t1", "2.0+0.3", 1.98, at("2.2+1.6") - at("2.0+0.3"))        # until the answer is back at the app
count("t2", "3.0+0.4", 0.045, at("3.1+2.2") - at("3.0+0.4"), dec=3)

# scene 2: the request goes all the way to the database and back; the timer counts
# the four parts sit close together: a shot of two of them would cut the others, so the camera
# follows the request in a shot of all four
SQUARE = union(*(BOX[p[0]] for p in PARTS))
r1 = Request("GET /orders/1042", "app", "2.0+0.1").place("app", "api")
push(cam, "2.0-0.3", SQUARE, d=0.9, pad=90)
r1.hop("2.0+0.5", "app", "api")
log("api", "GET /orders/1042", "2.0+1.4", tout="3-0.1")
r1.hop("2.1+0.2", "api", "service")
log("service", "find order 1042", "2.1+1.0", tout="3-0.1")
r1.hop("2.1+1.7", "service", "db")
log("db", "SELECT id = 1042", "2.1+2.5", tout="3-0.1")
r1.leave("2.2")
a1 = Request("200 OK", "db", "2.2", back=True).place("db", "service")
a1.hop("2.2+0.1", "db", "service", 0.5)
a1.hop("2.2+0.6", "service", "api", 0.5)
a1.hop("2.2+1.1", "api", "app", 0.5)
push(cam, "2.2-0.1", WIDE, d=1.2)
log("app", "order shown", "2.3+0.2", tout="3-0.1", ok=True)
# the next request starts clean: the route and the logs go under the chapter card
a1.leave("3-0.1")
r1.clear("3-0.1"); a1.clear("3-0.1")

# scene 3: the API answers from its copy; its code shows where the copy is kept
CODE = ["def get_order(order_id):", "    copy = cache.get(order_id)", "    if copy:", "        return copy",
        "    answer = service.find(order_id)", "    cache.set(order_id, answer, ttl=15 * 60)", "    return answer"]
r2 = Request("GET /orders/1042", "app", "3.0+0.1").place("app", "api")
cut(cam, "3.0-0.3", SQUARE, pad=90)
r2.hop("3.0+0.4", "app", "api")
log("api", "found a copy", "3.0+1.3", ok=True)
r2.leave("3.1")
code("code", 2940, 300, 1080, "api/orders.py", CODE, "3.1-0.4", lit=[(5, "3.1+0.5"), (1, "3.1+1.3")], tout="3.2-0.2")
push(cam, "3.1-0.3", union(BOX["api"], BOX["service"], BOX["code"]), d=0.9, pad=70)
a2 = Request("200 OK", "api", "3.1+1.7", back=True).place("api", "app")
push(cam, "3.1+1.6", WIDE, d=1.0)
a2.hop("3.1+1.8", "api", "app", 0.4)
veil("service", "3.2+0.4"); veil("db", "3.2+0.6")
cam.close()

# ---- fixed on screen ----
chapter("2-0.5", "The slow path", "2.0+0.6", d=0.3)
chapter("3-0.5", "The fast path", "3.0+0.6", d=0.3)
logo()      # the logo theme.py copied in, if there is one
finish("Why the second lookup is fast")
