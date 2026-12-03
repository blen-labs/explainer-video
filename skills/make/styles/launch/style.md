---
name: launch
description: A product film on a dark stage lit by coloured light; glass cards joined by beams, type that comes into focus, spring motion, parallax, and rack focus.
best_for: product launches, feature announcements, tools and workflows, anything that should feel like a keynote
fonts: inter, jetbrains-mono
---

# launch

The video is a stage the camera moves over. Coloured light sits behind it and follows the camera
more slowly than the stage (parallax), so moves have depth. Parts are glass cards that come into
focus on a spring; beams of light join them, and a comet runs along a beam when work moves. Titles
come in word by word. Real material goes on the cards: a terminal, the waveform of the voice,
pictures of frames. When something fixed on screen needs the eye, the stage behind it goes soft and
dim (rack focus), and comes back after.

## Rules

- Lay the stage out once, in world coordinates; scenes move the camera with `cam.move()`.
- Show real material, never a mock-up of it: real commands and their real output in `terminal()`,
  the real voice in `wave(levels(...))`, real frames in `shot()`.
- One `hot=True` card for each scene, at most. Accent words in a title: one or two.
- Words on screen are labels and numbers, never the narration's sentences.
- Before a terminal or an end card fixed on screen, `cam.effect(cue, "defocus")`; after it, `"refocus"`.
- Draw arrows and ticks as SVG (`icon()`): the fonts have Latin letters only, and `check.mjs`
  reports a character that no font can draw.

The brand colour from `theme.py --accent` colours the light, the glow, the tiles, and the accent
words; a second light (`--accent2`, cyan) stays for comets and gradients.

## Helpers (look.py)

| Helper | Use |
| --- | --- |
| `cam = world(first=..)` ... `cam.close()` | open the stage, with the light behind it |
| `card(id, x, y, label, tin, sub=None, w=520, h=150, ic=None, hot=False, body="")` | a glass card; `ic` names an icon; `body` is markup under the label (h >= 300) |
| `beam(a, b, tin)` | a beam of light from card a to card b; returns its path |
| `spark(path, tin)` | a comet that runs along a beam |
| `hud(words(text, tin, "h1", accent=("word",)) )` | big type fixed on screen, word by word |
| `title(n, text, kick=None, accent=())` | the scene title, top left, leaves at the end of the scene |
| `kicker(text, tin)` | small capitals over a title, for `hud()` |
| `terminal(x, y, w, [("$", "cmd", cue), ("ok", "result", None), ("", "output", None)], tin)` | a terminal; commands type out, results tick |
| `wave(x, y, w, h, levels(wav, n), tin, sweep=(cue, s), marks=[(share, label)])` | the waveform of real sound, with a playhead and marks |
| `shot(x, y, w, h, src, tin)` | a picture of a frame or a screen |
| `stat(x, y, value, label, tin, frm=0, dec=0, suffix="")` | a large glowing number that counts |
| `chip(x, y, text, tin, hot=False)`, `note(x, y, text, tin)` | a small tag; a short line of text |
| `frame(*ids, pad=0)` | the box around some cards, for `cam.move()` |
| `cam.effect(cue, "defocus")`, `cam.effect(cue, "refocus")` | rack focus on the whole stage |
| `logo()` | the logo that `theme.py --logo` copied in, top right |
| `icon(name)` | a stroke icon: doc, mic, page, film, play, check, wave, eye, ear, spark, term, user |

Motion: `SPRING` (from stage.py) is the default spring; `spring(bounce)` makes another. The
keyframes `springin`, `blurin`, `zoomin`, `popin`, `defocus`, `refocus` are in base.css.
