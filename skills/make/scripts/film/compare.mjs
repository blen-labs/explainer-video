// Shows which parts of a film changed, so that a small note stays a small change.
//   node compare.mjs <before.mp4> <after.mp4>      prints each stretch of time where the picture is different
import { spawn } from "node:child_process";
import { fileURLToPath } from "node:url";
const S = 240;
async function* frames(file) {
  const p = spawn("ffmpeg", ["-loglevel", "error", "-xerror", "-i", file, "-an", "-vf", `scale=${S}:${S}:flags=area,format=rgb24`, "-f", "rawvideo", "-"], { stdio: ["ignore", "pipe", "inherit"] }), closed = new Promise(r => { p.on("error", () => r(1)); p.on("close", r); });
  let have = [], n = 0; const N = S * S * 3;
  for await (const d of p.stdout) { have.push(d); n += d.length; if (n >= N) { let b = Buffer.concat(have); while (b.length >= N) { yield b.subarray(0, N); b = b.subarray(N); } have = [b]; n = b.length; } }
  if (await closed || n) throw new Error(`cannot read all of ${file}: the films were not compared`);
}
const rate = file => new Promise((ok, no) => { let s = ""; const p = spawn("ffprobe", ["-v", "error", "-select_streams", "v:0", "-show_entries", "stream=r_frame_rate", "-of", "csv=p=0", file]); p.stdout.on("data", d => s += d); p.on("close", () => { const [a, b] = s.trim().split("/"); +a ? ok(a / (b || 1)) : no(new Error(`cannot read ${file}`)); }); });
export async function compare(before, after) {
  const fps = await rate(before); if (fps !== await rate(after)) throw new Error("the two films have different frame rates");
  const A = frames(before), B = frames(after), runs = []; let i = 0, same = 0;
  for (;; i++) {
    const [a, b] = [await A.next(), await B.next()]; if (a.done && b.done) break;
    // a small spot counts: the encoder's own noise is spread thin and stays far under this
    let far = 0; if (a.done || b.done) far = 1e9; else for (let k = 0; k < a.value.length; k++) if (Math.abs(a.value[k] - b.value[k]) > 24) far++;
    if (far < 6) { same++; continue; }
    const r = runs.at(-1); if (r && i - r[1] <= fps / 5) r[1] = i; else runs.push([i, i]);
  }
  if (!i) throw new Error("there are no pictures to compare");
  return { fps, count: i, same, runs: runs.map(([a, b]) => [a / fps, (b + 1) / fps]) };
}
if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const [a, b] = process.argv.slice(2); if (!b) { console.error("usage: node compare.mjs <before.mp4> <after.mp4>"); process.exit(2); }
  const r = await compare(a, b).catch(e => { console.error(e.message); process.exit(2); }); for (const [x, y] of r.runs) console.log(`changed  ${x.toFixed(2)} to ${y.toFixed(2)} s`);
  console.log(`${r.same} of ${r.count} frames are the same`);
}
