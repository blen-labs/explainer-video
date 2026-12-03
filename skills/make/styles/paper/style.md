---
name: paper
description: The reader's own documents on a desk; printed sheets land on it, a highlighter sweeps the line the voice reads, a pen rings the figure that matters and strikes what no longer counts, bars are drawn from the table's numbers, and the camera reads over the reader's shoulder. A quiet bed and the sounds of paper and pen.
best_for: results, reports, audits, policy and research findings, a budget or a status update: anything that lives in a document or a table
fonts: newsreader, ibm-plex-sans
music: calm
---

# paper

The film is a desk with the reader's documents on it. Each sheet is real material: a note, a table
of figures, a page of a report. Nothing on a sheet animates in; it is printed. The work is done on
it: a highlighter sweeps the line the voice reads, a pen rings the figure that matters, strikes a row
that no longer counts, and writes a few words in the margin. The camera reads over the reader's
shoulder: it pushes in on each mark so the line fills the frame, and cuts back out to the whole sheet
to show where it sits. Between parts of the story a plain card names the next part in one line.

## The voice

- Write the script to this section once the style is chosen.
- Open on the finding, in one sentence. Then where it comes from: "Here is the table", "This is the
  line".
- Read a figure as the highlighter reaches it, then say what it means. Past tense for what happened,
  present tense for what it means.
- About 150 words a minute, 10 to 16 words in a sentence. One mark for each sentence that names a
  line or a figure; leave a gap after a ring, so the eye can find it.
- End on what follows from it, or where the source is. No slogans.

## Rules

- Lay the desk out once, in world coordinates; scenes move the camera with `push()` and `cut()`.
- Put the user's own material on the sheets: their table in `rows`, their figures, their wording.
  Every figure on a sheet has a row in `sources.md`; an illustration says so in `foot`.
- A sheet is printed: it lands whole. The highlighter, the pen and the bars are the only motion on it.
- Text is readable in every shot: `check.mjs` reports text under 24 px on screen as TOO SMALL TO READ.
  A whole sheet in one shot is the widest shot; push in to read a row.
- One mark at a time, in the order the voice reads. The highlighter for the line being read, the pen
  for the figure that matters (at most one ring in a shot).
- One `chapter()` card between parts of the story, two or three in a film.
- Flat colour. The only shadow is the short one under a sheet. No gradients, glow or glass:
  `slopcheck.py` reports them as LOOKS GENERATED.
- Sounds come from the helpers, at the cues the helpers use: never place a sound by hand.

The brand colour from `theme.py --accent` replaces the vermilion: `--accent` is the highlighter and
the bars, and `--accent-ink` (a shade that reads at 4.5:1 on the desk and the sheet) is the pen.
The music is `calm` unless the user asks for another (`sound.py --music bright`, `pulse` or `off`);
the paper and pen sounds stay.

## Helpers (look.py)

| Helper | Use |
| --- | --- |
| `cam = desk(first=..)` ... `cam.close()` | open the desk |
| `sheet(id, x, y, w, h, cue, kicker, title, text, head, rows, total, bars, foot)` | a printed sheet that lands on the desk; its parts get ids: `id.t0` (title lines), `id.x0` (text lines), `id.r0` (rows), `id.total`, `id.b0` (bars); a row's figure is `id.r0.v` |
| `mark(id, cue)` | the highlighter sweeps a line or a row |
| `circle(id, cue)` | the pen rings a figure (`id.r1.v`, `id.total.v`) or a line |
| `strike(id, cue)`, `underline(id, cue)` | the pen strikes a row's label, or underlines a line |
| `note(x, y, text, cue, to=None)` | a few words in the margin, in the pen's colour; `to` draws a line to a part |
| `push(cam, cue, box)`, `cut(cam, cue, box)` | camera: an eased push in or out (with a soft sound), or a hard cut (under a chapter card); `BOX[id]` and `union()` give the boxes |
| `chapter(cue, text, tout)` | a plain card with one line: the next part of the story |
| `endcard(cue, name, line)` | the last card: the name, and where to read more |
| (on the cards) | the logo that `theme.py --logo` copied in shows top right on each chapter card and the end card |

Motion: `GLIDE` (in stage.py) is the house ease: a soft start and a long settle. A sheet lands on it
with a small turn; nothing bounces.
