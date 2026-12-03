"""launch: the scene helpers. A keynote title sequence in the manner of a Swiss poster: a warm black
stage, very large tight type that rises out of a mask, one signal colour used as solid fields, flat
panels with square corners joined by square wires, a packet that runs along a wire when work moves,
and real material on screen (a terminal, a waveform of the voice, pictures of frames). Motion cuts and
wipes on a sharp ease; nothing glows, nothing is glass, nothing comes out of a blur.

Place cards, wires, and the rest in world coordinates between world() and cam.close(); titles, the
terminal on its own, slates, and end cards are fixed on screen and go after cam.close()."""
import array, json
import wave as _wav
from stage import *
import stage

NODES = {}
WIRES = []
SNAP = "cubic-bezier(.16,1,.3,1)"      # fast out, long settle: the house ease
INK = "#f2efe8"

# icons: drawn here as strokes on a 40 x 40 grid
ICONS = {
    "doc": "M10 4 H24 L31 11 V36 H10 Z M24 4 V11 H31 M15 19 H26 M15 25 H26 M15 31 H22",
    "mic": "M20 5 A6 6 0 0 1 26 11 V20 A6 6 0 0 1 14 20 V11 A6 6 0 0 1 20 5 Z M9 19 A11 11 0 0 0 31 19 M20 30 V36 M14 36 H26",
    "page": "M5 8 H35 V32 H5 Z M5 14 H35 M10 11 H11 M14 11 H15 M10 20 H22 M10 25 H28",
    "film": "M5 9 H35 V31 H5 Z M11 9 V31 M29 9 V31 M5 15 H11 M5 20 H11 M5 25 H11 M29 15 H35 M29 20 H35 M29 25 H35",
    "play": "M8 6 L33 20 L8 34 Z",
    "check": "M8 21 L16 29 L32 11",
    "wave": "M5 20 H9 M12 13 V27 M17 8 V32 M22 14 V26 M27 10 V30 M32 17 V23",
    "eye": "M4 20 C10 10 30 10 36 20 C30 30 10 30 4 20 Z M20 15 A5 5 0 1 1 19.9 15 Z",
    "ear": "M13 14 A8 8 0 0 1 29 14 C29 21 22 22 22 29 A5 5 0 0 1 12 30",
    "spark": "M20 4 V14 M20 26 V36 M4 20 H14 M26 20 H36 M9 9 L15 15 M25 25 L31 31 M31 9 L25 15 M15 25 L9 31",
    "term": "M5 8 H35 V32 H5 Z M11 16 L16 20 L11 24 M19 25 H27",
    "user": "M20 6 A7 7 0 1 1 19.9 6 Z M7 35 C9 26 31 26 33 35",
}


def icon(name, size=44, color=INK, width=3.5):
    s = size / 40
    return (f'<svg width="{size}" height="{size}" viewBox="0 0 40 40"><path d="{ICONS[name]}" style="fill:none;stroke:{color};'
            f'stroke-width:{width / s:.2f};stroke-linecap:square;stroke-linejoin:miter"/></svg>')


