# explainer-video

A Claude Code skill that makes a narrated explainer video with motion graphics. You give Claude the
material; it writes a script, builds an HTML page whose animations follow the narration sentence by
sentence, records a local text-to-speech voice (Kokoro), and renders an MP4 with captions.
The voice and the render run on your machine, with no API keys and no upload. Claude reads your
material and writes the script, so the material goes to Claude as in any other session.

The skill is in [`skills/make`](skills/make). This repository is a Claude Code
plugin; you install it from the BLEN marketplace.

## Install

In Claude Code:

```text
/plugin marketplace add blencorp/claude-plugins
/plugin install explainer-video@blencorp
```

The command is then `/explainer-video:make`, and Claude also uses the skill by itself when you ask
for an explainer video.

## Use

Ask for the video in your own words, for example:

> Make a three-minute explainer video of this design document for the team.

Claude then works in this order: facts and sources, script, picture with provisional timing,
pronunciation check, recording, render, and a check of the final file. It asks before each download.

## What you get

- An MP4 in 1080p with captions and a chapter for each scene, a 720p copy, the `.srt`, and a poster
  image of the title frame
- A script and a sources file, so each number in the video can be traced
- A scene progress bar, and your accent colour and logo with one command (`theme.py`)
- A pacing report of the recording: words per minute, pauses, and sentences that are too long
- Checks the agent runs before it reports: layout, captions, pronunciation as phonemes, and frames
  from the final file

## What it needs

- `python3`, `node`, and `ffmpeg`
- Playwright 1.48 or later, with Chromium
- For the voice: a Python environment with the packages pinned in
  [`requirements-tts.lock`](skills/make/scripts/requirements-tts.lock) (versions and hashes), and the Kokoro
  model (about 326 MB, fetched at a pinned revision with a checksum, only after you say yes)

Tested on macOS (Apple silicon) and Linux (x86_64), with Python 3.14, Node 22, and FFmpeg 6.

## What is in the skill

| Path | Content |
| --- | --- |
| `SKILL.md` | The method and its rules |
| `references/` | Every command in order, the voice, and the scene generator |
| `scripts/` | The narration parser, timing, recording, phoneme print, render, layout check, caption check, join |
| `assets/` | The page runtime: `cue.js` and a base `style.css` |
| `example/` | A complete small video: script, generator, respelling list |

## Try the example without a voice

```bash
S=skills/make; W=$(mktemp -d); mkdir -p $W/scenes && cp $S/assets/* $W/scenes/
python3 $S/scripts/prov_timing.py $S/example/script.md $W/prov.json
python3 $S/scripts/combine.py $W/prov.json $W/all.json
python3 $S/example/gen_example.py $W/scenes/page.html $W/all.json $W/prov.json
node $S/scripts/render.js $W/scenes/page.html $W/all.json $W/stills stills "$(python3 $S/scripts/times.py $W/all.json)"
```

The last command needs Playwright. If it is not installed in the current folder, install it
(`npm i playwright && npx playwright install chromium`) or set `PLAYWRIGHT_PATH` to an installed
`playwright` package.

## Evals

Two test cases for `claude plugin eval` are in [`evals/`](evals), outside the skill so the agent
under test cannot read them. The cases write files and run the scripts, so grant those tools, and
let the fix case build its starting project with its scaffold script:

```bash
claude plugin eval . --allow-tools Write Edit Bash --scaffold
```

Bash runs inside Claude Code's sandbox: on Linux install `bubblewrap` and `socat` first. Each run
is a real model call on your account.

## What the agent cannot check

The agent cannot hear. It checks pronunciation as phonemes before it records, and it tells you
where to listen. A person must listen to the final video.

## Security

The plugin has no hooks, the page it renders is offline, and each download is pinned and checked.
See [SECURITY.md](SECURITY.md).

## License

[MIT](LICENSE). The skill installs or calls third-party tools and does not bundle them; they keep
their own licenses, and two of them (`phonemizer`, eSpeak NG) are GPL. See
[Third-party licences](skills/make/references/voice.md#third-party-licences).
