"""paper: the scene helpers. The reader's own documents on a desk: printed sheets land on it, a
highlighter sweeps the line the voice reads, a pen circles the figure that matters, strikes what no
longer counts and writes a short note in the margin, and the camera reads over the reader's shoulder:
it pushes in on each mark and cuts back out to the whole sheet. Each helper records its sound (a sheet
landing, the highlighter, the pen) at its own cue; sound.py reads them from the page.

Place sheets in world coordinates between desk() and cam.close(); chapter cards and the end card are
fixed on screen and go after cam.close().

A sheet's parts get ids for push(), mark() and the pen: "<id>.t0" (title lines), "<id>.x0" (text
lines), "<id>.r0" (table rows), "<id>.total", "<id>.b0" (bars), and "<id>" for the whole sheet."""
import math
from stage import *
import stage

MARKS = {}                             # id of a line or row -> (cue, seconds) of its highlight
PAD = 90                               # the sheet's margin


def desk(first=None, w=7000, h=1900, pad=80, safe=(0, 0, 0, 150)):
    """Open the desk: a plain surface the sheets lie on. Shots keep the bottom 150 px clear, where
    players draw captions. Leave about 1300 px of desk between sheets, so a shot of one never shows the
    cut-off edge of the next."""
    cam = Camera(w, h, first, pad, safe=safe)
    cam.open()
    return cam


def _est(text, px, k=0.5):
    """The width of a line of text, near enough to frame it and to draw a pen mark around it."""
    return len(str(text)) * px * k


def _hl(id):
    if id not in MARKS:
        return ""
    cue, d = MARKS[id]
    return f'<div class="hl deco"{timing(cue, None, "wipe", d, ease="cubic-bezier(.35,0,.45,1)")}></div>'


def sheet(id, x, y, w, h, cue, kicker=None, title=(), text=(), head=None, rows=(), total=None, bars=(), foot=None, a="land"):
    """A printed sheet that lands on the desk at `cue`. Everything on it is printed: it is there when the
    sheet lands, and marks, the pen and bars do the work on it.
    title, text: lines (a heading of one to three lines, then plain text); head: (label, label) over the
    table; rows: (label, figure); total: (label, figure) under a heavy rule; bars: (label, value, figure,
    cue), drawn from the values when their cue comes (give a chart a sheet of its own: bars under a
    table show below it in a close-up of the table); foot: one line at the bottom, such as the source."""
    BOX[id] = (x, y, w, h)
    parts, top = [], 84
    if kicker:
        BOX[f"{id}.kick"] = (x + PAD, y + 84, _est(kicker, 36, 0.52), 48)
        parts.append(lambda: f'<div class="kick">{esc(kicker)}</div>')
        top = 140
    for i, line in enumerate([title] if isinstance(title, str) else title):
        k = f"{id}.t{i}"; t = top
        BOX[k] = (x + PAD, y + t, _est(line, 76), 85)
        parts.append(lambda k=k, t=t, line=line: f'<h2 class="ln ttl" style="top:{t}px">{_hl(k)}<div class="t">{esc(line)}</div></h2>')
        top += 85
    top += 24 if title else 0
    for i, line in enumerate([text] if isinstance(text, str) else text):
        k = f"{id}.x{i}"; t = top
        BOX[k] = (x + PAD, y + t, _est(line, 40, 0.46), 56)
        parts.append(lambda k=k, t=t, line=line: f'<div class="ln txt" style="top:{t}px">{_hl(k)}<div class="t">{esc(line)}</div></div>')
        top += 56
    top += 40 if text else 16
    def row(k, cls, t, label, fig):
        BOX[k] = (x + PAD, y + t, w - 2 * PAD, 84)
        BOX[k + ".v"] = (x + w - PAD - _est(fig, 40, 0.55), y + t + 18, _est(fig, 40, 0.55), 52)
        BOX[k + ".k"] = (x + PAD, y + t + 18, _est(label, 40, 0.52), 52)
        parts.append(lambda: f'<div class="row{cls}" data-raw style="top:{t}px">{_hl(k)}<div class="k">{esc(label)}</div><div class="v">{esc(fig)}</div></div>')
    if head:
        row(f"{id}.head", " head", top, *head); top += 84
    for i, (label, fig) in enumerate(rows):
        row(f"{id}.r{i}", "", top, label, fig); top += 84
    if total:
        top += 12
        row(f"{id}.total", " total", top, *total); top += 96
    if bars:
        top += 10
        big = max(v for _, v, _, _ in bars)
        room = w - 2 * PAD - 260
        for i, (label, v, fig, c) in enumerate(bars):
            bw = max(14, round(room * v / big))
            k = f"{id}.b{i}"; t = top
            BOX[k] = (x + PAD, y + t, w - 2 * PAD, 140)
            parts.append(lambda t=t, label=label, c=c: f'<div class="bk" data-raw style="top:{t}px"{timing(c, None, "fade", 0.3)}>{esc(label)}</div>')
            parts.append(lambda t=t, bw=bw, c=c: f'<div class="bar" style="top:{t + 58}px;width:{bw}px"{timing(c, None, "grow", 0.9, ease=GLIDE)}></div>')
            parts.append(lambda t=t, bw=bw, c=c, fig=fig: f'<div class="bv" data-raw style="top:{t + 66}px;left:{PAD + bw + 28}px"{timing(plus(str(c), 0.7), None, "fade", 0.3)}>{esc(fig)}</div>')
            top += 160
    if foot:
        parts.append(lambda: f'<div class="fn" style="top:{h - 90}px">{esc(foot)}</div>')
    e(lambda: f'<div class="sheet" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px"{timing(cue, None, a, 0.8, ease=GLIDE)}>'
              + "".join(p() for p in parts) + "</div>")
    sfx("page", cue)


