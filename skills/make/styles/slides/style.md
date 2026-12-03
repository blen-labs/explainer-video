---
name: slides
description: Clean title-and-content scenes on light paper: headings, cards, boxes, bars. The old default.
best_for: internal updates and status reports, where a plain, familiar look is the point
fonts: inter, jetbrains-mono
---

# slides

A light stage with a heading at the top of each scene, one persistent picture (boxes, an axis), and
cards or bars beside it. It is the most familiar look and the least distinctive: choose it when the
audience wants a status update, not a story.

## Rules

- A heading per scene, without a number above it: the progress bar says where we are.
- One persistent picture (`box`, an axis with one scale) that scenes light up, rather than a new
  layout per scene.
- A card holds facts the voice does not say word for word: numbers, names, short labels.
- Text at 22 px and up; nothing within 128 px of the left and right edges.

## Helpers (look.py)

| Helper | Use |
| --- | --- |
| `heading(n, title, kicker=None)` | the scene heading; enters at `n`, leaves at `ne` |
| `txt(x, y, text, tin, tout, style, cls)` | a line of text |
| `bar(x, y, w, h, color, tin, d, lin, tout)` | a bar that grows from the left |
| `card(x, y, w, tag, items, tout, hot)` | a card whose lines rise at their own cues |
| `box(x, y, label, tin, lit, tout)` | a labelled box of the persistent picture |
