"""Print the phonemes the voice will use, before any recording. An agent cannot hear, so this
print is its only check of pronunciation. Needs the TTS packages, not the model.

python -I phonemes.py <script.md> [--say say.json] [--lang en-us] [extra words or phrases ...]
It prints:
1. every token of the narration that is likely to be read wrong (capitals inside a word, all
   capitals, numbers with digits next to letters or symbols, currency, percentages, symbols,
   contractions), as written, as sent to the voice, and as phonemes;
2. every sentence that say.json changes, as sent to the voice and as phonemes, because a rule
   that spans several words or depends on its context only shows there;
3. the capital forms still left in the spoken text."""
import argparse, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))   # `python -I` leaves this folder off the path
import narration
from kokoro_onnx.tokenizer import Tokenizer

p = argparse.ArgumentParser()
p.add_argument("script"); p.add_argument("--say"); p.add_argument("--lang", default="en-us")
p.add_argument("extra", nargs="*")
a = p.parse_args()
SAY = narration.load_say(a.say)
tk = Tokenizer()
sents = [s for sc in narration.scenes(a.script) for s in sc["sentences"]]
text = " ".join(sents)

RISKY = re.compile("|".join([
    r"\b[A-Z]{2,}[a-z]?\b",              # all capitals: API, URLs
    r"\b\w*[a-z][A-Z]\w*\b",             # capitals inside a word: DataHub
    r"[$€£¥]\s?\d[\d,.]*\w*",            # currency: $5, €1.2M
    r"\b\d[\d,.]*\s?%",                  # percentages: 50%, 12.5 %
    r"\b\d[\d,.]*[A-Za-z]+\w*",          # digits then letters: 10ms, 4K, 3x, 2GB
    r"\b[A-Za-z]+\d\w*",                 # letters then digits: v2, H100, S3
    r"\b\d[\d,.]*\d\b",                  # numbers of two digits or more
    r"\S*[&@#/+=~<>^*_|\\]\S*",          # symbols: and/or, C++, #3, a=b
    r"\b\w+['’]\w+\b",                   # contractions: it's, we'll
]))
risky = sorted({m.group(0).strip(".,;:!?)(") for m in RISKY.finditer(text)} - {""})

def say_alone(w):
    return narration.spoken(w, SAY)

print("1. tokens")
for w in risky + a.extra:
    s = say_alone(w)
    note = ""
    if s == w and any(w in x and w not in narration.spoken(x, SAY) for x in sents):
        note = "  (changed in its sentence, see 2)"
    print(f"{w!r:28} {('say ' + repr(s)) if s != w else '':32} -> {tk.phonemize(s, a.lang)}{note}")

print("\n2. sentences that say.json changes")
changed = [(x, narration.spoken(x, SAY)) for x in sents]
changed = [(x, y) for x, y in changed if y != re.sub(r"[\"“”]", "", x)]
for x, y in changed:
    print(f"  {x}\n  say {y}\n  -> {tk.phonemize(y, a.lang)}\n")
if not changed:
    print("  none")

print("\n3. capital forms left in the spoken text:", sorted(set(re.findall(r"\b[A-Z]{2,}\b|\b\w*[a-z][A-Z]\w*\b", narration.spoken(text, SAY)))))
