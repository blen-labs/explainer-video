"""Contact sheets (12 frames each, two columns), so an agent can look at what the viewer will see.
python3 frames.py <all.json> <final.mp4> <out dir>    a middle and an end frame of every scene, taken
                                                      from the FINAL video file -> <out dir>/sheet-01.jpg ...
python3 frames.py --stills <stills dir> [<out dir>]   the stills that render.mjs wrote (frame_<t>.png), in
                                                      time order -> <out dir, default the stills dir>/sheet-01.jpg ..."""
import json, re, subprocess, sys
from pathlib import Path


def sheets(files, out, note):
    """Join the images into sheets of 12, left to right and top to bottom; print each sheet's path."""
    for old in out.glob("sheet-*.jpg"):
        old.unlink()
    for n in range(0, len(files), 12):
        part = files[n:n + 12]
        args = [x for f in part for x in ("-i", str(f))]
        lay = "|".join(f"{(i % 2) * 960}_{(i // 2) * 540}" for i in range(len(part)))
        fl = ("".join(f"[{i}]scale=960:540[v{i}];" for i in range(len(part))) + "".join(f"[v{i}]" for i in range(len(part)))
              + f"xstack=inputs={len(part)}:layout={lay}:fill=white") if len(part) > 1 else "[0]scale=960:540"
        sheet = out / f"sheet-{n // 12 + 1:02d}.jpg"
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", *args, "-filter_complex", fl, "-q:v", "3", str(sheet)], check=True)
        print(sheet, note(n, part))


a = sys.argv[1:]
if a[:1] == ["--stills"] and len(a) in (2, 3):
    src = Path(a[1]); out = Path(a[2]) if len(a) == 3 else src; out.mkdir(parents=True, exist_ok=True)
    stills = sorted(src.glob("frame_*.png"), key=lambda f: float(re.fullmatch(r"frame_([\d.]+)\.png", f.name).group(1)))
    if not stills:
        sys.exit(f"no frame_<t>.png in {src}: render the stills first (render.mjs ... stills)")
    sheets(stills, out, lambda n, part: "(left to right, then down; times " + ", ".join(f.name[6:-4] for f in part) + " s)")
elif len(a) == 3:
    scenes = json.load(open(a[0]))["video"]["scenes"]
    video, out = a[1], Path(a[2]); out.mkdir(parents=True, exist_ok=True)
    files = []
    for i, s in enumerate(scenes, 1):
        for tag, t in (("mid", s["start"] + s["dur"] * 0.5), ("end", s["start"] + s["dur"] - 0.9)):
            f = out / f"s{i:02d}-{tag}.png"
            subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-ss", f"{t:.2f}", "-i", video, "-frames:v", "1", "-vf", "scale=960:540", str(f)], check=True)
            files.append(f)
    sheets(files, out, lambda n, part: f"(scenes {n // 2 + 1} to {(n + len(part)) // 2}; left column: middle of the scene, right column: its end)")
else:
    sys.exit(__doc__)
