# Directing a film

You are the director, the designer and the animator. There is no theme to pick. Each film gets its own
world, drawn by code that you write for it. `F` is `${CLAUDE_SKILL_DIR}/scripts/film`; `P` is the film's folder.

## 1. The idea, before any code

Write `P/idea.md`, one page. Do it in this order:

- **What is it really about?** One sentence that a viewer would repeat to a friend.
- **Five worlds.** The first two that come to mind are the ones anybody would make: write them down
  and drop them. A world is a place with materials, light and rules, not a style word.
- **The swap test.** Put another subject into the world you like best. If it still works, the world is
  decoration. Choose one where the subject's own objects, materials or behaviour do the explaining.
- **The one thing** that is in the film from start to end, changes with every beat, and *is* the argument.
- **The laws:** where the light comes from, what things weigh, how they move, what they never do. A heavy
  world moves late and lands hard; a paper world flutters. Two or three colours and where each one is
  allowed. One typeface, used in a way that belongs here. What the captions are made of in this world.
- **What it sounds like:** what makes each sound. Music only if this film wants it.
- **What makes it unlike the last film you made.** If the ground, the type, the light and the kind of
  motion are not all different, start again.

Not allowed, in any film: rounded cards on a plain ground, icons in tiles, a gradient blob, a glow for
no reason, floating dots, a terminal window with three dots, text that fades up line by line.

## 2. The score

`P/score.json` is one list that the picture, the captions, the sound and the checks all read.

```json
{ "size": "9:16", "fps": 30, "blur": 5,
  "lines": [{ "text": "A square lid can fall in.", "gap": 0.2 }],
  "say": [["\\bBLEN\\b", "Blen"]],
  "keys": ["square", "fall"],
  "captions": { "chars": 22, "most": 4 },
  "cues": [{ "id": "drop", "at": "word:fall+0.05", "see": "the lid goes through the hole", "sound": "..." }] }
```

- `size`: `9:16`, `4:5`, `1:1`, `16:9`, or `[w, h]`. No narrator: leave out `lines`, give `duration`, and
  `bpm` if things land on beats.
- `at`: `word:fall`, `word:fall#2` (the second one), `word:fall!` (it ends), `line:3`, `beat:4.5`,
  `cue:drop`, `end`, or seconds; each with an offset such as `-0.1`. So a cue's `id` cannot end like one: `hit2`, not `hit-2`.
- **Move on words, not on sentences.** Nearly every key word makes something happen. A hit lands on the
  word's start, so the thing that hits must leave earlier: work back from the landing.
- The first thing moves before 0.5 s, and it is the most surprising thing you have.
- A new set-up every 2 to 4 s in a tall film. The next one grows out of something already on screen.
- Write lines for the ear: short, one idea, no list of features. 2.6 to 3 words a second.
- `node F/film.mjs times P` prints every word and cue with its time. With no recording the times are guessed.

## 3. The drawing code

`P/film.mjs`: `export default k => { /* load fonts, make textures */ return (g, t) => { /* the frame at t */ } }`.
`g` is a canvas 2D context (Skia: `filter`, `letterSpacing`, blend modes, conic gradients). Each frame
depends on `t` alone. Split a large film into more files beside it; it can import only those.

| | |
| --- | --- |
| time | `k.at(ref)`, `k.cue(id)`, `k.beat(n)`, `k.span(t, a, b, ease)`, `k.keys(t, [[time, value, ease], ...])`, `k.ease.in/out/inOut/smooth/swing` |
| physics | `k.spring(dt, {hz, damp})`, `k.hit(dt, fall)`, `k.ring(dt, hz, fall)`, `k.drop(dt, {h, g, bounce})` -> `{y, squash, hits}` |
| chance | `k.rand(...n)` 0 to 1, `k.noise(x, y, z)` -1 to 1, `k.fbm` |
| texture | `k.once(key, w, h, g => ...)` draws once; `k.pixels(key, w, h, (x, y) => [r, g, b, a])`; `await k.image(file)` |
| slow textures | `export function parts(k) { return { name: canvas, ... } }`, then `node F/film.mjs bake P` writes `P/parts/name.png` once; load them with `await k.image("parts/name.png")`. Never run drawing code outside `film.mjs`: it is not locked there |
| layers | `k.layer(g, {blur, alpha, blend, shadow, mask}, g => ...)` |
| lines | `k.trace`, `k.curve`, `k.part(pts, a, b)` (draw on), `k.morph(a, b, u)`, `k.resample`, `k.circle`, `k.length` |
| depth | `k.camera({eye, look, fov, roll})` -> `see([x,y,z])`, `path(pts)`, `faces(a,b,c)`; `k.lay(g, img, corners, cam)` puts a picture on a surface; `k.v3` |
| type | `k.font(name, file)`, `k.measure`, `k.fit`, `k.letters`, `k.outline(text, font, size)` (a path), `k.join(a, b, "Difference")` |
| for the checks | words drawn as shapes or from a texture: `k.note(word, x, y, w, h, size)` each frame, or `k.noteAt(word, [[x, y], ...], size, alpha)` with the corners on screen for words in depth. Without it a caption counts as not shown |
| captions | `k.caption(t)` -> `{age, left, words: [{w, key, age, state: "next"/"now"/"said"}]}` |

