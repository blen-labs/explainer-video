---
name: newsroom
description: A data-desk graphic on warm paper: serif headlines, charts built from the numbers, real documents with highlighter marks, counting figures.
best_for: results, policy, audits, ATO packages, anything where the evidence is a number or a document
fonts: newsreader, libre-franklin
---

# newsroom

The look of a newspaper's graphics desk. The evidence is on screen: a chart drawn from the actual
numbers on one scale, the actual sentence from the document with a highlighter across it, a figure
that counts to its value. Headlines are serif; labels are a sturdy sans; one red for emphasis and a
yellow highlighter.

## Rules

- Every chart is drawn from numbers in `sources.md`, on one scale per video, with its source under
  it. A drawing that is not data says "illustration" under it.
- A document shows the real words, verbatim (`doc()` marks it `data-raw`), and the highlighter
  marks the words the voice is talking about.
- One counting figure per scene at most; it counts to a real value.
- Headlines state the point, like a news headline; they do not label the scene ("Overview").

## Helpers (look.py)

| Helper | Use |
| --- | --- |
| `headline(n, kicker, text)` | the scene headline with its red kicker; leaves at the end of the scene |
| `doc(x, y, w, source, lines, tin, tout)` | a document excerpt; a line `("text", cue)` gets a highlighter at that cue |
| `bars(x, y, w, rows, tin, tout, unit, source, vmax)` | a bar chart; a row is `(label, value, shown, cue, hot)` |
| `stack(x, y, w, parts, tin, tout, total)` | one bar in parts that build in order; a part is `(label, value, cue)` |
| `figure(x, y, a, b, label, tin, tout, dec, suffix)` | a number that counts from a to b |
| `caveat(text, tin, tout)` | a small note at the top right: what is an illustration or a model |
