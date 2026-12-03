"""studio: the scene helpers. A product film: a sage desk with a fine grid that the camera moves over,
plain surfaces on it (a window, a prompt box, a list, a page, a terminal), a cursor that does the work,
a camera that pushes in on each action and cuts back out, and a line drawing that opens the film and
grows into the first window. Each helper also records its sound (a click, typing, a panel, a push)
at its own cue; sound.py reads them from the page.

Place surfaces in world coordinates between desk() and cam.close(); chapter cards and the end card are
fixed on screen and go after cam.close()."""
import json
from stage import *
import stage

GLIDE = "cubic-bezier(.5,0,.1,1)"     # a soft start and a long settle: the house ease
POP = spring(0.3)                      # a panel lands with a small overshoot, once
BOX = {}                               # id -> (x, y, w, h) of each surface, for frame()
SPOT = {}                              # id -> (x, y) of the thing to press on a surface
PRESS = {}                             # id -> the presses of its button, written when the page is written

def _circle(cx, cy, r):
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
    "eye": "M4 20 C10 10 30 10 36 20 C30 30 10 30 4 20 Z " + _circle(20, 20, 5),
    "ear": "M13 14 C13 9.6 16.6 6 21 6 C25.4 6 29 9.6 29 14 C29 21 22 22 22 29 C22 31.8 19.8 34 17 34 C14.2 34 12 32 12 30",
    "spark": "M20 4 V14 M20 26 V36 M4 20 H14 M26 20 H36",
    "term": "M5 8 H35 V32 H5 Z M11 16 L16 20 L11 24 M19 25 H27",
    "user": _circle(20, 13, 7) + " M7 35 C9 26 31 26 33 35",
    "list": "M14 10 H34 M14 20 H34 M14 30 H34 M6 10 H8 M6 20 H8 M6 30 H8",
    "search": _circle(17, 17, 12) + " M26 26 L35 35",
}


def icon(name, size=44, color="var(--ink)", width=3.5):
    s = size / 40
    return (f'<svg width="{size}" height="{size}" viewBox="0 0 40 40"><path d="{ICONS[name]}" style="fill:none;stroke:{color};'
            f'stroke-width:{width / s:.2f};stroke-linecap:round;stroke-linejoin:round"/></svg>')


def sfx(name, cue, d=None):
    """A sound at a cue, for sound.py: click, type (for d seconds), tick, pop, push (for d seconds), chime."""
    e(f'<div class="sfx deco abs" data-sfx="{name}"{timing(cue, None, "still", d)}></div>')


def _grid(w, h, step=80):
    return "".join([f'<div style="left:{x}px;top:0;width:2px;height:{h}px"></div>' for x in range(0, w, step)] +
                   [f'<div style="left:0;top:{y}px;width:{w}px;height:2px"></div>' for y in range(0, h, step)])


def desk(first=None, w=4000, h=2400, pad=90, safe=(0, 0, 0, 150)):
    """Open the desk: a fine grid that moves with the camera, so every push reads as a move. Shots keep
    the bottom 150 px clear, where players draw captions."""
    cam = Camera(w, h, first, pad, safe=safe)
    cam.open()
    e(f'<div class="grid deco abs" style="left:0;top:0;width:{w}px;height:{h}px">{_grid(w, h)}</div>')
    return cam


def push(cam, cue, box, d=1.1, pad=None):
    """Move the camera to frame `box` on the house ease, with a soft sound under it."""
    cam.move(cue, box, d=d, pad=pad, ease=GLIDE)
    sfx("push", cue, d)


def cut(cam, cue, box, pad=None):
    """A hard cut to `box`: the next frame is the new shot."""
    cam.move(cue, box, d=0.02, pad=pad, ease="steps(1,end)")


def frame(*ids, pad=0):
    """The box around the given surfaces (and margin `pad`), for push() and cut()."""
    b = union(*(BOX[i] for i in ids))
    return (b[0] - pad, b[1] - pad, b[2] + 2 * pad, b[3] + 2 * pad)


