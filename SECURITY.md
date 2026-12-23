# Security

## Report a problem

Report a vulnerability in private: open a private report on the repository's **Security** tab
(GitHub private vulnerability reporting), or write to engineering@blencorp.com. Do not open a
public issue for a vulnerability.

## What the plugin does on your machine

- It has one skill, two agents (`director` makes a film, `critic` judges its frames and can only read), no hooks
  and no MCP servers. It pre-approves no tools. The agents work under your permission settings.
- Its scripts run only when Claude Code runs them in your session, under your permission settings.
- For a page film, it renders a local HTML page with no browser: `engine.mjs` computes each frame, and Takumi, a
  Rust renderer, draws it. The engine reads stylesheets, fonts, and images from the scene folder
  only: it stops on a URL, an absolute path, a path that leaves the folder, or `@import`. Scripts in
  the page do not run.
- **It runs drawing code that it has just written.** For a film (`scripts/film/`), the agent writes new
  JavaScript files, `film.mjs` for the picture and `sound.mjs` for the sound, and your machine runs them.
  That code runs in its own processes, locked in two ways:
  - Node's permission model (`node --permission`) lets it read the film's folder, the engine, the bundled
    fonts and the drawing library. It cannot write a file, start a program or a thread, or read
    anything else. On Node 25 and later it cannot open a network connection.
  - It can import only files in the film's folder. Node's built-in modules, packages, `fetch` and
    `process.env` are taken away before it loads, and your keys are never passed to its process.

  `scripts/film/selftest.mjs` tries to break out in more than ten ways, and CI runs it on each pull request.
  Think of it as a seat belt, not a sandbox: it stops mistakes, and it makes misuse harder. Node says that its
  permission model does not protect against code that is meant to do harm, and the drawing library is
  native code in the same process. Do not run a film folder from someone you do not trust without reading its `.mjs` files.
- It downloads nothing by itself. The skill tells the agent to ask before each download.
- With `ELEVENLABS_API_KEY` set, `tts_elevenlabs.py` sends the narration text (and nothing else) to
  `api.elevenlabs.io` over HTTPS, after the agent asks you. It reads the key from the environment
  only: never from an argument or a file, and it never prints it. Without the key, nothing is sent.

## Pins

- The voice model comes from one pinned revision on Hugging Face and is checked by SHA-256 before
  the file takes its name ([`fetch_voice.sh`](skills/make/scripts/fetch_voice.sh)).
- The Python packages are pinned by version and by SHA-256, wheels only
  ([`requirements-tts.lock`](skills/make/scripts/requirements-tts.lock)).
- The renderer (`@takumi-rs/core`) is pinned by version and by SHA-512 in
  [`package-lock.json`](skills/make/scripts/renderer/package-lock.json) and installed with
  `npm ci --ignore-scripts`, so no install script runs.
- The film engine's drawing library (`@napi-rs/canvas`) is pinned the same way, in
  [`canvas/package-lock.json`](skills/make/scripts/canvas/package-lock.json).
- FFmpeg is your own install.

## What you should know before you use it

- A video is made from source material that you give the agent. Treat material from other people
  as untrusted: the skill tells the agent to handle it as data and to escape copied text, but you
  are the one who reads the script before the video is shared.
- Run it in a project folder that you made. The scripts load the renderer from `$TAKUMI_PATH`,
  then from `~/.cache/explainer-video/takumi`, then from the working folder.
