// The film engine's self-test: no voice, no download beyond the drawing library. Exit 1 on any failure.
//   node selftest.mjs
// It checks what must hold on every machine (times, sizes, the lock, the same frame twice, each check able
// to fail), not the exact pixels: Skia draws edges a little differently on each platform.
import { mkdtempSync, mkdirSync, existsSync, rmSync, writeFileSync, symlinkSync } from "node:fs";
import { execFile, spawn, spawnSync } from "node:child_process";
import { tmpdir } from "node:os";
import { basename, join } from "node:path";
import { createHash } from "node:crypto";
import { HERE } from "./canvas.mjs";
import { resolveScore } from "./score.mjs";
import { Crew, NET_BLOCKED } from "./host.mjs";

const TMP = mkdtempSync(join(tmpdir(), "film-")); let failed = 0, made = 0;
const ok = (name, pass, more = "") => { if (!pass) failed++; console.log(`${pass ? "ok  " : "FAIL"} ${name}${pass ? "" : `  ${more}`}`); };
const film = (score, code, extra = () => {}) => { const d = join(TMP, `f${made++}`); mkdirSync(d); writeFileSync(join(d, "score.json"), JSON.stringify(score)); writeFileSync(join(d, "film.mjs"), code); extra(d); return d; };
const run = (file, ...a) => new Promise(r => execFile(process.execPath, [join(HERE, file), ...a], { env: { ...process.env, FILM_TEST_SECRET: "x" } }, (e, out, err) => r({ code: e ? e.code : 0, out: out + err })));

// ---- the score ----
const S = resolveScore({ size: "9:16", bpm: 120, lines: [{ text: "It falls. It falls in 2.5 seconds." }], keys: ["falls#2"], cues: [{ id: "b", at: "cue:a+0.5" }, { id: "a", at: "word:falls#2-0.1" }, { id: "c", at: "beat:3" }] });
ok("a cue follows a word", Math.abs(S.cues.a - (S.words[3].start - 0.1)) < 1e-6 && Math.abs(S.cues.b - S.cues.a - 0.5) < 1e-6 && S.cues.c === 1.5);
ok("a key word and a number are words", S.words[3].key && !S.words[1].key && S.words[5].w === "2.5", JSON.stringify(S.words));
ok("captions hold every word once", S.phrases.flatMap(p => p.words).length === S.words.length);
const throws = (name, score, spoken) => { let m = ""; try { resolveScore(score, spoken); } catch (e) { m = e.message; } ok(name, m); };
throws("a word that is not said is an error", { size: "1:1", lines: [{ text: "One." }], cues: [{ id: "a", at: "word:two" }] });
throws("two cues that wait for each other are an error", { size: "1:1", duration: 1, cues: [{ id: "a", at: "cue:b" }, { id: "b", at: "cue:a" }] });
throws("a recording of other words is an error", { size: "1:1", lines: [{ text: "One." }] }, { lines: ["Two."], words: [], duration: 1 });

// ---- the lock ----
const stop = { size: [64, 64], duration: 1 };
const breakouts = {
  "a built-in module": 'import fs from "node:fs"; export default k => () => {}',
  "a built-in module, later": 'export default async k => { await import("child_process"); return () => {} }',
  "a data: module": 'export default async k => { await import("data:text/javascript,1"); return () => {} }',
  "a file outside the folder": 'import "../outside.mjs"; export default k => () => {}',
  "getBuiltinModule": 'export default k => { process.getBuiltinModule("fs").readFileSync("/etc/hosts"); return () => {} }',
  "a web request": 'export default async k => { await fetch("http://127.0.0.1:9"); return () => {} }',
  "the environment": 'export default k => { if (!process.env.FILM_TEST_SECRET) throw new Error("no secret here"); return () => {} }',
  "a picture outside the folder": 'export default async k => { await k.image("../secret.png"); return () => {} }',
  "a picture through a link": 'export default async k => { await k.image("link.png"); return () => {} }',
  "a font that was not loaded": 'export default k => (g, t) => { g.font = "40px Arial"; g.fillText("x", 5, 50); }',
  "Math.random": 'export default k => (g, t) => { Math.random(); }',
};
writeFileSync(join(TMP, "secret.png"), "secret"); writeFileSync(join(TMP, "outside.mjs"), "");
const locks = await Promise.all(Object.values(breakouts).map(code => run("film.mjs", "stills", film(stop, code, d => symlinkSync(join(TMP, "secret.png"), join(d, "link.png"))), "0.5")));
// each must stop for the right reason, not because the test film is broken in some other way
const why = /only its own files|outside the film's folder|has been restricted|getBuiltinModule is not a function|fetch is not defined|no secret here|did not load with k\.font|use k\.rand/;
Object.keys(breakouts).forEach((name, i) => ok(`locked: ${name}`, locks[i].code === 1 && why.test(locks[i].out), locks[i].out.slice(0, 200)));
if (!NET_BLOCKED) console.log("note this Node has no network permission: only the import lock keeps the film's code off the network");

