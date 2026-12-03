# Styles, the generator, and the camera

One HTML page holds every scene. A Python generator writes it, because positions, scales, camera
shots, and cues are easier to keep right as code than as hand-written HTML.

## How a project is put together

`style.py apply <style> <folder>` copies:

| Into | What | From |
| --- | --- | --- |
| `scenes/base.css` | the stage and the motion every style shares | `assets/` |
| `scenes/cue.js` | turns cues into animations; counters | `assets/` |
| `scenes/style.css` and `scenes/fonts/` | the look, and its fonts with their licences | `styles/<style>/`, `fonts/` |
| `scenes/theme.css` | the brand colour and logo (`theme.py`), loaded last | written empty if missing |
| `build/stage.py` | the core every generator uses | `scripts/` |
| `build/look.py` | the style's scene helpers | `styles/<style>/` |
| `build/gen.py` | the style's example, to replace with your scenes | `styles/<style>/example/` (only if missing, or with `--force`) |

The project keeps its own copies, so a later version of the plugin does not change a video that is
already made. Edit `theme.css` by hand for anything beyond the brand colour and logo; leave
`style.css` as shipped, or make a new style.

## The generator

```python
from stage import *      # start, e, esc, timing, plus, union, Camera, cover, progress, logo, finish
from look import *       # the style's helpers; its style.md lists them
start()
...                      # your scenes, with the style's helpers
finish("Title")          # checks every cue, writes the page, prints the cue table
```

- `timing(tin, tout, a, d, ease, lin)` writes the data attributes that time an element.
- `e(markup)` adds markup. Text from source material always goes through `esc()`.
- `finish()` exits 1 with `BAD CUE: ...` when a cue points past a scene or a sentence, and prints
  `LEAVES BEFORE IT HAS ARRIVED` or `A MOVE STARTS BEFORE THE ONE BEFORE IT HAS ENDED` for timing
  that cannot play.

## Cues and motion

`data-in`, `data-out`, `data-a` (keyframes), `data-d` (seconds), `data-ease` (any CSS easing, such
as `steps(24,end)` for typing), `data-lin` (linear). The shared keyframes are `fade`, `rise`, `pop`,
`grow`, `growy`, `slidein`, `draw` (an SVG line draws itself; give it `pathLength="1"`), `type`,
`wipe` (reveal left to right), `mark` (a highlighter sweeps a background), and `travel` (a dot moves
along an `offset-path` and shows only while it moves; `offset-rotate: auto` turns it along the path).
Cuts and masks: `maskup` (an element rises out of a parent with `overflow:hidden`: a word out of its
mask) and `wipeoff` (the reverse of `wipe`). On a whole world: `defocus` and `refocus` (a rack
focus). A clip-path that hides an element (a wipe that has not started) and a word still under its
mask count as hidden in `check.mjs`.

`stage.spring(bounce=0.35)` returns a spring as a CSS `linear()` easing; `SPRING` is the default.
Use it as `data-ease` (or `ease=SPRING` in `timing()`): the element passes its end and settles
back within its own `data-d`. Springs suit things that arrive (cards, words, tags); keep camera
moves on the default ease. The renderer blurs fast motion by itself (`references/commands.md`).

`data-moves` holds later animations on the same element: a JSON list of
`[cue, keyframes, seconds, easing]`, played in order, each holding its end state. Camera moves and
line highlights use it.

`data-count="from,to,cue,seconds,decimals,suffix"` makes a number count. `engine.mjs` writes the
number for each frame's time, so every render is the same.

The renderer animates any property whose two ends have the same shape: numbers, lengths, colours
(hex or rgba), and lists of functions in the same order (`transform`, `filter`, `box-shadow` with
the same number of shadows). A function missing at one end of a `transform` or `filter` starts
from its neutral value (`scale(1)`, `blur(0px)`). Two ends of different shapes jump at the middle.

## The camera

