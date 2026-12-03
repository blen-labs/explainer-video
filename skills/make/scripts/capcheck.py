"""Captions in an .srt must equal the script narration, sentence by sentence (the same split as tts.py).
Run it on the .srt you wrote and on the caption stream extracted from the final file.
python3 capcheck.py <script.md> <captions.srt>      exit code 1 on any mismatch"""
import re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import narration

srt = Path(sys.argv[2]).read_text()
want = [s for sc in narration.scenes(sys.argv[1]) for s in sc["sentences"]]
got = [" ".join(b.strip().split("\n")[2:]) for b in re.split(r"\n\s*\n", srt.strip()) if b.strip()]
bad = [(i, w, g) for i, (w, g) in enumerate(zip(want, got)) if w != g]
n = len(bad) + abs(len(want) - len(got))
print(len(want), "script sentences,", len(got), "captions, mismatches:", n)
for b in bad[:5]:
    print(b)
sys.exit(1 if n else 0)