def _marks(w=2720, h=1880, step=240, size=28):
    out = []
    for gx in range(step // 2, w, step):
        for gy in range(step // 2, h, step):
            out.append(f'<div style="left:{gx - size // 2}px;top:{gy - 1}px;width:{size}px;height:2px"></div>'
                       f'<div style="left:{gx - 1}px;top:{gy - size // 2}px;width:2px;height:{size}px"></div>')
    return "".join(out)


def world(first=None, w=3840, h=2160, pad=120, safe=(60, 230, 60, 150), depth=0.14):
    """Open the stage. Registration marks behind it follow the camera by `depth` of each move
    (parallax). Shots keep the title at the top clear, and the bottom 150 px, where players draw
    captions (safe)."""
    cam = Camera(w, h, first, pad, safe=safe)
    cam.layer("marks deco", k=depth, inner=_marks())
    cam.open()
    e(f'<svg class="wires deco" width="{w}" height="{h}">')
    e(lambda: "".join(WIRES))
    e('</svg>')
    return cam


def backdrop():
    """The registration marks, for a video with no world (no camera)."""
    e(f'<div class="marks deco">{_marks()}</div>')


def card(id, x, y, label, tin, sub=None, w=520, h=150, ic=None, hot=False, body="", tout=None, idx=None, d=0.7):
    """A flat panel: a stroke icon, a label, a line of mono under it, an optional index ("01") at the
    right, and optional `body` markup under a rule (h must leave room: the body starts 160 px down).
    It wipes in from the left. hot=True gives it the signal colour: one for each scene, at most."""
    NODES[id] = (x, y, w, h)
    ico = f'<div class="ic">{icon(ic)}</div>' if ic else ""
    left = "" if ic else ' style="left:36px"'
    s = f'<div class="lbl"{left}>{esc(label)}</div>' + (f'<div class="sub"{left}>{esc(sub)}</div>' if sub else "")
    n = f'<div class="idx">{esc(idx)}</div>' if idx else ""
    b = f'<div class="body">{body}</div>' if body else ""
    tab = '<div class="tab"></div>' if hot else ""
    e(f'<div class="card{" hot" if hot else ""}" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px"'
      f'{timing(tin, tout, "wipe", d, ease=SNAP)}>{tab}{ico}{s}{n}{b}</div>')


def _ends(a, b):
    """A square path from card a to card b: out of a side, one bend at the middle, into b."""
    ax, ay, aw, ah = NODES[a]; bx, by, bw, bh = NODES[b]
    dx = (bx + bw / 2) - (ax + aw / 2); dy = (by + bh / 2) - (ay + ah / 2)
    if abs(dx) >= abs(dy):
        x1, y1 = (ax + aw, ay + ah / 2) if dx > 0 else (ax, ay + ah / 2)
        x2, y2 = (bx, by + bh / 2) if dx > 0 else (bx + bw, by + bh / 2)
        if abs(y2 - y1) < 2:
            return f"M {x1:.0f} {y1:.0f} H {x2:.0f}"
        m = (x1 + x2) / 2
        return f"M {x1:.0f} {y1:.0f} H {m:.0f} V {y2:.0f} H {x2:.0f}"
    x1, y1 = (ax + aw / 2, ay + ah) if dy > 0 else (ax + aw / 2, ay)
    x2, y2 = (bx + bw / 2, by) if dy > 0 else (bx + bw / 2, by + bh)
    if abs(x2 - x1) < 2:
        return f"M {x1:.0f} {y1:.0f} V {y2:.0f}"
    m = (y1 + y2) / 2
    return f"M {x1:.0f} {y1:.0f} V {m:.0f} H {x2:.0f} V {y2:.0f}"


def wire(a, b, tin, d=0.6, tout=None):
    """A square wire from card a to card b that draws itself. Returns its path, for packet()."""
    p = _ends(a, b)
    WIRES.append(f'<path class="wire" d="{p}" pathLength="1" style="stroke-dasharray:1"{timing(tin, tout, "draw", d, ease=SNAP)}/>')
    return p


def packet(path, tin, d=0.8, tout=None):
    """A square of the signal colour that runs along a wire and lights it behind itself: work
    moving from one part to the next."""
    WIRES.append(f'<path class="wire on" d="{path}" pathLength="1" style="stroke-dasharray:1"{timing(tin, tout, "draw", d, ease="cubic-bezier(.6,0,.3,1)")}/>')
    e(f'<div class="packet deco" style="offset-path:path(\'{path}\')"{timing(tin, None, "travel", d, ease="cubic-bezier(.6,0,.3,1)")}></div>')


def words(text, tin, size="h2", step=0.06, accent=(), cls="", tout=None, d=0.8):
    """Words that rise one after another out of a mask, on the house ease. `accent` lists words
    drawn in the signal colour. Returns the markup; put it in hud() or a card."""
    out = []
    for i, wd in enumerate(text.split()):
        acc = ' class="acc"' if wd.strip(".,:;") in accent else ""
        out.append(f'<div class="m"><div{acc}{timing(plus(str(tin), round(step * i, 2)), tout, "maskup", d, ease=SNAP)}>{esc(wd)}</div></div>')
    return f'<div class="words {size} {cls}">{"".join(out)}</div>'


def hud(inner, top=76, left=100, tin=None, tout=None):
    """Fixed on screen. Wrap words() and kicker markup."""
    t = timing(tin, tout, "still") if tin else ""
    e(f'<div class="hud" style="left:{left}px;top:{top}px"{t}>{inner}</div>')


def kicker(text, tin, tout=None):
    """Small capitals in the signal colour after a solid square, for hud()."""
    return f'<div class="kick"{timing(tin, tout, "wipe", 0.5, ease=SNAP)}><div class="sq"></div>{esc(text)}</div>'


def title(n, text, kick=None, accent=()):
    """The scene title, fixed on screen at the top left; it leaves when the scene ends."""
    hud((kicker(kick, n) if kick else "") + words(text, plus(str(n), 0.1), "h2", accent=accent), tin=n, tout=f"{n}e")


def slate(cue, text=None, hold=0.5, d=0.35):
    """A solid field of the signal colour that wipes across the whole frame and off again, with
    optional big type on it: a hard cut between parts of the video. Use it two or three times in a
    video, not at every scene."""
    off = plus(str(cue), round(d + hold, 2))
    t = (f'<div class="st"><div class="words h1" style="width:1700px;color:var(--on-accent)">'
         + "".join(f'<div class="m"><div{timing(plus(str(cue), round(0.08 + 0.05 * i, 2)), None, "maskup", 0.6, ease=SNAP)}>{esc(w)}</div></div>'
                   for i, w in enumerate(text.split())) + '</div></div>') if text else ""
    e(f'<div class="slate deco"{timing(cue, None, "wipe", d, ease=SNAP)} data-moves=\'[["{off}", "wipeoff", {d}, "{SNAP}"]]\'>{t}</div>')


def chip(x, y, text, tin, hot=False, tout=None, size=None):
    """A small square tag in mono. hot=True fills it with the signal colour. `size` (px) sets a
    larger font for a tag in a wide shot, where the camera makes everything smaller."""
    fs = f";font-size:{size}px;padding:{size // 2}px {size * 0.8:.0f}px" if size else ""
    e(f'<div class="chip{" hot" if hot else ""}" style="left:{x}px;top:{y}px{fs}"{timing(tin, tout, "wipe", 0.45, ease=SNAP)}>{esc(text)}</div>')


def note(x, y, text, tin, tout=None):
    e(f'<div class="note" style="left:{x}px;top:{y}px"{timing(tin, tout, "wipe", 0.6, ease=SNAP)}>{esc(text)}</div>')


def stat(x, y, value, label, tin, frm=0, dec=0, suffix="", d=1.4, tout=None):
    """A very large number in the signal colour that counts up from `frm`, with its label under it."""
    e(f'<div class="stat" style="left:{x}px;top:{y}px" data-count="{frm},{value},{tin},{d},{dec},{esc(suffix)}"'
      f'{timing(tin, tout, "wipe", 0.5, ease=SNAP)}>{frm}{esc(suffix)}</div>')
    e(f'<div class="statlbl" style="left:{x + 10}px;top:{y + 230}px"{timing(plus(str(tin), 0.3), tout, "wipe", 0.5, ease=SNAP)}>{esc(label)}</div>')


def shot(x, y, w, h, src, tin, tout=None, a="wipe"):
    """A picture (a frame, a screenshot) with a thin border and square corners."""
    e(f'<div class="shot" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px;background-image:url({src})"{timing(tin, tout, a, 0.7, ease=SNAP)}></div>')


def terminal(x, y, w, lines, tin, title="zsh", step=0.45, lh=50, tout=None, a="wipe", prompt="$"):
    """A terminal panel. `lines` are (kind, text, cue or None): kind "$" is a command, typed out after
    its prompt; "ok" is a result with a tick; "" is plain output. Lines without a cue follow the
    line before by `step` seconds. `prompt` is drawn before commands. Text is verbatim material: it goes through esc() and is marked data-raw."""
    h = 60 + 34 + lh * len(lines) + 20
    body, t = [], plus(str(tin), 0.5)
    for i, (kind, text, cue) in enumerate(lines):
        t = cue or (t if i == 0 else plus(t, step))
        top = 60 + 34 + lh * i
        if kind == "$":
            n = max(1, len(text))
            body.append(f'<div class="ln" style="top:{top}px"{timing(t, None, "fade", 0.08)}><span class="p">{esc(prompt)} </span></div>'
                        f'<div class="ln" style="top:{top}px;left:{34 + 36}px"{timing(t, None, "type", round(0.03 * n, 2), ease=f"steps({n},end)")}>{esc(text)}</div>')
            t = plus(t, round(0.03 * n, 2))
        elif kind == "ok":
            body.append(f'<div class="tick" style="left:32px;top:{top - 3}px"{timing(t, None, "fade", 0.08)}></div>'
                        f'<div class="ln" style="top:{top}px;left:82px"{timing(t, None, "wipe", 0.4, ease=SNAP)}>{esc(text)}</div>')
        else:
            body.append(f'<div class="ln dim" style="top:{top}px"{timing(t, None, "wipe", 0.4, ease=SNAP)}><span class="dim">{esc(text)}</span></div>')
    e(f'<div class="term" data-raw style="left:{x}px;top:{y}px;width:{w}px;height:{h}px"{timing(tin, tout, a, 0.6, ease=SNAP)}>'
      f'<div class="tbar"><div class="ttl">{esc(title)}</div><div class="sq"></div></div>{"".join(body)}</div>')
    return h


def levels(wav_path, n=96, t0=0.0, t1=None):
    """Loudness of a WAV file in n steps between t0 and t1 seconds (0..1), for wave()."""
    with _wav.open(str(wav_path)) as f:
        rate, ch, sw = f.getframerate(), f.getnchannels(), f.getsampwidth()
        assert sw == 2, "16-bit WAV expected"
        data = array.array("h", f.readframes(f.getnframes()))
    if ch > 1:
        data = data[::ch]
    a, b = int(t0 * rate), int((t1 if t1 is not None else len(data) / rate) * rate)
    seg = data[a:b]
    k = max(1, len(seg) // n)
    out = [(sum(x * x for x in seg[i * k:(i + 1) * k][::8]) / max(1, len(seg[i * k:(i + 1) * k][::8]))) ** 0.5 for i in range(n)]
    top = max(out) or 1
    return [min(1.0, (v / top) ** 0.7) for v in out]


def wave(x, y, w, h, lv, tin, d=1.2, sweep=None, marks=(), tout=None):
    """A waveform of real sound (levels()). The bars rise one after another from `tin`; with
    sweep=(cue, seconds) a playhead runs across and the bars behind it turn the signal colour.
    marks = [(share 0..1, label)] are sentence starts."""
    n = len(lv); bw = w / n
    def bars(t=None):
        return "".join(f'<div style="left:{i * bw + bw * 0.2:.1f}px;top:{h / 2 - max(4, v * h) / 2:.1f}px;width:{bw * 0.6:.1f}px;height:{max(4, v * h):.1f}px"'
                       + (timing(plus(str(t), round(d * i / n, 2)), None, "growy", 0.45, ease=SNAP) if t else "") + '></div>' for i, v in enumerate(lv))
    e(f'<div class="abs wave" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px"{timing(tin, tout, "still")}>{bars(tin)}</div>')
    for share, label in marks:
        mx = x + share * w
        e(f'<div class="mark" style="left:{mx:.0f}px;top:{y - 30}px;height:{h + 60}px"{timing(plus(str(tin), d), tout, "growy", 0.4, ease=SNAP)}></div>')
        e(f'<div class="marklbl" style="left:{mx + 10:.0f}px;top:{y - 40}px"{timing(plus(str(tin), d + 0.2), tout, "wipe", 0.4, ease=SNAP)}>{esc(label)}</div>')
    if sweep:
        cue, secs = sweep
        e(f'<div class="abs wave lit deco" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px;clip-path:inset(0% 100% 0% 0%)"{timing(tin, tout, "still")} '
          f'data-moves=\'[["{cue}", "wipe", {secs}, "linear"]]\'>{bars()}</div>')
        stage.keyframes(f"sweep{len(stage.HEAD)}", f"from{{transform:translateX(0px)}}to{{transform:translateX({w:.0f}px)}}")
        name = f"sweep{len(stage.HEAD) - 1}"
        e(f'<div class="playhead" style="left:{x}px;top:{y - 20}px;height:{h + 40}px"{timing(cue, tout, "fade", 0.1)} '
          f'data-moves=\'[["{cue}", "{name}", {secs}, "linear"]]\'></div>')


def frame(*ids, pad=0):
    """The box around the given cards (and margin `pad`), for cam.move()."""
    b = union(*(NODES[i] for i in ids))
    return (b[0] - pad, b[1] - pad, b[2] + 2 * pad, b[3] + 2 * pad)
