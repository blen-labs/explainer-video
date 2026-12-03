"""Reads the narration of a script.md. Every script that reads the narration uses this module, so
they all find the same scenes and split the same sentences.

A scene is "## N. Title", numbered from 1 with no gaps. Under it, a line that starts with
"**On screen" or "---" is not spoken, and a line "**Hold:** 4" gives a scene with no narration
its length in seconds (3 by default). Every other line under the heading is narration.

A sentence ends at . ? or ! (or one of them followed by a closing quote), then a space, then a
capital letter or an opening quote."""
import json, re, sys
from pathlib import Path

HOLD = 3.0
SPLIT = re.compile(r"(?:(?<=[.?!])|(?<=[.?!][\"”’']))\s+(?=[A-Z\"“‘'])")
HEADING = re.compile(r"^## (\d+)\. (.*)")
HOLD_LINE = re.compile(r"^\*\*Hold:\*\*\s*([\d.]+)\s*s?\s*$")


def key(n):
    return f"s{n:02d}"


def sentences(text):
    text = " ".join(text.split())
    return [s for s in SPLIT.split(text) if s] if text else []


def scenes(path):
    """[{"n", "key", "title", "sentences", "hold"}] in script order. Exits with a message when
    the numbering has a gap, or a hold is set on a scene that has narration."""
    out, cur = [], None
    for line in Path(path).read_text().splitlines():
        m = HEADING.match(line)
        if m:
            cur = {"n": int(m.group(1)), "title": m.group(2).strip(), "text": [], "hold": None}
            out.append(cur)
            continue
        line = line.strip()
        if cur is None or not line or line.startswith("**On screen") or line.startswith("---"):
            continue
        h = HOLD_LINE.match(line)
        if h:
            cur["hold"] = float(h.group(1))
        elif line.startswith("**Hold"):
            sys.exit(f"scene {cur['n']}: write a hold as '**Hold:** 4' (seconds), not {line!r}")
        else:
            cur["text"].append(line)
    for i, sc in enumerate(out, 1):
        if sc["n"] != i:
            sys.exit(f"scene headings must be numbered 1, 2, 3 ... with no gaps: found {sc['n']} where {i} belongs")
        sc["key"] = key(sc["n"])
        sc["sentences"] = sentences(" ".join(sc.pop("text")))
        if sc["sentences"] and sc["hold"] is not None:
            sys.exit(f"scene {sc['n']}: a hold is only for a scene with no narration; the voice sets the length of this one")
        if not sc["sentences"] and sc["hold"] is None:
            sc["hold"] = HOLD
    if not out:
        sys.exit(f"no scenes in {path}: a scene starts with a heading like '## 1. Title'")
    return out


def load_say(path):
    return json.loads(Path(path).read_text()) if path else []


def spoken(text, say):
    """The text sent to the voice: the say.json respellings applied in order, double quotes removed."""
    for pat, repl in say:
        text = re.sub(pat, repl, text)
    return re.sub(r"[\"“”]", "", text)
