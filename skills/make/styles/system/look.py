"""system: the scene helpers. The parts of a system laid out on an engineer's dot-grid desk: each part is
a plain panel with its name and its own log. A request travels the wires between the parts and lights
its route; each part writes a log line as the request reaches it; a timer counts while the user waits;
the code that matters opens under its part, with the line that matters lit. The camera follows the
request: it pushes in on each part as the request reaches it and pulls back to the whole route.
Each helper records its sound (a part landing, a request leaving and arriving, a log line typing) at
its own cue; sound.py reads them.

Place parts in world coordinates between desk() and cam.close(); chapter cards and the end card are
fixed on screen and go after cam.close()."""
import json
from stage import *
import stage

def _dots(w, h, step):
    return "".join(f'<div style="left:{x - 3}px;top:{y - 3}px"></div>' for x in range(step, w, step) for y in range(step, h, step))


def desk(first=None, w=4400, h=2400, pad=90, safe=(0, 0, 0, 150), step=160):
    """Open the desk: a dot grid that moves with the camera, so every push reads as a move. Shots keep the
    bottom 150 px clear, where players draw captions."""
    cam = Camera(w, h, first, pad, safe=safe)
    cam.open()
    e(f'<div class="dots deco abs" style="left:0;top:0;width:{w}px;height:{h}px">{_dots(w, h, step)}</div>')
    return cam


def node(id, x, y, name, cue, ic="term", w=640, h=300, tout=None):
    """A part of the system: its name, a line icon (stage.ICONS), and room for two log lines (log()) under
    the middle, where a request that waits at the part does not cover them."""
    BOX[id] = (x, y, w, h)
    e(f'<div class="node" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px"{timing(cue, tout, "pop", 0.55, ease=POP)}>'
      f'<div class="ic">{icon(ic, 48, "var(--ink)", 3.5)}</div><div class="nm">{esc(name)}</div></div>')
    sfx("pop", cue)


def log(id, text, cue, slot=0, tout=None, ok=False):
    """A line in a part's log, typed at `cue` (slot 0 or 1); keep it within the panel (about 28
    characters for the default width). ok=True draws it in the accent ink."""
    x, y, w, h = BOX[id]
    n = max(1, len(text)); d = round(min(1.0, 0.03 * n), 2)
    BOX[f"{id}.log{slot}"] = (x + 30, y + 190 + 52 * slot, 0.6 * 34 * n, 42)
    e(f'<div class="lg abs" data-raw style="left:{x + 30}px;top:{y + 190 + 52 * slot}px"'
      f'{timing(cue, tout, "type", d, ease=f"steps({n},end)")}><span{" class=\"ok\"" if ok else ""}>{esc(text)}</span></div>')
    sfx("type", cue, d)


def _ports(a, b):
    """The two ends of the wire from part a to part b: side to side when b is beside a, else top to bottom."""
    ax, ay, aw, ah = BOX[a]; bx, by, bw, bh = BOX[b]
    if bx >= ax + aw:  return (ax + aw, ay + ah / 2), (bx, by + bh / 2)
    if bx + bw <= ax:  return (ax, ay + ah / 2), (bx + bw, by + bh / 2)
    if by >= ay + ah:  return (ax + aw / 2, ay + ah), (bx + bw / 2, by)
    return (ax + aw / 2, ay), (bx + bw / 2, by + bh)


def _line(p, q, cls, cue, d, tout=None, a="draw"):
    x0, y0 = min(p[0], q[0]) - 10, min(p[1], q[1]) - 10
    w, h = abs(q[0] - p[0]) + 20, abs(q[1] - p[1]) + 20
    path = f"M{p[0] - x0:.0f} {p[1] - y0:.0f} L{q[0] - x0:.0f} {q[1] - y0:.0f}"
    e(lambda: f'<svg class="draw deco" style="left:{x0:.0f}px;top:{y0:.0f}px" width="{w:.0f}" height="{h:.0f}" viewBox="0 0 {w:.0f} {h:.0f}">'
              f'<path class="{cls}" d="{path}" pathLength="1"{timing(cue, tout() if callable(tout) else tout, a, d, ease="cubic-bezier(.5,0,.3,1)")}/></svg>')


def wire(a, b, cue, d=0.5):
    """The wire between parts a and b, drawn at `cue`."""
    p, q = _ports(a, b)
    _line(p, q, "wire", cue, d)


