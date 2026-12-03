"""code: the scene helpers. Editors, diffs, and terminals on a desk (a stage.Camera world) that the
camera zooms over. Code and output are verbatim material: they go through esc() and are marked
data-raw for slopcheck.py."""
import json, re
from stage import *

LH, TAB, PADTOP = 52, 60, 18          # line height, tab bar, top padding of an editor body (match style.css)
EDITORS = {}

KW = {"py": r"\b(def|return|if|elif|else|for|while|in|not|and|or|import|from|class|with|as|try|except|raise|None|True|False|await|async|lambda)\b",
      "js": r"\b(const|let|var|function|return|if|else|for|while|await|async|new|class|import|from|export|throw|try|catch|null|true|false|typeof)\b"}
TOKEN = {"py": r"(#.*$)|(\"[^\"]*\"|'[^']*')|{kw}|(\b\d[\d_.]*\b)|(\b[A-Za-z_]\w*(?=\())",
         "js": r"(//.*$)|(\"[^\"]*\"|'[^']*'|`[^`]*`)|{kw}|(\b\d[\d_.]*\b)|(\b[A-Za-z_]\w*(?=\())"}


def color(line, lang="py"):
    """Syntax colours for one line: comments, strings, keywords, numbers, calls."""
    if lang not in KW:
        return esc(line)
    out, pos = [], 0
    for m in re.finditer(TOKEN[lang].replace("{kw}", KW[lang]), line):
        out.append(esc(line[pos:m.start()]))
        cls = ["c", "s", "k", "n", "f"][[i for i, g in enumerate(m.groups()[:5]) if g is not None][0]]
        out.append(f'<span class="{cls}">{esc(m.group(0))}</span>')
        pos = m.end()
    out.append(esc(line[pos:]))
    return "".join(out)


def desk(w=2400, h=1500, first=None, pad=60, safe=(70, 200, 70, 150)):
    """Open the desk: a world the camera moves over. Put editors and terminals between this and cam.close().
    Shots keep the top clear for the scene title, and the bottom 150 px for captions (safe)."""
    cam = Camera(w, h, first, pad, safe=safe)
    cam.open()
    return cam


FOCUS = {}


def _ed(id, x, y, w, tab, rows, tin, tout, lang, first):
    EDITORS[id] = (x, y, w)

    def build():
        body, no = [], first
        for i, r in enumerate(rows):
            kind, text, cue = (tuple(r) + (None,))[:3]
            cls = {"+": " add", "-": " del"}.get(kind, "")
            a, t0 = ("slidein", cue) if (kind == "+" and cue) else ("still", tin)
            moves = sorted(FOCUS.get((id, i + 1), []), key=lambda m: at(m[0]))
            mv = f" data-moves='{json.dumps(moves)}'" if moves else ""
            shown = "" if kind == "+" else str(no)
            if kind != "+": no += 1
            body.append(f'<div class="ln{cls}" id="{id}-L{i + 1}"{timing(t0, None, a, 0.5)}{mv}><span class="no">{shown}</span>'
                        f'<span class="g">{kind if kind != " " else ""}</span><span class="t">{color(text, lang)}</span></div>')
        return (f'<div class="ed" data-raw style="left:{x}px;top:{y}px;width:{w}px"{timing(tin, tout, "rise", 0.6)}>'
                f'<div class="tab">{tab}</div><div class="body">{"".join(body)}</div></div>')
    e(build)


def editor(id, x, y, w, tab, code, tin, tout=None, lang="py", first=1):
    """A file: `code` is a string of lines, `tab` the file name (and which lines, if shortened)."""
    _ed(id, x, y, w, f"<b>{esc(tab)}</b>", [(" ", ln) for ln in code.strip("\n").split("\n")], tin, tout, lang, first)


def diff(id, x, y, w, tab, rows, tin, tout=None, lang="py", first=1):
    """A change. rows: (" ", text) unchanged, ("+", text, cue) added at cue, ("-", text) removed (shown struck)."""
    _ed(id, x, y, w, f"<b>{esc(tab)}</b>diff", rows, tin, tout, lang, first)


def focus(id, line, cue, until=None):
    """A highlight sweeps across line `line` (counted from 1 among the rows) at `cue`, and goes at `until`."""
    FOCUS.setdefault((id, line), []).append([cue, "mark", 0.7])
    if until:
        FOCUS[(id, line)].append([until, "unmark", 0.4])


def terminal(id, x, y, w, rows, tin, tout=None):
    """rows: ("$ command", cue) is typed out at cue; ("output", cue) prints at cue."""
    out = []
    for text, cue in rows:
        if text.startswith("$ "):
            cmd = text[2:]
            out.append(f'<div class="row cmd"{timing(cue, None, "fade", 0.1)}><span class="typed"'
                       f'{timing(cue, None, "wipe", max(0.4, len(cmd) * 0.045), ease=f"steps({max(1, len(cmd))},end)")}>{esc(cmd)}</span></div>')
        else:
            out.append(f'<div class="row"{timing(cue, None, "fade", 0.2)}>{esc(text)}</div>')
    EDITORS[id] = (x, y, w)
    e(f'<div class="term" data-raw style="left:{x}px;top:{y}px;width:{w}px"{timing(tin, tout, "rise", 0.6)}>{"".join(out)}</div>')


def lines(id, a, b, pad=40):
    """The box (in desk coordinates) of lines a to b of an editor, for cam.move()."""
    x, y, w = EDITORS[id]
    return (x - pad, y + TAB + PADTOP + (a - 1) * LH - pad, w + 2 * pad, (b - a + 1) * LH + 2 * pad)


def title(n, text, kicker=None, tout=None):
    k = f'<div class="k">{esc(kicker)}</div>' if kicker else ""
    e(f'<div class="hud"{timing(n, tout or f"{n}e", "rise", 0.6)}>{k}<h2>{esc(text)}</h2></div>')


def callout(x, y, text, tin, tout=None):
    e(f'<div class="callout" style="left:{x}px;top:{y}px"{timing(tin, tout, "pop", 0.4)}>{esc(text)}</div>')


def caveat(text, tin, tout=None):
    e(f'<p class="caveat"{timing(tin, tout, "fade", 0.5)}>{esc(text)}</p>')
