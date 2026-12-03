"""The film's own sound, made here from numbers (no samples, no download): interface sounds at the cues
the page's helpers recorded, and, for a style with `music: bright`, `calm` or `pulse` in its style.md, a quiet music bed that
runs from the first frame to the last. mux.sh mixes both under the voice and lowers the music while
the voice speaks.

python3 sound.py <project dir> [--music bright|calm|pulse|off]
The music is the user's choice: --music sets it and keeps it in style.json, so a later run uses it too.
With no choice made, the style's own mood plays (its style.md); --no-music is the same as --music off.
Reads style.json, scenes/page.html (elements with data-sfx) and all.json; writes sound/sfx.wav and
sound/music.wav (only what the film has), and prints each sound's time. The same page and timing give
the same sound: the random numbers have a fixed seed."""
import json, math, random, re, struct, sys, wave
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import style as styles

SR_FX, SR_MU = 48000, 24000


def clock(all_json):
    S = json.load(open(all_json))["video"]
    def at(expr):
        m = re.match(r"^(\d+)(?:\.(\d+)|(e))?([+-][\d.]+)?$", str(expr).strip())
        assert m, f"bad cue {expr!r}"
        sc = S["scenes"][int(m.group(1)) - 1]
        t = sc["cues"][int(m.group(2))] if m.group(2) is not None else sc["start"] + sc["dur"] if m.group(3) else sc["start"]
        return t + (float(m.group(4)) if m.group(4) else 0)
    return at, S["duration"]


def events(page, at):
    out = []
    for m in re.finditer(r"<div [^>]*data-sfx=\"(\w+)\"[^>]*>", page):
        tag = m.group(0)
        t = at(re.search(r'data-in="([^"]+)"', tag).group(1))
        d = re.search(r'data-d="([\d.]+)"', tag)
        out.append((t, m.group(1), float(d.group(1)) if d else 0.0))
    return sorted(out)


def add(buf, i0, sig, gain=1.0):
    for k, v in enumerate(sig):
        j = i0 + k
        if 0 <= j < len(buf):
            buf[j] += v * gain


def lowpass(sig, cut, sr):
    a = 1 - math.exp(-2 * math.pi * cut / sr); y = 0.0; out = []
    for v in sig:
        y += a * (v - y); out.append(y)
    return out


# ---- interface sounds (48 kHz) ----
def s_click(rng):
    n = int(0.03 * SR_FX); out = []
    for i in range(n):
        t = i / SR_FX
        out.append(0.9 * math.exp(-t / 0.0025) * rng.uniform(-1, 1) + 0.6 * math.exp(-t / 0.006) * math.sin(2 * math.pi * 2600 * t))
    hp = [out[0]] + [out[i] - 0.85 * out[i - 1] for i in range(1, n)]          # thin it: a click, not a thump
    up = [0.45 * v for v in hp]                                                  # the release, 70 ms later
    return hp + [0.0] * int(0.07 * SR_FX - n) + up


def s_tap(rng):
    n = int(0.03 * SR_FX); f = rng.uniform(150, 210)
    noise = lowpass([rng.uniform(-1, 1) * math.exp(-i / SR_FX / 0.004) for i in range(n)], rng.uniform(2500, 4200), SR_FX)
    return [2.2 * noise[i] + 0.35 * math.exp(-i / SR_FX / 0.008) * math.sin(2 * math.pi * f * i / SR_FX) for i in range(n)]


def s_tick(rng):
    n = int(0.12 * SR_FX)
    return [math.exp(-i / SR_FX / 0.035) * (0.7 * math.sin(2 * math.pi * 1320 * i / SR_FX) + 0.25 * math.sin(2 * math.pi * 2640 * i / SR_FX)) for i in range(n)]


def s_pop(rng):
    n = int(0.12 * SR_FX); out = []; ph = 0.0
    for i in range(n):
        t = i / SR_FX; f = 360 + 300 * min(1, t / 0.05)
        ph += 2 * math.pi * f / SR_FX
        out.append(math.sin(ph) * (1 - math.exp(-t / 0.003)) * math.exp(-t / 0.03))
    return out


