---
tags: [explainer-video]
max_turns: 60
timeout_seconds: 1800
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

in the system style, i need a short narrated video (3 or 4 scenes, about a minute) that explains to my team why we moved our nightly report job from one big query to one query per region. the old job took about 40 minutes and failed whenever one region was slow; the new one runs the 6 regions 2 at a time and a slow region only delays itself. don't download anything without asking me, and stop before recording the voice. put it all in a folder called nightly-video. i want to see the script, the sources file and still frames first.
