// The film engine's self-test: no voice, no download beyond the drawing library. Exit 1 on any failure.
//   node selftest.mjs
// It checks what must hold on every machine (times, sizes, the lock, the same frame twice, each check able
// to fail), not the exact pixels: Skia draws edges a little differently on each platform.
import { mkdtempSync, mkdirSync, existsSync, readFileSync, rmSync, writeFileSync, symlinkSync } from "node:fs";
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
const run = (file, ...a) => new Promise(r => execFile(process.execPath, [join(HERE, file), ...a], { env: { ...process.env, FILM_TEST_SECRET: "x", EXPLAINER_VIDEO_WAIT: "20" } }, (e, out, err) => r({ code: e ? e.code : 0, out: out + err })));

// ---- the score ----
const S = resolveScore({ size: "9:16", bpm: 120, lines: [{ text: "It falls. It falls in 2.5 seconds." }], keys: ["falls#2"], cues: [{ id: "b", at: "cue:a+0.5" }, { id: "a", at: "word:falls#2-0.1" }, { id: "c", at: "beat:3" }] });
ok("a cue follows a word", Math.abs(S.cues.a - (S.words[3].start - 0.1)) < 1e-6 && Math.abs(S.cues.b - S.cues.a - 0.5) < 1e-6 && S.cues.c === 1.5);
ok("a key word and a number are words", S.words[3].key && !S.words[1].key && S.words[5].w === "2.5", JSON.stringify(S.words));
ok("captions hold every word once", S.phrases.flatMap(p => p.words).length === S.words.length);
const throws = (name, score, spoken) => { let m = ""; try { resolveScore(score, spoken); } catch (e) { m = e.message; } ok(name, m); };
throws("a word that is not said is an error", { size: "1:1", lines: [{ text: "One." }], cues: [{ id: "a", at: "word:two" }] });
throws("two cues that wait for each other are an error", { size: "1:1", duration: 1, cues: [{ id: "a", at: "cue:b" }, { id: "b", at: "cue:a" }] });
throws("a recording of other words is an error", { size: "1:1", lines: [{ text: "One." }] }, { from: { lines: [{ text: "Two." }] }, words: [], duration: 1 });
const spoken = { from: { lines: [{ text: "One." }], voice: null, say: null }, words: [{ w: "One.", line: 0, start: 0.1, end: 0.9 }], duration: 1.5 }, one1 = { size: "1:1", lines: [{ text: "One." }] };
ok("a recording that fits its score is taken", resolveScore(one1, spoken).words.length === 1);
throws("a recording with another voice is an error", { ...one1, voice: { speed: 2 } }, spoken);
throws("a recording with another spelling is an error", { ...one1, say: [["One", "Won"]] }, spoken);
throws("a recording that does not say what it was made from is an error", one1, { ...spoken, from: undefined });
throws("a film that ends before its last word is an error", { ...one1, duration: 0.5 }, spoken);
throws("a cue that reads as another cue with an offset is an error", { size: "1:1", duration: 3, cues: [{ id: "hit", at: 0.5 }, { id: "hit-1", at: 2 }] });
ok("words in other scripts are words", resolveScore({ size: "1:1", lines: [{ text: "こんにちは 世界。" }], cues: [{ id: "a", at: "word:世界" }] }).cues.a > 0.2);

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
  "a picture opened by its path": `export default async k => { const p = new (await k.image("dot.png")).constructor(); p.src = ${JSON.stringify(join(TMP, "secret.png"))}; return () => {} }`,
  "a picture saved by its path": `export default k => { k.canvas(8, 8).savePng(${JSON.stringify(join(TMP, "stolen.png"))}); return () => {} }`,
  "a signal to another program": `export default k => { process._debugProcess(${process.pid}); return () => {} }`,
  "a font that was not loaded": 'export default k => (g, t) => { g.font = "40px Arial"; g.fillText("x", 5, 50); }',
  "Math.random": 'export default k => (g, t) => { Math.random(); }',
};
const DOT = Buffer.from("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==", "base64");
writeFileSync(join(TMP, "secret.png"), "secret"); writeFileSync(join(TMP, "outside.mjs"), "");
const locks = await Promise.all(Object.values(breakouts).map(code => run("film.mjs", "stills", film(stop, code, d => { symlinkSync(join(TMP, "secret.png"), join(d, "link.png")); writeFileSync(join(d, "dot.png"), DOT); }), "0.5")));
// each must stop for the right reason, not because the test film is broken in some other way
const why = /only its own files|outside the film's folder|has been restricted|(getBuiltinModule|savePng|_debugProcess) is not a function|opens only with k\.image|fetch is not defined|no secret here|did not load with k\.font|use k\.rand/;
Object.keys(breakouts).forEach((name, i) => ok(`locked: ${name}`, locks[i].code === 1 && why.test(locks[i].out), locks[i].out.slice(0, 200)));
ok("locked: nothing was saved outside the folder", !existsSync(join(TMP, "stolen.png")));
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
const victim = join(TMP, "victim.txt"), away = join(TMP, "away"); writeFileSync(victim, "mine"); mkdirSync(away);
const PART = 'export function parts(k) { return { tex: k.canvas(8, 8) }; } export default k => () => {}';
const [l1, l2, l3] = await Promise.all([["bake", d => { mkdirSync(join(d, "parts")); symlinkSync(victim, join(d, "parts", "tex.png")); }], ["bake", d => symlinkSync(away, join(d, "parts"))], ["stills", d => symlinkSync(away, join(d, "look"))]].map(([m, links]) => run("film.mjs", m, film(stop, PART, links), "0.5")));
ok("locked: no output goes through a link", [l1, l2, l3].every(x => x.code === 1 && /is a link/.test(x.out)) && readFileSync(victim, "utf8") === "mine" && !existsSync(join(away, "tex.png")), l1.out + l2.out + l3.out);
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

