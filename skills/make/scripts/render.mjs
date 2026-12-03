// node render.mjs <page.html> <all.json> <outDir> stills <t1,t2,...>     -> <outDir>/frame_<t>.png
// node render.mjs <page.html> <all.json> <outDir> video                  -> <outDir>/video.mp4 (30 fps, no sound)
// No browser: engine.mjs works out every frame from the time alone, and Takumi draws it.
// The video is drawn at 3840x2160 (4K): at 1920x1080 the renderer gives scaled-down pictures and thin
// lines jagged edges. QUALITY=draft draws it at 1920x1080, about three times faster, for a quick look.
// Stills are always 1920x1080: they are for looking at the layout.
// Takumi draws on libuv's thread pool (read when the pool first starts).
import { availableParallelism } from "node:os";
process.env.UV_THREADPOOL_SIZE ??= String(Math.min(8, Math.max(2, availableParallelism() - 2)));   // 8: more threads add memory (each blurs whole layers), not speed
import { mkdirSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { spawn } from "node:child_process";
import { loadPage, makeRenderer, renderOptions, loadTakumi } from "./engine.mjs";
loadTakumi();   // first: if the renderer is missing, say how to install it before anything else
const [pagePath, allPath, outDir, mode, timesArg] = process.argv.slice(2);
const FPS = 30;
const QUALITY = process.env.QUALITY || "high";
if (!["high", "draft"].includes(QUALITY)) throw new Error(`QUALITY is "high" (the default, 3840x2160) or "draft" (1920x1080), not "${QUALITY}"`);
const SCALE = mode === "video" && QUALITY === "high" ? 2 : 1;
mkdirSync(outDir, { recursive: true });
const page = loadPage(pagePath, allPath);
const r = await makeRenderer(page);
const draw = (t, format) => r.render(page.frame(t), renderOptions(page, t, format, SCALE));
// Motion blur: while something moves, a frame is the mean of several pictures taken across half a
// frame (a 180 degree shutter), so a fast camera move looks filmed rather than stepped. The number of
// pictures follows the speed: about one for every 3 px that the fastest thing travels, up to MOTION_BLUR
// (default 16; 0 or 1 turns it off). Slow moves take one picture and cost nothing.
const MAXSUB = +(process.env.MOTION_BLUR ?? 16), SHUTTER = 0.5 / FPS;
async function drawMoving(t, sub) {
  const shots = await Promise.all(Array.from({ length: sub }, (_, i) => draw(t + ((i + 0.5) / sub - 0.5) * SHUTTER, "raw")));
  const acc = new Uint16Array(shots[0].length);
  for (const s of shots) for (let i = 0; i < s.length; i++) acc[i] += s[i];
  const out = Buffer.allocUnsafe(acc.length), h = sub >> 1;
  for (let i = 0; i < acc.length; i++) out[i] = (acc[i] + h) / sub;
  return out;
}
const pictures = t => MAXSUB > 1 && page.moving(t) ? Math.min(MAXSUB, Math.ceil(page.travel(t - SHUTTER / 2, t + SHUTTER / 2) / 3)) : 1;
if (mode === "stills") {
  for (const t of (timesArg ? timesArg.split(",").map(Number) : [page.duration - 0.1]))
    writeFileSync(join(outDir, `frame_${t.toFixed(1)}.png`), await draw(t, "png"));
} else {
  const n = Math.round(page.duration * FPS);
  const ff = spawn("ffmpeg", ["-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", `${1920 * SCALE}x${1080 * SCALE}`, "-framerate", String(FPS), "-i", "-",
    "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-r", String(FPS), join(outDir, "video.mp4")], { stdio: ["pipe", "inherit", "inherit"] });
  const closed = new Promise((res, rej) => ff.on("close", c => c === 0 ? res() : rej(new Error("ffmpeg exited " + c))));
  // Frames are drawn a few at a time; a still picture repeats the last frame.
  let last = null, drawn = 0, shots = 0;
  const AHEAD = +process.env.UV_THREADPOOL_SIZE, queue = [], held = [];
  for (let f = 0; f < n; f++) {
    const t = f / FPS;
    let k = 0;
    if (!last || page.busy(t)) { k = pictures(t); last = k > 1 ? drawMoving(t, k) : draw(t, "raw"); drawn++; shots += k; }
    queue.push(last); held.push(k);
    // keep at most AHEAD frames, and at most about 530 MB of pictures (64 at 1080p, 16 at 4K), in flight
    while (queue.length >= AHEAD || held.reduce((a, b) => a + b, 0) > 64 / (SCALE * SCALE)) { held.shift(); const buf = await queue.shift(); if (!ff.stdin.write(buf)) await new Promise(res => ff.stdin.once("drain", res)); }
  }
  for (const p of queue) { const buf = await p; if (!ff.stdin.write(buf)) await new Promise(res => ff.stdin.once("drain", res)); }
  ff.stdin.end();
  await closed;
  console.log("frames", n, "drawn", drawn, "pictures", shots, "seconds", page.duration);
}
