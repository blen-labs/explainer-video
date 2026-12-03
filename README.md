# explainer-video

[![ci](https://github.com/blen-labs/explainer-video/actions/workflows/ci.yml/badge.svg)](https://github.com/blen-labs/explainer-video/actions/workflows/ci.yml)

A Claude Code plugin that makes a narrated explainer video with motion graphics. You give Claude
the material; it writes the script, animates a page in step with the narration, records a voice,
and renders an MP4 with captions. The voice and the render run on your machine: no browser, no API
key, no upload.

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

If you say little, Claude reads the material and asks once: the style, who will watch, the length,
and what the video must show. It asks before each download. It checks the layout, the captions and
the pronunciation itself, but it cannot hear: listen to the video before you share it.

## Styles

A style is more than colours: it decides what the camera does, what carries the meaning, and how
things move. Each clip below is from the same 40-second example script; click one to watch the
whole video with sound.

| | |
| --- | --- |
| **studio**: a product film. Plain windows on a calm desk, a cursor that does the work, and a camera that pushes in on each action. For product updates, features, workflows. | [![studio](docs/samples/studio.gif)](https://github.com/blen-labs/explainer-video/releases/download/v0.4.0/example-studio.mp4)<br>[Watch with sound](https://github.com/blen-labs/explainer-video/releases/download/v0.4.0/example-studio.mp4) |
| **paper**: your documents on a desk. A highlighter follows the voice, and a pen circles the figure that matters. For results, reports, policy, audits. | [![paper](docs/samples/paper.gif)](https://github.com/blen-labs/explainer-video/releases/download/v0.4.0/example-paper.mp4)<br>[Watch with sound](https://github.com/blen-labs/explainer-video/releases/download/v0.4.0/example-paper.mp4) |
| **system**: the parts of a system. One request travels between them, a timer counts, and the code that matters opens with its line lit. For architecture, performance, incidents, code changes. | [![system](docs/samples/system.gif)](https://github.com/blen-labs/explainer-video/releases/download/v0.4.0/example-system.mp4)<br>[Watch with sound](https://github.com/blen-labs/explainer-video/releases/download/v0.4.0/example-system.mp4) |

Every style keeps the narration off the screen, shows the real thing (the data, the document, the
code) rather than a card about it, and has none of the generated look; `slopcheck.py` checks each
page. To make your own style, see [`references/styles.md`](skills/make/references/styles.md).

## What you get

- A 1080p MP4 with captions and chapters, a 720p copy, the `.srt`, and a poster image
- The script and a sources file, so each number in the video can be traced
- Your accent colour and logo with one command (`theme.py`)
- A music bed and sounds made on your machine, quieter while the voice speaks

## What it needs

- `python3`, `node`, and `ffmpeg`
- The renderer: [Takumi](https://github.com/kane50613/takumi) (MIT or Apache-2.0), about 8 MB from npm,
  pinned by [`package-lock.json`](skills/make/scripts/renderer/package-lock.json) and installed once
  with `npm ci --ignore-scripts`, only after you say yes. No browser.
- For the voice: a Python environment with the packages pinned in
  [`requirements-tts.lock`](skills/make/scripts/requirements-tts.lock) (versions and hashes), and the Kokoro
  model (about 326 MB, fetched at a pinned revision with a checksum, only after you say yes)

Tested on macOS (Apple silicon) with Python 3.14, Node 24, and FFmpeg 6; CI renders every style
on Linux (x86_64).

## Contributing

Issues and pull requests are welcome. [CONTRIBUTING.md](CONTRIBUTING.md) says how to set up, check a
change, and title a pull request. Everyone who takes part follows the
[code of conduct](CODE_OF_CONDUCT.md).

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