const shows = (word, code) => film({ size: "1:1", duration: 2, lines: [{ text: word }] }, `export default k => { ${FONT} return (g, t) => { g.fillStyle = "#123"; g.fillRect(0, 0, k.W, k.H); g.fillStyle = "#e85"; g.fillRect(900 * t % 800, 100, 300, 300); g.font = '120px "f"'; ${code} }; }`);
const [w1, w2, w3] = await Promise.all([shows("no", 'g.fillStyle = "#fff"; g.fillText("now", 300, 700);'), shows("no", 'g.fillStyle = "#fff"; g.fillText("n", 300, 700); g.fillText("o", 380, 700);'), shows("no", 'g.fillStyle = t > 1 && t < 1.2 ? "#fff" : "#1a2a3a"; g.fillText("no", 300, 700);')].map(d => run("check.mjs", d)));
ok("a word is not shown by a longer word that holds it", w1.code === 1 && w1.out.includes("NOT SHOWN"), w1.out);
ok("a word drawn letter by letter is shown", w2.code === 0, w2.out);
const brief = shows("One a two.", 'g.fillStyle = "#fff"; k.words.filter(w => w.start <= t).forEach((w, i) => { g.globalAlpha = t - w.start > 0.09 ? 1 : 0.1; g.fillText(w.w, 100 + 300 * i, 700); });'), w4 = await run("check.mjs", brief, "--fps", "5");
ok("with few frames a second, a word is looked for after it starts and has faded in", !w4.out.includes("NOT SHOWN"), w4.out);
ok("a text that can be read for only a moment is faint", w3.code === 1 && w3.out.includes("FAINT"), w3.out);

// ---- the sound ----
const KNOCK = 's.put(s.body(s.knock(1), [[210, 0.3, 1], [530, 0.2, 0.6], [1900, 0.1, 0.4]]), "cue:hit", -3);';
const tune = code => film({ size: "1:1", duration: 2, cues: [{ id: "hit", at: 0.5, sound: "a knock" }, { id: "end", at: 1.4, sound: "a knock" }] }, good, d => writeFileSync(join(d, "sound.mjs"), code));
const both = KNOCK + KNOCK.replace("cue:hit", "cue:end"), sounds = [tune(`export default s => { ${both} }`), tune(`export default s => { ${KNOCK} }`), tune('import "node:fs"; export default s => {}'), tune(`export default s => { ${KNOCK.replace("cue:hit", "cue:none")} }`), tune('export default s => { s.put(s.make(0.2, t => t > 0.1 ? NaN : 1), "cue:hit"); }'), tune(`export default s => { s.put(s.tone(2, 300), "cue:hit-0.5", -8); }`), tune(`export default s => { ${both} s.put(s.tone(0.2, 300), "cue:hit-1"); }`)];
const [m0, m1, m2, m3, m4, m5, m6] = await Promise.all(sounds.map(d => run("mix.mjs", d)));
ok("a film's sound comes out at -14 LUFS and under -1 dB", m0.code === 0 && existsSync(join(sounds[0], "audio", "mix.m4a")), m0.out);
ok("the check finds: NO SOUND", m1.code === 1 && m1.out.includes("NO SOUND"), m1.out);
ok("a sound that goes on does not hide a missing one", m5.code === 1 && /NO SOUND .*"end"/.test(m5.out) && !/NO SOUND .*"hit"/.test(m5.out), m5.out);
ok("a sound outside the film is an error", m6.code === 1 && m6.out.includes("outside the film"), m6.out);
const swap = film({ size: "1:1", lines: [{ text: "One." }] }, good, d => { mkdirSync(join(d, "audio")); writeFileSync(join(d, "audio", "voice.wav"), "another recording"); writeFileSync(join(d, "audio", "words.json"), JSON.stringify({ ...spoken, from: { lines: [{ text: "One." }] }, audio: "0" })); writeFileSync(join(d, "sound.mjs"), "export default s => {}"); }), m7 = await run("mix.mjs", swap);
ok("a recording that is not the one with these times is an error", m7.code === 1 && m7.out.includes("is not the recording"), m7.out);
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
const whole = readFileSync(join(was, "look", "picture.mp4")), torn = [0, 1].map(i => { const b = Buffer.from(whole), f = join(TMP, `torn${i}.mp4`); b.fill(0, b.indexOf("mdat") + 4, b.lastIndexOf("moov") - 4); writeFileSync(f, b); return f; });
const [t1, t2] = await Promise.all([[torn[0], torn[1]], [join(was, "look", "picture.mp4"), torn[0]]].map(p => run("compare.mjs", ...p)));
ok("films that cannot be read are not called the same", t1.code === 2 && t2.code === 2 && !/are the same/.test(t1.out + t2.out), t1.out + t2.out);
const joined = await run("mix.mjs", now); ok("the picture and the sound join in one file", joined.code === 0 && existsSync(join(now, `${basename(now)}.mp4`)), joined.out);

