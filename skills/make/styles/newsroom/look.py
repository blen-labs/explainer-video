"""newsroom: the scene helpers. A data-desk graphic: headlines, charts drawn from the numbers,
documents with highlighter marks, and counting figures. Text copied from source material goes
through esc(); a document is verbatim material and is marked data-raw for slopcheck.py."""
from stage import *
import stage


def headline(n, kicker, text, tout=None):
    """The scene headline with a red kicker above it and a rule over both."""
    e(f'<div class="hed"{timing(n, tout or f"{n}e", "rise", 0.6)}><p class="kick">{esc(kicker)}</p>'
      f'<h2 style="margin-top:12px">{esc(text)}</h2></div>')


def doc(x, y, w, source, lines, tin, tout=None):
    """A document excerpt, verbatim. lines: "text" or ("text", cue) for a line the highlighter marks."""
    body = []
    for ln in lines:
        if isinstance(ln, tuple):
            body.append(f'<span class="hl"{timing(ln[1], None, "mark", 0.8, ease="cubic-bezier(.5,0,.3,1)")}>{esc(ln[0])}</span>')
        else:
            body.append(esc(ln))
    e(f'<div class="doc" data-raw style="left:{x}px;top:{y}px;width:{w}px"{timing(tin, tout, "rise", 0.6)}>'
      f'<div class="from">{esc(source)}</div><p>{" ".join(body)}</p></div>')


def bars(x, y, w, rows, tin, tout=None, unit="", source=None, vmax=None, row_h=96):
    """A bar chart on one scale. rows: (label, value, shown, cue, hot). The bars grow at their cues."""
    vmax = vmax or max(r[1] for r in rows) or 1          # all zero: the bars stay at zero, the labels still show
    lw = 340
    for i, (label, v, shown, cue, hot) in enumerate(rows):
        yy = y + i * row_h
        bw = max(6, (w - lw - 220) * v / vmax)
        col = "var(--accent)" if hot else "var(--ink)"
        e(f'<p class="abs lbl" style="left:{x}px;top:{yy + 8}px;width:{lw - 20}px"{timing(plus(cue, -0.3), tout, "fade", 0.4)}>{esc(label)}</p>')
        e(f'<div class="abs" style="left:{x + lw}px;top:{yy}px;width:{bw:.0f}px;height:52px;background:{col};transform-origin:left"'
          f'{timing(cue, tout, "grow", 0.9)}></div>')
        e(f'<p class="abs val" style="left:{x + lw + bw + 18:.0f}px;top:{yy + 8}px;color:{col}"{timing(plus(cue, 0.7), tout, "fade", 0.4)}>{esc(shown)}</p>')
    e(f'<div class="abs" style="left:{x + lw}px;top:{y - 16}px;width:2px;height:{len(rows) * row_h}px;background:var(--ink)"{timing(tin, tout, "growy", 0.5)}></div>')
    if source:
        e(f'<p class="abs src" style="left:{x}px;top:{y + len(rows) * row_h + 4}px"{timing(tin, tout, "fade")}>{esc(source)}</p>')


def stack(x, y, w, parts, tin, tout=None, total=None, h=64):
    """One bar made of parts that build in order, on one scale. parts: (label, value, cue)."""
    tot = total or sum(p[1] for p in parts) or 1
    cx = x
    shades = ["#191919", "#4a4640", "#7a746a", "#a39b8d", "#c4122f"]
    for i, (label, v, cue) in enumerate(parts):
        pw = w * v / tot
        e(f'<div class="abs" style="left:{cx:.0f}px;top:{y}px;width:{max(0, pw - 4):.0f}px;height:{h}px;background:{shades[i % len(shades)]};transform-origin:left"'
          f'{timing(cue, tout, "grow", 0.6)}></div>')
        e(f'<p class="abs lbl" style="left:{cx:.0f}px;top:{y + h + 14}px;width:{max(120, pw - 8):.0f}px;font-size:24px"{timing(plus(cue, 0.3), tout, "fade", 0.4)}>{esc(label)}</p>')
        cx += pw


def figure(x, y, a, b, label, tin, tout=None, dec=0, suffix="", d=1.2):
    """A number that counts from a to b at its cue (drawn by the page's time hook), with its label."""
    a, b, d, dec = float(a), float(b), float(d), int(dec)
    e(f'<div class="abs" style="left:{x}px;top:{y}px"{timing(tin, tout, "fade", 0.3)}>'
      f'<div class="fig" data-count="{a:g},{b:g},{tin},{d:g},{dec},{esc(suffix)}">{a:.{dec}f}{esc(suffix)}</div><p class="figl" style="margin-top:34px">{esc(label)}</p></div>')


def caveat(text, tin, tout=None):
    """A small note at the top right: what is an illustration, what is a model. The bottom stays clear for captions."""
    e(f'<p class="caveat"{timing(tin, tout, "fade", 0.5)}>{esc(text)}</p>')


def rule(x, y, w, tin, tout=None):
    e(f'<div class="abs" style="left:{x}px;top:{y}px;width:{w}px;height:2px;background:var(--ink);transform-origin:left"{timing(tin, tout, "grow", 0.6)}></div>')
