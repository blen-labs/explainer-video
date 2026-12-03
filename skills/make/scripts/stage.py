"""The core of a scene generator, shared by every style. style.py copies it into a project's build/
folder beside the style's look.py, and the project's build/gen.py imports both:

    from stage import *     # start, e, esc, at, plus, spring, Camera, push, cut, Cursor, sfx, icon, logo, finish
    from look import *      # the style's own scene helpers

python3 build/gen.py <out page.html> <all.json> [timing.json]
The third argument prints the cue table: each sentence cue beside the sentence it resolves to. Read
it after every wording change, because a new sentence shifts the indexes after it.

finish() checks every cue (it exists, and nothing leaves before it has arrived), writes the page,
and exits 1 on a bad cue."""
import html, json, re, sys
from pathlib import Path

H, HEAD = [], []
OUT = T = CUES = None   # set by start(); in another module read them as stage.T, not a copy


def start(argv=None):
    global OUT, T, CUES
    argv = argv or sys.argv
    OUT = Path(argv[1])
    T = json.load(open(argv[2]))["video"]["scenes"]
    CUES = json.load(open(argv[3])) if len(argv) > 3 else None


def e(s):
    """Add markup to the page. A callable is resolved when the page is written."""
    H.append(s)


def esc(s):
    """Text copied from source material goes through esc(), so it can never become markup on the page."""
    return html.escape(str(s))


def keyframes(name, body):
    HEAD.append(f"@keyframes {name}{{{body}}}")


def css(rule):
    HEAD.append(rule)


def plus(expr, off):
    """A cue moved by `off` seconds: plus("2.1+0.3", -0.4) -> "2.1-0.10"."""
    m = re.match(r"^(.*?)([+-][\d.]+)?$", expr)
    v = float(m.group(2) or 0) + off
    return f"{m.group(1)}{v:+.2f}" if v else m.group(1)


def at(expr):
    m = re.match(r"^(\d+)(?:\.(\d+)|(e))?([+-][\d.]+)?$", str(expr))
    assert m, f"bad cue {expr!r}"
    assert 1 <= int(m.group(1)) <= len(T), f"no scene for cue {expr}"
    sc = T[int(m.group(1)) - 1]
    if m.group(2) is not None:
        assert int(m.group(2)) < len(sc["cues"]), f"no sentence for cue {expr} (scene {m.group(1)} has {len(sc['cues'])})"
        t = sc["cues"][int(m.group(2))]
    elif m.group(3):
        t = sc["start"] + sc["dur"]
    else:
        t = sc["start"]
    return t + (float(m.group(4)) if m.group(4) else 0)


def timing(tin, tout=None, a="fade", d=None, ease=None, lin=False):
    """The data- attributes that time an element."""
    s = f' data-in="{tin}" data-a="{a}"'
    if d is not None: s += f' data-d="{d}"'
    if ease: s += f' data-ease="{ease}"'
    if lin: s += ' data-lin="1"'
    if tout: s += f' data-out="{tout}"'
    return s


def spring(bounce=0.35, n=32):
    """A spring easing for data-ease, as a CSS linear() curve: it passes its end and settles back.
    bounce 0 is a soft stop; 0.35 overshoots by about 7%; 0.5 by about 16%. The spring settles in the
    element's own data-d, so the duration still sets the pace."""
    import math
    z = max(0.15, 1 - bounce)                                     # damping ratio
    w = math.log(400) / z                                         # settled (0.25%) at t = 1
    wd = w * math.sqrt(max(1e-6, 1 - z * z))
    def x(t):
        return 1 - math.exp(-z * w * t) * (math.cos(wd * t) + z * w / wd * math.sin(wd * t))
    return "linear(" + ", ".join(f"{x(i / n):.4f}".rstrip("0").rstrip(".") or "0" for i in range(n)) + ", 1)"


SPRING = spring()


def union(*boxes):
    """The smallest box (x, y, w, h) that holds all the given boxes."""
    x0 = min(b[0] for b in boxes); y0 = min(b[1] for b in boxes)
    x1 = max(b[0] + b[2] for b in boxes); y1 = max(b[1] + b[3] for b in boxes)
    return (x0, y0, x1 - x0, y1 - y0)


