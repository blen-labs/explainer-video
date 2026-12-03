"""slides: the scene helpers. Every element is absolutely placed on the 1920 x 1080 stage and
timed with cues (see stage.py). Text copied from source material goes through esc()."""
from stage import *


def heading(n, title, kicker=None):
    """The scene heading: enters at the start of scene n and leaves at its end. No number above it:
    the progress bar already says where we are."""
    k = f'<p class="kicker">{esc(kicker)}</p>' if kicker else ""
    e(f'<div class="abs" style="left:128px;top:84px"{timing(n, f"{n}e", "rise")}>{k}<h2 style="margin-top:{14 if k else 0}px">{esc(title)}</h2></div>')


def txt(x, y, s, tin, tout=None, style="", cls="", a="fade", d=None):
    e(f'<p class="abs {cls}" style="left:{x:.0f}px;top:{y}px;{style}"{timing(tin, tout, a, d)}>{esc(s)}</p>')


def bar(x, y, w, h, color, tin, d=0.7, lin=False, tout=None):
    e(f'<div class="abs" style="left:{x:.0f}px;top:{y}px;width:{w:.0f}px;height:{h}px;background:{color};transform-origin:left"'
      f'{timing(tin, tout, "grow", f"{d:.2f}", lin=lin)}></div>')


def card(x, y, w, tag, items, tout, hot=False):
    """items = [(cue, text)]: each line rises at its own cue; the card rises just before the first."""
    rows = "".join(f'<div class="item"{timing(t, None, "rise")}><span class="dot"></span><p style="font-size:30px;line-height:1.3;color:var(--ink)">{esc(s)}</p></div>' for t, s in items)
    e(f'<div class="card{" hot" if hot else ""} abs" style="left:{x}px;top:{y}px;width:{w}px"{timing(plus(items[0][0], -0.4), tout, "rise")}><p class="tag">{esc(tag)}</p>{rows}</div>')


def box(x, y, label, tin, lit=False, tout=None, d=0.35):
    e(f'<div class="box{" lit" if lit else ""}" style="left:{x}px;top:{y}px"{timing(tin, tout, "pop", d)}>{esc(label)}</div>')
