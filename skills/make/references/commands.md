# Commands

`S` is this skill's base directory; `P` is the project folder. Tools needed: `python3`, `node`,
`ffmpeg`, Playwright 1.48 or later with Chromium, and for the voice a Python environment with the pinned
packages. Install nothing and download nothing before the user says yes.

```bash
# one time for a project
mkdir -p P/build P/scenes P/audio && cp S/assets/cue.js S/assets/style.css P/scenes/
cp S/example/gen_example.py P/build/gen.py          # then replace the scenes
echo '[]' > P/build/say.json
python3 S/scripts/theme.py P/scenes --accent '#1f5fd0' --logo path/to/logo.png   # optional: brand colour and logo

# picture with provisional timing (no voice)
python3 S/scripts/prov_timing.py P/script.md P/prov.json
python3 S/scripts/combine.py P/prov.json P/prov-all.json
python3 P/build/gen.py P/scenes/page.html P/prov-all.json P/prov.json     # prints the cue table
T=$(python3 S/scripts/times.py P/prov-all.json)
node S/scripts/check.js P/scenes/page.html P/prov-all.json "$T"
node S/scripts/render.js P/scenes/page.html P/prov-all.json P/stills stills "$T"

# pronunciation, then the recording (see voice.md for the environment and the model)
VENV/bin/python -I S/scripts/phonemes.py P/script.md --say P/build/say.json
VENV/bin/python -I S/scripts/tts.py P/script.md MODEL_DIR P/audio --say P/build/say.json
VENV/bin/python -I S/scripts/tts.py P/script.md MODEL_DIR P/audio --say P/build/say.json --only s08   # one scene again
python3 S/scripts/pacing.py P/audio/timing.json                         # words per minute, pauses, long sentences

# final page, render, join
python3 S/scripts/combine.py P/audio/timing.json P/all.json
python3 P/build/gen.py P/scenes/page.html P/all.json P/audio/timing.json
node S/scripts/check.js P/scenes/page.html P/all.json "$(python3 S/scripts/times.py P/all.json)"
node S/scripts/render.js P/scenes/page.html P/all.json P/video video
python3 S/scripts/srt.py P/audio/timing.json P/captions.srt
bash S/scripts/mux.sh P/video/video.mp4 P/audio P/captions.srt P/My-video    # also chapters and My-video-poster.png

# checks on the final file
python3 S/scripts/capcheck.py P/script.md P/captions.srt
python3 S/scripts/capcheck.py P/script.md P/My-video.from-mp4.srt
python3 S/scripts/frames.py P/all.json P/My-video.mp4 P/frames       # then look at every sheet
```

- `render.js` and `check.js` find Playwright in the folder you run them from (`npm i playwright`
  there), or at `$PLAYWRIGHT_PATH`. `npx playwright install chromium` downloads a browser: ask first.
- A 10-minute video renders in about 5 minutes; run it in the background.
- The example: use `S/example/script.md`, `S/example/gen_example.py`, and `S/example/say.json` in
  place of the project files.
