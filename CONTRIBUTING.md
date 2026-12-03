# Contributing

Thank you for helping. Bug reports, fixes, new checks, and new styles are all welcome.

## Before you start

- For a bug, open an issue with the steps to reproduce it.
- For a new style or a large change, open an issue first, with a frame or a short clip of the look.
  A style is a lot of work to keep up, so we agree on it before the code.
- For a security problem, read [SECURITY.md](SECURITY.md) and report it in private.

## Set up

You need `python3`, `node`, and `ffmpeg`. The renderer is pinned by its lockfile:

```bash
npm ci --ignore-scripts --no-audit --no-fund --prefix skills/make/scripts/renderer
export TAKUMI_PATH=$PWD/skills/make/scripts/renderer
```

The voice is needed only to record; [`skills/make/references/voice.md`](skills/make/references/voice.md)
says how to set it up.

## Check your change

```bash
bash skills/make/scripts/selftest.sh              # every style's example, without a voice
bash skills/make/scripts/selftest.sh --previews   # also writes styles/<name>/preview.jpg
```

CI runs the first command on each pull request. For a change to a style or to the renderer, run
the second one, add the new previews to the pull request, and look at them: a passing check does
not show that a frame looks right. To try the skill end to end, the evals in [`evals/`](evals) run
a real model on your account; the README says how.

A style must pass `check.mjs` (layout and text size) and `slopcheck.py` (no narration on screen,
no walls of text, none of the generated look). [`references/styles.md`](skills/make/references/styles.md)
says what a style folder holds.

## Pull requests

- The title is a [Conventional Commit](https://www.conventionalcommits.org/): `feat: ...` for
  something new, `fix: ...` for a bug, `docs:`, `refactor:`, `test:`, `ci:` or `chore:` for the
  rest. We squash-merge, so the title becomes the commit on `main` and a line in the changelog.
- Keep one change in each pull request.
- Say how a reviewer can check it: the commands, and a still or a clip for anything visual.

## Releases

Maintainers merge the release pull request that the release workflow keeps open; the README's
[Releases](README.md#releases) section says what happens then.

## License

By contributing, you agree that your contribution is licensed under the [MIT License](LICENSE).
