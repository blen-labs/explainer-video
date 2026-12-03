"""Writes the project theme: an accent colour and, if given, a logo.
python3 theme.py <scenes dir> [--accent '#rrggbb'] [--logo file.png|.svg]
It writes <scenes dir>/theme.css (loaded after style.css) and copies the logo to <scenes dir>/logo.<ext>,
which the generator's logo() helper shows. Run it again to change the theme; style.css stays as shipped."""
import argparse, re, shutil
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("scenes"); ap.add_argument("--accent"); ap.add_argument("--logo")
a = ap.parse_args()
scenes = Path(a.scenes); scenes.mkdir(parents=True, exist_ok=True)
css = ["/* Project theme. theme.py writes this file; the page loads it after style.css. */"]
if a.accent:
    m = re.fullmatch(r"#([0-9a-fA-F]{6})", a.accent)
    assert m, "accent must be a colour like #1f5fd0"
    r, g, b = (int(m.group(1)[i:i + 2], 16) for i in (0, 2, 4))
    ink = "#%02x%02x%02x" % tuple(round(c * 0.8) for c in (r, g, b))      # a darker shade, for accent text
    lum = sum(k * (c / 255) ** 2.2 for k, c in zip((0.2126, 0.7152, 0.0722), (r, g, b)))
    on = "#0f0f0e" if lum > 0.18 else "#ffffff"                              # the text drawn on a field of the accent
    css.append(f":root{{--accent:{a.accent.lower()};--accent-ink:{ink};--on-accent:{on}}}")
    print("accent", a.accent.lower(), "accent text", ink)
if a.logo:
    src = Path(a.logo); assert src.is_file(), f"no logo file at {src}"
    assert src.suffix.lower() in (".png", ".jpg", ".jpeg", ".svg", ".webp"), "the logo must be a PNG, JPEG, SVG, or WebP file"
    for old in scenes.glob("logo.*"): old.unlink()
    dst = scenes / f"logo{src.suffix.lower()}"; shutil.copyfile(src, dst)
    print("logo", dst)
(scenes / "theme.css").write_text("\n".join(css) + "\n")
print("wrote", scenes / "theme.css")
