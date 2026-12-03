"""launch: the scene helpers. A product film: a dark stage lit by coloured light, glass cards joined by
beams of light, type that comes into focus word by word, spring motion, depth from parallax and rack
focus, and real material on screen (a terminal, a waveform of the voice, pictures of frames).

Place cards, beams, and the rest in world coordinates between world() and cam.close(); titles, the
terminal on its own, and end cards are fixed on screen and go after cam.close()."""
import array, json
import wave as _wav
from stage import *
import stage

NODES = {}
BEAMS = []

# icons: drawn here as strokes on a 40 x 40 grid, white on the card's coloured tile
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


def icon(name, size=40, color="#fff", width=3):
    s = size / 40
    return (f'<svg width="{size}" height="{size}" viewBox="0 0 40 40"><path d="{ICONS[name]}" style="fill:none;stroke:{color};'
            f'stroke-width:{width / s:.2f};stroke-linecap:round;stroke-linejoin:round"/></svg>')


def world(first=None, w=3840, h=2160, pad=120, safe=(60, 230, 60, 150), depth=0.14):
    """Open the stage. The light behind it follows the camera by `depth` of each move (parallax).
    Shots keep the title at the top clear, and the bottom 150 px, where players draw captions (safe)."""
    cam = Camera(w, h, first, pad, safe=safe)
    cam.layer("sky deco", k=depth)
    e('<div class="vignette deco"></div>')
    cam.open()
    e(f'<div class="abs world dots deco" style="left:0;top:0;width:{w}px;height:{h}px"></div>')
    e(f'<svg class="beams deco" width="{w}" height="{h}">')
    e(lambda: "".join(BEAMS))
    e('</svg>')
    return cam


def backdrop():
    """The light and the vignette, for a video with no world (no camera)."""
    e('<div class="sky deco"></div><div class="vignette deco"></div>')


def card(id, x, y, label, tin, sub=None, w=520, h=150, ic=None, hot=False, body="", tout=None, a="springin", d=0.9):
    """A glass card: an icon tile, a label, a line under it, and optional `body` markup below (h must
    leave room: the body starts 150 px down). It comes into focus on a spring."""
    NODES[id] = (x, y, w, h)
    tile = f'<div class="ic">{icon(ic)}</div>' if ic else ""
    left = "" if ic else ' style="left:34px"'
    s = f'<div class="lbl"{left}>{esc(label)}</div>' + (f'<div class="sub"{left}>{esc(sub)}</div>' if sub else "")
    b = f'<div class="body">{body}</div>' if body else ""
    e(f'<div class="card{" hot" if hot else ""}" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px"'
      f'{timing(tin, tout, a, d, ease=SPRING)}>{tile}{s}{b}</div>')


def _ends(a, b):
    ax, ay, aw, ah = NODES[a]; bx, by, bw, bh = NODES[b]
    dx = (bx + bw / 2) - (ax + aw / 2); dy = (by + bh / 2) - (ay + ah / 2)
    if abs(dx) >= abs(dy):
        x1, y1 = (ax + aw, ay + ah / 2) if dx > 0 else (ax, ay + ah / 2)
        x2, y2 = (bx, by + bh / 2) if dx > 0 else (bx + bw, by + bh / 2)
        c = (x2 - x1) * 0.5
        return f"M {x1:.0f} {y1:.0f} C {x1 + c:.0f} {y1:.0f}, {x2 - c:.0f} {y2:.0f}, {x2:.0f} {y2:.0f}"
    x1, y1 = (ax + aw / 2, ay + ah) if dy > 0 else (ax + aw / 2, ay)
    x2, y2 = (bx + bw / 2, by) if dy > 0 else (bx + bw / 2, by + bh)
    c = (y2 - y1) * 0.5
    return f"M {x1:.0f} {y1:.0f} C {x1:.0f} {y1 + c:.0f}, {x2:.0f} {y2 - c:.0f}, {x2:.0f} {y2:.0f}"