Bundled fonts (`k.font("x", "libre-franklin/libre-franklin-latin-800-normal.woff2")`): Libre Franklin 400 600
800, IBM Plex Sans 400 to 700, IBM Plex Mono 400 to 600, Newsreader 400 600 700 and italic. Or draw the
letters yourself. Another font is a download: ask the user.

## 4. Draw it well

This is where these films fail. A viewer decides in one frame whether a person made it.

- **Light.** One key light from one side. Every form has a lit side, a shaded side, and an edge that catches
  light. Every object that touches something has a dark, tight contact shadow and a wide, soft cast one.
- **Material.** Build it from its causes: iron has a cast grain, worn bright edges, rust in the low places,
  oil. Use `k.pixels` with height and light from its slope, not a flat fill with noise over it. Three sizes
  of detail: the form, the parts, the surface.
- **Values first.** Squint: three clear groups of light and dark, and the hero has the strongest contrast.
- **Size.** The hero fills half the frame or more. Things leave the frame. Small things in the middle of an
  empty ground look like slides.
- **Depth.** Something in front, the subject, something behind; the far things softer and lower in contrast.
- **Type** is set, not placed: tight at large sizes, one strong alignment, no more than two sizes at once.
- **Finish.** Look at a crop at full size. Straight, even, repeated or centred by default means unfinished.

## 5. Move it well

- Nothing is ever dead: the camera drifts, a hanging thing swings, light moves. Grain does not count.
- Before a big move, a small one the other way. After it, overshoot, then settle. Loose parts arrive late.
- Weight shows in what the *other* things do: dust jumps, the ground shakes, water ripples, neighbours tremble.
- A cut is a last resort. The thing on screen becomes the next thing: it opens, unrolls, is entered, or tips over.
- `blur` in the score is the number of pictures averaged for each frame; fast moves smear by themselves.

## 6. Make its sounds

`P/sound.mjs`: `export default s => { ... s.put(sound, "cue:drop", -4) ... }`. It runs in the same lock. There are no
finished sounds to pick: build each one from what makes it in this world, and make things of one material
sound related. A sound goes on a cue that has a `"sound"` in the score, never between them.

| | |
| --- | --- |
| things that ring | `s.body(force, [[hz, seconds, level], ...], tail)`: iron, wood, glass, a drum. The force is `s.knock(ms, seed)` (0.2 ms is steel on steel, 1.5 a hammer, 6 a palm) or shaped noise for a scrape, a roll, a squeak |
| raw | `s.noise(secs, seed)`, `s.tone(secs, hz or t => hz, "sine"/"tri"/"saw"/"square")`, `s.make(secs, t => value)` |
| shape | `s.env(b, [[t, level], ...] or t => level)`, `s.filter(b, "low"/"high"/"band", hz or t => hz, q)`, `s.drive(b, amount)` |
| place | `s.room(b, {secs, size, dark, wet})`: one place for the film, more `wet` for things far away |
| join | `s.mix([a, 0, 1], [b, 0.05, 0.4])`; `s.put(b, "cue:drop-0.3", db)`: `db` is its loudest moment against the voice's loudest (0 is the same) |

- A real hit has three parts: a click (over 2 kHz, a few ms), the body (150 Hz to 2 kHz, what a phone plays), and
  a low thump (60 to 120 Hz, falling in pitch). Real things are not in tune: do not use whole multiples.
