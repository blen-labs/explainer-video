"""The newsroom example: the lookup as a data-desk graphic.
python3 build/gen.py <out page.html> <all.json> [timing.json]      (the narration is example/script.md)

Copy this file for a real video and replace the scenes. Keep start() and finish(). In a real video
every number comes from sources.md; here the times are an illustration, and the page says so."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from stage import *
from look import *

start()

# ================= scene 1: the front page =================
e(f'<div class="hed" style="top:250px;width:1400px"{timing("1+0.2", "1e", "rise")}><p class="kick">Explainer</p>'
  '<h1 style="margin-top:18px">Why the second lookup is fast</h1></div>')
e(f'<p class="abs deck" style="left:128px;top:560px;width:1300px"{timing("1.1", "1e", "rise")}>'
  'The same question, asked twice, and where the time goes.</p>')
caveat("Example. The times in this video are an illustration, not measurements.", "1.1+1.0", "1e")

# ================= scene 2: the first lookup =================
headline(2, "First lookup", "Four hops before the user sees an answer")
stack(128, 430, 1120, [("app to API", 0.3, "2.0+0.4"), ("API to service", 0.5, "2.1+0.2"),
                       ("service to database", 0.9, "2.1+1.8"), ("answer back", 0.3, "2.2")], "2.0", "2e")
e(f'<p class="abs src" style="left:128px;top:600px"{timing("2.2+0.6", "2e", "fade")}>0 s</p>')
e(f'<p class="abs val" style="left:1060px;top:600px"{timing("2.2+0.6", "2e", "fade")}>about 2 s</p>')
figure(1440, 400, 0, 4, "hops", "2.2", "2e", d=1.0)
e(f'<p class="abs deck" style="left:128px;top:740px;width:1100px;font-size:36px"{timing("2.3+0.2", "2e", "rise")}>'
  'Nothing is broken. The answer just travels far.</p>')
caveat("Illustration: the times are not measured.", "2.0", "2e")

# ================= scene 3: the second lookup =================
headline(3, "Second lookup", "The API answers from the copy it kept")
bars(128, 440, 1000, [("First lookup", 2.0, "about 2 s", "3.0+0.6", False),
                      ("Second lookup", 0.01, "milliseconds", "3.1+1.4", True)], "3.0+0.3", None, vmax=2.0,
     source="Illustration: one scale for both bars")
doc(1220, 400, 560, "Example design note · cache", ["The API keeps each answer it fetches.",
    ("It reuses that answer for 15 minutes,", "3.1+0.2"), "then asks the service again."], "3.0+0.4")
figure(128, 680, 4, 2, "hops on the second lookup", "3.0+1.0", d=1.0)
e(f'<p class="abs deck" style="left:900px;top:820px;width:880px;font-size:36px"{timing("3.2+0.4", None, "rise")}>'
  'Pay once, then reuse it for fifteen minutes.</p>')

progress(color="var(--accent)", track="var(--rule)", h=6)
logo()      # the logo theme.py copied in, if there is one
finish("Why the second lookup is fast")