// ---- a film that passes, in every size, and gives the same frame whatever was drawn before it ----
const FONT = 'const F = k.font("f", "libre-franklin/libre-franklin-latin-800-normal.woff2");';
const good = `export default k => { ${FONT}
  const tex = k.pixels("tx", 64, 64, (x, y) => [x * 4, y * 4, 90]);
  return (g, t) => { g.fillStyle = "#123"; g.fillRect(0, 0, k.W, k.H);
    const cam = k.camera({ eye: [2 * Math.sin(t * 2), 3, 5], look: [0, 0, 0] }); k.lay(g, tex, [[-3, 0, -3], [3, 0, -3], [3, 0, 3], [-3, 0, 3]], cam, { n: 6 });
    k.layer(g, { blur: 4, alpha: 0.8 }, x => { x.fillStyle = "#e85"; x.fill(k.curve(k.circle(k.W / 2 + 200 * Math.sin(t * 5), k.H * 0.6, 120), true)); });
    g.fillStyle = "#fff"; g.font = '90px "f"'; const c = k.caption(t); let x = k.W * 0.1;
    if (c) for (const w of c.words) { g.globalAlpha = w.state === "now" ? 1 : 0.7; g.fillText(w.w, x, k.H * 0.3); x += k.measure(w.w + " ", g.font).w; } }; }`;
