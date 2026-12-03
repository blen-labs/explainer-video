"""blueprint: the scene helpers. The drawing is a world (stage.Camera) larger than the frame; parts,
wires, and measures are placed in world coordinates between world() and cam.close(). Titles and
the title block are fixed on screen and go after cam.close()."""
from stage import *
import stage

NODES = {}


def world(first=None, w=3840, h=2160, pad=140, safe=(60, 190, 60, 150)):
    """Open the drawing. `first` is the box the camera shows before its first move (default: all).
    Shots keep the title at the top clear, and the bottom 150 px, where players draw captions (safe)."""
    cam = Camera(w, h, first, pad, safe=safe)
    cam.open()
    e(f'<div class="abs world grid" style="left:0;top:0;width:{w}px;height:{h}px"></div>')
    e(f'<svg class="draw" width="{w}" height="{h}" style="pointer-events:none">')
    e(lambda: "".join(WIRES))
    e('</svg>')
    return cam


WIRES = []


def node(id, x, y, label, tin, sub=None, w=420, h=150, hot=False, tout=None):
    """A part of the system, drawn as an outline that draws itself, with its label."""
    NODES[id] = (x, y, w, h)
    s = f'<div class="lbl">{esc(label)}</div>' + (f'<div class="sub">{esc(sub)}</div>' if sub else "")
    e(f'<div class="node{" hot" if hot else ""}" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px"{timing(tin, tout, "fade", 0.4)}>'
      f'<svg width="{w}" height="{h}"><rect class="draw" x="0" y="0" width="{w}" height="{h}" pathLength="1" '
      f'style="fill:none;stroke-dasharray:1"{timing(tin, None, "draw", 0.9, lin=True)}/></svg>{s}</div>')


def _ends(a, b):
    ax, ay, aw, ah = NODES[a]; bx, by, bw, bh = NODES[b]
    dx = (bx + bw / 2) - (ax + aw / 2); dy = (by + bh / 2) - (ay + ah / 2)
    if abs(dx) >= abs(dy):
        x1, y1 = (ax + aw, ay + ah / 2) if dx > 0 else (ax, ay + ah / 2)
        x2, y2 = (bx, by + bh / 2) if dx > 0 else (bx + bw, by + bh / 2)
        c = (x2 - x1) * 0.45
        return f"M {x1:.0f} {y1:.0f} C {x1 + c:.0f} {y1:.0f}, {x2 - c:.0f} {y2:.0f}, {x2:.0f} {y2:.0f}"
    x1, y1 = (ax + aw / 2, ay + ah) if dy > 0 else (ax + aw / 2, ay)
    x2, y2 = (bx + bw / 2, by) if dy > 0 else (bx + bw / 2, by + bh)
    c = (y2 - y1) * 0.45
    return f"M {x1:.0f} {y1:.0f} C {x1:.0f} {y1 + c:.0f}, {x2:.0f} {y2 - c:.0f}, {x2:.0f} {y2:.0f}"


def wire(a, b, tin, d=0.9, hot=False, tout=None):
    """A wire from part a to part b that draws itself. Returns its path, for pulse()."""
    p = _ends(a, b)
    WIRES.append(f'<path class="wire{" hot" if hot else ""}" d="{p}" pathLength="1"{timing(tin, tout, "draw", d, lin=True)}/>')
    return p


def pulse(path, tin, d=1.0):
    """A dot that travels along a wire: a request, a message, data moving. It shows only while it moves."""
    e(f'<div class="pulse" style="offset-path:path(\'{path}\')"{timing(tin, None, "travel", d, ease="cubic-bezier(.45,0,.55,1)")}></div>')


def dim(x0, x1, y, label, tin, tout=None):
    """A dimension line from x0 to x1 at height y, with end ticks and its measure above it."""
    WIRES.append(f'<path class="dimline" d="M {x0} {y - 22} L {x0} {y + 22} M {x0} {y} L {x1} {y} M {x1} {y - 22} L {x1} {y + 22}" '
                 f'pathLength="1"{timing(tin, tout, "draw", 0.8, lin=True)}/>')
    e(f'<div class="dimlbl" style="left:{(x0 + x1) / 2:.0f}px;top:{y - 70}px"{timing(plus(tin, 0.5), tout, "fade", 0.5)}>{esc(label)}</div>')


def note(x, y, text, tin, tout=None):
    e(f'<div class="note" style="left:{x}px;top:{y}px"{timing(tin, tout, "rise", 0.5)}>{esc(text)}</div>')


def caveat(text, tin, tout=None):
    """A small note fixed on screen, top right under the title block: what is an illustration, what is a model."""
    e(f'<div class="caveat"{timing(tin, tout, "fade", 0.5)}>{esc(text)}</div>')


def frame(*ids, pad=0):
    """The box around the given parts (and margin `pad`), for cam.move()."""
    b = union(*(NODES[i] for i in ids))
    return (b[0] - pad, b[1] - pad, b[2] + 2 * pad, b[3] + 2 * pad)


def title(n, text, kicker=None, tout=None):
    """The scene title, fixed on screen at the top left."""
    k = f'<div class="k">{esc(kicker)}</div>' if kicker else ""
    e(f'<div class="hud"{timing(n, tout or f"{n}e", "rise", 0.6)}>{k}<h2>{esc(text)}</h2></div>')


def titleblock(name, w=460):
    """The title block of the drawing, top right, with the number of the sheet (scene) on screen. The bottom
    of the frame stays clear for captions."""
    n = len(stage.T)
    e(f'<div class="tblock" style="width:{w}px"><div>{esc(name)}</div><div>&nbsp;</div></div>')
    for i in range(1, n + 1):
        e(f'<div class="sheet" style="--tw:{w}px"{timing(i, f"{i}e" if i < n else None, "fade", 0.3)}>Sheet {i} of {n}</div>')
