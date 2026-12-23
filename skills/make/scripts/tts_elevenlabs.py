"""Script -> per-scene narration WAVs + cue timing JSON, with the ElevenLabs API. The same output as
tts.py (audio/sNN.wav, audio/timing.json), so the rest of the chain does not change.

Each scene is spoken in one request, so the voice keeps its intonation across sentences. The
request returns the time of every character, which gives the start and end of each sentence with
no guessing from pauses. The text before and after the scene goes with the request, so scenes join
smoothly.

The API key comes from the ELEVENLABS_API_KEY environment variable only. It is never printed, and it
is never an argument, so it does not reach a command line or a log. The script text is sent to
ElevenLabs: say so to the user before the first recording.

python3 tts_elevenlabs.py <script.md> <out dir> [--voice ID] [--model eleven_v4] [--say say.json]
                          [--seed 7] [--only s03,s07] [--lead 0.4] [--tail 0.9] [--dry-run] [--caps-checked]
python3 tts_elevenlabs.py --voices            the voices this key can use: id, name, description
Before anything is sent, it lists the all-caps words that reach the voice as written (BLEN, API,
MP4). A voice reads one as a word or spells it out, and there is no phoneme print to check which, so
the recording stops until each is decided: a word gets a say.json respelling ("Blen"), and an
acronym stays as it is. --caps-checked says that the words left are acronyms to spell out.
No packages: the Python standard library only."""
import argparse, base64, json, os, re, sys, time, urllib.error, urllib.request, wave
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))   # `python -I` leaves this folder off the path
import narration

API = "https://api.elevenlabs.io"
SR = 24000
VOICE = "JBFqnCBsd6RMkjVDRZzb"         # George, a warm narrator from the default voices; --voices lists others
NO_CONTEXT = {"eleven_v3"}            # models that do not take previous_text / next_text
CAPS = re.compile(r"\b(?=[A-Z0-9]*[A-Z][A-Z0-9]*[A-Z])[A-Z0-9]{2,}\b")   # two capitals or more, digits allowed: BLEN, API, MP4


def key():
    k = os.environ.get("ELEVENLABS_API_KEY", "").strip()
    if not k:
        sys.exit("ELEVENLABS_API_KEY is not set. Add `export ELEVENLABS_API_KEY=...` to your shell profile "
                 "and restart Claude Code, or record with the local voice (tts.py).")
    return k


class NoRedirect(urllib.request.HTTPRedirectHandler):
    """urllib sends the headers on to wherever a redirect points, and one of them is the key."""
    def redirect_request(self, *args):
        return None


OPEN = urllib.request.build_opener(NoRedirect).open


def call(method, path, body=None):
    req = urllib.request.Request(API + path, method=method, data=json.dumps(body).encode() if body else None,
                                 headers={"xi-api-key": key(), "Content-Type": "application/json", "Accept": "application/json"})
    for attempt in range(4):
        try:
            with OPEN(req, timeout=300) as r:
                return json.load(r)
        except urllib.error.HTTPError as err:
            detail = err.read().decode("utf-8", "replace")[:400]
            if err.code == 401:
                sys.exit("ElevenLabs refused the key (401). Check ELEVENLABS_API_KEY.")
            if err.code in (429, 500, 502, 503, 504) and attempt < 3:
                print(f"ElevenLabs answered {err.code}; trying again in {2 ** attempt} s", flush=True)
                time.sleep(2 ** attempt); continue
            raise RuntimeError(f"ElevenLabs answered {err.code}: {detail}") from None


def list_voices():
    for v in call("GET", "/v1/voices").get("voices", []):
        labels = ", ".join(f"{k} {x}" for k, x in (v.get("labels") or {}).items())
        print(f"{v['voice_id']}  {v.get('name', '')}  ({v.get('category', '')}; {labels})")


