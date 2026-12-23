"""Checks voice_words_elevenlabs.py with a pretend voice: nothing is sent. Each word is a tone, so its time can be measured."""
import json, math, sys, tempfile
from array import array
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import voice_words_elevenlabs as v

def pretend(text, a, before, after):
    pcm, starts, ends, t = array("h"), [], [], 0.25
    pcm.extend([0] * int(t * v.SR))
    for i, ch in enumerate(text):
        d = 0.5 if ch == " " and text[i - 1] in ".,?" else 0.07
        starts.append(t); ends.append(t + d); t += d
        n = int(t * v.SR) - len(pcm)
        pcm.extend([0] * n if ch == " " else [int(9000 * math.sin(2 * math.pi * 300 * k / v.SR)) for k in range(n)])
    return pcm.tobytes(), starts, ends

v.el.speak = pretend
with tempfile.TemporaryDirectory() as tmp:
    score = Path(tmp) / "score.json"
    lines = [{"text": "One line here.", "gap": 0.2}, {"text": "Then BLEN again.", "gap": 0.9}, {"text": "The end."}]
    score.write_text(json.dumps({"size": "9:16", "lines": lines, "say": [["BLEN", "Blen"]]}))
    sys.argv = ["x", str(score), tmp]
    v.main()
    import wave
    with wave.open(tmp + "/voice.wav") as w:
        pcm = array("h", w.readframes(w.getnframes()))
    got = json.loads((Path(tmp) / "words.json").read_text())
    W = got["words"]
    assert [w["w"] for w in W] == " ".join(x["text"] for x in lines).split(), W
    loud = lambda t0, t1: max(map(abs, pcm[int(t0 * v.SR):int(t1 * v.SR)]), default=0)
    for w in W:
        assert loud(w["start"] + 0.005, w["start"] + 0.03) > 3000 and loud(w["end"] - 0.03, w["end"] - 0.005) > 3000, f"not heard at its time: {w}"
    for a, b, gap in ((2, 3, 0.2), (5, 6, 0.9)):
        assert abs(W[b]["start"] - W[a]["end"] - gap) < 0.01 and loud(W[a]["end"] + 0.01, W[b]["start"] - 0.01) == 0, (W[a], W[b])
print("ok   ElevenLabs words keep their times when the pauses change")