class Camera:
    """A world: a canvas larger than the stage, and a camera that moves over it. Place elements in
    world coordinates between open() and close(), then plan shots with move(): each shot is a box
    (x, y, w, h) that the camera fits into the 1920 x 1080 frame with a margin. Call move() in the
    order the shots play: each move starts from where the one before it ended. The moves are written
    into the page when it is written, so move() can come after close()."""
    n = 0

    def __init__(self, w=3840, h=2160, first=None, pad=140, tin="1", safe=(0, 0, 0, 0)):
        """safe = (left, top, right, bottom): space on screen that shots keep clear, for titles and notes."""
        self.w, self.h, self.pad, self.tin, self.safe = w, h, pad, tin, safe
        self.cur = self.first = self.fit(first or (0, 0, w, h), pad)
        self.at0 = self.cur_n = self._nums(first or (0, 0, w, h), pad)
        self.moves = []
        self.layers = []

    def _nums(self, b, pad=None):
        pad = self.pad if pad is None else pad
        x, y, w, h = b
        l, t, r, bt = self.safe
        W, Hh = 1920 - l - r, 1080 - t - bt
        s = min(W / (w + 2 * pad), Hh / (h + 2 * pad))
        return (l + W / 2 - (x + w / 2) * s, t + Hh / 2 - (y + h / 2) * s, s)

    def fit(self, b, pad=None):
        pad = self.pad if pad is None else pad
        x, y, w, h = b
        l, t, r, bt = self.safe
        W, Hh = 1920 - l - r, 1080 - t - bt
        s = min(W / (w + 2 * pad), Hh / (h + 2 * pad))
        cx, cy = l + W / 2, t + Hh / 2
        return f"translate({cx - (x + w / 2) * s:.1f}px,{cy - (y + h / 2) * s:.1f}px) scale({s:.4f})"

    def move(self, cue, b, d=1.6, pad=None, ease=None):
        """At `cue`, move over `d` seconds to frame box `b`."""
        tf = self.fit(b, pad)
        Camera.n += 1
        name = f"cam{Camera.n}"
        keyframes(name, f"from{{transform:{self.cur}}}to{{transform:{tf}}}")
        self.moves.append([cue, name, d] + ([ease] if ease else []))
        self.cur = tf
        new = self._nums(b, pad)
        for ly in self.layers:
            ly["moves"].append([cue, self._layer_frames(ly, self.cur_n, new), d] + ([ease] if ease else []))
        self.cur_n = new

    def effect(self, cue, keyframes_name, d=1.0, ease=None):
        """Play a keyframes on the whole world at `cue`, in the order of the moves: defocus, refocus."""
        self.moves.append([cue, keyframes_name, d] + ([ease] if ease else []))

    def _layer_frames(self, ly, a, b):
        def tf(n):
            k = ly["k"]
            dx = max(-ly["room"], min(ly["room"], k * (n[0] - self.at0[0])))
            dy = max(-ly["room"], min(ly["room"], k * (n[1] - self.at0[1])))
            return f"translate({dx:.1f}px,{dy:.1f}px) scale({1 + k * (n[2] / self.at0[2] - 1):.4f})"
        Camera.n += 1
        name = f"par{Camera.n}"
        keyframes(name, f"from{{transform:{tf(a)}}}to{{transform:{tf(b)}}}")
        return name

    def layer(self, cls, k=0.15, room=380, inner=""):
        """A layer fixed on screen behind the world that follows the camera by a share k of its moves:
        depth. Call it before open(). `room` is how far (px) the layer may slide; make it that much
        larger than the frame on each side in its CSS."""
        ly = {"k": k, "room": room, "moves": []}
        self.layers.append(ly)
        e(lambda: f'<div class="{cls}" data-in="{self.tin}" data-a="still" data-moves=\'{json.dumps(ly["moves"])}\'>{inner}</div>')

    def open(self):
        e(lambda: f'<div class="world" style="width:{self.w}px;height:{self.h}px;transform:{self.first}" '
                  f'data-in="{self.tin}" data-a="still" data-moves=\'{json.dumps(self.moves)}\'>')

    def close(self):
        e("</div>")


# ---- the craft every style shares: the house ease, a camera that pushes and cuts, a cursor that does
# the work, line icons, and sounds at cues (sound.py reads them from the page) ----
GLIDE = "cubic-bezier(.5,0,.1,1)"     # a soft start and a long settle: the house ease
POP = spring(0.3)                      # a panel lands with a small overshoot, once
BOX = {}                               # id -> (x, y, w, h) of each surface, for frame()
SPOT = {}                              # id -> (x, y) of the thing to press on a surface
PRESS = {}                             # id -> the presses of its button, written when the page is written

def circle_path(cx, cy, r):
    """A circle as four cubic curves: the renderer measures paths of M, L, H, V, C and Z."""
    k = 0.5523 * r
    return (f"M{cx - r} {cy} C{cx - r} {cy - k:.2f} {cx - k:.2f} {cy - r} {cx} {cy - r} C{cx + k:.2f} {cy - r} {cx + r} {cy - k:.2f} {cx + r} {cy} "
            f"C{cx + r} {cy + k:.2f} {cx + k:.2f} {cy + r} {cx} {cy + r} C{cx - k:.2f} {cy + r} {cx - r} {cy + k:.2f} {cx - r} {cy} Z")