def speak(text, a, prev_text, next_text):
    """One request: PCM audio (24 kHz, 16-bit, mono) and the start and end time of each character."""
    body = {"text": text, "model_id": a.model, "seed": a.seed}
    if a.model not in NO_CONTEXT:
        if prev_text: body["previous_text"] = prev_text
        if next_text: body["next_text"] = next_text
    try:
        r = call("POST", f"/v1/text-to-speech/{a.voice}/with-timestamps?output_format=pcm_24000", body)
    except RuntimeError as err:
        if "previous_text" not in body and "next_text" not in body or not re.search(r"previous_text|next_text|stitch", str(err)):
            raise
        print(f"{a.model} does not take the text around a scene; recording the scene on its own", flush=True)
        body.pop("previous_text", None); body.pop("next_text", None)
        r = call("POST", f"/v1/text-to-speech/{a.voice}/with-timestamps?output_format=pcm_24000", body)
    al = r["alignment"]
    if "".join(al["characters"]) != text:
        raise RuntimeError("the alignment does not match the text that was sent; cues cannot be placed")
    return base64.b64decode(r["audio_base64"]), al["character_start_times_seconds"], al["character_end_times_seconds"]


def cues_for(sents, starts, ends, offset):
    """Sentence k starts at its first character and ends at its last, in the joined text. Each
    sentence also keeps the times of its words, for visuals that react inside a sentence."""
    out, pos = [], 0
    for s in sents:
        words = [{"word": m.group(0), "start": round(offset + starts[pos + m.start()], 3), "end": round(offset + ends[pos + m.end() - 1], 3)}
                 for m in re.finditer(r"\S+", s)]
        out.append({"start": words[0]["start"], "end": words[-1]["end"], "words": words})
        pos += len(s) + 1
    return out