def beam(a, b, tin, d=0.8, tout=None):
    """A beam of light from card a to card b that draws itself. Returns its path, for spark()."""
    p = _ends(a, b)
    for cls in ("beam-halo", "beam"):
        BEAMS.append(f'<path class="{cls}" d="{p}" pathLength="1" style="stroke-dasharray:1"{timing(tin, tout, "draw", d, lin=True)}/>')
    return p


def spark(path, tin, d=0.9):
    """A comet of light that runs along a beam: work moving from one part to the next."""
    e(f'<div class="spark deco" style="offset-path:path(\'{path}\')"{timing(tin, None, "travel", d, ease="cubic-bezier(.5,0,.3,1)")}></div>')


def words(text, tin, size="h2", step=0.07, accent=(), cls="", tout=None):
    """Words that come into focus one after another, on a spring. `accent` lists words drawn in the
    accent gradient. Returns the markup; put it in hud() or a card."""
    out = []
    for i, wd in enumerate(text.split()):
        acc = ' class="acc"' if wd.strip(".,:;") in accent else ""
        out.append(f'<div{acc}{timing(plus(str(tin), round(step * i, 2)), tout, "springin", 0.9, ease=SPRING)}>{esc(wd)}</div>')
    return f'<div class="words {size} {cls}">{"".join(out)}</div>'


def hud(inner, top=76, left=100, tin=None, tout=None):
    """Fixed on screen. Wrap words() and kicker markup."""
    t = timing(tin, tout, "still") if tin else ""
    e(f'<div class="hud" style="left:{left}px;top:{top}px"{t}>{inner}</div>')


def kicker(text, tin, tout=None):
    return f'<div class="kick"{timing(tin, tout, "blurin", 0.6)}>{esc(text)}</div>'


def title(n, text, kick=None, accent=()):
    """The scene title, fixed on screen at the top left; it leaves when the scene ends."""
    hud((kicker(kick, n) if kick else "") + words(text, plus(str(n), 0.1), "h2", accent=accent), tin=n, tout=f"{n}e")


def chip(x, y, text, tin, hot=False, tout=None):
    e(f'<div class="chip{" hot" if hot else ""}" style="left:{x}px;top:{y}px"{timing(tin, tout, "popin", 0.7, ease=SPRING)}>{esc(text)}</div>')


def note(x, y, text, tin, tout=None):
    e(f'<div class="note" style="left:{x}px;top:{y}px"{timing(tin, tout, "blurin", 0.6)}>{esc(text)}</div>')


def stat(x, y, value, label, tin, frm=0, dec=0, suffix="", d=1.6, tout=None):
    """A large glowing number that counts up from `frm`, with its label under it."""
    e(f'<div class="stat" style="left:{x}px;top:{y}px" data-count="{frm},{value},{tin},{d},{dec},{esc(suffix)}"'
      f'{timing(tin, tout, "zoomin", 0.8)}>{frm}{esc(suffix)}</div>')
    e(f'<div class="statlbl" style="left:{x + 6}px;top:{y + 170}px"{timing(plus(str(tin), 0.3), tout, "blurin", 0.6)}>{esc(label)}</div>')


def shot(x, y, w, h, src, tin, tout=None, a="zoomin"):
    """A picture (a frame, a screenshot) with rounded corners and a shadow."""
    e(f'<div class="shot" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px;background-image:url({src})"{timing(tin, tout, a, 0.9)}></div>')