class Request:
    """A request (or, with back=True, its answer) that travels the wires. hop() moves it from one part
    to the next along their wire and lights the wire behind it; leave() takes it off the desk. Call them
    in the order they play. clear(cue) turns the lit route off (before the next request)."""
    n = 0

    def __init__(self, label, at, cue, back=False):
        self.label, self.cls = label, "req back" if back else "req"
        self.w = round(0.6 * 36 * len(label) + 56)
        x, y, w, h = BOX[at]
        self.x, self.y = x + w / 2, y + h / 2
        self.cue, self.moves, self.out, self.lit_out = cue, [], None, None
        e(lambda: f'<div class="{self.cls}" data-raw style="transform:{self._at(self.x0, self.y0)}"'
                  f'{timing(self.cue, self.out, "fade", 0.2)} data-moves=\'{json.dumps(self.moves)}\'>{esc(self.label)}</div>')
        self.x0, self.y0 = self.x, self.y

    def _at(self, x, y):
        return f"translate({x - self.w / 2:.0f}px,{y - 34:.0f}px)"

    def place(self, a, b):
        """Put it at the start of the wire from a to b before it first shows (at the port, not the centre)."""
        p, _ = _ports(a, b)
        self.x = self.x0 = p[0]; self.y = self.y0 = p[1]
        return self

    def hop(self, cue, a, b, d=0.8):
        """Travel from part a to part b at `cue`, over `d` seconds; the wire lights behind it."""
        p, q = _ports(a, b)
        Request.n += 1
        name = f"req{Request.n}"
        keyframes(name, f"from{{transform:{self._at(*p)}}}to{{transform:{self._at(*q)}}}")
        self.moves.append([cue, name, d, "cubic-bezier(.5,0,.3,1)"])
        self.x, self.y = q
        _line(p, q, "lit", cue, d, tout=lambda: self.lit_out)
        sfx("send", cue, d)
        sfx("tick", plus(str(cue), d))

    def leave(self, cue):
        self.out = cue

    def clear(self, cue):
        self.lit_out = cue


def request(label, a, b, cue, d=0.8, back=False):
    """One hop: the request shows at part a's end of the wire at `cue`, travels to part b, and goes into
    it, so a close-up of b shows its log line, not the request waiting at its edge. Returns the Request,
    for clear()."""
    r = Request(label, a, cue, back).place(a, b)
    r.hop(plus(str(cue), 0.1), a, b, d)
    # the fade out takes 0.5 s and ends at leave(): it starts just before the request arrives, so the
    # request is solid along the wire and fades as it goes in
    r.leave(plus(str(cue), 0.1 + d + 0.3))
    return r


COUNTS = {}                            # timer id -> (cue, to, seconds, decimals, suffix)


def timer(id, x, y, label, cue, w=520, tout=None):
    """A timer that shows how long the user waits; count() makes it run."""
    BOX[id] = (x, y, w, 220)
    def html():
        c, to, d, dec, suf = COUNTS.get(id, ("1", 0, 1, 2, " s"))
        return (f'<div class="timer" style="left:{x}px;top:{y}px;width:{w}px;height:220px"{timing(cue, tout, "pop", 0.55, ease=POP)}>'
                f'<div class="lb">{esc(label)}</div><div class="n" data-count="0,{to},{c},{d},{dec},{suf}">{0:.{dec}f}{suf}</div></div>')
    e(html)
    sfx("pop", cue)


def count(id, cue, to, d, dec=2, suffix=" s"):
    """Run timer `id` from 0 to `to` between `cue` and `cue` + d seconds of film. Use at() to measure d
    from the cues: d = at("2.2+1.6") - at("2.0+0.3") runs it until the answer is back."""
    COUNTS[id] = (cue, to, round(d, 2), dec, suffix)


def code(id, x, y, w, path, lines, cue, lit=(), tout=None, first=1):
    """A code file under its part: the path, numbered lines. lit: (line index, cue) pairs; each line is
    lit, with a bar in the accent, when its cue comes. Show five to eight lines: the ones that matter."""
    h = 62 + 56 * len(lines) + 24
    BOX[id] = (x, y, w, h)
    lights = dict(lit)
    rows = []
    for i, ln in enumerate(lines):
        top = 74 + 56 * i
        BOX[f"{id}.l{i}"] = (x, y + top, w, 56)
        glow = (f'<div class="lit"{timing(lights[i], None, "wipe", 0.4, ease="cubic-bezier(.4,0,.3,1)")}></div>'
                f'<div class="bar"{timing(lights[i], None, "fade", 0.15)}></div>') if i in lights else ""
        rows.append(f'<div class="cl" style="top:{top}px">{glow}<div class="no">{first + i}</div><div class="tx">{esc(ln)}</div></div>')
    e(f'<div class="code" data-raw style="left:{x}px;top:{y}px;width:{w}px;height:{h}px"{timing(cue, tout, "pop", 0.55, ease=POP)}>'
      f'<div class="pt">{esc(path)}</div>{"".join(rows)}</div>')
    sfx("pop", cue)
    for i, c in lit:
        sfx("tick", c)


def veil(id, cue, tout=None):
    """Dim a part: the request did not need it."""
    x, y, w, h = BOX[id]
    e(f'<div class="veil deco" style="left:{x - 2}px;top:{y - 2}px;width:{w + 4}px;height:{h + 4}px;opacity:.62"{timing(cue, tout, "fade", 0.5)}></div>')


def chapter(cue, text, tout, d=0.5):
    """A plain card in the desk colour with one line: the next part of the story. Fixed on screen."""
    e(f'<div class="card"{timing(cue, tout, "fade", d)}>{logo()}<div class="line"{timing(plus(str(cue), 0.15), None, "rise", 0.6, ease=GLIDE)}>{esc(text)}</div></div>')


def endcard(cue, name, line=None):
    """The last card: the name, and where to find it (a repository, a command). Fixed on screen."""
    sub = f'<div class="sub"{timing(plus(str(cue), 0.7), None, "fade", 0.5)}>{esc(line)}</div>' if line else ""
    e(f'<div class="card"{timing(cue, None, "fade", 0.6)}>{logo()}<div class="name"{timing(plus(str(cue), 0.3), None, "rise", 0.7, ease=GLIDE)}>{esc(name)}</div>{sub}</div>')
    sfx("chime", plus(str(cue), 0.3))
