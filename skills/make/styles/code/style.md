---
name: code
description: A dark editor and terminal: real code with syntax colours, diffs that build line by line, a camera that zooms into the lines being discussed.
best_for: PR walkthroughs, bug fixes, API changes, release notes for developers
fonts: jetbrains-mono, inter
---

# code

The code is the picture. An editor shows the real file, a diff shows the real change line by line,
the camera zooms into the lines the voice is talking about, and a terminal types the real command
and prints its real output.

## Rules

- Show real code and real output, copied verbatim (the helpers mark them `data-raw`). Shorten a file
  to the lines that matter and say so in the file tab ("api.py, lines 10 to 24"); never invent output.
- One idea per shot: zoom to the lines being discussed with `cam.move(cue, lines("api", 3, 5))`.
- Mark with `focus()` the line the voice names, at the sentence that names it.
- Keep a file to 14 lines on screen; split a longer change into two shots.

## Helpers (look.py)

| Helper | Use |
| --- | --- |
| `cam = desk(w, h, first)` ... `cam.close()` | open the desk (a world); editors and terminals go between |
| `editor(id, x, y, w, tab, code, tin, tout, lang="py", first=1)` | a file with line numbers and syntax colours |
| `diff(id, x, y, w, tab, rows, tin, tout, lang="py")` | a change: rows `(" ", text)`, `("+", text, cue)`, `("-", text)` |
| `focus(id, line, cue, until=None)` | a highlight sweeps across one line, and goes at `until` |
| `terminal(id, x, y, w, rows, tin, tout)` | rows `("$ command", cue)` are typed, other rows print at their cue |
| `lines(id, a, b, pad=40)` | the box of lines a to b, for `cam.move()` |
| `title(n, text, kicker=None)` | the scene title, fixed on screen |
| `caveat(text, tin, tout)` | a small note at the top right |
