"""Script -> per-scene narration WAVs + cue timing JSON (Kokoro, kokoro-onnx).

Natural flow: consecutive sentences are spoken in one call, so the voice sets its own pauses
between them. A chunk is accepted only when the pauses found equal its sentence count minus one
and sit where the text says they should; if not, that chunk is spoken one sentence at a time.

A scene with no narration is silence for its hold ("**Hold:** 4", 3 s by default). Scenes that
are no longer in the script are dropped from timing.json and their WAVs are deleted, so an old
scene never reaches the video. timing.json is written after every scene.

python tts.py <script.md> <model dir> <out dir> [--speed 1.0] [--gap 0.55] [--lead 0.4] [--tail 0.9] [--say say.json]
              [--voice af_heart] [--lang en-us] [--only s03,s07]
<model dir> holds model.onnx and <voice>.bin. Run with `python -I`: the model is a downloaded file."""
import argparse, json, re, sys, tempfile, wave
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))   # `python -I` leaves this folder off the path
import narration
import numpy as np
from kokoro_onnx import Kokoro

p = argparse.ArgumentParser()
p.add_argument("script"); p.add_argument("model_dir"); p.add_argument("out")
p.add_argument("--speed", type=float, default=1.0)
p.add_argument("--gap", type=float, default=0.55, help="seconds between chunks")
# a scene change is a breath, not a stop: lead + tail is about 1.3 s, as tts_elevenlabs.py has it
p.add_argument("--lead", type=float, default=0.4, help="seconds of silence before a scene's speech")
p.add_argument("--tail", type=float, default=0.9, help="seconds of silence after it")
p.add_argument("--say", help="JSON list of [regex, replacement]: respelling for the voice only")
p.add_argument("--voice", default="af_heart"); p.add_argument("--lang", default="en-us")
p.add_argument("--only", help="scene keys to record again, comma separated")
a = p.parse_args()
SCRIPT, MODEL_DIR, OUT = Path(a.script), Path(a.model_dir), Path(a.out)
SR, LEAD, TAIL, MAXCH, PAD = 24000, a.lead, a.tail, 300, 0.06
SAY = narration.load_say(a.say)
SCENES = narration.scenes(SCRIPT)
KEYS = [sc["key"] for sc in SCENES]
ONLY = set(a.only.split(",")) if a.only else None
if ONLY and ONLY - set(KEYS):
    sys.exit(f"--only names scenes that are not in the script: {', '.join(sorted(ONLY - set(KEYS)))}")
OUT.mkdir(parents=True, exist_ok=True)

def trim(x):
    idx = np.where(np.abs(x) > 0.01)[0]
    if not idx.size:
        return x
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

def save_timing():
    tmp = OUT / "timing.json.part"
    tmp.write_text(json.dumps({k: timing[k] for k in KEYS if k in timing}, indent=1))
    tmp.replace(OUT / "timing.json")

# Keep only the scenes that are still in the script, in script order.
old = json.loads((OUT / "timing.json").read_text()) if (OUT / "timing.json").exists() else {}
timing = {k: old[k] for k in KEYS if k in old}

def drop_stale():
    for f in sorted(OUT.glob("s*.wav")):
        if re.fullmatch(r"s\d+", f.stem) and f.stem not in KEYS:
            f.unlink(); print(f"{f.stem} removed: no such scene in the script now", flush=True)
    for k in sorted(set(old) - set(KEYS)):
        print(f"{k} dropped from timing.json: no such scene in the script now", flush=True)
    save_timing()

stats = {"chunks": 0, "single": 0, "fallback": 0}
with tempfile.TemporaryDirectory() as tmpdir:
    voice = np.fromfile(MODEL_DIR / f"{a.voice}.bin", dtype=np.float32).reshape(-1, 1, 256)
    np.savez(Path(tmpdir) / "voices.npz", **{a.voice: voice})
    k = Kokoro(str(MODEL_DIR / "model.onnx"), str(Path(tmpdir) / "voices.npz"))
    # Only now, with the model loaded, touch the recordings: a wrong model path leaves them as they were.
    drop_stale()
    say = lambda t: trim(k.create(narration.spoken(t, SAY), voice=a.voice, speed=a.speed, lang=a.lang)[0].astype(np.float32))
    for sc in SCENES:
        key = sc["key"]
        if ONLY and key not in ONLY: continue
        sents = sc["sentences"]
        if not sents:
            audio, cues = np.zeros(int(sc["hold"] * SR), np.float32), []
        else:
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
                    lens = [len(narration.spoken(s, SAY)) for s in ch]
                    tot = sum(lens); acc = 0; ok = len(runs) == len(ch) - 1
                    for i, r in enumerate(runs):
                        acc += lens[i]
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
            parts[-1] = np.zeros(int(TAIL * SR), np.float32)   # the last gap becomes the tail, so a tail shorter than the gap holds
            audio = np.concatenate(parts)
        with wave.open(str(OUT / f"{key}.wav"), "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
            w.writeframes((np.clip(audio, -1, 1) * 32767).astype(np.int16).tobytes())
        timing[key] = {"title": sc["title"], "duration": round(len(audio) / SR, 3), "cues": cues}
        save_timing()
        print(key, round(len(audio) / SR, 1), len(cues) if cues else f"silent {sc['hold']:g} s", flush=True)

missing = [k for k in KEYS if k not in timing]
if missing:
    print("not recorded yet:", ", ".join(missing), "(record them before combine.py)")
stale = [sc["key"] for sc in SCENES if sc["key"] in timing and [c["text"] for c in timing[sc["key"]]["cues"]] != sc["sentences"]]
if stale:
    print("recorded from older wording, record again:", ",".join(stale), "(--only " + ",".join(stale) + ")")
print("total", round(sum(v["duration"] for v in timing.values()), 1), stats, "speed", a.speed, "gap", a.gap)
