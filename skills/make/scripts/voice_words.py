"""Speaks a film's lines with the local voice (Kokoro) and gives the time of every word.

The model reports how long it holds each phoneme ("durations"). A word starts where its first phoneme
starts and ends where its last one ends, so no time is guessed from the pauses.

VENV/bin/python -I voice_words.py <score.json> <model dir> <out dir> [--phonemes]
Reads "lines" from the score: [{"text": "...", "gap": 0.2}], gap = seconds of quiet after the line
(the voice itself keeps up to 0.18 s around a pause, so a shorter gap comes out as long as that).
Also "voice" ({"name": "af_heart", "speed": 1.0, "lang": "en-us"}), "say" ([[regex, replacement]]: the
voice's spelling only), and "lead" and "tail" (seconds before the first word and after the last).
Writes <out>/voice.wav and <out>/words.json. --phonemes prints what the voice will say, and records nothing.
Run with `python -I`: the model is a downloaded file."""
import argparse, hashlib, json, re, sys, tempfile, wave
from pathlib import Path

SR, FRAME = 24000, 600          # the model's sample rate, and the samples in one duration unit
EARLY = 0.045                   # the voice is heard this much before the model's own edge (measured: 28 to 80 ms)
WORDCH = re.compile(r"[^\W_]")        # a letter or a digit, in any script


def respell(text, say):
    for pat, repl in say:
        text = re.sub(pat, repl, text)
    return re.sub(r"[\"“”]", "", text)


def distance(a, b):
    row = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        prev, row[0] = row[0], i
        for j, y in enumerate(b, 1):
            prev, row[j] = row[j], min(row[j] + 1, row[j - 1] + 1, prev + (x != y))
    return row[-1]


def match(words, groups):
    """Which phoneme groups each word covers. The phonemizer may join two words ("of the") or make
    several groups from one ("24"), so this finds the cheapest split of the groups over the words.
    Returns [(first group, last group, words that share them)]."""
    W, G = len(words), len(groups)
    if W == G:
        return [(i, i, 1) for i in range(W)]
    INF = 1e9
    best = [[INF] * (G + 1) for _ in range(W + 1)]
    back = {}
    best[0][0] = 0
    for i in range(W + 1):
        for j in range(G + 1):
            if best[i][j] >= INF:
                continue
            for dw, dg in [(1, n) for n in range(1, 9)] + [(2, 1), (3, 1)]:
                if i + dw <= W and j + dg <= G:
                    c = best[i][j] + distance("".join(words[i:i + dw]), "".join(groups[j:j + dg]))
                    if c < best[i + dw][j + dg]:
                        best[i + dw][j + dg] = c
                        back[(i + dw, j + dg)] = (dw, dg)
    if best[W][G] >= INF:
        sys.exit(f"cannot match {W} words to {G} spoken groups: {' '.join(groups)}")
    out, i, j = [], W, G
    while i:
        dw, dg = back[(i, j)]
        out.append((j - dg, j - 1, dw))
        i, j = i - dw, j - dg
    return out[::-1]


def quiets(rooms):
    """The silence to add after each line. rooms: [(seconds kept before its first word, seconds kept after its
    last, gap)]. What a line keeps differs, so both sides of each pause count as they are."""
    before = [r[0] for r in rooms[1:]] + [0.0]
    return [max(0.0, gap - after - b) for (_, after, gap), b in zip(rooms, before)]


