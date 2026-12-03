"""Writes the project theme: an accent colour and, if given, a logo.
python3 theme.py <scenes dir> [--accent '#rrggbb'] [--logo file.png|.svg]
It writes <scenes dir>/theme.css (loaded after style.css) and copies the logo to <scenes dir>/logo.<ext>,
which the generator's logo() helper shows. Run it again to change the theme: a flag you leave out keeps
what the last run set (the accent, the logo). style.css stays as shipped."""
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
    rgb = lambda h: tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))
    def rel(c):                                                              # WCAG relative luminance
        return sum(k * ((v / 255) / 12.92 if v / 255 <= 0.03928 else ((v / 255 + 0.055) / 1.055) ** 2.4) for k, v in zip((0.2126, 0.7152, 0.0722), c))
    def contrast(x, y):
        hi, lo = sorted((rel(x), rel(y)), reverse=True)
        return (hi + 0.05) / (lo + 0.05)
    # accent text sits on the style's surfaces: a light style needs a darker shade, a dark style a lighter
    # one; step it until it reads (4.5:1, as for body text) on every surface the style names
    style_css = (scenes / "style.css").read_text() if (scenes / "style.css").exists() else ""
    grounds = [rgb(v) for k, v in re.findall(r"--(paper|panel):\s*(#[0-9a-fA-F]{6})", style_css)] or [(255, 255, 255)]
    dark = rel(grounds[0]) < 0.2
    to = 255 if dark else 0
    for s in [0.2 + 0.05 * i for i in range(17)]:
        ink_rgb = tuple(round(c + (to - c) * s) for c in (r, g, b))
        if min(contrast(ink_rgb, gr) for gr in grounds) >= 4.5:
            break
    ink = "#%02x%02x%02x" % ink_rgb
    on = "#0f0f0e" if rel((r, g, b)) > 0.18 else "#ffffff"                  # the text drawn on a field of the accent
    css.append(f":root{{--accent:{a.accent.lower()};--accent-ink:{ink};--on-accent:{on}}}")
    print("accent", a.accent.lower(), "accent text", ink)
elif (scenes / "theme.css").exists():
    # a run that only changes the logo keeps the accent that an earlier run chose
    css += re.findall(r"^:root\{--accent:.*$", (scenes / "theme.css").read_text(), re.M)
if a.logo:
    src = Path(a.logo); assert src.is_file(), f"no logo file at {src}"
    assert src.suffix.lower() in (".png", ".jpg", ".jpeg", ".svg", ".webp"), "the logo must be a PNG, JPEG, SVG, or WebP file"
    for old in scenes.glob("logo.*"): old.unlink()
    dst = scenes / f"logo{src.suffix.lower()}"; shutil.copyfile(src, dst)
    print("logo", dst)
(scenes / "theme.css").write_text("\n".join(css) + "\n")
print("wrote", scenes / "theme.css")
