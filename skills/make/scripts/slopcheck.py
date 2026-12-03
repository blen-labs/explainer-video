"""Checks the page for the habits that make an explainer look generated:
- REPEATS THE NARRATION: on-screen text that shares five words in a row with the narration. The
  screen should show what the voice cannot (the diagram, the number, the code), not read along.
  Headings may echo the narration. Verbatim material shown on purpose (code, tool output, a quoted
  document) carries data-raw and is not checked.
- WALL OF TEXT: one element with more than 20 words of text that is not raw material.
- NUMBERED EYEBROW: a label like "2 · Title" above a heading; the progress bar already says where we are.
- LOOKS GENERATED: the visual habits of generated design, in the page's CSS and style attributes:
  gradient text, a soft gradient between two colours (light, a glowing bar), a coloured glow (a shadow
  with no offset and a wide blur), and glass (backdrop-filter). It judges the technique, not the hue:
  a brand purple drawn flat passes. Hard-stop gradients (grid lines, a marker) pass.
  A gradient that carries data (a heat-map legend) is the exception: say so in the review.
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


# ---- the look: CSS in the page, its linked style sheets, and style attributes ----
page = Path(sys.argv[2])
html = page.read_text()
css = re.findall(r"<style[^>]*>(.*?)</style>", html, re.S)
css += [(page.parent / h).read_text() for h in re.findall(r'<link[^>]+href="([^":]+\.css)"', html) if (page.parent / h).is_file()]
css += re.findall(r'style="([^"]*)"', html) + re.findall(r"style='([^']*)'", html)
css = re.sub(r"/\*.*?\*/", "", "\n".join(css), flags=re.S).replace("&quot;", '"')


def top_split(v):
    out, depth, cur = [], 0, ""
    for ch in v:
        depth += (ch == "(") - (ch == ")")
        if ch == "," and depth == 0: out.append(cur.strip()); cur = ""
        else: cur += ch
    return out + [cur.strip()] if cur.strip() else out


def args_of(v, start):
    depth, i = 0, start
    for j in range(start, len(v)):
        depth += (v[j] == "(") - (v[j] == ")")
        if depth == 0: return v[start + 1:j]
    return v[start + 1:]


COLOR = re.compile(r"#[0-9a-f]{3,8}\b|(?:rgba?|hsla?|color-mix)\((?:[^()]|\([^()]*\))*\)|var\(--[\w-]+\)|\b(?:transparent|white|black)\b", re.I)
def clear(c):
    """A colour with no alpha: transparent, rgba(...,0), hsla(...,0), #rgb0 or #rrggbb00."""
    c = c.lower().replace(" ", "")
    return (c == "transparent" or bool(re.fullmatch(r"(?:rgba|hsla)\([^)]*[,/]0?\.?0*%?\)", c))
            or bool(re.fullmatch(r"#[0-9a-f]{3}0|#[0-9a-f]{6}00", c)))


looks = []
low = css.lower()
for m in re.finditer(r"(?:repeating-)?(linear|radial|conic)-gradient\(", low):
    a = args_of(low, m.end() - 1)
    stops = []
    for part in top_split(a):
        c = COLOR.search(part)
        if not c: continue                                              # a direction, a shape, "at 30% 20%"
        pos = re.findall(r"(-?[\d.]+)(px|%)", part[c.end():])
        stops.append((c.group(0).replace(" ", ""), [float(x) for x, _ in pos]))
    soft_two = soft_fade = False
    for (c1, p1), (c2, p2) in zip(stops, stops[1:]):
        if c1 == c2: continue
        hard = p1 and p2 and abs(p1[-1] - p2[0]) <= 1                   # a hard stop: a line, a stripe, a dot
        if hard: continue
        if clear(c1) or clear(c2): soft_fade = True
        else: soft_two = True
    if soft_two: looks.append("a soft gradient between colours: " + m.group(0) + a[:60])
    elif soft_fade and m.group(1) == "radial": looks.append("a radial fade (coloured light, a vignette): " + m.group(0) + a[:60])
if re.search(r"background-clip\s*:\s*text", low): looks.append("gradient text (background-clip: text)")
if re.search(r"backdrop-filter\s*:\s*(?!none)", low): looks.append("glass (backdrop-filter)")
for m in re.finditer(r"(?:box|text)-shadow\s*:\s*([^;}\"']+)", low):
    for sh in top_split(m.group(1)):
        n = [float(x) for x in re.findall(r"(?<![\w.#-])(-?[\d.]+)(?:px)?(?![\w.%])", COLOR.sub(" ", sh))]
        c = COLOR.search(sh)
        dark = c and re.match(r"(rgba?\(0,0,0|#000|black)", c.group(0).replace(" ", ""))
        if "inset" not in sh and len(n) >= 3 and n[0] == 0 and n[1] == 0 and n[2] >= 20 and not dark:
            looks.append("a glow (a shadow with no offset): " + sh[:60])
for m in re.finditer(r"drop-shadow\(\s*0(?:px)?\s+0(?:px)?\s+(\d+)px", low):
    if int(m.group(1)) >= 20: looks.append("a glow (drop-shadow with no offset)")
looks = list(dict.fromkeys(looks))
for u in looks[:8]:
    print(f"LOOKS GENERATED: {u}")
print(f"look: {len(looks)} generated-looking effects (gradient text, soft colour gradients, glow, glass)")
sys.exit(1 if repeats else 0)
