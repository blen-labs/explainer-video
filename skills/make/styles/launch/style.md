---
name: launch
description: A keynote title sequence in the manner of a Swiss poster; warm black, very large type that rises out of a mask, one signal colour used as solid fields, flat panels, square wires, hard cuts, a camera with parallax.
best_for: product launches, feature announcements, tools and workflows, anything that should feel like a keynote
fonts: libre-franklin, ibm-plex-mono
---

# launch

The video is a stage the camera moves over. Registration marks sit behind it and follow the camera
more slowly than the stage (parallax), so moves have depth. Parts are flat panels with square
corners that wipe in from the left; square wires join them, and a packet in the signal colour runs
along a wire, lighting it, when work moves. Titles rise out of a mask word by word, in a heavy
grotesque set tight. The signal colour is used as a solid: an accent word, a number, a filled chip,
the edge of the one panel that matters, and now and then a field that crosses the whole frame (a
slate) as a hard cut. Real material goes on the panels: a terminal, the waveform of the voice,
pictures of frames.

## Rules

- Lay the stage out once, in world coordinates; scenes move the camera with `cam.move()`.
- Show real material, never a mock-up of it: real commands and their real output in `terminal()`,
  the real voice in `wave(levels(...))`, real frames in `shot()`.
- A shot shows three panels at most, so their text stays readable: `check.mjs` reports text under
  16 px on screen as TOO SMALL TO READ. Show more parts by moving the camera, not by zooming out.
- One `hot=True` panel for each scene, at most. Accent words in a title: one or two.
- Words on screen are labels and numbers, never the narration's sentences.
- The signal colour is flat. No gradients, glow, glass, soft shadows, or blur-ins: `slopcheck.py`
  reports them as LOOKS GENERATED.
- `slate()` two or three times in a video, at the turns of the story, not at every scene.
- Before a terminal or an end card fixed on screen, move the camera to an empty part of the stage
  and `cam.effect(cue, "defocus")`; after it, `"refocus"`. A move and an effect on the stage must not
  overlap: finish the move first.
- Draw arrows and ticks as SVG (`icon()`) or CSS: the fonts have Latin letters only, and `check.mjs`
  reports a character that no font can draw.

The brand colour from `theme.py --accent` replaces the signal colour everywhere; `--on-accent` is
the text drawn on it (dark on a light accent, white on a dark one).

## Helpers (look.py)

| Helper | Use |
| --- | --- |
| `cam = world(first=..)` ... `cam.close()` | open the stage, with the marks behind it |
| `card(id, x, y, label, tin, sub=None, w=520, h=150, ic=None, hot=False, body="", idx=None)` | a flat panel; `ic` names an icon; `idx` is a small index ("01") at the right; `body` is markup under a rule (h >= 300) |
| `wire(a, b, tin)` | a square wire from panel a to panel b; returns its path |
| `packet(path, tin)` | a square that runs along a wire and lights it |
| `hud(words(text, tin, "h1", accent=("word",)) )` | big type fixed on screen, word by word out of a mask |
| `title(n, text, kick=None, accent=())` | the scene title, top left, leaves at the end of the scene |
| `kicker(text, tin)` | small capitals after a square, for `hud()` |
| `slate(cue, text=None, hold=0.5)` | a field of the signal colour that wipes across the frame and off: a hard cut |
| `terminal(x, y, w, [("$", "cmd", cue), ("ok", "result", None), ("", "output", None)], tin)` | a terminal; commands type out, results tick |
| `wave(x, y, w, h, levels(wav, n), tin, sweep=(cue, s), marks=[(share, label)])` | the waveform of real sound; the played part turns the signal colour |
| `shot(x, y, w, h, src, tin)` | a picture of a frame or a screen |
| `stat(x, y, value, label, tin, frm=0, dec=0, suffix="")` | a very large number in the signal colour that counts |
| `chip(x, y, text, tin, hot=False, size=None)`, `note(x, y, text, tin)` | a small tag (`size` for a wide shot); a short line of mono |
| `frame(*ids, pad=0)` | the box around some panels, for `cam.move()` |
| `cam.effect(cue, "defocus")`, `cam.effect(cue, "refocus")` | rack focus on the whole stage |
| `logo()` | the logo that `theme.py --logo` copied in, top right |
| `icon(name)` | a stroke icon: doc, mic, page, film, play, check, wave, eye, ear, spark, term, user |

Motion: `SNAP` (in look.py) is the house ease: fast out, long settle. The keyframes `wipe`,
`wipeoff`, `maskup`, `draw`, `defocus`, `refocus` are in base.css.