def opening(x, y, name, cue, into, d=0.9, tout=None):
    """The film opens: the line drawing `name` draws itself at (x, y) (its centre), a paper panel pops
    in behind it, and the panel grows into the box `into` (x, y, w, h), where the first window lands at
    the cue this returns."""
    ix, iy, iw, ih = into
    s0 = 330 / iw                                                  # the panel starts 330 px wide, under the drawing
    pop, grow = plus(str(cue), round(d * 0.7, 2)), plus(str(cue), round(d + 0.6, 2))
    lands = plus(grow, 0.8)
    tx, ty = x - (ix + iw / 2), y - (iy + ih / 2)                  # the panel's centre starts under the drawing
    keyframes(f"panelpop{len(stage.HEAD)}", f"from{{transform:translate({tx:.0f}px,{ty:.0f}px) scale(0)}}"
              f"to{{transform:translate({tx:.0f}px,{ty:.0f}px) scale({s0:.4f})}}")
    pk = f"panelpop{len(stage.HEAD) - 1}"
    keyframes(f"panelgrow{len(stage.HEAD)}", f"from{{transform:translate({tx:.0f}px,{ty:.0f}px) scale({s0:.4f});border-radius:{60 / s0:.0f}px}}"
              f"to{{transform:translate(0px,0px) scale(1);border-radius:22px}}")
    gk = f"panelgrow{len(stage.HEAD) - 1}"
    e(f'<div class="paperpanel deco" style="left:{ix}px;top:{iy}px;width:{iw}px;height:{ih}px;transform:scale(0);'
      f'border-radius:{60 / s0:.0f}px" data-in="{pop}" data-a="{pk}" data-d="0.6" data-ease="{POP}" '
      f'data-moves=\'[["{grow}", "{gk}", 0.8, "{GLIDE}"]]\' data-out="{plus(lands, 0.6)}"></div>')
    size = 150
    e(f'<svg class="draw deco" style="left:{x - size / 2:.0f}px;top:{y - size / 2:.0f}px" width="{size}" height="{size}" viewBox="0 0 40 40">'
      f'<path d="{ICONS[name]}" pathLength="1" style="stroke:var(--ink);stroke-width:1.7;stroke-dasharray:1"'
      f'{timing(cue, plus(grow, 0.45), "draw", d, ease="cubic-bezier(.6,0,.3,1)")}/></svg>')
    sfx("pop", pop)
    sfx("push", grow, 0.8)
    return lands


def window(id, x, y, w, h, cue, title=None, body="", tout=None, a="fade", d=0.35):
    """A plain window with a title bar; `body` is markup placed in its content area (0, 0 at the top
    left under the bar). With opening(), give the cue opening() returns and the default fade."""
    BOX[id] = (x, y, w, h)
    bar = f'<div class="bar"><div class="ttl">{esc(title)}</div></div>' if title else ""
    top = "" if title else ' style="top:0"'
    e(f'<div class="win" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px"{timing(cue, tout, a, d)}>{bar}<div class="in"{top}>{body}</div></div>')
    if a != "fade":
        sfx("pop", cue)


def panel(id, x, y, w, h, cue, cls, inner, tout=None):
    BOX[id] = (x, y, w, h)
    e(f'<div class="{cls}" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px"{timing(cue, tout, "pop", 0.55, ease=POP)}>{inner}</div>')
    sfx("pop", cue)


