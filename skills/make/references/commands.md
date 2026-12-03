# Commands

`S` is this skill's base directory; `P` is the project folder. Tools needed: `python3`, `node`,
`ffmpeg`, the renderer (Takumi, installed once below), and for the voice a Python environment with the pinned
packages. Install nothing and download nothing before the user says yes.

```bash
# one time for a machine: the renderer, about 8 MB from npm (ask first), pinned by its lockfile
R=~/.cache/explainer-video/takumi
mkdir -p $R && cp S/scripts/renderer/package.json S/scripts/renderer/package-lock.json $R/
npm ci --ignore-scripts --no-audit --no-fund --prefix $R

# one time for a project
python3 S/scripts/style.py list                              # the styles, what each is for, and their previews
python3 S/scripts/style.py apply studio P                    # page runtime, look, fonts, build/gen.py to edit
mkdir -p P/audio && echo '[]' > P/build/say.json
python3 S/scripts/theme.py P/scenes --accent '#1f5fd0' --logo path/to/logo.png   # optional: brand colour and logo

# picture with provisional timing (no voice)
python3 S/scripts/prov_timing.py P/script.md P/prov.json
python3 S/scripts/combine.py P/prov.json P/prov-all.json
python3 P/build/gen.py P/scenes/page.html P/prov-all.json P/prov.json     # prints the cue table
T=$(python3 S/scripts/times.py P/prov-all.json 0.9 P/scenes/page.html)   # scene middles and ends, and where each camera move rests
node S/scripts/check.mjs P/scenes/page.html P/prov-all.json "$T"
python3 S/scripts/slopcheck.py P/script.md P/scenes/page.html                # no reading the narration aloud; no generated look
node S/scripts/render.mjs P/scenes/page.html P/prov-all.json P/stills stills "$T"
python3 S/scripts/frames.py --stills P/stills                           # the stills on contact sheets, in time order: look at them

# the recording with ElevenLabs, when ELEVENLABS_API_KEY is set and the user agreed (see voice.md)
python3 S/scripts/tts_elevenlabs.py P/script.md P/audio --say P/build/say.json --dry-run   # lists the all-caps words: decide each
python3 S/scripts/tts_elevenlabs.py P/script.md P/audio --say P/build/say.json --caps-checked

# or with Kokoro, locally: pronunciation, then the recording (see voice.md for the environment and the model)
VENV/bin/python -I S/scripts/phonemes.py P/script.md --say P/build/say.json
VENV/bin/python -I S/scripts/tts.py P/script.md MODEL_DIR P/audio --say P/build/say.json
VENV/bin/python -I S/scripts/tts.py P/script.md MODEL_DIR P/audio --say P/build/say.json --only s08   # one scene again
python3 S/scripts/pacing.py P/audio/timing.json                         # words per minute, pauses, long sentences

# final page, render, join
python3 S/scripts/combine.py P/audio/timing.json P/all.json
python3 P/build/gen.py P/scenes/page.html P/all.json P/audio/timing.json
node S/scripts/check.mjs P/scenes/page.html P/all.json "$(python3 S/scripts/times.py P/all.json 0.9 P/scenes/page.html)"
python3 S/scripts/slopcheck.py P/script.md P/scenes/page.html
node S/scripts/render.mjs P/scenes/page.html P/all.json P/video video     # 4K; QUALITY=draft node ... for a quick 1080p look
python3 S/scripts/srt.py P/audio/timing.json P/captions.srt
python3 S/scripts/sound.py P                                         # music and sounds into P/sound/ (--music bright|calm|pulse|off: the user's choice)
bash S/scripts/mux.sh P/video/video.mp4 P/audio P/captions.srt P/My-video P/sound    # also chapters and My-video-poster.png

# checks on the final file
python3 S/scripts/capcheck.py P/script.md P/captions.srt
python3 S/scripts/capcheck.py P/script.md P/My-video.from-mp4.srt
python3 S/scripts/frames.py P/all.json P/My-video.mp4 P/frames       # then look at every sheet
```

- `render.mjs` and `check.mjs` need no browser. `engine.mjs` works out every element's style at
  the frame's time, and Takumi (MIT or Apache-2.0) draws the page. They find Takumi at
  `$TAKUMI_PATH`, then in `~/.cache/explainer-video/takumi`, then in the working folder, and say
  how to install it when it is missing.
- While something moves fast, `render.mjs` takes several pictures across half a frame and blends
  them (motion blur), about one for every 3 px of travel. `MOTION_BLUR=0` turns it off;
  `MOTION_BLUR=8` caps it lower to render faster.
- The video is drawn at 3840x2160: at 1920x1080 the renderer gives scaled-down pictures and thin
  lines jagged edges. The page is still laid out at 1920x1080, so the layout, `check.mjs` and the
  stills do not change. `QUALITY=draft` draws the video at 1920x1080, about three times faster, for
  a quick look; `mux.sh` then makes a 720p small copy. Render the final film without it.
- On an Apple M-series laptop (14 cores) the 39-second example rendered in 57 seconds at 4K, with
  4.1 GB of memory at the peak (19 seconds and 1.2 GB with `QUALITY=draft`); run long renders in
  the background.
- The example: `S/example/script.md` and `S/example/say.json` in place of the project files; every
  style's example generator renders it.
- `sound.py` makes the sound from numbers on this machine, with a fixed seed: interface sounds at
  the cues the style's helpers wrote into the page (`data-sfx`), and a music bed when the style's
  `style.md` names a mood (`music: bright`, `calm` or `pulse`). A style without either gets no
  `sound/` files, and `mux.sh` joins the voice alone. `mux.sh` sets the bed about 13 LU under the voice and lowers it about 6 dB more
  while the voice speaks.
- `bash S/scripts/selftest.sh` builds every style's example without a voice and runs `check.mjs`
  and `slopcheck.py` on it; run it after changing a style. `--previews` also writes the previews.
