// Draws frames for host.mjs. This process runs the film's own drawing code, which was written for this
// film a moment ago, so it is locked in three ways. Node's permission flags (set by host.mjs) allow it to read
// a few folders and nothing else: no writing, no commands, no other programs, and no network where Node
// can block it (25 and later). The film may import only its own files: Node's built-in modules, packages
// and web requests are taken away before it loads. And the drawing library is native code, which those flags
// do not hold, so its own ways to open a file by name are taken away too.
import { registerHooks } from "node:module";
import { readFileSync, realpathSync, readSync, writeSync } from "node:fs";
import { join, sep } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { loadCanvas, FONTS } from "./canvas.mjs";
import { readFilm } from "./score.mjs";
import { makeKit } from "./kit.mjs";
import { makeEar } from "./ear.mjs";

const node = process, DIR = realpathSync(node.argv[2]), C = loadCanvas(), film = readFilm(DIR);
const inside = p => { const r = realpathSync(p); if (r !== DIR && !r.startsWith(DIR + sep)) throw new Error(`"${p}" is outside the film's folder`); return r; };
const say = console.error.bind(console);                                                     // stdout carries the frames
globalThis.console = Object.freeze({ log: say, info: say, debug: say, warn: say, error: say });

// ---- fonts: only those the film names. A name it did not load would draw in some system font, so that is an error. ----
const faces = new Map();
function fonts(name, file) {
  if (faces.has(name)) return name;
  let path; try { path = inside(join(DIR, file)); } catch { path = realpathSync(join(FONTS, file)); if (!path.startsWith(realpathSync(FONTS) + sep)) throw new Error(`the font "${file}" is not in the film's folder or the bundled fonts`); }
  const list = () => new Map(C.GlobalFonts.families.map(f => [f.family, f.styles.length])), was = list();
  const ownName = C.GlobalFonts.registerFromPath(path) && C.GlobalFonts.families.find(f => f.styles.length > (was.get(f.family) || 0));
  if (!C.GlobalFonts.registerFromPath(path, name)) throw new Error(`cannot read the font "${file}"`);
  const last = ownName?.styles.at(-1);
  faces.set(name, { family: ownName?.family || name, weight: last?.weight || 400, style: last?.style || "normal" });
  return name;
}
fonts.known = name => { if (!faces.has(name)) throw new Error(`the font "${name}" is not loaded: call k.font first`); return faces.get(name); };
const pictures = new Map();

const k = makeKit({ C, film, fonts });
k.image = async file => { const p = inside(join(DIR, file)); if (!pictures.has(p)) pictures.set(p, await C.loadImage(readFileSync(p))); return pictures.get(p); };