def mark(id, cue, d=0.55):
    """The highlighter sweeps over a line or a row of a sheet, left to right, at `cue`."""
    assert id in BOX, f"no line or row {id!r} to mark"
    MARKS[id] = (cue, d)
    sfx("mark", cue, d)


def _pen(box, path, cue, d):
    x, y, w, h = box
    e(f'<svg class="draw deco" style="left:{x:.0f}px;top:{y:.0f}px" width="{w:.0f}" height="{h:.0f}" viewBox="0 0 {w:.0f} {h:.0f}">'
      f'<path class="pen" d="{path}" pathLength="1"{timing(cue, None, "ink", d, ease="cubic-bezier(.45,0,.35,1)")}/></svg>')
    sfx("pen", cue, d)


def _smooth(pts):
    """A path through the points, as cubic curves (Catmull-Rom): the renderer measures M, L, H, V, C and Z."""
    out = [f"M{pts[0][0]:.1f} {pts[0][1]:.1f}"]
    for i in range(len(pts) - 1):
        p0, p1, p2 = pts[max(0, i - 1)], pts[i], pts[i + 1]
        p3 = pts[min(len(pts) - 1, i + 2)]
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        out.append(f"C{c1[0]:.1f} {c1[1]:.1f} {c2[0]:.1f} {c2[1]:.1f} {p2[0]:.1f} {p2[1]:.1f}")
    return " ".join(out)


def circle(id, cue, d=0.75, pad=26):
    """The pen rings a figure, the way a reader does: one loose loop that ends past where it started.
    `id` is a row's figure ("<sheet>.r1.v", "<sheet>.total.v"), a row, or a line."""
    bx, by, bw, bh = BOX[id]
    rx, ry = bw / 2 + pad, bh / 2 + pad * 0.7
    m = 12
    W, H = 2 * rx + 2 * m, 2 * ry + 2 * m
    cx, cy = W / 2, H / 2
    pts = []
    for i in range(29):
        a = -2.3 + i / 28 * 2 * math.pi * 1.1
        r = 1 + 0.035 * math.sin(3 * a + 0.7) - 0.03 * i / 28
        pts.append((cx + rx * r * math.cos(a), cy + ry * r * math.sin(a)))
    _pen((bx + bw / 2 - cx, by + bh / 2 - cy, W, H), _smooth(pts), cue, d)