const words = { lines: [{ text: "One small test, then it is over." }], captions: { chars: 14 }, cues: [{ id: "go", at: "word:small", sound: "x" }] };
const sizes = ["9:16", "4:5", "1:1", "16:9"], goods = sizes.map(size => film({ size, ...words }, good));
(await Promise.all(goods.map(d => run("check.mjs", d)))).forEach((r, i) => ok(`a moving ${sizes[i]} film is clean`, r.code === 0, r.out.slice(0, 400)));
const sha = b => createHash("sha1").update(b).digest("hex"), one = [];
for (const ts of [[0.7], [0.2, 1.9, 0.7]]) { const c = new Crew(goods[0], 1); await c.run(ts.map(t => ({ t, blur: 4 })), a => { one.push(sha(a.body)); }); c.end(); }
ok("a frame does not depend on the frames before it", one[0] === one.at(-1));
const baked = film(stop, 'export function parts(k) { const c = k.canvas(8, 8); c.getContext("2d").fillRect(0, 0, 8, 8); return { "a-part": c }; } export default async k => { const p = await k.image("parts/a-part.png"); return g => g.drawImage(p, 0, 0); }');
const b1 = await run("film.mjs", "bake", baked), b2 = await run("film.mjs", "stills", baked, "0.5");
ok("textures are baked inside the lock", b1.code === 0 && b2.code === 0 && existsSync(join(baked, "parts", "a-part.png")), b1.out + b2.out);
const sly = film(stop, 'export function parts(k) { return { "../../out": k.canvas(8, 8) }; } export default k => () => {}'), b3 = await run("film.mjs", "bake", sly);
ok("locked: a part cannot leave its folder", b3.code === 1 && /cannot be a part's name/.test(b3.out), b3.out);
const c1 = new Crew(goods[3], 1); let bytes = 0; await c1.run([{ t: 0.1 }], a => { bytes = a.body.length; }); c1.end();
ok("a 16:9 frame is 1920x1080", bytes === 1920 * 1080 * 4, bytes);

// ---- every check can fail ----
const faults = `export default k => { ${FONT} return (g, t) => { g.fillStyle = "#222"; g.fillRect(0, 0, k.W, k.H); g.fillStyle = "#fff";
  for (let i = 0; i < 900; i++) { g.globalAlpha = 0.05; g.fillRect(k.rand(i, t) * k.W, k.rand(t, i) * k.H, 2, 2); } g.globalAlpha = 1;
  g.font = '20px "f"'; g.fillText("tiny words", 200, 900); g.font = '80px "f"'; g.fillText("under buttons", 200, 1800); g.fillStyle = "#2b2b2b"; g.fillText("faint words", 200, 1100); }; }`;
const r = await run("check.mjs", film({ size: "9:16", tail: 1, lines: [{ text: "Hello." }], cues: [{ id: "bang", at: "word:Hello", sound: "x" }] }, faults));
for (const kind of ["STILL", "SLOW HOOK", "NO PICTURE", "NOT SHOWN", "COVERED", "SMALL", "FAINT"]) ok(`the check finds: ${kind}`, r.out.includes(kind), r.out.slice(0, 600));

const hidden = body => `export default k => { ${FONT} return (g, t) => { g.fillStyle = "#222"; g.fillRect(0, 0, k.W, k.H); g.drawImage(k.once("w", 400, 200, x => { x.fillStyle = "#fff"; x.font = '90px "f"'; x.fillText("Hello", 10, 120); }), 200, 700); ${body} }; }`;
const said = { size: "9:16", tail: 0.5, lines: [{ text: "Hello." }] };
const [h1, h2] = await Promise.all([hidden(""), hidden('k.noteAt("Hello", [[210, 750], [450, 750], [450, 820], [210, 820]], 90);')].map(code => run("check.mjs", film(said, code))));
ok("words in a texture count only when the film notes them", h1.out.includes("NOT SHOWN") && !h2.out.includes("NOT SHOWN"), h1.out + h2.out);

// ---- the sound ----
const KNOCK = 's.put(s.body(s.knock(1), [[210, 0.3, 1], [530, 0.2, 0.6], [1900, 0.1, 0.4]]), "cue:hit", -3);';
const tune = code => film({ size: "1:1", duration: 2, cues: [{ id: "hit", at: 0.5, sound: "a knock" }, { id: "end", at: 1.4, sound: "a knock" }] }, good, d => writeFileSync(join(d, "sound.mjs"), code));
const both = KNOCK + KNOCK.replace("cue:hit", "cue:end"), sounds = [tune(`export default s => { ${both} }`), tune(`export default s => { ${KNOCK} }`), tune('import "node:fs"; export default s => {}'), tune(`export default s => { ${KNOCK.replace("cue:hit", "cue:none")} }`), tune('export default s => { s.put(s.make(0.2, t => t > 0.1 ? NaN : 1), "cue:hit"); }')];
const [m0, m1, m2, m3, m4] = await Promise.all(sounds.map(d => run("mix.mjs", d)));
ok("a film's sound comes out at -14 LUFS and under -1 dB", m0.code === 0 && existsSync(join(sounds[0], "audio", "mix.m4a")), m0.out);
ok("the check finds: NO SOUND", m1.code === 1 && m1.out.includes("NO SOUND"), m1.out);
ok("locked: a built-in module in the sound code", m2.code === 1 && /only its own files/.test(m2.out), m2.out);
ok("a sound with nothing to see is an error", m3.code === 1 && m3.out.includes("something to see"), m3.out);
ok("a broken sound is an error", m4.code === 1 && /broken|not a number/.test(m4.out), m4.out);
// a wrong level must be reported: measure a file that is too quiet, and a word under a loud sound
const { faults: level } = await import("./mix.mjs");
ok("the check finds: LOUDNESS", level.loudness({ I: -20, peak: -3 }) && level.loudness({ I: -14, peak: -0.4 }) && !level.loudness({ I: -14.3, peak: -1.2 }));
ok("the check finds: MASKED", level.masked(0.1, 0.09) && !level.masked(0.1, 0.02));

// ---- a small note stays a small change, and the whole chain joins up ----
const { compare } = await import("./compare.mjs");
const dot = at => film({ size: [320, 320], duration: 2, blur: 1, cues: [{ id: "hit", at: 0.5, sound: "a knock" }] }, `export default k => (g, t) => { g.fillStyle = "#357"; g.fillRect(0, 0, 320, 320); g.fillStyle = "#fff"; g.fillRect(20 + 100 * t, 200, 60, 60); if (t > ${at} && t < 1.5) g.fillRect(100, 40, 30, 30); }`, d => writeFileSync(join(d, "sound.mjs"), `export default s => { ${KNOCK} }`));
const [was, now] = [dot(9), dot(1)]; await Promise.all([was, now].map(d => run("film.mjs", "video", d)));
const cmp = await compare(join(was, "look", "picture.mp4"), join(now, "look", "picture.mp4"));
ok("a change is found where it is, and nowhere else", cmp.runs.length === 1 && Math.abs(cmp.runs[0][0] - 1) < 0.1 && Math.abs(cmp.runs[0][1] - 1.5) < 0.1, JSON.stringify(cmp));
const joined = await run("mix.mjs", now); ok("the picture and the sound join in one file", joined.code === 0 && existsSync(join(now, `${basename(now)}.mp4`)), joined.out);

const rough = await run("film.mjs", "video", now, "--draft"), told = await run("mix.mjs", now); ok("a draft picture is named as a draft", rough.code === 0 && /DRAFT/.test(told.out) && !/DRAFT/.test(joined.out), told.out);
const broken = film({ size: [320, 320], duration: 2, blur: 1, cues: [] }, `export default k => (g, t) => { if (t > 0.3) throw new Error("this film is broken"); }`);
const late = await Promise.race([run("film.mjs", "video", broken), new Promise(r => setTimeout(r, 20000, { code: 0, out: "it never ended" }).unref())]); ok("a film that fails in the middle of a render ends with its error", late.code === 1 && /this film is broken/.test(late.out), late.out);

const large = film({ size: "9:16", duration: 3, blur: 1, cues: [] }, `export default k => (g, t) => { g.fillStyle = "#357"; g.fillRect(0, 0, k.W, k.H); g.fillStyle = "#fff"; g.fillRect(200 * t, 200, 60, 60); }`);
const lone = new Crew(large, 1), held = []; await lone.run(Array.from({ length: 80 }, (_, i) => ({ t: i / 30, blur: 1 })), (a, i) => { if (i === 20 || i === 79) held.push(+spawnSync("ps", ["-o", "rss=", "-p", String(lone.men[0].p.pid)]).stdout / 1024); }); lone.end();
ok("a long render does not keep its pictures in memory", held[0] > 0 && held[1] - held[0] < 150, `${held.map(Math.round).join(" to ")} MB in 60 pictures`);

const waiting = `import { Crew } from ${JSON.stringify(new URL("./host.mjs", import.meta.url).href)}; const c = new Crew(${JSON.stringify(large)}, 2), a = Date.now(); await c.run([{ t: 0, blur: 1 }, { t: 1, blur: 1 }], () => {}); console.log(a, Date.now()); await new Promise(r => setTimeout(r, 300)); console.log(Date.now()); process.exit();`;
const temp = join(TMP, "turn"); mkdirSync(temp); writeFileSync(join(temp, `explainer-video-turn-${process.getuid()}`), "1 a process that is gone");
const pair = await Promise.all([0, 1, 2, 3].map(() => new Promise(r => { const p = spawn(process.execPath, ["--input-type=module", "-e", waiting], { env: { ...process.env, TMPDIR: temp } }); let o = ""; p.stdout.on("data", d => { o += d; }); p.on("close", () => r(o.trim().split(/\s+/).map(Number))); })));
pair.sort((a, b) => a[1] - b[1]);
ok("films drawn at once take turns, and a crash does not block the next", pair.every((p, i) => p.length === 3 && (!i || p[1] >= pair[i - 1][2])), JSON.stringify(pair));
rmSync(TMP, { recursive: true, force: true });
const speech = spawnSync("python3", [join(HERE, "voice_test.py")], { encoding: "utf8" }); ok("ElevenLabs words keep their times (a pretend voice; nothing is sent)", speech.status === 0, speech.stderr);
console.log(failed ? `${failed} failed` : "the film engine passes");
process.exit(failed ? 1 : 0);