def prompt(id, x, y, text, cue, button="Run", placeholder="Ask for anything", tout=None, typed=None, w=None, h=200):
    """A prompt box, as wide as its text needs (or `w`), so a push in on it fills the frame. It lands
    at `cue`; the text types in from `typed` (default: 0.8 s later). The button's centre is SPOT[id],
    for the cursor; Cursor.click(cue, id) presses it. Returns the cue at which the typing ends."""
    w = w or max(640, round(17.5 * len(text) + 140))
    BOX[id] = (x, y, w, h)
    t0 = typed or plus(str(cue), 0.8)
    n = max(1, len(text)); dur = round(min(3.2, 0.045 * n), 2)
    PRESS.setdefault(id, [])
    bw = 30 * 2 + 0.6 * 28 * len(button)                          # the button's width, near enough
    SPOT[id] = (x + w - 22 - bw / 2, y + h - 20 - 30)
    def html():
        mv = f" data-moves='{json.dumps(PRESS[id])}'" if PRESS[id] else ""
        return (f'<div class="prompt" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px"{timing(cue, tout, "pop", 0.55, ease=POP)}>'
                f'<div class="ph"{timing(cue, t0, "fade", 0.2)}>{esc(placeholder)}</div>'
                f'<div class="txt" data-raw{timing(t0, None, "type", dur, ease=f"steps({n},end)")}>{esc(text)}</div>'
                f'<div class="btn" style="transform-origin:center"{timing(cue, None, "still")}{mv}>{esc(button)}</div></div>')
    e(html)
    sfx("pop", cue)
    sfx("type", t0, dur)
    return plus(t0, dur)


def press(id, cue):
    """Press the button of surface `id` (prompt()) at `cue`."""
    PRESS[id].append([cue, "press", 0.24])


def answer(x, y, w, lines, cue, step=0.35, tout=None, lh=46, dim=False):
    """Lines that come in one after another, as an answer does. Returns the cue of the last line."""
    t = str(cue)
    for i, line in enumerate(lines):
        t = str(cue) if i == 0 else plus(t, step)
        e(f'<div class="ans{" dim" if dim else ""}" data-raw style="left:{x}px;top:{y + lh * i}px;max-width:{w}px"'
          f'{timing(t, tout, "wipe", 0.4, ease="linear")}>{esc(line)}</div>')
    return t


def checklist(id, x, y, w, items, cue, step=0.6, title=None, tout=None, lh=64):
    """A list whose items come in and tick one after another. items: (text, cue or None); an item with
    no cue follows the one before by `step` seconds; it ticks 0.45 s after it comes in."""
    top = 84 if title else 34
    h = top + lh * len(items) + 20
    BOX[id] = (x, y, w, h)
    body, t = [f'<div class="hd">{esc(title)}</div>'] if title else [], plus(str(cue), 0.4)
    ticks = []
    for i, (text, c) in enumerate(items):
        t = c or (t if i == 0 else plus(t, step))
        tick = plus(t, 0.45)
        body.append(f'<div class="it" style="top:{top + lh * i}px"{timing(t, None, "rise", 0.4, ease=GLIDE)}>'
                    f'<div class="ring"></div><div class="done"{timing(tick, None, "pop", 0.35, ease=POP)}>{icon("check", 24, "var(--on-accent)", 4)}</div>'
                    f'<div class="txt" data-raw>{esc(text)}</div></div>')
        ticks.append(tick)
    e(f'<div class="list" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px"{timing(cue, tout, "pop", 0.55, ease=POP)}>{"".join(body)}</div>')
    sfx("pop", cue)
    for tk in ticks:
        sfx("tick", tk)
    return ticks[-1]


