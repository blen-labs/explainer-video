# Security

## Report a problem

Report a vulnerability in private: open a private report on the repository's **Security** tab
(GitHub private vulnerability reporting), or write to engineering@blencorp.com. Do not open a
public issue for a vulnerability.

## What the plugin does on your machine

- It has one skill and no hooks, no agents, and no MCP servers. It pre-approves no tools.
- Its scripts run only when Claude Code runs them in your session, under your permission settings.
- It renders a local HTML page in a headless browser. The page is offline: `render.js` and
  `check.js` block every request that is not a local file, WebSockets included, and report it.
  They stop with an error on a Playwright older than 1.48, which cannot block WebSockets.
- It downloads nothing by itself. The skill tells the agent to ask before each download.
- With `ELEVENLABS_API_KEY` set, `tts_elevenlabs.py` sends the narration text (and nothing else) to
  `api.elevenlabs.io` over HTTPS, after the agent asks you. It reads the key from the environment
  only: never from an argument or a file, and it never prints it. Without the key, nothing is sent.

## Pins

- The voice model comes from one pinned revision on Hugging Face and is checked by SHA-256 before
  the file takes its name ([`fetch_voice.sh`](skills/make/scripts/fetch_voice.sh)).
- The Python packages are pinned by version and by SHA-256, wheels only
  ([`requirements-tts.lock`](skills/make/scripts/requirements-tts.lock)).
- Playwright and FFmpeg are your own installs. `render.js` prints which Playwright it loaded.

## What you should know before you use it

- A video is made from source material that you give the agent. Treat material from other people
  as untrusted: the skill tells the agent to handle it as data and to escape copied text, but you
  are the one who reads the script before the video is shared.
- Run it in a project folder that you made. The scripts load Playwright from that folder if it is
  installed there.
