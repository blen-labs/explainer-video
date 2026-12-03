"""Checks the page for the habits that make an explainer look generated:
- REPEATS THE NARRATION: on-screen text that shares five words in a row with the narration. The
  screen should show what the voice cannot (the diagram, the number, the code), not read along.
  Headings may echo the narration. Verbatim material shown on purpose (code, tool output, a quoted
  document) carries data-raw and is not checked.
- WALL OF TEXT: one element with more than 20 words of text that is not raw material.
- NUMBERED EYEBROW: a label like "2 · Title" above a heading; the progress bar already says where we are.
python3 slopcheck.py <script.md> <page.html>      exit code 1 when on-screen text repeats the narration"""
import re, sys
from html.parser import HTMLParser
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import narration

VOID = {"br", "img", "hr", "meta", "link", "input", "source", "wbr", "path", "line", "circle", "rect", "polyline"}


class Units(HTMLParser):
    """For every timed element (one with data-in): its text that counts (not in a heading, not raw),
    and all its text."""
    def __init__(self):
        super().__init__(); self.stack, self.units, self.skip = [], [], 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"): self.skip += 1
        if tag in VOID: return
        a = dict(attrs)
        quiet = tag in ("h1", "h2", "h3") or "data-raw" in a or bool(self.stack and self.stack[-1]["quiet"])
        raw = "data-raw" in a or bool(self.stack and self.stack[-1]["raw"])
        self.stack.append({"tag": tag, "timed": "data-in" in a, "quiet": quiet, "counts": [], "all": [], "raw": raw})

    def handle_endtag(self, tag):
        if tag in ("script", "style"): self.skip -= 1
        if tag in VOID: return
        while self.stack:
            f = self.stack.pop()
            counts, alltext = " ".join(" ".join(f["counts"]).split()), " ".join(" ".join(f["all"]).split())
            if f["timed"] and not f["raw"] and alltext:
                self.units.append((counts, alltext))
            # a timed element is its own unit: its text does not also count for the element around it
            if self.stack and not f["timed"]:
                self.stack[-1]["counts"].append(counts)
                if not f["raw"]: self.stack[-1]["all"].append(alltext)
            if f["tag"] == tag: break

    def handle_data(self, d):
        if self.skip or not self.stack: return
        f = self.stack[-1]
        f["all"].append(d)
        if not f["quiet"]: f["counts"].append(d)


words = lambda s: re.findall(r"[a-z0-9]+(?:'[a-z]+)?", s.lower().replace("’", "'"))
sents = [s for sc in narration.scenes(sys.argv[1]) for s in sc["sentences"]]
grams = {tuple(w[i:i + 5]) for s in sents for w in [words(s)] for i in range(len(w) - 4)}
p = Units(); p.feed(Path(sys.argv[2]).read_text())
units = list(dict.fromkeys(p.units))
repeats, walls, eyebrows = [], [], []
for counts, alltext in units:
    w = words(counts)
    if any(tuple(w[i:i + 5]) in grams for i in range(len(w) - 4)): repeats.append(alltext)
    if len(words(alltext)) > 20: walls.append(alltext)
    if re.match(r"^\d+\s*·\s", alltext): eyebrows.append(alltext)
for label, items in (("REPEATS THE NARRATION", repeats), ("WALL OF TEXT", walls), ("NUMBERED EYEBROW", eyebrows)):
    for u in list(dict.fromkeys(items))[:8]:
        print(f"{label}: {u[:90]}")
print(f"{len(units)} timed texts: {len(set(repeats))} repeat the narration, {len(set(walls))} walls of text, {len(set(eyebrows))} numbered eyebrows")
sys.exit(1 if repeats else 0)
