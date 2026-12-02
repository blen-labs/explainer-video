"""Script -> per-scene narration WAVs + cue timing JSON (Kokoro, kokoro-onnx).

Natural flow: consecutive sentences are spoken in one call, so the voice sets its own pauses
between them. A chunk is accepted only when the pauses found equal its sentence count minus one
and sit where the text says they should; if not, that chunk is spoken one sentence at a time.

python tts.py <script.md> <model dir> <out dir> [--speed 1.0] [--gap 0.55] [--say say.json]
              [--voice af_heart] [--lang en-us] [--only s03,s07]
<model dir> holds model.onnx and <voice>.bin. Run with `python -I`: the model is a downloaded file."""
import argparse, json, re, wave
from pathlib import Path
import numpy as np
from kokoro_onnx import Kokoro

p = argparse.ArgumentParser()
p.add_argument("script"); p.add_argument("model_dir"); p.add_argument("out")
p.add_argument("--speed", type=float, default=1.0)
p.add_argument("--gap", type=float, default=0.55, help="seconds between chunks")
p.add_argument("--say", help="JSON list of [regex, replacement]: respelling for the voice only")
p.add_argument("--voice", default="af_heart"); p.add_argument("--lang", default="en-us")
p.add_argument("--only", help="scene keys to record again, comma separated")
a = p.parse_args()
SCRIPT, MODEL_DIR, OUT = Path(a.script), Path(a.model_dir), Path(a.out)
ONLY = set(a.only.split(",")) if a.only else None
OUT.mkdir(parents=True, exist_ok=True)
SR, LEAD, TAIL, MAXCH, PAD = 24000, 0.7, 1.8, 300, 0.06
SAY = json.loads(Path(a.say).read_text()) if a.say else []

def spoken(t):
    for pat, repl in SAY:
        t = re.sub(pat, repl, t)
    return t.replace("“", "").replace("”", "").replace('"', "")

def scenes():
    out, cur = [], None
    for line in SCRIPT.read_text().splitlines():
        m = re.match(r"^## (\d+)\. (.*)", line)
        if m:
            cur = {"n": int(m.group(1)), "title": m.group(2), "text": ""}; out.append(cur)
        elif cur and line and not line.startswith("**On screen") and not line.startswith("---"):
            cur["text"] += " " + line.strip()
    return out

def trim(x):
    idx = np.where(np.abs(x) > 0.01)[0]
    pad = int(PAD * SR)
    return x[max(0, idx[0] - pad): idx[-1] + pad]

def pauses(x):
    win = int(0.02 * SR)
    quiet = np.convolve(np.abs(x), np.ones(win) / win, "same") < 0.012
    runs, s = [], None
    for i, q in enumerate(quiet):
        if q and s is None: s = i
        if not q and s is not None:
            if (i - s) / SR >= 0.12: runs.append((s, i))
            s = None
    return runs

voice = np.fromfile(MODEL_DIR / f"{a.voice}.bin", dtype=np.float32).reshape(-1, 1, 256)
np.savez(OUT / "voices.npz", **{a.voice: voice})
k = Kokoro(str(MODEL_DIR / "model.onnx"), str(OUT / "voices.npz"))
say = lambda t: trim(k.create(spoken(t), voice=a.voice, speed=a.speed, lang=a.lang)[0].astype(np.float32))
timing = json.loads((OUT / "timing.json").read_text()) if (OUT / "timing.json").exists() else {}
stats = {"chunks": 0, "single": 0, "fallback": 0}
for sc in scenes():
    key = f"s{sc['n']:02d}"
    if ONLY and key not in ONLY: continue
    sents = re.split(r"(?<=[.?!])\s+(?=[A-Z\"])", sc["text"].strip())
    chunks, cur = [], []
    for s in sents:
        if cur and (sum(len(x) for x in cur) + len(s) > MAXCH or len(cur) == 3): chunks.append(cur); cur = []
        cur.append(s)
    chunks.append(cur)
    parts, cues, t = [np.zeros(int(LEAD * SR), np.float32)], [], LEAD
    for ch in chunks:
        done = False
        if len(ch) > 1:
            x = say(" ".join(ch))
            runs = sorted(sorted(pauses(x), key=lambda r: r[0] - r[1])[: len(ch) - 1])
            tot = sum(len(spoken(s)) for s in ch); acc = 0; ok = len(runs) == len(ch) - 1
            for i, r in enumerate(runs):
                acc += len(spoken(ch[i]))
                if (r[1] - r[0]) / SR < 0.28 or abs((r[0] + r[1]) / 2 / len(x) - acc / tot) > 0.13: ok = False
            if ok:
                edges = [0] + [e for r in runs for e in r] + [len(x)]
                for i, s in enumerate(ch):
                    cues.append({"text": s, "start": round(t + edges[2 * i] / SR, 3), "end": round(t + edges[2 * i + 1] / SR, 3)})
                parts += [x, np.zeros(int(a.gap * SR), np.float32)]; t += len(x) / SR + a.gap
                stats["chunks"] += 1; done = True
            else:
                stats["fallback"] += 1
        if not done:
            for s in ch:
                x = say(s)
                cues.append({"text": s, "start": round(t, 3), "end": round(t + len(x) / SR, 3)})
                parts += [x, np.zeros(int(a.gap * SR), np.float32)]; t += len(x) / SR + a.gap
                stats["single"] += 1
    parts.append(np.zeros(int(max(0.0, TAIL - a.gap) * SR), np.float32))
    audio = np.concatenate(parts)
    with wave.open(str(OUT / f"{key}.wav"), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(audio, -1, 1) * 32767).astype(np.int16).tobytes())
    timing[key] = {"title": sc["title"], "duration": round(len(audio) / SR, 3), "cues": cues}
    print(key, round(len(audio) / SR, 1), len(cues), flush=True)
(OUT / "timing.json").write_text(json.dumps(timing, indent=1))
(OUT / "voices.npz").unlink()
print("total", round(sum(v["duration"] for v in timing.values()), 1), stats, "speed", a.speed, "gap", a.gap)
