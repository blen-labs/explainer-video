"""Checks the voice scripts with a pretend voice: nothing is sent, and no voice package is needed. Each word is a tone, so its time can be measured."""
import contextlib, http.server, io, json, math, os, sys, tempfile, threading
from array import array
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import voice_words as local
import voice_words_elevenlabs as v

def pretend(text, a, before, after):
    pcm, starts, ends, t = array("h"), [], [], 0.25
    pcm.extend([0] * int(t * v.SR))
    for i, ch in enumerate(text):
        d = 0.5 if ch == " " and text[i - 1] in ".,?" else 0.07
        starts.append(t); ends.append(t + d); t += d
        n = int(t * v.SR) - len(pcm)
        pcm.extend([0] * n if ch == " " else [int(9000 * math.sin(2 * math.pi * 300 * k / v.SR)) for k in range(n)])
    return pcm.tobytes(), starts, ends

real, v.el.speak = v.el.speak, pretend
with tempfile.TemporaryDirectory() as tmp:
    score = Path(tmp) / "score.json"
    lines = [{"text": "One line here.", "gap": 0.2}, {"text": "Then BLEN again.", "gap": 0.9}, {"text": "The end."}]
    score.write_text(json.dumps({"size": "9:16", "lines": lines, "say": [["BLEN", "Blen"]]}))
    sys.argv = ["x", str(score), tmp]
    v.main()
    import wave
    with wave.open(tmp + "/voice.wav") as w:
        pcm = array("h", w.readframes(w.getnframes()))
    got = json.loads((Path(tmp) / "words.json").read_text())
    W = got["words"]
    assert [w["w"] for w in W] == " ".join(x["text"] for x in lines).split(), W
    loud = lambda t0, t1: max(map(abs, pcm[int(t0 * v.SR):int(t1 * v.SR)]), default=0)
    for w in W:
        assert loud(w["start"] + 0.005, w["start"] + 0.03) > 3000 and loud(w["end"] - 0.03, w["end"] - 0.005) > 3000, f"not heard at its time: {w}"
    for a, b, gap in ((2, 3, 0.2), (5, 6, 0.9)):
        assert abs(W[b]["start"] - W[a]["end"] - gap) < 0.01 and loud(W[a]["end"] + 0.01, W[b]["start"] - 0.01) == 0, (W[a], W[b])
    assert got["from"] == {"lines": lines, "say": [["BLEN", "Blen"]], "lead": None, "tail": None} and len(got["audio"]) == 64, got

    # ---- what is shown before a yes is what would be sent; a line that cannot be used stops before that ----
    def script(*args):
        out, stop = io.StringIO(), ""
        sys.argv = ["x", str(score), tmp, *args]
        with contextlib.redirect_stdout(out):
            try: v.main()
            except SystemExit as e: stop = str(e.code)
        return out.getvalue(), stop
    sent = []
    v.el.speak = lambda text, *a: sent.append(text) or pretend(text, *a)
    shown, _ = script("--dry-run")
    assert "One line here.\nThen Blen again.\nThe end.\n" in shown and not sent, shown
    score.write_text(json.dumps({"lines": [{"text": "One."}, {"text": "..."}]}))
    assert "line 2 has no words" in script()[1] and not sent, sent
    score.write_text(json.dumps({"lines": [{"text": "こんにちは 世界。"}]}))
    script(); assert [w["w"] for w in json.loads((Path(tmp) / "words.json").read_text())["words"]] == ["こんにちは", "世界。"]
    os.remove(tmp + "/voice.wav"); os.symlink(tmp + "/elsewhere", tmp + "/voice.wav"); sent.clear()
    assert "is a link" in script()[1] and not sent and not os.path.exists(tmp + "/elsewhere")

# ---- a redirect must not carry the key to another server ----
got = []
class Other(http.server.BaseHTTPRequestHandler):
    def do_GET(self): got.append(dict(self.headers)); self.send_response(200); self.end_headers(); self.wfile.write(b"{}")
    def log_message(self, *a): pass
other = http.server.HTTPServer(("127.0.0.1", 0), Other)
class First(Other):
    def do_POST(self): self.send_response(302); self.send_header("Location", f"http://localhost:{other.server_port}/"); self.end_headers()
    do_GET = do_POST
first = http.server.HTTPServer(("127.0.0.1", 0), First)
for s in (first, other): threading.Thread(target=s.serve_forever, daemon=True).start()
os.environ.update(ELEVENLABS_API_KEY="pretend", no_proxy="*"); v.el.API = f"http://127.0.0.1:{first.server_port}"
for ask in (("POST", "/", {"text": "x"}), ("GET", "/")):
    try: v.el.call(*ask); raise AssertionError("a redirect was followed")
    except RuntimeError as e: assert "302" in str(e), e
assert not got, "the key reached another server"

# ---- the local voice: a pause is as long as the score asks, whatever each line keeps around it ----
rooms = [(0.06, 0.12, 0.35), (0.01, 0.05, 0.2), (0.06, 0.12, 0.1), (0.03, 0.12, 0.5)]
q = local.quiets(rooms)
for i, want in enumerate((0.35, 0.2, 0.15, 0.5)):          # the third keeps 0.12 and 0.03 by itself, more than its 0.1
    after = rooms[i + 1][0] if i + 1 < len(rooms) else 0
    assert abs(rooms[i][1] + q[i] + after - want) < 1e-9, (i, q)
print("ok   ElevenLabs words keep their times when the pauses change")
