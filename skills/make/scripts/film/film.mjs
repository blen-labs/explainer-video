// The film engine's command line. <film> is a folder with score.json and film.mjs.
//   node film.mjs times  <film>                      every word and cue with its time
//   node film.mjs bake   <film>                      draws the film's slow textures once, into <film>/parts/ (see film.md)
//   node film.mjs stills <film> 0.4,1.2,cue:drop     full-size PNGs in <film>/look/
//   node film.mjs sheet  <film> 0.4,1.2,... [name]   one contact sheet, to look at
//   node film.mjs strip  <film> <from> <to> [step]   every step (0.1 s) on sheets: transitions and hits
//   node film.mjs video  <film> [--draft]            <film>/look/picture.mp4, no sound (--draft: no motion blur)
import { mkdirSync, writeFileSync } from "node:fs";
import { spawn } from "node:child_process";
import { join } from "node:path";
import { Crew, NET_BLOCKED } from "./host.mjs";
import { loadCanvas } from "./canvas.mjs";

const [mode, dir, ...rest] = process.argv.slice(2), flags = rest.filter(a => a.startsWith("--")), args = rest.filter(a => !a.startsWith("--"));
if (!mode || !dir) { console.error("usage: node film.mjs times|bake|stills|sheet|strip|video <film> ..."); process.exit(2); }
const crew = new Crew(dir, mode === "bake" ? 1 : undefined, mode === "bake" ? "bake" : "draw"), film = crew.film, look = join(dir, "look"), blur = flags.includes("--draft") ? 1 : film.score.blur ?? 5;
const when = s => /^[\d.]+$/.test(s) ? +s : film.at(s);
if (!NET_BLOCKED && mode !== "times") console.error("note: this Node cannot block the network for the film's code by itself (Node 25 can); the film still cannot import anything that reaches it");

async function sheet(times, name) {
  const C = loadCanvas(), wide = film.W > film.H, cols = Math.min(times.length, wide ? 3 : 6), w = wide ? 640 : 330, h = Math.round(w * film.H / film.W), per = cols * (wide ? 4 : 3), out = [];
  const pics = []; await crew.run(times.map(t => ({ t, as: "png", blur })), a => { pics.push(a.body); });
  for (let p = 0; p * per < times.length; p++) {
    const some = pics.slice(p * per, (p + 1) * per), c = C.createCanvas(cols * (w + 8), Math.ceil(some.length / cols) * (h + 26)), g = c.getContext("2d");
    g.fillStyle = "#777"; g.fillRect(0, 0, c.width, c.height); g.imageSmoothingQuality = "high"; g.font = "15px Menlo, monospace";
    for (const [i, b] of some.entries()) { const x = i % cols * (w + 8), y = Math.floor(i / cols) * (h + 26); g.drawImage(await C.loadImage(b), x + 4, y + 22, w, h); g.fillStyle = "#fff"; g.fillText(times[p * per + i].toFixed(2), x + 6, y + 16); }
    const f = join(look, `${name}${times.length > per ? `-${p + 1}` : ""}.png`); writeFileSync(f, c.toBuffer("image/png")); out.push(f);
  }
  console.log(out.join("\n"));
}
try {
  mkdirSync(look, { recursive: true });
  if (mode === "times") {
    console.log(`${film.W}x${film.H}, ${film.duration.toFixed(2)} s, ${film.voice || (film.words.length ? "times guessed: no recording yet" : "no narrator")}`);
    for (const p of film.phrases) console.log(p.words.map(w => `${w.start.toFixed(2)} ${w.key ? "*" : ""}${w.w}`).join("   "));
    for (const c of film.list) console.log(`${c.t.toFixed(2).padStart(6)}  ${c.id}  (${c.at})${c.sound ? `  sound: ${typeof c.sound === "string" ? c.sound : c.sound.make}` : ""}${c.see ? `  see: ${c.see}` : ""}`);
  } else if (mode === "bake") {
    // The film's code draws in its locked process and hands the pictures back; only this program writes them.
    await crew.run([{ t: 0, as: "bake" }], a => {
      const to = join(dir, "parts"); mkdirSync(to, { recursive: true }); let at = 0;
      for (const p of a.parts) {
        if (!/^[a-z0-9][a-z0-9_-]{0,60}$/i.test(p.name)) throw new Error(`"${p.name}" cannot be a part's name: use letters, digits, - and _`);
        writeFileSync(join(to, `${p.name}.png`), a.body.subarray(at, at += p.size));
      }
      console.log(`${a.parts.length} parts in ${to}`);
    });
  } else if (mode === "stills") {
    const ts = args[0].split(",").map(when);
    await crew.run(ts.map(t => ({ t, as: "png", blur })), (a, i) => { const f = join(look, `still-${ts[i].toFixed(2)}.png`); writeFileSync(f, a.body); console.log(f); });
  } else if (mode === "sheet") await sheet(args[0].split(",").map(when), args[1] || "sheet");
  else if (mode === "strip") {
    const [a, b, s] = [when(args[0]), when(args[1]), +(args[2] || 0.1)]; await sheet(Array.from({ length: Math.floor((b - a) / s + 1.001) }, (_, i) => a + i * s), `strip-${a.toFixed(2)}`);
  } else if (mode === "video") {
    const n = Math.round(film.duration * film.fps), t0 = Date.now();
    const ff = spawn("ffmpeg", ["-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", `${film.W}x${film.H}`, "-framerate", String(film.fps), "-i", "-",
      "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-maxrate", "30M", "-bufsize", "60M", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", ...(flags.includes("--draft") ? ["-metadata", "comment=draft"] : []), join(look, "picture.mp4")], { stdio: ["pipe", "inherit", "inherit"] });
    const closed = new Promise((ok, no) => ff.on("close", c => c ? no(new Error("ffmpeg stopped with " + c)) : ok()));
    // ffmpeg waits for pictures that never come, and does not hear a softer signal: a film that fails would never end
    try {
      await crew.run(Array.from({ length: n }, (_, i) => ({ t: i / film.fps, blur })), async a => { if (!ff.stdin.write(a.body)) await new Promise(r => ff.stdin.once("drain", r)); });
    } catch (e) { closed.catch(() => {}); ff.kill("SIGKILL"); throw e; }
    ff.stdin.end(); await closed;
    console.log(`${join(look, "picture.mp4")}: ${n} frames in ${((Date.now() - t0) / 1000).toFixed(0)} s`);
  } else throw new Error(`unknown mode "${mode}"`);
} catch (e) { console.error(e.message); process.exitCode = 1; } finally { crew.end(); }