def main():
    import numpy as np                 # here, so that the tests can load this file without the voice packages
    import onnxruntime as rt
    from kokoro_onnx import Kokoro
    p = argparse.ArgumentParser()
    p.add_argument("score"); p.add_argument("model_dir"); p.add_argument("out")
    p.add_argument("--phonemes", action="store_true")
    a = p.parse_args()
    score = json.loads(Path(a.score).read_text())
    lines, say = score.get("lines") or [], score.get("say") or []
    if not lines:
        sys.exit("the score has no lines: a film with no narrator needs no recording")
    v = {"name": "af_heart", "speed": 1.0, "lang": "en-us", **(score.get("voice") or {})}
    out, model = Path(a.out), Path(a.model_dir)
    for f in ("voice.wav", "words.json"):
        if (out / f).is_symlink():
            sys.exit(f"{out / f} is a link: the recording is written only in the film's folder")
    opts = rt.SessionOptions(); opts.log_severity_level = 3
    sess = rt.InferenceSession(str(model / "model.onnx"), opts, providers=["CPUExecutionProvider"])
    outputs = [o.name for o in sess.get_outputs()]
    if "durations" not in outputs:
        sys.exit(f"this model reports no durations ({', '.join(outputs)}): get the timestamped one, see references/film.md")
    style = np.fromfile(model / f"{v['name']}.bin", dtype=np.float32).reshape(-1, 1, 256)
    with tempfile.TemporaryDirectory() as tmp:
        np.savez(Path(tmp) / "v.npz", **{v["name"]: style})
        k = Kokoro.from_session(sess, str(Path(tmp) / "v.npz"))
    ipa = lambda t: " ".join(k.tokenizer.phonemize(t, v["lang"]).split())

    # Consecutive lines go in one call, up to the model's length, so the voice flows from one to the next.
    items = []
    for n, ln in enumerate(lines):
        words = ln["text"].split()
        if not any(WORDCH.search(w) for w in words):
            sys.exit(f"line {n + 1} has no words")
        spoken = respell(ln["text"], say)
        items.append({"n": n, "words": words, "ipa": ipa(spoken), "gap": float(ln.get("gap", 0.2)), "break": bool(ln.get("break"))})
    if a.phonemes:
        for it in items:
            print(f"{it['n'] + 1:>2}  {lines[it['n']]['text']}\n    {it['ipa']}")
        return
    batches, cur = [], []
    for it in items:
        if cur and (sum(len(x["ipa"]) + 1 for x in cur) + len(it["ipa"]) > 480 or it["break"]):
            batches.append(cur); cur = []
        cur.append(it)
    batches.append(cur)

    segs = []
    for b in batches:
        text = " ".join(x["ipa"] for x in b)
        toks = k.tokenizer.tokenize(text)
        known = k.tokenizer.known(text)
        if len(known) != len(toks):
            sys.exit("the tokenizer dropped a phoneme it should know; word times would drift")
        feeds = {}
        for i in sess.get_inputs():
            feeds[i.name] = (np.array([[0, *toks, 0]], np.int64) if i.name in ("input_ids", "tokens")
                             else style[min(len(toks), len(style)) - 1] if i.name == "style"
                             else np.array([v["speed"]], np.int32 if "int" in i.type else np.float32))
        res = dict(zip(outputs, sess.run(None, feeds)))
        # the model holds each phoneme for a whole number of units, and reports the number before rounding
        dur = np.maximum(1, np.round(np.asarray(res["durations"]).ravel()))
        wav = np.asarray(next(res[n] for n in outputs if n != "durations")).ravel().astype(np.float32)
        if len(dur) != len(toks) + 2 or abs(dur.sum() * FRAME - len(wav)) > FRAME:
            sys.exit(f"durations do not fit the sound: {len(dur)} for {len(toks) + 2} tokens, {dur.sum() * FRAME:.0f} for {len(wav)} samples")
        edge = np.maximum(0, np.concatenate([[0], np.cumsum(dur)]) * FRAME - EARLY * SR)      # edge[i + 1] is where phoneme i starts
        # groups: runs of phonemes between spaces, without the punctuation at their ends
        groups, g = [], None
        for i, ch in enumerate(known):
            if ch.isspace():
                g = None
            elif ch not in ".,!?;:—…\"()“”":
                if g is None:
                    g = [i, i]; groups.append(g)
                g[1] = i
        at = 0
        for x in b:
            ng = len([w for w in re.sub(r"[.,!?;:—…\"()“”]", " ", x["ipa"]).split() if w])
            mine = groups[at:at + ng]; at += ng
            real = [w for w in x["words"] if WORDCH.search(w)]
            if ng == len(real):
                pairs = [(i, i, 1) for i in range(ng)]
            else:
                pairs = match([re.sub(r"[.,!?;:\s]", "", ipa(respell(w, say))) for w in real],
                              ["".join(known[c:d + 1]) for c, d in mine])
            spans = []
            for c, d, share in pairs:
                s, e = edge[mine[c][0] + 1], edge[mine[d][1] + 2]
                for q in range(share):
                    spans.append((s + (e - s) * q / share, s + (e - s) * (q + 1) / share))
            x["spans"] = spans
            x["real"] = real
        if at != len(groups):
            sys.exit(f"{len(groups)} spoken groups, {at} used: the lines and the phonemes do not agree")
        # cut the voice into lines at the quietest point between them, then join them with the gaps the score asks for
        level = np.convolve(np.abs(wav), np.ones(240) / 240, "same")
        cuts = [max(0, int(b[0]["spans"][0][0] - 0.06 * SR))]
        for x, y in zip(b, b[1:]):
            lo, hi = int(x["spans"][-1][1]), int(y["spans"][0][0])
            cuts.append(lo + int(np.argmin(level[lo:hi])) if hi > lo else (lo + hi) // 2)
        cuts.append(len(wav))
        for i, x in enumerate(b):
            s0 = max(cuts[i], int(x["spans"][0][0] - 0.06 * SR))
            s1 = min(cuts[i + 1], int(x["spans"][-1][1] + 0.12 * SR))
            seg = wav[s0:s1].copy()
            f = min(len(seg) // 2, int(0.006 * SR)); ramp = np.linspace(0, 1, f, dtype=np.float32)
            seg[:f] *= ramp; seg[-f:] *= ramp[::-1]
            segs.append((x, seg, s0, ((x["spans"][0][0] - s0) / SR, (s1 - x["spans"][-1][1]) / SR, x["gap"])))
    n = int(score.get("lead", 0.12) * SR); parts, words, t = [np.zeros(n, np.float32)], [], n / SR
    for (x, seg, s0, _), quiet in zip(segs, quiets([s[3] for s in segs])):
        for w, (s, e) in zip(x["real"], x["spans"]):
            words.append({"w": w, "line": x["n"], "start": round(t + (s - s0) / SR, 3), "end": round(t + (e - s0) / SR, 3)})
        parts += [seg, np.zeros(int(quiet * SR), np.float32)]; t += (len(seg) + int(quiet * SR)) / SR
    parts.append(np.zeros(int(score.get("tail", 0.6) * SR), np.float32))
    audio = np.concatenate(parts)
    out.mkdir(parents=True, exist_ok=True)
    with wave.open(str(out / "voice.wav"), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(audio, -1, 1) * 32767).astype(np.int16).tobytes())
    (out / "words.json").write_text(json.dumps({"duration": round(len(audio) / SR, 3), "voice": f"kokoro/{v['name']}",
                                                "audio": hashlib.sha256((out / "voice.wav").read_bytes()).hexdigest(),
                                                "from": {k: score.get(k) for k in ("lines", "say", "lead", "tail", "voice")}, "words": words}, indent=0))
    talk = words[-1]["end"] - words[0]["start"]
    print(f"{len(words)} words, {len(audio) / SR:.1f} s, {60 * len(words) / talk:.0f} words a minute")


if __name__ == "__main__":
    main()