- No two hits alike: change force, pitch and level a little. The biggest moment is the loudest; most are 6 to 12 dB lower.
- Silence is a sound. Leave a gap before the biggest hit. No music unless `idea.md` says why.
- Keep long sounds low and dull under words, and let hits land on a word's start, not in its middle.

`node F/mix.mjs P --all` makes the sound, mixes it, and prints how strong each sound is in three bands. You cannot
hear it, so read `look/sound.png`, and tell the user which times to listen to and what to listen for.

## 7. Look, name the worst, fix it

Draw, then look with your own eyes, every time:

```bash
node F/film.mjs sheet P 0.4,cue:drop,cue:drop+0.2 name     # moments side by side
node F/film.mjs strip P 4.8 6.4 0.1                          # every tenth of a second through a transition
node F/film.mjs stills P cue:drop+0.1                        # full size: read it, then crop and read the details
```

After each look write down the three weakest things you see, as a hard critic would, and fix them. Ask:
would this stop a thumb? With the sound off, what does it say? Which part looks like a computer drew it by
default? Stop only when the worst thing left is small.

Keep text that must be read inside the safe area of a tall film: clear of the top 14%, the bottom 22%, the left 6%
and the right 12% (the apps cover those). Nothing to be read is under 44 px in a tall film, 30 px in a wide one.

## 8. Every command, in order

`S` is the skill's `scripts` folder, `F` is `S/film`, `P` the film's folder, `C` is `~/.cache/explainer-video`.
Tools: `node` 24 or later (25 can also block the network for the film's code), `ffmpeg`, `python3`.

```bash
# once for a machine; ask before each: it is a download
mkdir -p $C/canvas && cp S/canvas/package.json S/canvas/package-lock.json $C/canvas/
npm ci --ignore-scripts --no-audit --no-fund --prefix $C/canvas        # the drawing library, 28 MB on disk, from npm
bash S/fetch_voice.sh $C/voice --words --yes                            # the local voice, 326 MB, from Hugging Face
                                                                        # its Python packages: see voice.md

# the plan, with guessed times
node F/film.mjs times P
node F/film.mjs sheet P 0.5,cue:drop,end-0.5 first

# the voice: the local one
VENV/bin/python -I S/voice_words.py P/score.json $C/voice P/audio --phonemes     # read every line of it
VENV/bin/python -I S/voice_words.py P/score.json $C/voice P/audio
# or ElevenLabs, when a key is set and the user said yes to sending the text
python3 S/voice_words_elevenlabs.py P/score.json P/audio --dry-run       # the exact text: show it to the user before the yes
python3 S/voice_words_elevenlabs.py P/score.json P/audio --caps-checked

# the film
node F/film.mjs bake P                       # only if film.mjs has parts
node F/film.mjs video P --draft              # no motion blur: is the timing right?
node F/check.mjs P --all                     # --fps 15 for a slow film
node F/film.mjs video P                      # the picture
node F/mix.mjs P --all                       # the sound, the join, the loudness: P/<name>.mp4 and .srt
node F/compare.mjs before.mp4 P/<name>.mp4   # after a change: which seconds are different
```

- Record the voice early. Guessed times are often 10% out, and every move hangs on them.
- `check` and `mix` must both be clean. A finding you allow on purpose goes in the score (`holds`, `loose`) with a
  reason in `idea.md`.
- A longer end after the recording: set `duration` in the score. A change to `lines`, `say`, `lead`, `tail` or `voice` needs
  a new recording, and the engine stops until there is one.
- A pause (`gap`) under about 0.18 s comes out as long as the voice's own quiet around it.
- "No answer for 300 s" means that the film's code hangs. If it is only slow, make it cheaper, or give it longer with
  `EXPLAINER_VIDEO_WAIT=<seconds>`.
- Fast moves that show separate copies need more exposures in the final render: `blur` 9 to 13, and 5 while you work.
- Time one frame before a full render: frames x `blur` x that time / 8. Over ten minutes, make the drawing cheaper.
- **When the user sends a note,** keep a copy of the last `P/<name>.mp4`, change only what the note is about, and run
  `compare`. If seconds changed that the note is not about, you changed too much: undo that part. A new wording
  moves every later time, so say so.