def main():
    p = argparse.ArgumentParser()
    p.add_argument("script", nargs="?"); p.add_argument("out", nargs="?")
    p.add_argument("--voices", action="store_true", help="list the voices this key can use, then stop")
    p.add_argument("--voice", default=VOICE); p.add_argument("--model", default="eleven_v4")
    p.add_argument("--say", help="JSON list of [regex, replacement]: respelling for the voice only")
    p.add_argument("--seed", type=int, default=7, help="the same seed gives a close second recording")
    p.add_argument("--only", help="scene keys to record again, comma separated")
    p.add_argument("--lead", type=float, default=0.4, help="seconds of silence before a scene's speech")
    p.add_argument("--tail", type=float, default=0.9, help="seconds of silence after it")
    p.add_argument("--dry-run", action="store_true", help="print what would be sent and its size; send nothing")
    p.add_argument("--caps-checked", action="store_true", help="the all-caps words left in the text are acronyms to spell out")
    a = p.parse_args()
    if a.voices:
        return list_voices()
    if not (a.script and a.out):
        p.error("give <script.md> and <out dir>, or --voices")
    if not a.dry_run:
        key()
    SAY = narration.load_say(a.say)
    SCENES = narration.scenes(a.script)
    KEYS = [sc["key"] for sc in SCENES]
    ONLY = set(a.only.split(",")) if a.only else None
    if ONLY and ONLY - set(KEYS):
        sys.exit(f"--only names scenes that are not in the script: {', '.join(sorted(ONLY - set(KEYS)))}")
    OUT = Path(a.out); OUT.mkdir(parents=True, exist_ok=True)
    engine = f"elevenlabs/{a.model}/{a.voice}"

    old = json.loads((OUT / "timing.json").read_text()) if (OUT / "timing.json").exists() else {}
    timing = {k: old[k] for k in KEYS if k in old}

    def save():
        tmp = OUT / "timing.json.part"
        tmp.write_text(json.dumps({k: timing[k] for k in KEYS if k in timing}, indent=1))
        tmp.replace(OUT / "timing.json")

    # The voice gets each sentence as respelled by say.json; captions keep the script's spelling.
    said = {sc["key"]: [" ".join(narration.spoken(s, SAY).split()) for s in sc["sentences"]] for sc in SCENES}
    for sc in SCENES:
        for s, x in zip(sc["sentences"], said[sc["key"]]):
            if not x:
                sys.exit(f"say.json leaves nothing to say for this sentence of {sc['key']}: {s!r}")
    todo = [sc for sc in SCENES if sc["sentences"] and (not ONLY or sc["key"] in ONLY)]
    caps = {}                          # word -> the scenes that say it
    for sc in todo:
        for w in dict.fromkeys(CAPS.findall(" ".join(said[sc["key"]]))):
            caps.setdefault(w, []).append(sc["key"])
    if caps:
        print("all-caps words the voice gets as written; it may read each as a word or spell it out:")
        for w, ks in caps.items():
            print(f"  {w}  ({', '.join(ks)})")
        print("For a word, add a say.json respelling, such as [\"\\\\bBLEN\\\\b\", \"Blen\"]. An acronym stays as it is.")
    if a.dry_run:
        n = sum(len(" ".join(said[sc["key"]])) for sc in todo)
        for sc in todo:
            print(f"{sc['key']}  {' '.join(said[sc['key']])}")
        print(f"would send {len(todo)} scenes, {n} characters, to {engine}; nothing sent")
        return
    if caps and not a.caps_checked:
        sys.exit("Nothing sent. Decide each word above, then run again with --caps-checked.")
    chars = 0
    for n, sc in enumerate(SCENES):
        k = sc["key"]
        if ONLY and k not in ONLY: continue
        if not sc["sentences"]:
            pcm, cues = b"\0\0" * int(sc["hold"] * SR), []
        else:
            text = " ".join(said[k])
            # the nearest narrated scene on each side; a silent scene between does not break the flow
            prev_text = next((" ".join(said[x["key"]]) for x in reversed(SCENES[:n]) if x["sentences"]), "")
            next_text = next((" ".join(said[x["key"]]) for x in SCENES[n + 1:] if x["sentences"]), "")
            audio, starts, ends = speak(text, a, prev_text, next_text)
            chars += len(text)
            spoken_cues = cues_for(said[k], starts, ends, a.lead)
            cues = [{"text": s, **c} for s, c in zip(sc["sentences"], spoken_cues)]
            pcm = b"\0\0" * int(a.lead * SR) + audio + b"\0\0" * int(a.tail * SR)
        with wave.open(str(OUT / f"{k}.wav"), "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm)
        timing[k] = {"title": sc["title"], "duration": round(len(pcm) / 2 / SR, 3), "cues": cues, "voice": engine}
        save()
        print(k, round(len(pcm) / 2 / SR, 1), len(cues) if cues else f"silent {sc['hold']:g} s", flush=True)

    # Only after a recording that worked: drop scenes that are no longer in the script.
    for f in sorted(OUT.glob("s*.wav")):
        if re.fullmatch(r"s\d+", f.stem) and f.stem not in KEYS:
            f.unlink(); print(f"{f.stem} removed: no such scene in the script now", flush=True)
    save()
    missing = [k for k in KEYS if k not in timing]
    if missing:
        print("not recorded yet:", ", ".join(missing), "(record them before combine.py)")
    stale = [sc["key"] for sc in SCENES if sc["key"] in timing and [c["text"] for c in timing[sc["key"]]["cues"]] != sc["sentences"]]
    if stale:
        print("recorded from older wording, record again:", ",".join(stale), "(--only " + ",".join(stale) + ")")
    mixed = sorted({timing[k].get("voice", "kokoro") for k in timing if timing[k]["cues"]})
    if len(mixed) > 1:
        print("scenes were recorded with different voices:", ", ".join(mixed), "- record them all with one voice")
    print("total", round(sum(v["duration"] for v in timing.values()), 1), "characters sent", chars, "voice", engine)


if __name__ == "__main__":
    main()
