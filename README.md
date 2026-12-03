# explainer-video

A Claude Code skill that makes a narrated explainer video with motion graphics. You give Claude the
material; it writes a script, builds an HTML page whose animations follow the narration sentence by
sentence, records a local text-to-speech voice (Kokoro), and renders an MP4 with captions. The
render needs no browser: a small Rust renderer draws each frame, with motion blur on fast moves.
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

Ask for the video in your own words, and name a style first if you know the one you want:

```text
/explainer-video:make system explain how our FHIR sync works, for the new engineers
/explainer-video:make a three-minute video of this design document for the team
```

If you type only the command, or say little, Claude reads the material and asks once, in one
question card: the style (its recommendation first), who will watch, the length, and what the
video must show. Each question has a default, so one click is enough.
Then it works in this order: facts and sources, script, picture with provisional timing,
pronunciation check, recording, render, and a check of the final file. It asks before each download.

## Styles

A style is more than colours: it decides what the camera does, what carries the meaning, and how
things move. Each one below is the same 40-second example script.

| | |
| --- | --- |
| **studio**: a product film; plain surfaces on a calm desk (a window, a prompt box, a list that ticks, a terminal), a cursor that does the work, a camera that pushes in on each action, a line drawing that grows into the first window, and a quiet music bed with interface sounds under the voice. For product updates, features, workflows. | ![studio](skills/make/styles/studio/preview.jpg) |
| **paper**: the reader's own documents on a desk; printed sheets land, a highlighter sweeps the line the voice reads, a pen circles the figure that matters and writes a short note in the margin. For results, reports, policy, audits. | ![paper](skills/make/styles/paper/preview.jpg) |
| **system**: the parts of a system on a dot-grid desk; one request travels the wires and lights its route, each part writes a log line, a timer counts while the user waits, and the code that matters opens with its line lit. For architecture, integrations, performance, incidents, PR walkthroughs. | ![system](skills/make/styles/system/preview.jpg) |

Every style follows the same rules against the generated look: the screen never reads the
narration aloud, there are no walls of text, what is shown is the real thing (the data, the
document, the code) rather than a card about it, and the look has none of the generated habits:
no gradient text, purple-to-blue light, glow, or glass. `slopcheck.py` checks the text and the look
on every page.
To make your own style, a brand or a team look, see [`references/styles.md`](skills/make/references/styles.md).

## What you get

- An MP4 in 1080p with captions and a chapter for each scene, a 720p copy, the `.srt`, and a poster
  image of the title frame
- A script and a sources file, so each number in the video can be traced
- Three styles, fonts bundled so the video looks the same on every machine, and your accent colour
  and logo with one command (`theme.py`)
- A music bed for each style and sounds at each action, made on your machine from numbers (no
  samples, no download); the music goes quieter while the voice speaks
- A pacing report of the recording: words per minute, pauses, and sentences that are too long
- Checks the agent runs before it reports: layout, captions, pronunciation as phonemes, and frames
  from the final file

## What it needs

- `python3`, `node`, and `ffmpeg`
- The renderer: [Takumi](https://github.com/kane50613/takumi) (MIT or Apache-2.0), about 8 MB from npm,
  pinned by [`package-lock.json`](skills/make/scripts/renderer/package-lock.json) and installed once
  with `npm ci --ignore-scripts`, only after you say yes. No browser.
- For the voice: a Python environment with the packages pinned in
  [`requirements-tts.lock`](skills/make/scripts/requirements-tts.lock) (versions and hashes), and the Kokoro
  model (about 326 MB, fetched at a pinned revision with a checksum, only after you say yes)

Tested on macOS (Apple silicon) with Python 3.14, Node 24, and FFmpeg 6. Release 0.3.0 was also
tested on Linux (x86_64); the browser-free renderer is not yet tested there. Takumi ships builds
for Linux x64 and arm64 (glibc and musl), macOS, and Windows.

## What is in the skill

| Path | Content |
| --- | --- |
| `SKILL.md` | The method and its rules |
| `references/` | Every command in order, the voice, and the styles, generator, and camera |
| `styles/` | The looks: each with its rules, stylesheet, scene helpers, example generator, and preview |
| `scripts/` | The narration parser, timing, recording, phoneme print, the renderer (`engine.mjs`, `render.mjs`) and layout check (`check.mjs`), caption check, slop check, join, self-test |
| `assets/` | The page runtime every style shares: `cue.js` and `base.css` |
| `fonts/` | The bundled fonts, each with its licence (SIL Open Font License) |
| `example/` | The example script that every style renders, and its respelling list |

## Try the example without a voice

```bash
S=skills/make; W=$(mktemp -d)
python3 $S/scripts/style.py apply studio $W             # or paper, system
python3 $S/scripts/prov_timing.py $S/example/script.md $W/prov.json
python3 $S/scripts/combine.py $W/prov.json $W/all.json
python3 $W/build/gen.py $W/scenes/page.html $W/all.json $W/prov.json
node $S/scripts/render.mjs $W/scenes/page.html $W/all.json $W/stills stills "$(python3 $S/scripts/times.py $W/all.json)"
```

`bash skills/make/scripts/selftest.sh` does this for every style and runs the layout and slop
checks on each.

The last command needs the renderer. Install it once (about 8 MB; the command copies the pinned
lockfile):

```bash
R=~/.cache/explainer-video/takumi; mkdir -p $R
cp skills/make/scripts/renderer/package*.json $R/ && npm ci --ignore-scripts --no-audit --no-fund --prefix $R
```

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

## Releases

Pull request titles are Conventional Commits (`feat:`, `fix:`, `docs:`, ...): a squash merge makes
the title the commit on `main`. A workflow keeps one open release pull request built from those
commits: it raises the version in `.claude-plugin/plugin.json` and adds the changes to
`CHANGELOG.md`. Before 1.0, a `feat:` raises the minor version and a `fix:` the patch. Merging the
release pull request tags `vX.Y.Z` and publishes the GitHub release; nothing is released on any
other merge. The marketplace, [blencorp/claude-plugins](https://github.com/blencorp/claude-plugins),
then opens a pull request that pins the new commit, and users get the version after that one merges.

## Security

The plugin has no hooks, the page it renders is offline, and each download is pinned and checked.
See [SECURITY.md](SECURITY.md).

## License

[MIT](LICENSE), except the bundled fonts in [`skills/make/fonts`](skills/make/fonts) (IBM Plex
Sans and Mono, Newsreader, Libre Franklin), which keep their SIL Open Font License;
each folder holds its licence. The skill also installs or calls third-party tools that it does not
bundle; they keep their own licenses, and two of them (`phonemizer`, eSpeak NG) are GPL. See
[Third-party licences](skills/make/references/voice.md#third-party-licences).