def terminal(x, y, w, lines, tin, title="zsh", step=0.45, lh=50, tout=None, a="springin", prompt="$"):
    """A terminal window. `lines` are (kind, text, cue or None): kind "$" is a command, typed out after
    its prompt; "ok" is a result with a green tick; "" is plain output. Lines without a cue follow the
    line before by `step` seconds. `prompt` is drawn before commands. Text is verbatim material: it goes through esc() and is marked data-raw."""
    h = 58 + 34 + lh * len(lines) + 20
    body, t = [], plus(str(tin), 0.5)
    for i, (kind, text, cue) in enumerate(lines):
        t = cue or (t if i == 0 else plus(t, step))
        top = 58 + 34 + lh * i
        if kind == "$":
            n = max(1, len(text))
            body.append(f'<div class="ln" style="top:{top}px"{timing(t, None, "fade", 0.1)}><span class="p">{esc(prompt)} </span></div>'
                        f'<div class="ln" style="top:{top}px;left:{34 + 36}px"{timing(t, None, "type", round(0.03 * n, 2), ease=f"steps({n},end)")}>{esc(text)}</div>')
            t = plus(t, round(0.03 * n, 2))
        elif kind == "ok":
            body.append(f'<div class="tick" style="left:30px;top:{top - 4}px"{timing(t, None, "popin", 0.6, ease=SPRING)}>'
                        f'<div style="position:absolute;left:5px;top:5px">{icon("check", 24, "#3ee58f", 3)}</div></div>'
                        f'<div class="ln" style="top:{top}px;left:82px"{timing(t, None, "blurin", 0.5)}>{esc(text)}</div>')
        else:
            body.append(f'<div class="ln dim" style="top:{top}px"{timing(t, None, "blurin", 0.5)}><span class="dim">{esc(text)}</span></div>')
    dots = "".join(f'<div class="dot" style="left:{24 + 30 * i}px;background:{c}"></div>' for i, c in enumerate(["#ff5f57", "#febc2e", "#28c840"]))
    e(f'<div class="term" data-raw style="left:{x}px;top:{y}px;width:{w}px;height:{h}px"{timing(tin, tout, a, 0.9, ease=SPRING)}>'
      f'<div class="tbar">{dots}<div class="ttl">{esc(title)}</div></div>{"".join(body)}</div>')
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
    sweep=(cue, seconds) a playhead runs across. marks = [(share 0..1, label)] are sentence starts."""
    n = len(lv); bw = w / n
    bars = "".join(f'<div style="left:{i * bw + bw * 0.2:.1f}px;top:{h / 2 - max(4, v * h) / 2:.1f}px;width:{bw * 0.6:.1f}px;height:{max(4, v * h):.1f}px"'
                   f'{timing(plus(str(tin), round(d * i / n, 2)), None, "growy", 0.5, ease=SPRING)}></div>' for i, v in enumerate(lv))
    e(f'<div class="abs wave" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px"{timing(tin, tout, "still")}>{bars}</div>')
    for share, label in marks:
        mx = x + share * w
        e(f'<div class="mark" style="left:{mx:.0f}px;top:{y - 30}px;height:{h + 60}px"{timing(plus(str(tin), d), tout, "growy", 0.5)}></div>')
        e(f'<div class="marklbl" style="left:{mx + 10:.0f}px;top:{y - 40}px"{timing(plus(str(tin), d + 0.2), tout, "blurin", 0.5)}>{esc(label)}</div>')
    if sweep:
        cue, secs = sweep
        stage.keyframes(f"sweep{len(stage.HEAD)}", f"from{{transform:translateX(0px)}}to{{transform:translateX({w:.0f}px)}}")
        name = f"sweep{len(stage.HEAD) - 1}"
        e(f'<div class="playhead" style="left:{x}px;top:{y - 20}px;height:{h + 40}px"{timing(cue, tout, "fade", 0.3)} '
          f'data-moves=\'[["{cue}", "{name}", {secs}, "linear"]]\'></div>')


def frame(*ids, pad=0):
    """The box around the given cards (and margin `pad`), for cam.move()."""
    b = union(*(NODES[i] for i in ids))
    return (b[0] - pad, b[1] - pad, b[2] + 2 * pad, b[3] + 2 * pad)