def strike(id, cue, d=0.45):
    """The pen strikes through a row's label or a line: it no longer counts."""
    bx, by, bw, bh = BOX[id + ".k"] if id + ".k" in BOX else BOX[id]
    W, H = bw + 40, 40
    _pen((bx - 20, by + bh / 2 - 20, W, H), f"M6 26 C{W * 0.3:.0f} 22 {W * 0.7:.0f} 18 {W - 6:.0f} 14", cue, d)


def underline(id, cue, d=0.5):
    """The pen underlines a line of a sheet."""
    bx, by, bw, bh = BOX[id]
    W, H = bw + 20, 30
    _pen((bx - 10, by + bh - 6, W, H), f"M4 12 C{W * 0.35:.0f} 20 {W * 0.65:.0f} 6 {W - 4:.0f} 14", cue, d)


def note(x, y, text, cue, to=None):
    """A short note in the margin, written in the pen's colour at `cue`; `to` (an id) draws a line from
    the note to it first. Keep it to a few words: the voice says the rest."""
    if to:
        bx, by, bw, bh = BOX[to]
        x0, y0 = x - 16, y + 30
        x1, y1 = bx + bw + 24, by + bh / 2
        lx, ly = min(x0, x1) - 10, min(y0, y1) - 10
        W, H = abs(x1 - x0) + 20, abs(y1 - y0) + 20
        a, b = (x0 - lx, y0 - ly), (x1 - lx, y1 - ly)
        _pen((lx, ly, W, H), f"M{a[0]:.0f} {a[1]:.0f} C{a[0] - 40:.0f} {a[1]:.0f} {b[0] + 40:.0f} {b[1]:.0f} {b[0]:.0f} {b[1]:.0f}", cue, 0.4)
        cue = plus(str(cue), 0.35)
    BOX[f"note@{x},{y}"] = (x, y, _est(text, 48, 0.42), 56)
    e(f'<div class="note" style="left:{x}px;top:{y}px"{timing(cue, None, "wipe", round(min(1.2, 0.05 * len(text)), 2), ease="linear")}>{esc(text)}</div>')
    sfx("pen", cue, round(min(1.2, 0.05 * len(text)), 2))


def chapter(cue, text, tout, d=0.5):
    """A plain card in the desk colour with one line: the next part of the story. Fixed on screen."""
    e(f'<div class="card"{timing(cue, tout, "fade", d)}>{logo()}<div class="rule"{timing(plus(str(cue), 0.1), None, "grow", 0.5, ease=GLIDE)}></div>'
      f'<div class="line"{timing(plus(str(cue), 0.2), None, "rise", 0.6, ease=GLIDE)}>{esc(text)}</div></div>')


def endcard(cue, name, line=None):
    """The last card: the name, and where to read more. Fixed on screen."""
    sub = f'<div class="sub"{timing(plus(str(cue), 0.7), None, "fade", 0.5)}>{esc(line)}</div>' if line else ""
    e(f'<div class="card"{timing(cue, None, "fade", 0.6)}>{logo()}<div class="rule"{timing(plus(str(cue), 0.2), None, "grow", 0.5, ease=GLIDE)}></div>'
      f'<div class="name"{timing(plus(str(cue), 0.3), None, "rise", 0.7, ease=GLIDE)}>{esc(name)}</div>{sub}</div>')
    sfx("chime", plus(str(cue), 0.3))


# the pen's line draws itself; it is hidden until then (a round cap would show as a dot)
keyframes("ink", "0%{stroke-dashoffset:1;opacity:0}1%{opacity:1}100%{stroke-dashoffset:0;opacity:1}")
keyframes("land", "from{opacity:0;transform:translateY(90px) rotate(-1.4deg)}to{opacity:1;transform:none}")
