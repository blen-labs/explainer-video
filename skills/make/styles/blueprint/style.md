---
name: blueprint
description: One large technical drawing on dark blue; the camera flies between its parts while wires draw themselves and data travels along them.
best_for: architecture, integrations, data flows, incidents: anything that is a system with parts
fonts: ibm-plex-sans, ibm-plex-mono
---

# blueprint

The whole video is one drawing of the system, larger than the frame. The camera moves over it:
wide to show the whole, close to show one part. Parts are drawn as outlines that draw themselves,
wires connect them, a dot travels along a wire to show a request, and dimension lines measure time
or distance like an engineering drawing. A title block in the top right corner says which sheet we
are on; the bottom of the frame stays clear for captions.

## Rules

- Lay the drawing out once, for the whole video, in world coordinates (3840 x 2160). Scenes move the
  camera; they do not rebuild the picture.
- Frame a shot by the parts in it: `cam.move(cue, frame("api", "cache"))`. Never hand-type a transform.
- Show flow with `pulse()` along a wire, at the sentence that describes it.
- Use amber (`hot=True`) for the one thing each scene is about; everything else stays blue.
- On-screen text is labels and measures, not sentences.
- World text at 40 px or more: the wide shot scales it down by half.

## Helpers (look.py)

| Helper | Use |
| --- | --- |
| `cam = world(first=..)` ... `cam.close()` | open the drawing; place parts between the two |
| `node(id, x, y, label, tin, sub=None, w=420, h=150, hot=False)` | a part, drawn as an outline |
| `wire(a, b, tin, d=0.9, hot=False)` | a wire from part a to part b that draws itself; returns its path |
| `pulse(path, tin, d=1.0)` | a dot that travels along a wire |
| `dim(x0, x1, y, label, tin, tout=None)` | a dimension line with its measure |
| `note(x, y, text, tin, tout=None)` | a short amber note in the drawing |
| `frame(*ids, pad=0)` | the box around some parts, for `cam.move()` |
| `title(n, text)` | the scene title, fixed on screen |
| `titleblock(name)` | the drawing's title block with the sheet number; replaces the progress bar |
