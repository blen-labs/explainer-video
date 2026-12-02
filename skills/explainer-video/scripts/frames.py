"""Takes a middle frame and an end frame of every scene from the FINAL video file and joins them into
contact sheets (12 frames each), so an agent can look at what the viewer will see.
python3 frames.py <all.json> <final.mp4> <out dir>     -> <out dir>/sheet-01.jpg ..."""
import json, subprocess, sys
from pathlib import Path

scenes = json.load(open(sys.argv[1]))["video"]["scenes"]
video, out = sys.argv[2], Path(sys.argv[3]); out.mkdir(parents=True, exist_ok=True)
files = []
for i, s in enumerate(scenes, 1):
    for tag, t in (("mid", s["start"] + s["dur"] * 0.5), ("end", s["start"] + s["dur"] - 0.9)):
        f = out / f"s{i:02d}-{tag}.png"
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-ss", f"{t:.2f}", "-i", video, "-frames:v", "1", "-vf", "scale=960:540", str(f)], check=True)
        files.append(str(f))
for n in range(0, len(files), 12):
    part = files[n:n + 12]
    args = [x for f in part for x in ("-i", f)]
    lay = "|".join(f"{(i % 2) * 960}_{(i // 2) * 540}" for i in range(len(part)))
    fl = "".join(f"[{i}]null[v{i}];" for i in range(len(part))) + "".join(f"[v{i}]" for i in range(len(part))) + f"xstack=inputs={len(part)}:layout={lay}:fill=white"
    if len(part) == 1: fl = "[0]null"
    sheet = out / f"sheet-{n // 12 + 1:02d}.jpg"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", *args, "-filter_complex", fl, "-q:v", "3", str(sheet)], check=True)
    print(sheet, "(left column: middle of the scene, right column: its end)")
