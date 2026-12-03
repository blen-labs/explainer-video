"""The core of a scene generator, shared by every style. style.py copies it into a project's build/
folder beside the style's look.py, and the project's build/gen.py imports both:

    from stage import *     # start, e, esc, at, plus, spring, Camera, cover, progress, logo, finish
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
    """The logo that theme.py copied into the scenes folder, if there is one."""
    for f in sorted(OUT.parent.glob("logo.*")):
        e(f'<img class="abs" src="{f.name}" alt="" style="left:{x}px;top:{y}px;width:{w}px;height:auto">')
        return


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