// ---- close the doors, then load the film ----
// The film can change any shared function, so these are taken first and never looked up again.
const { apply } = Reflect, { isView } = ArrayBuffer, src = Object.getOwnPropertyDescriptor(C.Image.prototype, "src");
Object.defineProperty(C.Image.prototype, "src", { enumerable: true, configurable: false, get: src.get, set(v) {
  if (!isView(v)) throw new Error("a picture opens only with k.image, from the film's folder"); apply(src.set, this, [v]);
} });
for (const X of [C.CanvasElement, C.SVGCanvas]) for (const f of Object.getOwnPropertyNames(X.prototype)) if (/^save/i.test(f)) delete X.prototype[f];
const MODE = node.argv[3] || "draw", entry = pathToFileURL(join(DIR, MODE === "sound" ? "sound.mjs" : "film.mjs")).href;
registerHooks({ resolve(spec, ctx, next) {
  if (spec === entry) return next(spec, ctx);
  if (!/^\.\.?\//.test(spec)) throw new Error(`the film imports "${spec}": it may import only its own files`);
  const r = next(spec, ctx); inside(fileURLToPath(r.url)); return r;
} });
for (const g of ["fetch", "WebSocket", "EventSource", "XMLHttpRequest", "Worker", "BroadcastChannel", "navigator"]) try { delete globalThis[g]; } catch { /* fixed on this Node */ }
Math.random = () => { throw new Error("Math.random gives another film on each render: use k.rand"); };
Date.now = performance.now = () => { throw new Error("a frame depends on t alone, not on the clock"); };
const OUT = 1;
const turn = (later => () => new Promise(r => later(r)))(setImmediate), ROOM = +node.argv[4] || 3 * 2 ** 30;
// Not a list of what to remove: "process" also has hidden functions, and one sends a signal to any program.
Object.defineProperty(globalThis, "process", { value: Object.freeze({ env: Object.freeze({}) }), configurable: false, writable: false });

// For words drawn as shapes: tells the checks what they say and where they are.
k.note = (s, x, y, w, h, size = h) => { if (watching) { const m = g.getTransform(); texts.push({ s: String(s), x0: m.a * x + m.e, y0: m.d * y + m.f, x1: m.a * (x + w) + m.e, y1: m.d * (y + h) + m.f, size: size * Math.abs(m.d), alpha: g.globalAlpha }); } };
// The same for words on a surface in depth: their corners in screen pixels, wherever they were drawn.
k.noteAt = (s, points, size, alpha = 1) => { if (watching) { const x = points.map(p => p[0]), y = points.map(p => p[1]); texts.push({ s: String(s), x0: Math.min(...x), y0: Math.min(...y), x1: Math.max(...x), y1: Math.max(...y), size, alpha }); } };
const main = k.canvas(film.W, film.H), g = main.getContext("2d");
let draw, bake, sound;
const texts = []; let watching = false;
// While a check looks at a frame, note each text drawn straight into it: where it is and how large. Text in a
// smaller texture says nothing about the screen, so the film must note that itself (k.note, k.noteAt).
for (const f of ["fillText", "strokeText"]) {
  const P = Object.getPrototypeOf(g), real = P[f];
  P[f] = function (s, x, y, w) {
    const face = /(?:px|em|%)(?:\/\S+)?\s+["']?([^"',]+)/.exec(this.font)?.[1];
    if (!faces.has(face)) throw new Error(`text "${s}" is in the font "${face}", which the film did not load with k.font`);
    if (watching && String(s).trim() && this.canvas.width === film.W && this.canvas.height === film.H) {
      const m = this.getTransform(), b = this.measureText(s), c = (px, py) => [m.a * px + m.c * py + m.e, m.b * px + m.d * py + m.f];
      const q = [c(x - b.actualBoundingBoxLeft, y - b.actualBoundingBoxAscent), c(x + b.actualBoundingBoxRight, y - b.actualBoundingBoxAscent), c(x + b.actualBoundingBoxRight, y + b.actualBoundingBoxDescent), c(x - b.actualBoundingBoxLeft, y + b.actualBoundingBoxDescent)];
      const size = parseFloat(/([\d.]+)px/.exec(this.font)?.[1] || 0) * Math.sqrt(Math.abs(m.a * m.d - m.b * m.c));
      texts.push({ s: String(s), x0: Math.min(...q.map(v => v[0])), y0: Math.min(...q.map(v => v[1])), x1: Math.max(...q.map(v => v[0])), y1: Math.max(...q.map(v => v[1])), size, alpha: this.globalAlpha });
    }
    return w === undefined ? real.call(this, s, x, y) : real.call(this, s, x, y, w);
  };
}
function frame(t) { g.reset(); g.save(); draw(g, Math.min(Math.max(t, 0), film.duration)); g.restore(); return main.data(); }

// A moving frame is the mean of several pictures across the time the shutter is open. When the first and
// the last of them are the same, one is enough.
function exposed(t, most, shutter) {
  if (most < 2) return Buffer.from(frame(t));
  const open = shutter / film.fps, at = i => t + (i / (most - 1) - 0.5) * open;
  const a = Buffer.from(frame(at(0))), z = frame(at(most - 1));
  let moved = 0; for (let i = 0; i < a.length; i += 4 * 61) if (Math.abs(a[i] - z[i]) + Math.abs(a[i + 1] - z[i + 1]) > 6) moved++;
  if (moved < 3) return a;
  const sum = new Uint16Array(a.length); for (let i = 0; i < sum.length; i++) sum[i] = a[i] + z[i];
  for (let s = 1; s < most - 1; s++) { const d = frame(at(s)); for (let i = 0; i < sum.length; i++) sum[i] += d[i]; }
  for (let i = 0; i < sum.length; i++) a[i] = (sum[i] + (most >> 1)) / most;
  return a;
}
// The contrast a viewer gets: the lightest and darkest tenth of what is really on screen where the text is.
const lin = Array.from({ length: 256 }, (_, i) => (i /= 255) <= 0.04045 ? i / 12.92 : ((i + 0.055) / 1.055) ** 2.4);
function contrast(px, b) {
  const x0 = Math.max(0, b.x0 | 0), x1 = Math.min(film.W, Math.ceil(b.x1)), y0 = Math.max(0, b.y0 | 0), y1 = Math.min(film.H, Math.ceil(b.y1)), v = [];
  if (x1 <= x0 || y1 <= y0) return 0;
  const step = Math.max(1, Math.floor(Math.sqrt((x1 - x0) * (y1 - y0) / 3000)));
  for (let y = y0; y < y1; y += step) for (let x = x0; x < x1; x += step) { const i = (y * film.W + x) * 4; v.push(0.2126 * lin[px[i]] + 0.7152 * lin[px[i + 1]] + 0.0722 * lin[px[i + 2]]); }
  v.sort((a, c) => a - c); const n = Math.max(1, v.length / 10 | 0), mean = a => a.reduce((s, x) => s + x, 0) / a.length;
  return +((mean(v.slice(-n)) + 0.05) / (mean(v.slice(0, n)) + 0.05)).toFixed(2);
}
function small(w) {
  const h = Math.round(w * film.H / film.W), c = k.once("small", w, h, () => {}), x = c.getContext("2d");
  x.imageSmoothingQuality = "high"; x.drawImage(main, 0, 0, w, h); return Buffer.from(c.data());
}
function send(head, body = Buffer.alloc(0)) {
  const h = Buffer.from(JSON.stringify({ ...head, size: body.length })), n = Buffer.alloc(4); n.writeUInt32LE(h.length);
  for (let b of [n, h, body]) while (b.length) { try { b = b.subarray(writeSync(OUT, b)); } catch (e) { if (e.code !== "EAGAIN") throw e; } }
}
try {
  const mod = await import(entry); bake = mod.parts;
  const made = MODE === "draw" ? await mod.default(k) : () => {};
  if (MODE === "sound") sound = mod.default;
  draw = typeof made === "function" ? made : made.draw;
  if (typeof draw !== "function") throw new Error("film.mjs must export default (k) => (g, t) => { ...draw the frame at t... }");
  send({ ready: true });
} catch (e) { send({ error: String(e.stack || e) }); node.exit(1); }

const ask = Buffer.alloc(65536); let text = "";
for (;;) {
  let n = 0; try { n = readSync(0, ask, 0, ask.length); } catch (e) { if (e.code === "EAGAIN") continue; if (e.code === "EOF") break; throw e; }
  if (!n) break;
  text += ask.toString("utf8", 0, n); const lines = text.split("\n"); text = lines.pop();
  for (const l of lines) {
    const q = JSON.parse(l);
    // The canvas library gives the memory of a read picture back only when the event loop turns, and this loop never
    // turned: 8 MB stayed behind for each exposure, enough to stop a whole computer.
    await turn();
    if (node.memoryUsage.rss() > ROOM) { send({ n: q.n, error: `at ${(q.t || 0).toFixed(3)} s: a drawing process holds more than ${(ROOM / 2 ** 30).toFixed(1)} GB: make fewer or smaller canvases, and make them once` }); node.exit(1); }
    try {
      if (q.as === "bake") {
        if (typeof bake !== "function") throw new Error("film.mjs has no parts to bake: export function parts(k) { return { name: canvas, ... } }");
        const made = await bake(k), names = Object.keys(made), pngs = names.map(n => made[n].toBuffer("image/png"));
        send({ n: q.n, parts: names.map((name, i) => ({ name, size: pngs[i].length })) }, Buffer.concat(pngs));
      } else if (q.as === "sound") {
        const { ear, out, puts } = makeEar({ film, k }); await sound(ear);
        if (!out.every(Number.isFinite)) throw new Error("the sound is broken: it is not a number somewhere");
        send({ n: q.n, puts }, Buffer.from(out.buffer));
      } else if (q.as === "probe") { texts.length = 0; watching = true; const px = frame(q.t); watching = false; for (const x of texts) x.contrast = contrast(px, x); send({ n: q.n, texts }, small(q.width || 180)); }
      else if (q.as === "png") { const b = exposed(q.t, q.blur || 1, q.shutter || 0.5), im = g.createImageData(film.W, film.H); im.data.set(b); g.reset(); g.putImageData(im, 0, 0); send({ n: q.n }, main.toBuffer("image/png")); }
      else send({ n: q.n }, exposed(q.t, q.blur || 1, q.shutter || 0.5));
    } catch (e) { send({ n: q.n, error: `at ${q.t.toFixed(3)} s: ${e.stack || e}` }); node.exit(1); }
  }
}
