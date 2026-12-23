# explainer-video

[![ci](https://github.com/blen-labs/explainer-video/actions/workflows/ci.yml/badge.svg)](https://github.com/blen-labs/explainer-video/actions/workflows/ci.yml)

A Claude Code plugin that directs and makes a video from one line: a Reel, a Short, a launch film, an
explainer, a release teaser. There is no theme to pick. Claude finds an idea for your subject, writes new
code that draws that film's own world, records a voice, makes the sounds, and times all of it to the words.
The render runs on your machine, with no browser. The voice is ElevenLabs when you have a key, or a local
voice (Kokoro) with no key and no upload.

## Install

In Claude Code:

```text
/plugin marketplace add blencorp/claude-plugins
/plugin install explainer-video@blencorp
```

The command is then `/explainer-video:make`, and Claude also uses the skill by itself when you ask
for a video.

## Use

Say what the video is about. One line is enough, and so is nothing: with no words after the command, the film
is about what you were just working on.

```text
/explainer-video:make a reel that launches our new search
/explainer-video:make a short: why manhole covers are round
/explainer-video:make a wide 15-second teaser for this release, no narrator
```

Claude decides the size, the length and the look, tells you what it decided, and shows you a few finished
frames before the slow part. It asks before each download, before your words go to ElevenLabs, and before it
uses any tool that costs money.

Then talk to it as you would to a person: "make the hook bigger", "slower at the end". It changes only that
part, and shows you which seconds are different.

It checks its own film: still stretches, a slow start, text that is too small, too faint or under an app's
buttons, a sound with nothing to see, a word that is not in the captions, and the loudness. It cannot hear.
It gives you the exact times to listen to: do that before you share the film.

### Examples

Click a clip to get the whole film with sound. The prompt behind each one, and the notes that shaped it, are in
[`docs/examples.md`](docs/examples.md): copy one and change the subject. Your film will look different, because
each film gets its own look.

| One second: how the plugin works | Release teaser: type and sound only |
| :---: | :---: |
| [![one second](docs/samples/one-second.gif)](https://github.com/blen-labs/explainer-video/releases/download/v0.5.0/example-one-second.mp4) | [![teaser](docs/samples/teaser.gif)](https://github.com/blen-labs/explainer-video/releases/download/v0.5.0/example-teaser.mp4) |

| The crew: a puppet comedy | Launch reel | Why manhole covers are round |
| :---: | :---: | :---: |
| [![crew](docs/samples/crew.gif)](https://github.com/blen-labs/explainer-video/releases/download/v0.5.0/example-crew.mp4) | [![launch](docs/samples/launch.gif)](https://github.com/blen-labs/explainer-video/releases/download/v0.5.0/example-launch.mp4) | [![manhole](docs/samples/manhole.gif)](https://github.com/blen-labs/explainer-video/releases/download/v0.5.0/example-manhole.mp4) |

### How it works

One file, `score.json`, holds the words with their times and every event. The picture, the captions, the sound
and the checks all read it, so a hit lands on its word. One agent directs each film, and another one that has
not seen the plan judges it from the frames alone. The method is in
[`references/film.md`](skills/make/references/film.md).

## Page films: studio, paper, system

Name one of these three styles first when you want a long walkthrough of screens, documents or code, in 4K
with chapters. This way of working asks you about the style, the length and the music in two short rounds:

```text
/explainer-video:make system explain how our FHIR sync works, for the new engineers
```

A style is more than colours: it decides what the camera does, what carries the meaning, and how
things move. Each clip below is from the same 40-second example script; click one to watch the
whole video with sound. These are 1080p copies made with version 0.4.0. The plugin still makes these three
styles, and now draws them in 4K.

| | |
| --- | --- |
| **studio**: a product video. Plain windows on a calm desk, a cursor that does the work, and a camera that pushes in on each action. For product updates, features, workflows. | [![studio](docs/samples/studio.gif)](https://github.com/blen-labs/explainer-video/releases/download/v0.4.0/example-studio.mp4)<br>[Watch with sound](https://github.com/blen-labs/explainer-video/releases/download/v0.4.0/example-studio.mp4) |
| **paper**: your documents on a desk. A highlighter follows the voice, and a pen circles the figure that matters. For results, reports, policy, audits. | [![paper](docs/samples/paper.gif)](https://github.com/blen-labs/explainer-video/releases/download/v0.4.0/example-paper.mp4)<br>[Watch with sound](https://github.com/blen-labs/explainer-video/releases/download/v0.4.0/example-paper.mp4) |
| **system**: the parts of a system. One request travels between them, a timer counts, and the code that matters opens with its line lit. For architecture, performance, incidents, code changes. | [![system](docs/samples/system.gif)](https://github.com/blen-labs/explainer-video/releases/download/v0.4.0/example-system.mp4)<br>[Watch with sound](https://github.com/blen-labs/explainer-video/releases/download/v0.4.0/example-system.mp4) |

In every style the screen does not read the narration aloud, and it shows the real thing (the data, the
document, the code) rather than a card about it. `slopcheck.py` checks each page for text that repeats the
narration, long blocks of text, numbered labels, and four signs of a generated look: gradient text, soft
gradients, glow and glass. To make your own style, see [`references/styles.md`](skills/make/references/styles.md).

## What you get

For a film:

- An MP4 at the size you will post (1080x1920, 1080x1350, 1080x1080 or 1920x1080), at about -14 LUFS
- With a narrator, the captions in the picture as part of the design, and as an `.srt`

For a page film:

- A 4K MP4 with chapters, a 1080p copy and a poster image, at about -16 LUFS
- The captions as a track that the viewer can turn on, and as an `.srt`
- Your accent colour and logo if you give them, and a music bed (bright, calm, pulse or none)

For both, a sources file, so each claim can be traced.

## What it needs

- `python3`, `node` (24 or later) and `ffmpeg`
- For a film, the drawing library: [`@napi-rs/canvas`](https://github.com/Brooooooklyn/canvas) (MIT), about 28 MB on
  disk from npm, pinned by [`package-lock.json`](skills/make/scripts/canvas/package-lock.json)
- For a page film, the renderer: [Takumi](https://github.com/kane50613/takumi) (MIT or Apache-2.0), about 8 MB from npm,
  pinned by [`package-lock.json`](skills/make/scripts/renderer/package-lock.json) and installed once
  with `npm ci --ignore-scripts`, only after you say yes. No browser.
- For the voice, one of:
  - **ElevenLabs** (the most natural sound): an API key in your shell profile, nothing to install.
    Add `export ELEVENLABS_API_KEY="..."` to `~/.zshrc` (or your shell's profile) and restart
    Claude Code. The narration text goes to ElevenLabs; Claude asks before the first recording.
  - **Kokoro** (local, nothing sent out): a Python environment with the packages pinned in
    [`requirements-tts.lock`](skills/make/scripts/requirements-tts.lock) (versions and hashes), and the
    Kokoro model (about 326 MB, fetched at a pinned revision with a checksum, only after you say yes). A film
    uses the version of the model that also gives the time of each word

Tested on macOS (Apple silicon) with Python 3.14, Node 24 and 26, and FFmpeg 9. On Linux (x86_64), CI checks the
layout and the text of each page style's example and runs the film engine's self-test. It does not render a
whole video.

## Contributing

Issues and pull requests are welcome. [CONTRIBUTING.md](CONTRIBUTING.md) says how to set up, check a
change, and title a pull request. Everyone who takes part follows the
[code of conduct](CODE_OF_CONDUCT.md).

## Security

The plugin runs drawing and sound code that it has just written for your film. That code runs in its own process,
with the ways to write files, start programs and read other folders taken away. This stops mistakes. It is not a
sandbox against code that is meant to do harm, so read the code of a film folder that someone else gives you
before you run it. The plugin has no hooks, and each download is pinned and checked.
See [SECURITY.md](SECURITY.md).

## License

[MIT](LICENSE), except the bundled fonts in [`skills/make/fonts`](skills/make/fonts) (IBM Plex
Sans and Mono, Newsreader, Libre Franklin), which keep their SIL Open Font License;
each folder holds its licence. The skill also installs or calls third-party tools that it does not
bundle; they keep their own licenses, and two of them (`phonemizer`, eSpeak NG) are GPL. See
[Third-party licences](skills/make/references/voice.md#third-party-licences).