ICONS = {
    "doc": "M10 4 H24 L31 11 V36 H10 Z M24 4 V11 H31 M15 19 H26 M15 25 H26 M15 31 H22",
    "mic": "M14 11 C14 7.7 16.7 5 20 5 C23.3 5 26 7.7 26 11 V20 C26 23.3 23.3 26 20 26 C16.7 26 14 23.3 14 20 Z M9 19 C9 25.1 13.9 30 20 30 C26.1 30 31 25.1 31 19 M20 30 V36 M14 36 H26",
    "page": "M5 8 H35 V32 H5 Z M5 14 H35 M10 20 H22 M10 25 H28",
    "film": "M5 9 H35 V31 H5 Z M11 9 V31 M29 9 V31 M5 15 H11 M5 20 H11 M5 25 H11 M29 15 H35 M29 20 H35 M29 25 H35",
    "play": "M10 6 L32 20 L10 34 Z",
    "check": "M8 21 L16 29 L32 11",
    "wave": "M5 20 H9 M12 13 V27 M17 8 V32 M22 14 V26 M27 10 V30 M32 17 V23",
    "eye": "M4 20 C10 10 30 10 36 20 C30 30 10 30 4 20 Z " + circle_path(20, 20, 5),
    "ear": "M13 14 C13 9.6 16.6 6 21 6 C25.4 6 29 9.6 29 14 C29 21 22 22 22 29 C22 31.8 19.8 34 17 34 C14.2 34 12 32 12 30",
    "spark": "M20 4 V14 M20 26 V36 M4 20 H14 M26 20 H36",
    "term": "M5 8 H35 V32 H5 Z M11 16 L16 20 L11 24 M19 25 H27",
    "user": circle_path(20, 13, 7) + " M7 35 C9 26 31 26 33 35",
    "list": "M14 10 H34 M14 20 H34 M14 30 H34 M6 10 H8 M6 20 H8 M6 30 H8",
    "search": circle_path(17, 17, 12) + " M26 26 L35 35",
}


def icon(name, size=44, color="var(--ink)", width=3.5):
    s = size / 40
    return (f'<svg width="{size}" height="{size}" viewBox="0 0 40 40"><path d="{ICONS[name]}" style="fill:none;stroke:{color};'
            f'stroke-width:{width / s:.2f};stroke-linecap:round;stroke-linejoin:round"/></svg>')


def sfx(name, cue, d=None):
    """A sound at a cue, for sound.py: click, type (for d seconds), tick, pop, push (for d seconds), chime."""
    e(f'<div class="sfx deco abs" data-sfx="{name}"{timing(cue, None, "still", d)}></div>')


def push(cam, cue, box, d=1.1, pad=None):
    """Move the camera to frame `box` on the house ease, with a soft sound under it."""
    cam.move(cue, box, d=d, pad=pad, ease=GLIDE)
    sfx("push", cue, d)


def cut(cam, cue, box, pad=None):
    """A hard cut to `box`: the next frame is the new shot. Put a cut under a chapter card, or between
    shots that share nothing, so the jump reads as an edit."""
    cam.move(cue, box, d=0.02, pad=pad, ease="steps(1,end)")


def frame(*ids, pad=0):
    """The box around the given surfaces (and margin `pad`), for push() and cut()."""
    b = union(*(BOX[i] for i in ids))
    return (b[0] - pad, b[1] - pad, b[2] + 2 * pad, b[3] + 2 * pad)


def press(id, cue):
    """Press the button of surface `id` (prompt()) at `cue`."""
    PRESS[id].append([cue, "press", 0.24])


class Cursor:
    """The cursor, in world coordinates (the camera scales it with everything else). to() glides it to a
    point; click() presses it there, with a click sound. Call them in the order they play."""
    n = 0

    def __init__(self, x, y, cue, tout=None):
        self.x, self.y, self.moves, self.clicks = x, y, [], []
        self.tf = f"translate({x}px,{y}px)"
        e(lambda: (f'<div class="cursor deco" style="transform:{self.tf}"{timing(cue, tout, "fade", 0.3)} '
                   f'data-moves=\'{json.dumps(self.moves)}\'><svg width="44" height="60" viewBox="0 0 22 30"'
                   + (f" data-in=\"{cue}\" data-a=\"still\" data-moves='{json.dumps(self.clicks)}'" if self.clicks else "") + '>'
                   '<path d="M2 2 L2 24 L7.5 18.5 L11.5 27.5 L15 26 L11 17 L19 17 Z" style="fill:#17211c;stroke:#ffffff;stroke-width:1.6;stroke-linejoin:round"/></svg></div>'))

    def to(self, cue, x, y, d=0.8):
        Cursor.n += 1
        name = f"cur{Cursor.n}"
        keyframes(name, f"from{{transform:translate({self.x}px,{self.y}px)}}to{{transform:translate({x}px,{y}px)}}")
        self.moves.append([cue, name, d, GLIDE])
        self.x, self.y = x, y

    def click(self, cue, target=None):
        """Press at `cue`; with `target` (a surface id from prompt()), its button goes down too."""
        self.clicks.append([cue, "press", 0.24])
        if target:
            press(target, cue)
        sfx("click", cue)