def s_push(rng, d):
    n = int(max(0.3, d) * SR_FX)
    raw = [rng.uniform(-1, 1) for _ in range(n)]
    low = lowpass(lowpass(raw, 700, SR_FX), 900, SR_FX)
    return [3.0 * v * math.sin(math.pi * i / n) ** 2 for i, v in enumerate(low)]


def s_chime(rng):
    n = int(2.2 * SR_FX); out = [0.0] * n
    for f0, t0 in ((880.0, 0.0), (1318.5, 0.11)):
        i0 = int(t0 * SR_FX)
        for i in range(n - i0):
            t = i / SR_FX; env = math.exp(-t / 0.7)
            out[i0 + i] += 0.5 * env * math.sin(2 * math.pi * f0 * t + 1.2 * env * math.sin(2 * math.pi * f0 * 3.5 * t))
    return out


def s_page(rng):
    """A sheet slides onto a desk: a soft brush of noise, then a low touch as it lands."""
    n = int(0.45 * SR_FX)
    raw = lowpass(lowpass([rng.uniform(-1, 1) for _ in range(n)], 3200, SR_FX), 4200, SR_FX)
    hp = [raw[0]] + [raw[i] - 0.92 * raw[i - 1] for i in range(1, n)]
    out = []
    for i, v in enumerate(hp):
        t = i / SR_FX
        out.append(2.4 * v * min(1, t / 0.06) * math.exp(-max(0, t - 0.06) / 0.12) + 0.5 * math.exp(-max(0, t - 0.3) / 0.03) * (t > 0.3) * math.sin(2 * math.pi * 110 * t))
    return out


def s_mark(rng, d):
    """A felt highlighter along a line: a soft, grainy stroke for d seconds."""
    n = int(max(0.2, d) * SR_FX)
    low = lowpass(lowpass([rng.uniform(-1, 1) for _ in range(n)], 2400, SR_FX), 2400, SR_FX)
    f = rng.uniform(9, 14)
    return [3.0 * v * math.sin(math.pi * i / n) ** 0.6 * (0.75 + 0.25 * math.sin(2 * math.pi * f * i / SR_FX)) for i, v in enumerate(low)]


def s_pen(rng, d):
    """A pen on paper: short scratches of bright noise for d seconds."""
    n = int(max(0.15, d) * SR_FX)
    raw = [rng.uniform(-1, 1) for _ in range(n)]
    hp = [raw[0]] + [raw[i] - 0.6 * raw[i - 1] for i in range(1, n)]
    band = lowpass(hp, 6000, SR_FX)
    grain, g, out = int(0.03 * SR_FX), 1.0, []
    for i, v in enumerate(band):
        if i % grain == 0:
            g = rng.uniform(0.35, 1.0)
        out.append(1.6 * v * g * math.sin(math.pi * i / n) ** 0.5)
    return out


def s_send(rng, d):
    """A request leaves along a wire: a short swish of noise that rises in pitch, for about d seconds."""
    n = int(min(0.6, max(0.2, d * 0.7)) * SR_FX); y = 0.0; out = []
    for i in range(n):
        k = i / n
        a = 1 - math.exp(-2 * math.pi * (500 + 3500 * k * k) / SR_FX)
        y += a * (rng.uniform(-1, 1) - y)
        out.append(2.2 * y * math.sin(math.pi * k) ** 1.5)
    return out


LEVEL = {"send": 0.05, "click": 0.22, "tap": 0.09, "tick": 0.10, "pop": 0.12, "push": 0.05, "chime": 0.16, "page": 0.10, "mark": 0.05, "pen": 0.05}


def thin(evs, gap=0.25):
    """Sounds of one kind closer than `gap` seconds blur into a rattle: keep the first of each run."""
    last, out = {}, []
    for t, name, d in evs:
        if name not in ("type", "push", "mark", "pen", "send") and t - last.get(name, -9) < gap:
            continue
        last[name] = t; out.append((t, name, d))
    return out


