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

For the film engine, install its drawing library the same way and run its self-test:

```bash
npm ci --ignore-scripts --no-audit --no-fund --prefix skills/make/scripts/canvas
CANVAS_PATH=$PWD/skills/make/scripts/canvas node skills/make/scripts/film/selftest.mjs
```

CI runs the first command and the film self-test on each pull request. For a change to a style or to the renderer, run
the second one, add the new previews to the pull request, and look at them: a passing check does
not show that a frame looks right. To try the skill end to end, run the [evals](#evals).

A style must pass `check.mjs` (layout and text size) and `slopcheck.py` (no narration on screen,
no walls of text, none of the generated look). [`references/styles.md`](skills/make/references/styles.md)
says what a style folder holds.

## How the skill is laid out

| Path | Content |
| --- | --- |
| `SKILL.md` | How a film is made, and when to use the page method instead |
| `references/film.md`, `references/page-film.md` | The two methods |
| `scripts/film/` | The film engine: score, drawing kit, sound kit, the locked worker, checks, mix, self-test |
| `../../agents/` | The director and the critic |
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

## Evals

Three test cases for `claude plugin eval` are in [`evals/`](evals), outside the skill so the agent
under test cannot read them. The cases write files and run the scripts, so grant those tools, and
let the fix case build its starting project with its scaffold script:

```bash
claude plugin eval . --allow-tools Write Edit Bash --scaffold
```

Bash runs inside Claude Code's sandbox: on Linux install `bubblewrap` and `socat` first. Each run
is a real model call on your account.

## Pull requests

- The title is a [Conventional Commit](https://www.conventionalcommits.org/): `feat: ...` for
  something new, `fix: ...` for a bug, `docs:`, `refactor:`, `test:`, `ci:` or `chore:` for the
  rest. We squash-merge, so the title becomes the commit on `main` and a line in the changelog.
- Keep one change in each pull request.
- Say how a reviewer can check it: the commands, and a still or a clip for anything visual.

## Releases

A workflow ([`release.yml`](.github/workflows/release.yml)) keeps a release branch,
built from the pull request titles merged to `main` since the last release: it raises the version in `.claude-plugin/plugin.json` and adds the changes to
`CHANGELOG.md`. GitHub does not let the workflow open a pull request in this repository, so a maintainer opens it
from that branch, with the label `autorelease: pending`; the workflow then keeps it up to date. Before 1.0, a `feat:` raises the minor version and a `fix:` the patch. Merging the
release pull request tags `vX.Y.Z` and publishes the GitHub release; nothing is released on any
other merge. The marketplace, [blencorp/claude-plugins](https://github.com/blencorp/claude-plugins),
then opens a pull request that pins the new commit, and users get the version after that one merges.

## License

By contributing, you agree that your contribution is licensed under the [MIT License](LICENSE).
