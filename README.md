# explainer-video

A Claude Code skill that makes a narrated explainer video with motion graphics: a script in
Markdown, an HTML page whose animations follow the narration sentence by sentence, a local
text-to-speech voice (Kokoro), and an MP4 with captions. Everything runs on your machine.

The skill is in [`skills/explainer-video`](skills/explainer-video). This repository is also a
Claude Code plugin (`.claude-plugin/plugin.json`).

## Install

As a personal skill, available in every project as `/explainer-video`:

```bash
cp -R skills/explainer-video ~/.claude/skills/explainer-video
```

As a plugin, while you develop it (the skill is then `/explainer-video:explainer-video`):

```bash
claude --plugin-dir .
```

To share it with a team, list this plugin in a marketplace (a repository with
`.claude-plugin/marketplace.json`); see the Claude Code documentation on plugin marketplaces.

## What it needs

`python3`, `node`, `ffmpeg`, Playwright with Chromium, and for the voice a Python environment with
the packages pinned in `skills/explainer-video/scripts/requirements-tts.txt` and the Kokoro model
(about 326 MB, downloaded at a pinned revision with a checksum, only after you say yes).

## Try the example without a voice

```bash
S=skills/explainer-video; mkdir -p /tmp/ev/scenes && cp $S/assets/* /tmp/ev/scenes/
python3 $S/scripts/prov_timing.py $S/example/script.md /tmp/ev/prov.json
python3 $S/scripts/combine.py /tmp/ev/prov.json /tmp/ev/all.json
python3 $S/example/gen_example.py /tmp/ev/scenes/page.html /tmp/ev/all.json /tmp/ev/prov.json
node $S/scripts/render.js /tmp/ev/scenes/page.html /tmp/ev/all.json /tmp/ev/stills stills "$(python3 $S/scripts/times.py /tmp/ev/all.json)"
```

## Licence

Not chosen yet. Third-party tools the skill installs or calls keep their own licences; see
`skills/explainer-video/references/voice.md`.