def doc(id, x, y, w, h, title, paras, cue, tout=None, step=0.25):
    """A page: a title and short paragraphs that come in one after another."""
    body = [f'<div class="h">{esc(title)}</div>']
    top = 120
    for i, p in enumerate(paras):
        body.append(f'<div class="p" data-raw style="top:{top}px"{timing(plus(str(cue), 0.4 + step * i), None, "fade", 0.4)}>{esc(p)}</div>')
        top += 44 * (1 + len(p) // max(1, int((w - 88) / 15))) + 22
    panel(id, x, y, w, h, cue, "doc", "".join(body), tout)


def terminal(id, x, y, w, lines, cue, title="terminal", step=0.45, lh=50, tout=None, prompt_sign="$"):
    """A light terminal. lines: (kind, text, cue or None); kind "$" types out after the prompt sign,
    "ok" ticks, "" is plain output. Lines without a cue follow the one before by `step` seconds."""
    h = 70 + lh * len(lines) + 24
    body, t = [f'<div class="ttl">{esc(title)}</div>'], plus(str(cue), 0.5)
    for i, (kind, text, c) in enumerate(lines):
        t = c or (t if i == 0 else plus(t, step))
        top = 76 + lh * i
        if kind == "$":
            n = max(1, len(text)); dur = round(0.035 * n, 2)
            body.append(f'<div class="ln" style="top:{top}px"{timing(t, None, "fade", 0.08)}><span class="p">{esc(prompt_sign)} </span></div>'
                        f'<div class="ln" style="top:{top}px;left:{30 + 38}px"{timing(t, None, "type", dur, ease=f"steps({n},end)")}>{esc(text)}</div>')
            sfx("type", t, dur)
            t = plus(t, dur)
        elif kind == "ok":
            body.append(f'<div class="tick" style="left:30px;top:{top - 3}px"{timing(t, None, "fade", 0.08)}></div>'
                        f'<div class="ln" style="top:{top}px;left:70px"{timing(t, None, "wipe", 0.35, ease="linear")}>{esc(text)}</div>')
            sfx("tick", t)
        else:
            body.append(f'<div class="ln dim" style="top:{top}px"{timing(t, None, "wipe", 0.35, ease="linear")}>{esc(text)}</div>')
    BOX[id] = (x, y, w, h)
    e(f'<div class="term" data-raw style="left:{x}px;top:{y}px;width:{w}px;height:{h}px"{timing(cue, tout, "pop", 0.55, ease=POP)}>{"".join(body)}</div>')
    sfx("pop", cue)
    return h


def shot(id, x, y, w, h, src, cue, tout=None):
    """A picture of a screen, on a surface with rounded corners."""
    panel(id, x, y, w, h, cue, "shot", "", tout)
    stage.H[-2] = stage.H[-2].replace('class="shot" style="', f'class="shot" style="background-image:url({src});')


def chip(x, y, text, cue, hot=False, tout=None, size=None):
    """A small tag. `size` (px) sets a larger font for a tag in a wide shot, where the camera makes
    everything smaller."""
    fs = f";font-size:{size}px;padding:{size // 2}px {size:.0f}px" if size else ""
    e(f'<div class="chip{" hot" if hot else ""}" style="left:{x}px;top:{y}px{fs}"{timing(cue, tout, "pop", 0.45, ease=POP)}>{esc(text)}</div>')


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


def dim(cue, tout=None, box=(0, 0, 4000, 2400)):
    """Everything drawn before this goes dim; what comes after stays bright. In world coordinates."""
    x, y, w, h = box
    e(f'<div class="dimmer deco" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px"{timing(cue, tout, "fade", 0.35)}></div>')


def chapter(cue, text, tout, d=0.5):
    """A plain card in the desk colour with one line: the next part of the story. Fixed on screen."""
    e(f'<div class="card"{timing(cue, tout, "fade", d)}><div class="line"{timing(plus(str(cue), 0.15), None, "rise", 0.6, ease=GLIDE)}>{esc(text)}</div></div>')


def endcard(cue, name, line=None, ic=None):
    """The last card: the name, and where to try it. Fixed on screen."""
    mark = (f'<svg class="draw" style="left:930px;top:290px" width="60" height="60" viewBox="0 0 40 40"><path d="{ICONS[ic]}" pathLength="1" '
            f'style="stroke:var(--accent);stroke-width:3;stroke-dasharray:1"{timing(plus(str(cue), 0.2), None, "draw", 0.8, ease=GLIDE)}/></svg>') if ic else ""
    sub = f'<div class="sub"{timing(plus(str(cue), 0.7), None, "fade", 0.5)}>{esc(line)}</div>' if line else ""
    e(f'<div class="card"{timing(cue, None, "fade", 0.6)}>{mark}<div class="name"{timing(plus(str(cue), 0.3), None, "rise", 0.7, ease=GLIDE)}>{esc(name)}</div>{sub}</div>')
    sfx("chime", plus(str(cue), 0.3))


keyframes("press", "0%{transform:scale(1)}40%{transform:scale(.86)}100%{transform:scale(1)}")