def render_fx(evs, dur, seed=7):
    rng = random.Random(seed)
    buf = [0.0] * int((dur + 2.5) * SR_FX)
    for t, name, d in thin(evs):
        i0 = int(t * SR_FX)
        if name == "type":
            at_ = 0.0
            while at_ < d:
                add(buf, i0 + int(at_ * SR_FX), s_tap(rng), LEVEL["tap"] * rng.uniform(0.6, 1.0))
                at_ += rng.uniform(0.055, 0.1)
        elif name in ("push", "mark", "pen", "send"):
            add(buf, i0, {"push": s_push, "mark": s_mark, "pen": s_pen, "send": s_send}[name](rng, d), LEVEL[name])
        elif name in ("click", "tick", "pop", "chime", "page"):
            add(buf, i0, {"click": s_click, "tick": s_tick, "pop": s_pop, "chime": s_chime, "page": s_page}[name](rng), LEVEL[name])
        else:
            print("unknown sound:", name, file=sys.stderr)
    return buf[:int(dur * SR_FX)]


# ---- the music bed (24 kHz): four chords, a soft pad, a low bass, and a keyboard part. A style's
# style.md picks the mood: bright (a product video), calm (documents), pulse (systems) ----
def hz(m):
    return 440.0 * 2 ** ((m - 69) / 12)


MOODS = {
    # chords (MIDI notes), beats a minute, piano notes (chance on the beat, off the beat), bass on (beats)
    "bright": ([[53, 57, 60, 64], [57, 60, 64, 67], [50, 53, 57, 60, 64], [46, 50, 53, 57]], 84, (0.5, 0.3), (0, 4)),    # Fmaj7 Am7 Dm9 Bbmaj7
    "calm": ([[48, 52, 55, 59], [45, 48, 52, 55], [41, 45, 48, 52], [43, 47, 50, 53]], 70, (0.28, 0.0), (0,)),          # Cmaj7 Am7 Fmaj7 G7
    "pulse": ([[50, 53, 57, 60], [46, 50, 53, 57], [43, 46, 50, 53], [45, 48, 52, 55]], 96, (0.35, 0.2), (0, 1, 2, 3, 4, 5, 6, 7)),  # Dm7 Bbmaj7 Gm7 Am7
}
MOODS["on"] = MOODS["bright"]


def pad_tone(notes, secs):
    n = int(secs * SR_MU); out = [0.0] * n
    att, rel = 1.4, 1.6
    for m in notes:
        for det, g in ((-0.0018, 0.5), (0.0018, 0.5), (1.0, 0.12)):
            f = hz(m + 12) * (2 if det == 1.0 else 1 + det)
            w = 2 * math.pi * f / SR_MU
            for i in range(n):
                t = i / SR_MU
                env = min(1, t / att) * min(1, max(0, (secs - t) / rel))
                out[i] += g * env * math.sin(w * i)
    return out


def ep_tone(m, secs=1.4):
    n = int(secs * SR_MU); f = hz(m); w = 2 * math.pi * f / SR_MU
    return [math.exp(-i / SR_MU / 0.42) * (1 - math.exp(-i / SR_MU / 0.004)) * math.sin(w * i + 1.6 * math.exp(-i / SR_MU / 0.15) * math.sin(w * i))
            for i in range(n)]


def bass_tone(m, secs):
    n = int(secs * SR_MU); w = 2 * math.pi * hz(m) / SR_MU
    return [min(1, i / 480) * min(1, (n - i) / 2400) * (0.85 + 0.15 * math.exp(-i / SR_MU / 0.3)) * (math.sin(w * i) + 0.25 * math.sin(2 * w * i))
            for i in range(n)]


