"""Speaks a film's lines with ElevenLabs and gives the time of every word: the same files as voice_words.py.

The lines go in one request, so the voice flows, and ElevenLabs returns the time of each character. The
pause after a line is then made as long as the score's "gap": quiet is cut out or added in its middle.

python3 voice_words_elevenlabs.py <score.json> <out dir> [--voice ID] [--model eleven_v4] [--seed 7]
                                  [--dry-run] [--caps-checked]
The text is sent to ElevenLabs: get the user's yes first. The key comes from ELEVENLABS_API_KEY only and
is never printed. --dry-run prints what would be sent and its all-caps words, and sends nothing."""
import argparse, json, re, sys, wave
from array import array
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import tts_elevenlabs as el

SR = el.SR


def fit_gaps(pcm, words, lines, lead, tail):
    """Sets the quiet between lines. words: [{"w", "line", "start", "end"}] in seconds of pcm. Returns (samples, words)."""
    out, moved = array("h", bytes(2 * int(lead * SR))), []
    first = max(0, int((words[0]["start"] - 0.06) * SR))
    for n in range(len(lines)):
        mine = [w for w in words if w["line"] == n]
        after = [w for w in words if w["line"] == n + 1]
        stop = min(len(pcm), int((mine[-1]["end"] + 0.12) * SR))
        nxt = max(stop, int((after[0]["start"] - 0.06) * SR)) if after else len(pcm)
        if after and int(after[0]["start"] * SR) - stop < int(0.06 * SR):      # the voice hardly pauses here: cut between the words
            stop = nxt = int((mine[-1]["end"] + after[0]["start"]) / 2 * SR)
        shift = len(out) / SR - first / SR
        moved += [{**w, "start": round(w["start"] + shift, 3), "end": round(w["end"] + shift, 3)} for w in mine]
        out.extend(pcm[first:stop])
        if after:
            quiet = lines[n].get("gap", 0.2) - (after[0]["start"] - nxt / SR) - (stop / SR - mine[-1]["end"])
            out.extend(array("h", bytes(2 * max(0, int(quiet * SR)))))
        first = nxt
    out.extend(array("h", bytes(2 * int(tail * SR))))
    return out, moved


def main():
    p = argparse.ArgumentParser()
    p.add_argument("score"); p.add_argument("out")
    p.add_argument("--voice", default=el.VOICE); p.add_argument("--model", default="eleven_v4"); p.add_argument("--seed", type=int, default=7)
    p.add_argument("--dry-run", action="store_true"); p.add_argument("--caps-checked", action="store_true")
    a = p.parse_args()
    score = json.loads(Path(a.score).read_text()); lines = score.get("lines") or []
    if not lines:
        sys.exit("the score has no lines: a film with no narrator needs no recording")
    said = []
    for ln in lines:
        s = ln["text"]
        for pat, repl in score.get("say") or []:
            s = re.sub(pat, repl, s)
        said.append(" ".join(s.split()))
        if len(said[-1].split()) != len(ln["text"].split()):
            sys.exit(f"\"say\" changes the number of words in {ln['text']!r}: join them with a hyphen, so that each word keeps its time")
    text, caps = " ".join(said), sorted({w for s in said for w in el.CAPS.findall(s)})
    if caps:
        print("all-caps words the voice gets as written (add a \"say\" respelling for one that is read as a word):", ", ".join(caps))
    if a.dry_run:
        print(f"would send {len(text)} characters to elevenlabs/{a.model}/{a.voice}; nothing sent"); return
    if caps and not a.caps_checked:
        sys.exit("Nothing sent. Decide each word above, then run again with --caps-checked.")
    audio, starts, ends = el.speak(text, a, "", "")
    words, pos = [], 0
    for n, (ln, s) in enumerate(zip(lines, said)):
        for shown, m in zip(ln["text"].split(), re.finditer(r"\S+", s)):
            if re.search(r"[A-Za-z0-9]", shown):
                words.append({"w": shown, "line": n, "start": starts[pos + m.start()], "end": ends[pos + m.end() - 1]})
        pos += len(s) + 1
    pcm, words = fit_gaps(array("h", audio), words, lines, score.get("lead", 0.12), score.get("tail", 0.6))
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    with wave.open(str(out / "voice.wav"), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
    (out / "words.json").write_text(json.dumps({"duration": round(len(pcm) / SR, 3), "voice": f"elevenlabs/{a.model}/{a.voice}", "lines": [x["text"] for x in lines], "words": words}, indent=0))
    print(f"{len(words)} words, {len(pcm) / SR:.1f} s, {60 * len(words) / (words[-1]['end'] - words[0]['start']):.0f} words a minute, {len(text)} characters sent")


if __name__ == "__main__":
    main()
