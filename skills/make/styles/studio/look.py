"""studio: the scene helpers. A product video: a sage desk with a fine grid that the camera moves over,
plain surfaces on it (a window, a prompt box, a list, a terminal, a picture), a cursor that does the work,
a camera that pushes in on each action and cuts back out, and a line drawing that opens the film and
grows into the first window. Each helper also records its sound (a click, typing, a panel, a push)
at its own cue; sound.py reads them from the page.

Place surfaces in world coordinates between desk() and cam.close(); chapter cards and the end card are
fixed on screen and go after cam.close()."""
import json
from stage import *
import stage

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


def chapter(cue, text, tout, d=0.5):
    """A plain card in the desk colour with one line: the next part of the story. Fixed on screen."""
    e(f'<div class="card"{timing(cue, tout, "fade", d)}>{logo()}<div class="line"{timing(plus(str(cue), 0.15), None, "rise", 0.6, ease=GLIDE)}>{esc(text)}</div></div>')


def endcard(cue, name, line=None, ic=None):
    """The last card: the name, and where to try it. Fixed on screen."""
    mark = (f'<svg class="draw" style="left:930px;top:290px" width="60" height="60" viewBox="0 0 40 40"><path d="{ICONS[ic]}" pathLength="1" '
            f'style="stroke:var(--accent-ink);stroke-width:3;stroke-dasharray:1"{timing(plus(str(cue), 0.2), None, "draw", 0.8, ease=GLIDE)}/></svg>') if ic else ""
    sub = f'<div class="sub"{timing(plus(str(cue), 0.7), None, "fade", 0.5)}>{esc(line)}</div>' if line else ""
    e(f'<div class="card"{timing(cue, None, "fade", 0.6)}>{logo()}{mark}<div class="name"{timing(plus(str(cue), 0.3), None, "rise", 0.7, ease=GLIDE)}>{esc(name)}</div>{sub}</div>')
    sfx("chime", plus(str(cue), 0.3))

