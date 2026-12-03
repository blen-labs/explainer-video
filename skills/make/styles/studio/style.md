---
name: studio
description: A product video; a calm sage desk with a grid, real surfaces (a window, a prompt box, a list, a terminal) that float on it, a cursor that does the work, a camera that pushes in on each action, a line drawing that opens the film and grows into the first window, a quiet music bed and soft interface sounds under the voice.
best_for: product updates, feature launches, a workflow or a tool shown step by step, anything a person does on a screen
fonts: libre-franklin, ibm-plex-sans, ibm-plex-mono
music: bright
---

# studio

The film is a desk the camera moves over. The material sits on it as plain surfaces: a window, a
prompt box, a list that ticks, a terminal, a picture of a screen. A cursor does the work
on them: it moves, it clicks, the text types in, the answer comes in line by line. The camera pushes
in on each action so its words fill the frame, and cuts back out to show where it fits. A line
drawing opens the film: it draws itself, a paper panel pops in behind it, and the panel grows into
the first window. Between parts of the story a plain card names the next part in one line. A quiet
music bed runs under the voice from the first frame to the last, and each click, each line of typing
and each panel has a soft sound of its own.

## The voice

- Write the script to this section once the style is chosen.
- A product video, not a tutorial. Open on a hook: the result, or the chore it removes, in one
  short line. Name the product in the next line or two.
- Then one real task from start to end, in the present tense, as it happens on screen. Talk to the
  viewer ("you", "we"), and say each action just before the cursor does it: the cue drives it.
- Short lines with energy: 4 to 14 words, with a two- or three-word beat now and then ("Hit Run.").
  About 160 words a minute. Leave a gap after an action, so the picture can finish it.
- Leave out the words of a manual: "First", "Next", "Let's see it in action", "Here we ...".
- Every claim stays true and checkable: a number from the run beats an adjective.
- End on a punch: one line that lands, such as a number from the run or the fact that the film
  itself was made with the product. Then where to get it. No slogans and no hype words.

## Rules

- Lay the desk out once, in world coordinates; scenes move the camera with `push()` and `cut()`.
- Show the user's material on plain surfaces: their prompt in `prompt()`, their steps in `checklist()`,
  their commands in `terminal()`, their own markup in a `window()` body, their screens in `shot()`. Never draw another company's app (no
  browser chrome, no chat-app look-alike, no logos you do not own).
- Text is readable in every shot: `check.mjs` reports text under 24 px on screen as TOO SMALL TO READ, and text
  that a close-up cuts as CUT BY THE FRAME. A wide shot shows the whole surface; push in to read it.
- One action at a time: the cursor finishes a click before the camera moves on.
- One `chapter()` card between parts of the story, two or three in a film.
- Words on screen are the material and short labels, never the narration's sentences.
- Flat colour. The only shadow is the short one under a surface. No gradients, glow or glass:
  `slopcheck.py` reports them as LOOKS GENERATED.
- Sounds come from the helpers, at the cues the helpers use: never place a sound by hand.
  `sound.py` reads them from the page; a new voice moves them with it.

The brand colour from `theme.py --accent` replaces the cobalt everywhere: `--accent` for fills,
`--accent-ink` (a shade that reads at 4.5:1 on the surfaces) for text and thin lines, and `--on-accent` for
the text on a fill. The music is `bright` unless the user asks for another (`sound.py --music calm`,
`pulse` or `off`); the interface sounds stay.

## Helpers (look.py)

| Helper | Use |
| --- | --- |
| `cam = desk(first=..)` ... `cam.close()` | open the desk (a grid that moves with the camera) |
| `opening(x, y, icon, cue, into=(x, y, w, h))` | a line drawing draws itself, a paper panel pops in behind it, and grows into the box `into` (the first window) |
| `window(id, x, y, w, h, cue, title=None, body="")` | a plain window with a title bar; `body` is its content |
| `prompt(id, x, y, w, text, cue, button="Run")` | a prompt box; the text types in, then the cursor can click the button (`spot(id)`) |
| `answer(x, y, w, lines, cue, step=0.35)` | lines that come in one after another, as an answer does |
| `checklist(id, x, y, w, items, cue, step=0.6)` | a list whose items tick one after another; items are (text, cue or None) |
| `terminal(x, y, w, lines, cue)` | a light terminal: commands type out, results tick |
| `shot(x, y, w, h, src, cue)` | a picture of a screen |
| `chip(x, y, text, cue, hot=False, size=None)` | a small tag; `size` for a tag in a wide shot |
| `cur = Cursor(x, y, cue)`; `cur.to(cue, x, y)`; `cur.click(cue)` | the cursor: it glides, it clicks (with a sound) |
| `push(cam, cue, box, d=1.1)`, `cut(cam, cue, box)` | camera: an eased push in or out (with a soft sound), or a hard cut (under a chapter card) |
| `chapter(cue, text, tout)` | a plain card with one line: the next part of the story |
| `endcard(cue, name, line)` | the last card: the name, and where to try it |
| (on the cards) | the logo that `theme.py --logo` copied in shows top right on each chapter card and the end card |
| `icon(name)` | a line icon: doc, mic, page, film, play, check, wave, eye, ear, spark, term, user, list, search |

Motion: `GLIDE` (in look.py) is the house ease: a soft start and a long settle. Panels pop on a small
spring; nothing bounces twice.
