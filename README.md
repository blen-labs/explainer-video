# explainer-video

[![ci](https://github.com/blen-labs/explainer-video/actions/workflows/ci.yml/badge.svg)](https://github.com/blen-labs/explainer-video/actions/workflows/ci.yml)

A Claude Code plugin that makes a narrated explainer video with motion graphics. You give Claude
the material; it writes the script, animates a page in step with the narration, records a voice,
and renders an MP4 with captions. The render runs on your machine, with no browser. The voice is
ElevenLabs when you have a key, or a local voice (Kokoro) with no key and no upload.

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

If you say little, Claude reads the material and asks what your line left open, in two short
rounds with its pick first in each: before the script (the style, who will watch, the length, what
it must show), and at the stills, before the slow part (record or change, the music, the voice).
Click to accept its picks, or type your own. It asks before each download. It checks the layout, the captions and
the pronunciation itself, but it cannot hear: listen to the video before you share it.

## Styles

A style is more than colours: it decides what the camera does, what carries the meaning, and how
things move. Each clip below is from the same 40-second example script; click one to watch the
whole video with sound.

| | |
| --- | --- |
| **studio**: a product video. Plain windows on a calm desk, a cursor that does the work, and a camera that pushes in on each action. For product updates, features, workflows. | [![studio](docs/samples/studio.gif)](https://github.com/blen-labs/explainer-video/releases/download/v0.4.0/example-studio.mp4)<br>[Watch with sound](https://github.com/blen-labs/explainer-video/releases/download/v0.4.0/example-studio.mp4) |
| **paper**: your documents on a desk. A highlighter follows the voice, and a pen circles the figure that matters. For results, reports, policy, audits. | [![paper](docs/samples/paper.gif)](https://github.com/blen-labs/explainer-video/releases/download/v0.4.0/example-paper.mp4)<br>[Watch with sound](https://github.com/blen-labs/explainer-video/releases/download/v0.4.0/example-paper.mp4) |
| **system**: the parts of a system. One request travels between them, a timer counts, and the code that matters opens with its line lit. For architecture, performance, incidents, code changes. | [![system](docs/samples/system.gif)](https://github.com/blen-labs/explainer-video/releases/download/v0.4.0/example-system.mp4)<br>[Watch with sound](https://github.com/blen-labs/explainer-video/releases/download/v0.4.0/example-system.mp4) |

Every style keeps the narration off the screen, shows the real thing (the data, the document, the
code) rather than a card about it, and has none of the generated look; `slopcheck.py` checks each
page. To make your own style, see [`references/styles.md`](skills/make/references/styles.md).

## What you get

- A 4K MP4 with captions and chapters, a 1080p copy to share, the `.srt`, and a poster image
- The script and a sources file, so each number in the video can be traced
- Your accent colour and logo with one command (`theme.py`)
- A music bed and sounds made on your machine, quieter while the voice speaks. Each style has a
  default; ask for the music you want ("calm music", "something upbeat", "no music") and Claude
  picks the closest mood: bright, calm, pulse, or none

## What it needs

- `python3`, `node`, and `ffmpeg`
- The renderer: [Takumi](https://github.com/kane50613/takumi) (MIT or Apache-2.0), about 8 MB from npm,
  pinned by [`package-lock.json`](skills/make/scripts/renderer/package-lock.json) and installed once
  with `npm ci --ignore-scripts`, only after you say yes. No browser.
- For the voice, one of:
  - **ElevenLabs** (the most natural sound): an API key in your shell profile, nothing to install.
    Add `export ELEVENLABS_API_KEY="..."` to `~/.zshrc` (or your shell's profile) and restart
    Claude Code. The narration text goes to ElevenLabs; Claude asks before the first recording.
  - **Kokoro** (local, nothing sent out): a Python environment with the packages pinned in
    [`requirements-tts.lock`](skills/make/scripts/requirements-tts.lock) (versions and hashes), and the
    Kokoro model (about 326 MB, fetched at a pinned revision with a checksum, only after you say yes)

Tested on macOS (Apple silicon) with Python 3.14, Node 24, and FFmpeg 6; CI renders every style
on Linux (x86_64).

## Contributing

Issues and pull requests are welcome. [CONTRIBUTING.md](CONTRIBUTING.md) says how to set up, check a
change, and title a pull request. Everyone who takes part follows the
[code of conduct](CODE_OF_CONDUCT.md).

## Security

The plugin has no hooks, the page it renders is offline, and each download is pinned and checked.
See [SECURITY.md](SECURITY.md).

## License

[MIT](LICENSE), except the bundled fonts in [`skills/make/fonts`](skills/make/fonts) (IBM Plex
Sans and Mono, Newsreader, Libre Franklin), which keep their SIL Open Font License;
each folder holds its licence. The skill also installs or calls third-party tools that it does not
bundle; they keep their own licenses, and two of them (`phonemizer`, eSpeak NG) are GPL. See
[Third-party licences](skills/make/references/voice.md#third-party-licences).