`Camera(w, h, first, pad, safe=(left, top, right, bottom))` makes a world: a canvas larger than the
frame. Place elements in world coordinates between `cam.open()` and `cam.close()`, then plan shots:

```python
cam.move("2.1+0.4", (1200, 300, 1400, 700), d=1.6)     # at that cue, frame this box of the world
cam.move("2.2+0.2", union(box_a, box_b))              # boxes joined; blueprint's frame("api", "db") gives them by name
```

A shot is a box `(x, y, w, h)`; the camera fits it into the frame, inside the safe area, with a
margin. Call `move()` in the order the shots play, each after the one before has ended. `union(*boxes)` joins boxes. Never
hand-type a transform. `check.mjs` ignores what is wholly outside the frame and reports text that the
frame cuts (`CUT BY THE FRAME`): widen or move the shot, or move the text.

Depth: `cam.layer("sky deco", k=0.14)`, called before `cam.open()`, adds a layer fixed behind the
world that follows each camera move by the share `k` (parallax); make it `room` px larger than the
frame on each side. `cam.effect(cue, "defocus")` plays a keyframes on the whole world, in the order
of the moves: a rack focus before something fixed on screen, `"refocus"` after it.

## Rules that save a render

- Every element that should leave needs `data-out`; one that stays to the end has none. An element
  must not leave before it has arrived.
- Later elements are drawn on top. Put a cover before the elements of its scene.
- Tie a visual to the sentence that names it, with a small offset (`4.2+0.4`), not to a fixed
  second. Offsets tuned for a slow voice are late for a faster one: after a new recording, look at
  the middle frames again.
- Use one scale for one quantity in the whole video, so bars in different scenes can be compared.
- Mark a drawing that is not data as "illustration", and a model as a model.
- Keep text at 22 px on screen and up; in a world, remember that a wide shot scales it down.
  `check.mjs` reports a line under 24 px on screen as `TOO SMALL TO READ`.
- Keep text out of the caption zone: x 240 to 1680 in the bottom 150 px, where players draw
  captions. `check.mjs` reports `IN THE CAPTION ZONE`. A camera keeps it clear with `safe`'s bottom
  of 150; an element the camera would show there leaves while that shot lasts.

## The cue table

`gen.py page.html all.json timing.json` prints, for each `N.K` cue in the page, the sentence it
resolves to. Read it after every change to the narration. A visual that appears on the wrong
sentence is the most common defect, and no automatic check finds it.

## Making a new style (a brand, a team look)

Copy the style closest to what you want to `styles/<name>/` and change:

1. `style.md`: the frontmatter (`name`, `description`, `best_for`, `fonts` as folder names in
   `fonts/`, and `music: on` for a music bed), the rules, and the table of helpers.
2. `style.css`: `@font-face` for local font files only (the page is offline), the colour variables
   (`--paper`, `--ink`, `--accent`, `--accent-ink`, `--rule`; `theme.py` reads `--paper` and `--panel` to pick an `--accent-ink` that reads on them), and the classes the helpers use.
3. `look.py`: the scene helpers. Write markup with `e()` and time it with `timing()`.
4. `example/gen.py`: the shared `example/script.md` in this style.

For interface sounds, have a helper write `<div class="sfx deco abs" data-sfx="click" data-in="<cue>"
 data-a="still"></div>` at the cue of what it shows (studio's `sfx()` does): click, type (with
`data-d`), tick, pop, push (with `data-d`), chime. `sound.py` reads them, so a new voice moves them.

Give layers that are decoration (marks, grain, a packet, a slate) the class `deco`: `check.mjs`
does not check them. Text in a layer blurred by 6 px or more (a rack focus) is not checked either.
A see-through fill (alpha under 0.9) hides nothing, so text under a tint is still checked.

Fonts go in `fonts/<family>/` with the font's licence file; ship only fonts whose licence allows
it (the bundled ones are SIL Open Font License). Then run `scripts/selftest.sh --previews`: it builds
every style's example, runs `check.mjs` and `slopcheck.py`, and writes `preview.jpg`.
