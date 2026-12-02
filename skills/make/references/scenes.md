# The page and the scene generator

One HTML page holds every scene. A Python generator writes it, because positions, bar lengths, and
cues are easier to keep right as code than as hand-written HTML. Start from
`example/gen_example.py`: keep its helpers and its validation, replace its scenes.

## The stage

- 1920 x 1080, absolutely placed elements (`class="abs"`), `assets/style.css` for type and colour.
  Change the CSS variables at the top for your own look (`--accent`, `--ink`, `--paper`); a logo is
  an `<img>` you add yourself.
- `assets/cue.js` turns `data-in`, `data-out`, `data-a` (keyframes: `fade`, `rise`, `pop`, `grow`,
  `growy`, `slidein`), `data-d` (seconds), and `data-lin` (linear easing) into CSS animations.
  `render.js` pauses them and steps them, so what you see in a still is what the video shows.

## One persistent picture

Give the video one picture that stays on screen and changes: the parts of the system as boxes, a
time axis, a map. Scenes light it up, add bars, or lay a card beside it. A viewer who has learned
the picture in scene 2 reads scene 9 at a glance; a new layout in every scene makes them start
again each time. For a scene that needs the whole stage (a table, two cards), lay a `cover()` in
the page colour over the picture and remove it at the end of the scene.

Use one scale for one axis in the whole video (a `X(seconds)` function), so bars in different
scenes can be compared.

## Helpers in the example

| Helper | Use |
| --- | --- |
| `txt(x, y, text, tin, tout, style)` | a line of text |
| `bar(x, y, w, h, color, tin, d, lin, tout)` | a bar that grows from the left; `lin=True` for something that takes time |
| `header(n, eyebrow, title)` | the scene heading; enters at `n`, leaves at `ne` |
| `card(x, y, w, tag, items, tout)` | a card whose lines rise at their own cues |
| `cover(tin, tout)` | a panel over the persistent picture |
| `plus(cue, seconds)` | a cue moved by an offset |

- `progress()`: a thin bar at the bottom with one segment for each scene; a segment fills when its
  scene starts. It costs no render time, because each segment animates for a moment only.
- `logo()`: the logo that `theme.py` copied to `scenes/`, in the top right corner. It prints
  nothing when the project has no logo.

The page loads `style.css`, then `theme.css`. `theme.py` writes `theme.css` (the accent colour and
the logo); edit `theme.css` by hand for anything else, and leave `style.css` as shipped.

## Rules that save a render

- Every element that should leave needs `data-out`; one that stays to the end has none. An element
  must not leave before it has arrived: the validation prints such a pair and the generator exits 1.
- Later elements are drawn on top. Put a cover before the elements of its scene.
- Tie a visual to the sentence that names it, with a small offset (`4.2+0.4`), not to a fixed
  second. Offsets tuned for a slow voice are late for a faster one: after a new recording, look at
  the middle frames again.
- Mark a drawing that is not data as "illustration". Mark a model as a model.
- Leave room: text at 22 px and up, nothing within 128 px of the left and right edges, nothing
  under a line that crosses the stage. `check.js` reports what touches.
- The closing title, if you want one, is a cover over everything a few seconds before the end of
  the last scene (`Ne-2.6`).

## The cue table

`gen.py page.html all.json timing.json` prints, for each `N.K` cue in the page, the sentence it
resolves to. Read it after every change to the narration. A card line that appears on the wrong
sentence is the most common defect, and no automatic check finds it.
