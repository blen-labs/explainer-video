"""Print the phonemes the voice will use, before any recording. An agent cannot hear, so this
print is its only check of pronunciation. Needs the TTS packages, not the model.

python -I phonemes.py <script.md> [--say say.json] [--lang en-us] [extra words or phrases ...]
It prints every token of the narration that is likely to be read wrong (capitals inside a word,
all capitals, digits), as written and as sent to the voice, and the capital forms still left."""
import argparse, json, re
from pathlib import Path
from kokoro_onnx.tokenizer import Tokenizer

p = argparse.ArgumentParser()
p.add_argument("script"); p.add_argument("--say"); p.add_argument("--lang", default="en-us")
p.add_argument("extra", nargs="*")
a = p.parse_args()
SAY = json.loads(Path(a.say).read_text()) if a.say else []
def spoken(t):
    for pat, repl in SAY:
        t = re.sub(pat, repl, t)
    return t
tk = Tokenizer()
text, on = [], False
for line in Path(a.script).read_text().splitlines():
    if re.match(r"^## \d+\. ", line): on = True
    elif on and line and not line.startswith("**On screen") and not line.startswith("---"): text.append(line.strip())
text = " ".join(text)
risky = sorted(set(re.findall(r"\b[A-Z]{2,}[a-z]?\b|\b\w*[a-z][A-Z]\w*\b|\b\d[\d,.]*\d\b|\b\w+'\w+\b", text)))
for w in risky + a.extra:
    s = spoken(w)
    print(f"{w!r:28} {('say ' + repr(s)) if s != w else '':32} -> {tk.phonemize(s, a.lang)}")
print("capital forms left in the spoken text:", sorted(set(re.findall(r"\b[A-Z]{2,}\b|\b\w*[a-z][A-Z]\w*\b", spoken(text)))))
