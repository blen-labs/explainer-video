---
name: system
description: The parts of a system on an engineer's dot-grid desk; each part a plain panel with its name and its own log, a request that travels the wires and lights its route, a timer that counts while the user waits, the code that matters opening under its part, and a camera that follows the request. A steady bed and soft sounds for each hop.
best_for: how a system works, an architecture or an integration, a request or a data flow, an incident, a fix or a pull request walkthrough
fonts: ibm-plex-sans, ibm-plex-mono
music: pulse
---

# system

The film is a desk with the system laid out on it once: each part (an app, a service, a queue, a
database) is a plain panel with its name. Something always does the work: a request leaves one part,
travels the wire to the next and lights its route; the part writes a line in its log as the request
arrives; a timer counts while the user waits. When the story needs the reason, the code opens under
its part and the line that matters is lit. The camera follows the request: it travels in a shot of
the parts it joins, the camera pushes in on the part it reaches as that part writes its log line,
and pulls back to show the whole route. Between parts of the story a plain card names the next part
in one line.

## The voice

- Write the script to this section once the style is chosen.
- Open on the question the film answers ("Why is the second lookup fast?"), or on what broke.
- Then follow one request, or one change, from start to end, in the present tense: "The app asks the
  API." Name each part as the request reaches it; say a time as the timer stops.
- About 150 words a minute, 10 to 16 words in a sentence. One hop for each sentence that names a
  part; leave a gap after a hop, so the eye can follow the route.
- Then the turn: what is different the second time, or what the fix changes. End on the rule to
  remember. No slogans.

## Rules

- Lay the desk out once, in world coordinates; scenes move the camera with `push()` and `cut()`.
- The parts, the log lines and the code are the user's own: their names, real log lines, real code.
  Show five to eight lines of code: the ones that matter.
- Text is readable in every shot: `check.mjs` reports text under 24 px on screen as TOO SMALL TO READ.
  Lay four to six parts out in a block that fills a 16:9 frame (two rows, not one long row), so the
  wide shot of the whole system stays readable. Code is detail for a close-up: give it a `tout`
  before the camera pulls back.
- One request at a time; the camera finishes a hop before it moves on.
- One `chapter()` card between parts of the story, two or three in a film.
- Flat colour. The only shadow is the short one under a panel. No gradients, glow or glass:
  `slopcheck.py` reports them as LOOKS GENERATED.
- Sounds come from the helpers, at the cues the helpers use: never place a sound by hand.

The brand colour from `theme.py --accent` replaces the teal: `--accent` is the request and its lit
route, `--accent-ink` (a shade that reads at 4.5:1 on the desk and the panels) is accent text such as
a log line that went well, and `--on-accent` the text on the request. The music is `pulse` unless
the user asks for another (`sound.py --music bright`, `calm` or `off`); the sounds stay.

## Helpers (look.py)

| Helper | Use |
| --- | --- |
| `cam = desk(first=..)` ... `cam.close()` | open the desk (a dot grid that moves with the camera) |
| `node(id, x, y, name, cue, ic="term")` | a part of the system: its name and a line icon (`icon()` names) |
| `wire(a, b, cue)` | the wire between two parts, side to side or top to bottom |
| `r = request(label, a, b, cue)` | one hop: the request travels from part a to part b, lights the wire, and goes into b (for a close-up of b) |
| `r = Request(label, at, cue).place(a, b)`; `r.hop(cue, a, b)`; `r.leave(cue)`; `r.clear(cue)` | a request (or, with `back=True`, its answer) that stays on the wire over several hops, for a wide shot; `clear()` turns the lit route off |
| `log(id, text, cue, slot=0, tout=None, ok=False)` | a line in a part's log, typed as the request arrives |
| `timer(id, x, y, label, cue)`; `count(id, cue, to, d)` | a timer, and its run from 0 to `to` over `d` seconds (measure `d` with `at()`) |
| `code(id, x, y, w, path, lines, cue, lit=[(i, cue)])` | a code file with numbered lines; each `lit` line lights when its cue comes |
| `veil(id, cue)` | dim a part the request no longer needs |
| `push(cam, cue, box)`, `cut(cam, cue, box)` | camera: an eased push (`BOX[part]` with `pad=110` for a close-up of one part) (with a soft sound), or a hard cut (under a chapter card); `BOX[id]` and `union()` give the boxes |
| `chapter(cue, text, tout)` | a plain card with one line: the next part of the story |
| `endcard(cue, name, line)` | the last card: the name, and where to find it |
| (on the cards) | the logo that `theme.py --logo` copied in shows top right on each chapter card and the end card |

Motion: `GLIDE` (in stage.py) is the house ease: a soft start and a long settle. Panels pop on a
small spring; a request eases out of one part and into the next.