const rough = await run("film.mjs", "video", now, "--draft"), told = await run("mix.mjs", now); ok("a draft picture is named as a draft", rough.code === 0 && /DRAFT/.test(told.out) && !/DRAFT/.test(joined.out), told.out);
const broken = film({ size: [320, 320], duration: 2, blur: 1, cues: [] }, `export default k => (g, t) => { if (t > 0.3) throw new Error("this film is broken"); }`);
const late = await Promise.race([run("film.mjs", "video", broken), new Promise(r => setTimeout(r, 20000, { code: 0, out: "it never ended" }).unref())]); ok("a film that fails in the middle of a render ends with its error", late.code === 1 && /this film is broken/.test(late.out), late.out);

const large = film({ size: "9:16", duration: 3, blur: 1, cues: [] }, `export default k => (g, t) => { g.fillStyle = "#357"; g.fillRect(0, 0, k.W, k.H); g.fillStyle = "#fff"; g.fillRect(200 * t, 200, 60, 60); }`);
const lone = new Crew(large, 1), held = []; await lone.run(Array.from({ length: 80 }, (_, i) => ({ t: i / 30, blur: 1 })), (a, i) => { if (i === 20 || i === 79) held.push(+spawnSync("ps", ["-o", "rss=", "-p", String(lone.men[0].p.pid)]).stdout / 1024); }); lone.end();
ok("a long render does not keep its pictures in memory", held[0] > 0 && held[1] - held[0] < 150, `${held.map(Math.round).join(" to ")} MB in 60 pictures`);

const endless = film(stop, "export default k => (g, t) => { for (;;); }"), stuck = env => { const p = spawn(process.execPath, [join(HERE, "film.mjs"), "stills", endless, "0.5"], { env: { ...process.env, TMPDIR: TMP, ...env } }); let o = ""; p.stderr.on("data", d => { o += d; }); return { p, end: new Promise(r => p.on("close", code => r({ code, out: o }))) }; };
const s1 = await stuck({ EXPLAINER_VIDEO_WAIT: "2" }).end; ok("a drawing that never ends is stopped", s1.code === 1 && s1.out.includes("no answer for 2 s"), s1.out);
const s2 = stuck({}); await new Promise(r => setTimeout(r, 2500)); s2.p.kill("SIGTERM"); const s3 = await s2.end; await new Promise(r => setTimeout(r, 300));
const left = spawnSync("ps", ["-axo", "args="], { encoding: "utf8" }).stdout.split("\n").filter(l => l.includes("worker.mjs") && l.includes(basename(TMP)) && l.includes(basename(endless))); ok("a film that is stopped leaves no drawing process behind", s3.code === 143 && !left.length, left.join("\n"));

const waiting = `import { Crew } from ${JSON.stringify(new URL("./host.mjs", import.meta.url).href)}; const c = new Crew(${JSON.stringify(large)}, 2), a = Date.now(); await c.run([{ t: 0, blur: 1 }, { t: 1, blur: 1 }], () => {}); console.log(a, Date.now()); await new Promise(r => setTimeout(r, 300)); console.log(Date.now()); process.exit();`;
const temp = join(TMP, "turn"); mkdirSync(temp);
const crash = spawnSync(process.execPath, ["--input-type=module", "-e", waiting.replace("console.log(a", 'process.kill(process.pid, "SIGKILL"); console.log(a')], { env: { ...process.env, TMPDIR: temp } });
const pair = await Promise.all([0, 1, 2, 3].map(() => new Promise(r => { const p = spawn(process.execPath, ["--input-type=module", "-e", waiting], { env: { ...process.env, TMPDIR: temp } }); let o = ""; p.stdout.on("data", d => { o += d; }); p.on("close", () => r(o.trim().split(/\s+/).map(Number))); })));
pair.sort((a, b) => a[1] - b[1]);
ok("films drawn at once take turns, and a crash does not block the next", crash.signal === "SIGKILL" && pair.every((p, i) => p.length === 3 && (!i || p[1] >= pair[i - 1][2])), JSON.stringify(pair));
rmSync(TMP, { recursive: true, force: true });
const speech = spawnSync("python3", [join(HERE, "voice_test.py")], { encoding: "utf8" }); ok("the voice scripts: times, pauses, the key and the text (a pretend voice; nothing is sent)", speech.status === 0, speech.stderr);
console.log(failed ? `${failed} failed` : "the film engine passes");
process.exit(failed ? 1 : 0);