def render_music(dur, mood="bright", seed=11):
    rng = random.Random(seed)
    CHORDS, BPM, (p_on, p_off), bass_beats = MOODS[mood]
    beat = 60 / BPM; span = 8 * beat                              # one chord for two bars
    n = int((dur + span) * SR_MU)
    buf = [0.0] * n
    pads = {i: pad_tone(c, span + 1.6) for i, c in enumerate(CHORDS)}
    eps, basses = {}, {}
    k = 0
    while k * span < dur:
        ci = k % len(CHORDS); c = CHORDS[ci]; t0 = k * span
        add(buf, int(t0 * SR_MU), pads[ci], 0.10)
        if t0 > 0:                                                # bass from the second chord on
            blen = min(4, 8 / len(bass_beats)) * beat * (0.6 if len(bass_beats) > 2 else 1)
            for b in bass_beats:
                bt = t0 + b * beat
                if bt < dur - 2:
                    basses.setdefault((c[0], blen), bass_tone(c[0] - 12, blen))
                    add(buf, int(bt * SR_MU), basses[(c[0], blen)], 0.16 if len(bass_beats) <= 2 else 0.11)
        if t0 >= span and t0 < dur - span:                         # the piano from the second chord to the last
            tones = sorted(c[1:] + [c[0] + 12, c[1] + 12])
            for s in range(16):
                if rng.random() < (p_on if s % 2 == 0 else p_off):
                    m = tones[(s * 3 + k) % len(tones)] + 12
                    eps.setdefault(m, ep_tone(m))
                    jit = rng.uniform(-0.008, 0.008)
                    add(buf, int((t0 + s * beat / 2 + jit) * SR_MU), eps[m], 0.07 * rng.uniform(0.6, 1.0))
        k += 1
    out = lowpass(buf[:int(dur * SR_MU)], 5000, SR_MU)
    fade = int(2.5 * SR_MU)
    for i in range(min(fade, len(out))):
        out[-1 - i] *= i / fade
    for i in range(min(int(1.2 * SR_MU), len(out))):
        out[i] *= i / (1.2 * SR_MU)
    return out


def write(path, sig, sr, peak=0.5):
    top = max(1e-9, max(abs(v) for v in sig))
    g = min(1.0, peak / top)
    with wave.open(str(path), "wb") as f:
        f.setnchannels(1); f.setsampwidth(2); f.setframerate(sr)
        f.writeframes(b"".join(struct.pack("<h", int(max(-1, min(1, v * g)) * 32767)) for v in sig))


def main():
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    P = Path(a[0])
    conf = json.loads((P / "style.json").read_text()) if (P / "style.json").exists() else {}
    name = conf.get("style")
    choice = "off" if "--no-music" in a else a[a.index("--music") + 1] if "--music" in a[:-1] else None
    if choice is not None:
        if choice not in MOODS and choice != "off":
            sys.exit(f"--music is one of {', '.join(m for m in MOODS if m != 'on')} or off, not {choice!r}")
        conf["music"] = choice
        (P / "style.json").write_text(json.dumps(conf) + "\n")
    # the user's choice first, then the style's own mood
    mood = conf.get("music") or (styles.meta(name).get("music", "off") if name else "off")
    music = mood in MOODS
    at, dur = clock(P / "all.json")
    evs = events((P / "scenes" / "page.html").read_text(), at)
    out = P / "sound"
    out.mkdir(exist_ok=True)
    for f in ("sfx.wav", "music.wav"):
        (out / f).unlink(missing_ok=True)
    if evs:
        write(out / "sfx.wav", render_fx(evs, dur), SR_FX, peak=0.6)
        counts = {}
        for _, n, _ in evs:
            counts[n] = counts.get(n, 0) + 1
        print("sounds:", ", ".join(f"{n} {c}" for n, c in sorted(counts.items())))
        print("first:", ", ".join(f"{t:.2f} {n}" for t, n, _ in evs[:8]))
    if music:
        write(out / "music.wav", render_music(dur, mood), SR_MU, peak=0.5)
        print(f"music: {mood}, {dur:.1f} s")
    if not evs and not music:
        print("no sound for this film: mux.sh joins the voice alone")


if __name__ == "__main__":
    main()