keyframes("press", "0%{transform:scale(1)}40%{transform:scale(.86)}100%{transform:scale(1)}")


def cover(tin, tout=None, top=0, height=1080, left=0, width=1920, bg="var(--paper)"):
    """A panel in the page colour over everything drawn before it."""
    e(f'<div class="abs" style="left:{left}px;top:{top}px;width:{width}px;height:{height}px;background:{bg}"'
      f'{timing(tin, tout, "fade", 0.6)}></div>')


def progress(color="var(--accent)", track="var(--rule)", h=10, gap=6):
    """One segment for each scene along the bottom edge; a segment fills when its scene starts."""
    n = len(T)
    w = (1920 - gap * (n - 1)) / n
    for i in range(n):
        x = i * (w + gap)
        e(f'<div class="abs" style="left:{x:.1f}px;top:{1080 - h}px;width:{w:.1f}px;height:{h}px;background:{track}"></div>')
        e(f'<div class="abs" style="left:{x:.1f}px;top:{1080 - h}px;width:{w:.1f}px;height:{h}px;background:{color};transform-origin:left"'
          f'{timing(i + 1, None, "grow", 0.6)}></div>')


def logo(x=1668, y=84, w=124):
    """The logo that theme.py copied into the scenes folder, as an <img> for a card ("" if there is none).
    The chapter cards and the end card carry it: a logo fixed over the desk would sit on the parts that
    a wide shot puts in the top right corner."""
    for f in sorted(OUT.parent.glob("logo.*")):
        return f'<img class="abs" src="{f.name}" alt="" style="left:{x}px;top:{y}px;width:{w}px;height:auto">'
    return ""


def finish(title="Explainer"):
    try:
        _finish(title)
    except AssertionError as err:
        print("BAD CUE:", err)
        sys.exit(1)


def _finish(title):
    page = "\n".join(x() if callable(x) else x for x in H)
    head = ('<!doctype html>\n<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=1920">\n'
            f'<title>{esc(title)}</title>\n<link rel="stylesheet" href="base.css">\n<link rel="stylesheet" href="style.css">\n'
            '<link rel="stylesheet" href="theme.css">\n' + (f"<style>\n{chr(10).join(HEAD)}\n</style>\n" if HEAD else "") +
            '</head><body data-scene="video">\n<section>\n')
    html_out = head + page + '\n</section>\n<script src="cue.js"></script>\n</body></html>\n'

    bad = 0
    for m in re.finditer(r'<[^>]*data-in="([^"]+)"[^>]*>', html_out):
        tag = m.group(0)
        tin = at(m.group(1))
        d = float((re.search(r'data-d="([\d.]+)"', tag) or [0, 0.7])[1])
        o = re.search(r'data-out="([^"]+)"', tag)
        if o and at(o.group(1)) - 0.5 < tin + d - 1e-6:
            bad += 1; print("LEAVES BEFORE IT HAS ARRIVED:", m.group(1), o.group(1), tag[:100])
        mv = re.search(r"data-moves='([^']+)'", tag)
        last = tin
        for cue, _name, dur, *_ in (json.loads(mv.group(1)) if mv else []):
            t0 = at(cue)
            if t0 < last - 1e-6:
                bad += 1; print("A MOVE STARTS BEFORE THE ONE BEFORE IT HAS ENDED:", cue, tag[:80])
            if o and t0 > at(o.group(1)) - 0.5 + 1e-6:
                bad += 1; print("A MOVE STARTS AFTER THE ELEMENT HAS LEFT:", cue, o.group(1), tag[:80])
            last = t0 + dur
    for m in re.finditer(r'data-count="[^"]*?,[^"]*?,([^",]+)', html_out):
        at(m.group(1))
    print("elements", html_out.count("data-in="), "bad", bad)
    OUT.write_text(html_out)

    if CUES:
        found = re.finditer(r'(?:data-(?:in|out)="|\["|data-count="[^,"]*,[^,"]*,)(\d+\.\d+)(?![\d.])', html_out)
        refs = sorted({m.group(1) for m in found},
                      key=lambda r: tuple(map(int, r.split("."))))
        for r in refs:
            n, k = map(int, r.split("."))
            cues = CUES.get(f"s{n:02d}", {}).get("cues", [])
            if k < len(cues):
                print(f"{r:>6} => {cues[k]['text'][:60]}")
    sys.exit(1 if bad else 0)
