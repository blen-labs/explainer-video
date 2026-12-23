# The voice

Two engines write the same files (`audio/sNN.wav`, `audio/timing.json`), so the rest of the chain
does not change:

| | ElevenLabs (`tts_elevenlabs.py`) | Kokoro (`tts.py`) |
| --- | --- | --- |
| When | `ELEVENLABS_API_KEY` is set and the user agrees that the text goes to ElevenLabs | no key, or the user wants nothing sent out |
| Sound | one request per scene: the voice carries its intonation across sentences | up to three sentences per call, pauses found by silence |
| Setup | the key, nothing to install | a Python environment and a 326 MB model |
| Pronunciation check | none: ask the user to listen at names and numbers | `phonemes.py` |
| Cost | the user's ElevenLabs plan, about 1,200 characters for a 75-second video | none |

## ElevenLabs

The key comes from the `ELEVENLABS_API_KEY` environment variable only, as ElevenLabs' own tools
read it. The user adds `export ELEVENLABS_API_KEY=...` to their shell profile (for example
`~/.zshrc`) and restarts Claude Code. Never ask for the key in chat, and never put it in a command,
a file, or a log.

```bash
test -n "$ELEVENLABS_API_KEY" && echo set                       # is there a key? prints no key
python3 S/scripts/tts_elevenlabs.py --voices                     # the voices this key can use
python3 S/scripts/tts_elevenlabs.py P/script.md P/audio --say P/build/say.json --dry-run   # the all-caps words to decide
python3 S/scripts/tts_elevenlabs.py P/script.md P/audio --say P/build/say.json --caps-checked
python3 S/scripts/tts_elevenlabs.py P/script.md P/audio --say P/build/say.json --caps-checked --only s08
```

- Each scene is one request to `/v1/text-to-speech/{voice}/with-timestamps`. The answer gives the
  time of every character, so each sentence's start and end are exact. The text of the narrated
  scenes before and after goes with the request (`previous_text`, `next_text`), so scenes join
  smoothly; a model that does not take it (`eleven_v3`) is recorded scene by scene.
- `--model` defaults to `eleven_v4`, which ElevenLabs recommends for video narration;
  `eleven_multilingual_v2` is steadier for long text. `--voice` takes a voice id from `--voices`;
  the default is George, a warm narrator from ElevenLabs' default voices. `--seed` (default 7)
  makes a second recording close to the first.
- Scenes have 0.4 s of silence before the speech and 0.9 s after (`--lead`, `--tail`), so a scene
  change is a short breath, not dead air. Each sentence in `timing.json` also keeps the times of
  its words.
- `--dry-run` prints the exact text of each scene and the number of characters a recording would send, and
  sends nothing. Show that text to the user when you ask. A full recording sends every narrated scene again; use `--only` for one scene.
- A busy or failing service (429, 5xx) is tried again up to three times.
- `timing.json` records the engine, model, and voice of each scene. The script warns when scenes
  were recorded with different voices: record them all again with one.
- `say.json` respellings apply, as for Kokoro. Captions keep the script's spelling.
- All-caps words: the script lists each one the voice would get as written (BLEN, API, MP4), with
  its scenes, in `--dry-run` too. A voice may read one as a word or spell it out, so a recording
  stops until you decide: respell a word in `say.json` (`["\\bBLEN\\b", "Blen"]`), leave an
  acronym, then run again with `--caps-checked`.
- Errors: a refused key stops with a message; any other error prints ElevenLabs' answer, never the
  key.

## Kokoro

Kokoro runs locally with `kokoro-onnx`. Nothing is sent to a service.

## Environment

The packages are pinned in `scripts/requirements-tts.txt` (13 packages, the full set, so install
with no dependency resolution). Tested with Python 3.14 on macOS (Apple silicon).

```bash
uv venv --python 3.14 VENV
uv pip install --python VENV/bin/python --only-binary :all: --no-deps --require-hashes -r S/scripts/requirements-tts.lock
uv pip freeze --python VENV/bin/python | diff - S/scripts/requirements-tts.txt     # must print nothing
```

Installing packages is a download. Ask first. Wheels only (`--only-binary :all:`), so no package
runs a build script. Before you change a pin, check the new versions for known vulnerabilities.

## Model

`scripts/fetch_voice.sh <dir> --yes` downloads two files from Hugging Face at a pinned revision and
checks their SHA-256:

| File | Size | Source |
| --- | --- | --- |
| `model.onnx` | 325,532,232 bytes | `onnx-community/Kokoro-82M-v1.0-ONNX`, `onnx/model.onnx` |
| `af_heart.bin` | 522,240 bytes | the same repository, `voices/af_heart.bin` |

State those three things to the user and get a yes before each download. Ask in the same question
whether to keep the model until the video is accepted: deleting it after each recording means a
326 MB download for every correction. Put the model in its own folder, away from scripts, and run
everything that reads it with `python -I`.

`af_heart` is a female American English voice. `fetch_voice.sh <dir> --voice <name> --yes` adds another one
(0.5 MB, the same question first): `af_bella` (female) or `am_michael` (male). Any other is another file from the
same repository (`voices/<name>.bin`): add its checksum to `fetch_voice.sh` before you use it. Then pass
`--voice <name>` to `tts.py`, or set `voice.name` in a film's `score.json`.

## Pronunciation: print, read, respell, print again

You cannot hear the result, so the phoneme print is your check.

```bash
VENV/bin/python -I S/scripts/phonemes.py P/script.md --say P/build/say.json "any extra phrase"
```

It prints three parts. First, each risky token of the narration (capitals inside a word, all
capitals, numbers, digits next to letters such as `10ms` or `v2`, currency, percentages, symbols
such as `and/or`, contractions) as written, as sent to the voice, and as phonemes. Second, every
sentence that `say.json` changes, as sent to the voice and as phonemes: a rule that spans several
words, or that depends on the words around it, shows only there. Third, the capital forms still
left in the spoken text. Read every line:

- A product name with capitals inside is often read letter by letter at the capital. Respell it
  as the word people say.
- An acronym that is spelled out usually reads right as it is. Check before you respell: letters
  separated by spaces can go wrong, for example a leading "A" becomes the article.
- Plain words often read right where a "helpful" respelling does not. Test the plain form first.
- Numbers with separators and decimals read right; a sentence must still not start with a digit.
- Units and symbols often do not: `$5` reads as "dollar five" and `10ms` as "ten M S". Write
  them out in the script ("five dollars", "10 milliseconds") or respell them.

`build/say.json` is a list of `[regular expression, replacement]` pairs, applied in order to the
text sent to the voice only:

```json
[
  ["\\bnginx\\b", "engine x"],
  ["\\bSQLite\\b", "S Q lite"]
]
```

After each change, print again. Keep the script and the captions in the correct spelling.

## Flow

`tts.py` speaks up to three consecutive sentences (300 characters) in one call, so the voice sets
its own pauses, then finds those pauses to time each sentence. A chunk is accepted only when the
pauses found equal the sentence count minus one and sit where the text lengths say they should;
otherwise that chunk is spoken one sentence at a time. Its last line reports
`{'chunks': n, 'single': n, 'fallback': n}`.

- `--speed` (default 1.0) and `--gap` (seconds between chunks, default 0.55) are arguments.
- To see the pacing, print the gaps between `end` and the next `start` in `audio/timing.json`.
  Gaps near half a second sound like speech; a second or more between every sentence sounds read.
- What you can measure: gaps, sentence lengths, sound level. What you cannot: whether it sounds
  natural. Say so, and give the user times to listen at.

## Third-party licences

The skill installs or calls these; it does not bundle them. The licences below were read from each
package or model card when this skill was written; confirm them at the source before you
redistribute a derived work.

| Component | Licence | Where it is stated |
| --- | --- | --- |
| Kokoro model weights (`onnx-community/Kokoro-82M-v1.0-ONNX`) | Apache-2.0 | the model card on Hugging Face |
| `kokoro-onnx` | MIT | the `LICENSE` file in the package |
| `phonemizer` | GPL-3.0-or-later | the package metadata |
| eSpeak NG (the library inside `espeakng-loader`) | GPL-3.0-or-later | the eSpeak NG project; the loader package states no licence of its own |
| ONNX Runtime | MIT | the package metadata |
| NumPy | BSD-3-Clause and others | the package metadata |
| Takumi (`@takumi-rs/core`, the renderer) | MIT OR Apache-2.0 | the package metadata |
| The bundled fonts (`fonts/`) | SIL Open Font License 1.1 | `OFL.txt` in each font folder (from the Fontsource packages) |
| FFmpeg | LGPL or GPL, by build | `ffmpeg -version` (a build with `--enable-gpl` is GPL) |

`phonemizer` and eSpeak NG are copyleft. The skill's own scripts are MIT and only call them at run
time, in the user's own environment.
