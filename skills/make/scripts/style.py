"""Lists the visual styles, and sets one up in a project.

python3 style.py list
python3 style.py apply <style> <project dir> [--force]

apply copies into the project: scenes/base.css, scenes/cue.js, the style's scenes/style.css and its
fonts (with their licences) into scenes/fonts/, build/stage.py and the style's build/look.py, an
empty scenes/theme.css if there is none (theme.py writes it), and the style's example generator as
build/gen.py if the project has none (--force replaces it). It records the style in style.json."""
import json, re, shutil, sys
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
STYLES = SKILL / "styles"


def meta(name):
    text = (STYLES / name / "style.md").read_text()
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    out = {}
    for line in (m.group(1) if m else "").splitlines():
        k, _, v = line.partition(":")
        out[k.strip()] = v.strip()
    out["fonts"] = [f.strip() for f in out.get("fonts", "").split(",") if f.strip()]
    return out


def names():
    return sorted(p.name for p in STYLES.iterdir() if (p / "style.md").exists())


def list_styles():
    for n in names():
        m = meta(n)
        prev = STYLES / n / "preview.jpg"
        print(f"{n:10} {m.get('description', '')}")
        print(f"{'':10} best for: {m.get('best_for', '')}")
        if prev.exists():
            print(f"{'':10} preview: {prev}")


def apply(name, project, force=False):
    if name not in names():
        sys.exit(f"no style {name!r}; the styles are: {', '.join(names())}")
    P, S = Path(project), STYLES / name
    scenes, build = P / "scenes", P / "build"
    scenes.mkdir(parents=True, exist_ok=True); build.mkdir(parents=True, exist_ok=True)
    old = json.loads((P / "style.json").read_text()).get("style") if (P / "style.json").exists() else None
    for f in ("base.css", "cue.js"):
        shutil.copyfile(SKILL / "assets" / f, scenes / f)
    shutil.copyfile(S / "style.css", scenes / "style.css")
    if not (scenes / "theme.css").exists():
        (scenes / "theme.css").write_text("/* Project theme. theme.py writes this file; the page loads it after style.css. */\n")
    if (scenes / "fonts").exists():
        shutil.rmtree(scenes / "fonts")
    for fam in meta(name)["fonts"]:
        shutil.copytree(SKILL / "fonts" / fam, scenes / "fonts" / fam)
    shutil.copyfile(SKILL / "scripts" / "stage.py", build / "stage.py")
    shutil.copyfile(S / "look.py", build / "look.py")
    gen = build / "gen.py"
    if force or not gen.exists():
        shutil.copyfile(S / "example" / "gen.py", gen)
        print("wrote build/gen.py from the style's example: replace its scenes with yours")
    elif old and old != name:
        print(f"the style changed from {old} to {name}: build/gen.py still uses {old}'s helpers; rewrite its scenes with {name}'s look.py")
    (P / "style.json").write_text(json.dumps({"style": name}) + "\n")
    print(f"style {name} applied to {P}: fonts {', '.join(meta(name)['fonts'])}")


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a or a[0] == "list":
        list_styles()
    elif a[0] == "apply" and len(a) >= 3:
        apply(a[1], a[2], "--force" in a)
    else:
        sys.exit(__doc__)
