// Makes the film's sound, mixes it with the voice, joins it to the picture, and measures the result.
//   node mix.mjs <film> [--all]     --all also prints how strong each sound is
// Reads <film>/sound.mjs (the film's own sound code; it runs in the same lock as film.mjs) and audio/voice.wav.
// Writes audio/fx.wav, audio/mix.wav and look/sound.png (to look at), and, when look/picture.mp4 is there,
// <film>/<name>.mp4 and .srt. Exit 1 when it finds something:
// LOUDNESS   not -14 LUFS (1 either way), or a true peak over -1 dB, in the finished file
// NO SOUND   a cue that names a sound, and sound.mjs puts none there that can be heard
// MASKED     a word that a sound covers
import { createHash } from "node:crypto";
import { existsSync, readFileSync, writeFileSync } from "node:fs";
import { spawnSync } from "node:child_process";
import { basename, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { Crew, outFile } from "./host.mjs";
import { SR } from "./ear.mjs";
const TARGET = -14, TOP = -1, db = v => 20 * Math.log10(v + 1e-9);
export const faults = {
  loudness: m => Math.abs(m.I - TARGET) > 1 || m.peak > TOP || Number.isNaN(m.I + m.peak),
  masked: (word, sound) => db(word) - db(sound) < 4,
};
if (process.argv[1] === fileURLToPath(import.meta.url)) await main();

async function main() {
const dir = process.argv[2]; if (!dir) { console.error("usage: node mix.mjs <film>"); process.exit(2); }
const P = f => outFile(dir, "audio", f), recording = join(dir, "audio", "voice.wav"), bad = [];
const ff = (args, input) => { const r = spawnSync("ffmpeg", ["-hide_banner", "-y", ...args], { input, maxBuffer: 1 << 30 }); if (r.status) throw new Error(`ffmpeg: ${String(r.stderr).split("\n").slice(-6).join("\n")}`); return r; };
const floats = b => new Float32Array(b.buffer.slice(b.byteOffset, b.byteOffset + (b.length & ~3))), bytes = a => Buffer.from(a.buffer, a.byteOffset, a.byteLength);
const raw = ["-f", "f32le", "-ar", String(SR), "-ac", "1"];
const measure = f => { const s = String(ff(["-nostats", "-i", f, "-vn", "-af", "ebur128=peak=true", "-f", "null", "-"]).stderr).split("Summary:").pop(); return { I: +/I:\s+(-?[\d.]+|-inf)/.exec(s)[1].replace("inf", "Infinity"), peak: +/Peak:\s+(-?[\d.]+|-inf)/.exec(s)[1].replace("inf", "Infinity") }; };
const clock = t => { const ms = Math.round(t * 1000), p = (v, n = 2) => String(v).padStart(n, "0"); return `${p(ms / 3600000 | 0)}:${p((ms / 60000 | 0) % 60)}:${p((ms / 1000 | 0) % 60)},${p(ms % 1000, 3)}`; };
// how strong a sound is between two times, without the low end that covers no words
const thin = b => { const a = Math.exp(-2 * Math.PI * 250 / SR); let l = 0; return b.map(v => { l = a * l + (1 - a) * v; return v - l; }); };
const rms = (b, t0, t1) => { let s = 0, n = 0; for (let i = Math.max(0, t0 * SR | 0); i < Math.min(b.length, t1 * SR | 0); i++) { s += b[i] * b[i]; n++; } return Math.sqrt(s / (n || 1)); };

const crew = new Crew(dir, 1, "sound"), { film } = crew;
try {
  let fx, puts; await crew.run([{ t: 0, as: "sound" }], a => { fx = floats(a.body); puts = a.puts; });
  let voice = new Float32Array(fx.length);
  if (film.words.length) {
    if (!existsSync(recording)) throw new Error("there is no recording yet: run voice_words.py first");
    if (createHash("sha256").update(readFileSync(recording)).digest("hex") !== film.audio) throw new Error("audio/voice.wav is not the recording that audio/words.json has the times of: record it again");
    // a close, even voice: the rumble out, the loud words a little nearer to the quiet ones
    const tidy = "highpass=f=75,acompressor=threshold=-20dB:ratio=2.5:attack=4:release=90:makeup=1", v = floats(ff(["-loglevel", "error", "-i", recording, "-af", tidy, ...raw, "-"]).stdout);
    const top = v.reduce((m, x) => Math.max(m, Math.abs(x)), 0) || 1; voice.set(v.subarray(0, voice.length).map(x => x / top));
  }
  ff([...raw, "-i", "-", P("fx.wav")], bytes(fx.map(x => x * 0.5)));
  const sum = voice.map((v, i) => 0.5 * (v + fx[i]));
  // Turn it up to the target, hold the peaks down, encode, and measure what came out. The encoder moves both a little.
  let gain = 0, top = TOP - 0.8, got;
  for (let i = 0; i < 6; i++) {
    ff([...raw, "-i", "-", "-af", `volume=${gain.toFixed(2)}dB,aresample=192000,alimiter=limit=${(10 ** (top / 20)).toFixed(4)}:attack=1.5:release=60:level=false,aresample=${SR},pan=stereo|c0=c0|c1=c0`, "-c:a", "aac", "-b:a", "192k", P("mix.m4a")], bytes(sum));
    got = measure(P("mix.m4a")); if (Math.abs(got.I - TARGET) < 0.3 && got.peak <= TOP || got.I === -Infinity) break;
    gain += Math.max(-12, Math.min(12, (TARGET - got.I) * 1.1)); if (got.peak > TOP) top = Math.max(-5, top - (got.peak - TOP + 0.1));       // one stray peak from the encoder must not crush the film
  }
  const V = thin(voice), F = thin(fx);
  for (const c of film.list) if (c.sound) { const b = Math.max(0, ...puts.filter(p => p.id === c.id).map(p => p.heard)); if (db(b) < -50) bad.push(`NO SOUND   ${c.t.toFixed(2)} s  "${c.id}"`); }
  for (const w of film.words) { const word = rms(V, w.start, w.end), sound = rms(F, w.start, w.end); if (faults.masked(word, sound)) bad.push(`MASKED     ${w.start.toFixed(2)} s  "${w.w}" is only ${(db(word) - db(sound)).toFixed(1)} dB over the sound (4 is the least)`); }
  // For someone who cannot hear it: how strong each sound is against the voice, in three bands, and a picture of
  // the sounds alone (level, then pitch from low to high) over the level of the whole mix. A line each second.
  const split = (b, t0, t1) => { const cut = (hz, x) => { const a = 1 - Math.exp(-2 * Math.PI * hz / SR); let l = 0; return x.map(v => (l += a * (v - l))); }, x = b.slice(Math.max(0, t0 * SR | 0), t1 * SR | 0), lo = cut(150, cut(150, x)), mid = cut(2000, x); return [lo, mid.map((v, n) => v - lo[n]), x.map((v, n) => v - mid[n])].map(y => rms(y, 0, y.length / SR)); };
  const spoken = film.words.length ? Math.sqrt(film.words.reduce((a, q) => a + rms(voice, q.start, q.end) ** 2, 0) / film.words.length) : 0.15;
  if (process.argv.includes("--all")) for (const p of puts) console.log(`${p.t.toFixed(2).padStart(6)}  ${p.id.padEnd(12)} ${p.secs.toFixed(1)} s   under 150 Hz ${split(fx, p.t, p.t + Math.min(0.25, p.secs)).map(v => db(v / spoken).toFixed(0).padStart(4)).join("   ").replace(/^(\s*\S+)\s+(\S+)\s+(\S+)$/, "$1   middle $2   over 2 kHz $3")}   (dB against the voice)`);
  ff(["-loglevel", "error", "-i", P("fx.wav"), "-i", P("mix.m4a"), "-filter_complex", `[0:a]asplit=2[a][b];[a]showwavespic=s=1600x200:colors=0x3060c0[w];[b]showspectrumpic=s=1600x420:legend=0:scale=log:fscale=log[s];[1:a]aformat=channel_layouts=mono,showwavespic=s=1600x200:colors=0x3060c0[m];[w][s][m]vstack=3,drawgrid=w=${(1600 / film.duration).toFixed(3)}:h=0:t=1:c=red@0.6`, "-frames:v", "1", outFile(dir, "look", "sound.png")]);
  const picture = join(dir, "look", "picture.mp4"), name = basename(resolve(dir)); let made = P("mix.m4a"), draft = false;
  if (existsSync(picture)) {
    const about = JSON.parse(spawnSync("ffprobe", ["-v", "error", "-show_entries", "format=duration:format_tags=comment", "-of", "json", picture]).stdout || "{}").format || {}, secs = +about.duration;
    if (!(secs > 0)) throw new Error("look/picture.mp4 is not whole, because its render was stopped: render it again");
    draft = about.tags?.comment === "draft";
    if (Math.abs(secs - film.duration) > 0.1) throw new Error(`look/picture.mp4 is ${secs.toFixed(2)} s and the film is ${film.duration.toFixed(2)} s: render it again`);
    made = outFile(dir, `${name}.mp4`); ff(["-loglevel", "error", "-i", picture, "-i", P("mix.m4a"), "-map", "0:v", "-map", "1:a", "-c", "copy", "-t", String(secs), "-movflags", "+faststart", made]);
    if (film.phrases.length) writeFileSync(outFile(dir, `${name}.srt`), film.phrases.map((p, i) => `${i + 1}\n${clock(p.start)} --> ${clock(p.end)}\n${p.words.map(w => w.w).join(" ")}\n`).join("\n"));
    got = measure(made);
  }
  if (faults.loudness(got)) bad.push(`LOUDNESS   ${got.I} LUFS, true peak ${got.peak} dB (${TARGET} and ${TOP} at most)`);
  console.log(`${made}: ${got.I} LUFS, true peak ${got.peak} dB, ${puts.length} sounds${draft ? ", with a DRAFT picture (no motion blur)" : ""}`);
  if (bad.length) { console.log(bad.join("\n")); process.exitCode = 1; }
} catch (e) { console.error(e.message); process.exitCode = 1; } finally { crew.end(); }
}
