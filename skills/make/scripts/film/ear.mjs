// What a film's sound code gets: ways to make a sound from its causes, not a set of finished sounds.
// A sound is a Float32Array at 48,000 samples a second, one channel.
import { cueOf } from "./score.mjs";
export const SR = 48000;
export function makeEar({ film, k }) {
  const out = new Float32Array(Math.ceil((film.duration + 0.02) * SR)), puts = [];
  const len = sec => Math.max(1, Math.round(sec * SR)), at = (x, t) => typeof x === "function" ? x(t) : x;
  const make = (sec, f) => { const b = new Float32Array(len(sec)); for (let i = 0; i < b.length; i++) b[i] = f(i / SR, i); return b; };
  const map = (b, f) => { const o = new Float32Array(b.length); for (let i = 0; i < b.length; i++) o[i] = f(b[i], i / SR, i); return o; };
  const peak = b => { let m = 0; for (const v of b) m = Math.max(m, Math.abs(v)); return m; };
  // white noise; another seed is another noise
  const noise = (sec, seed = 1) => { let a = (seed * 2654435761 + 1013904223) >>> 0; return make(sec, () => { a ^= a << 13; a >>>= 0; a ^= a >>> 17; a ^= a << 5; a >>>= 0; return a / 2147483648 - 1; }); };
  const SHAPE = { sine: p => Math.sin(2 * Math.PI * p), tri: p => 1 - 4 * Math.abs((p % 1) - 0.5), saw: p => 2 * (p % 1) - 1, square: p => (p % 1) < 0.5 ? 1 : -1 };
  const tone = (sec, hz, shape = "sine") => { let p = 0; const f = SHAPE[shape]; return make(sec, t => { const v = f(p); p += at(hz, t) / SR; return v; }); };
  // the level over time: a function of t, or [[time, level], ...] joined by straight lines
  const env = (b, e) => { if (typeof e === "function") return map(b, (v, t) => v * e(t)); let i = 0; return map(b, (v, t) => { while (i < e.length - 2 && t > e[i + 1][0]) i++; const [a, x] = e[i], [c, y] = e[i + 1] || [a + 1, x]; return v * (x + (y - x) * Math.min(1, Math.max(0, (t - a) / (c - a || 1e-9)))); }); };
  // kind: "low", "high" or "band"; hz may be a function of t (a filter that opens or closes)
  function filter(b, kind, hz, q = 0.707) {
    let x1 = 0, x2 = 0, y1 = 0, y2 = 0, b0, b1, b2, a1, a2;
    return map(b, (x, t, i) => {
      if (i % 32 === 0 && (i === 0 || typeof hz === "function" || typeof q === "function")) {
        const w = 2 * Math.PI * Math.min(SR * 0.45, Math.max(10, at(hz, t))) / SR, c = Math.cos(w), al = Math.sin(w) / (2 * at(q, t)), a0 = 1 + al;
        [b0, b1, b2] = (kind === "low" ? [(1 - c) / 2, 1 - c, (1 - c) / 2] : kind === "high" ? [(1 + c) / 2, -1 - c, (1 + c) / 2] : [al, 0, -al]).map(v => v / a0); a1 = -2 * c / a0; a2 = (1 - al) / a0;
      }
      const y = b0 * x + b1 * x1 + b2 * x2 - a1 * y1 - a2 * y2; x2 = x1; x1 = x; y2 = y1; y1 = y; return y;
    });
  }
  // A thing that rings. `force` is what is done to it (a short knock, a scrape of noise), `modes` are the
  // tones it can give: [hz, seconds until it is 60 dB down, level]. `tail` lets it ring after the force ends.
  // The result has a peak of 1, so that parts can be mixed by level.
  function body(force, modes, tail = 0.5) {
    const o = new Float32Array(force.length + len(tail));
    for (const [hz, secs, level] of modes) {
      if (hz > SR * 0.45) continue;
      const r = Math.exp(-6.91 / (secs * SR)), w = 2 * Math.PI * hz / SR, a = 2 * r * Math.cos(w), b = r * r, g = level * Math.sin(w); let y1 = 0, y2 = 0;
      for (let i = 0; i < o.length; i++) { const y = a * y1 - b * y2 + (i < force.length ? force[i] * g : 0); y2 = y1; y1 = y; o[i] += y; }
    }
    const p = peak(o) || 1; return map(o, v => v / p);
  }
  // the force of one knock: hard and short, or soft and long
  const knock = (ms = 1.5, seed = 1) => { const n = noise(ms * 3 / 1000, seed); return map(n, (v, t) => Math.sin(Math.PI * Math.min(1, t * 1000 / ms)) + 0.35 * v * Math.exp(-t * 1000 / ms)); };
  // the place: eight echoing walls. secs: how long it rings; size: metres; dark: how fast the walls swallow the highs; wet: 0 to 1
  function room(b, { secs = 0.6, size = 5, dark = 0.4, wet = 0.25 } = {}) {
    const N = 8, L = [1, 1.13, 1.27, 1.41, 1.59, 1.73, 1.91, 2.13].map(x => Math.max(8, Math.round(x * size / 343 * SR * 1.7) | 1)), line = L.map(n => new Float32Array(n)), low = new Float32Array(N), o = new Float32Array(b.length + len(secs));
    const g = L.map(n => 10 ** (-3 * n / (secs * SR)));
    for (let i = 0; i < o.length; i++) {
      const x = i < b.length ? b[i] : 0; let s = 0, m = 0;
      for (let j = 0; j < N; j++) { const v = line[j][i % L[j]]; low[j] += (1 - dark) * (v - low[j]); s += low[j]; m += low[j] * (j % 2 ? -1 : 1); }
      for (let j = 0; j < N; j++) line[j][i % L[j]] = x + (low[j] - s * 2 / N) * g[j];
      o[i] = x * (1 - wet) + m * wet * 0.5;
    }
    return o;
  }
  const drive = (b, amount = 2) => map(b, v => Math.tanh(v * amount) / Math.tanh(amount));
  // several sounds as one: [sound, seconds after the start, level]
  const mix = (...parts) => { const o = new Float32Array(Math.max(...parts.map(([b, t = 0]) => len(t) + b.length))); for (const [b, t = 0, g = 1] of parts) { const i0 = t ? len(t) : 0; for (let i = 0; i < b.length; i++) o[i0 + i] += b[i] * g; } return o; };
  // Puts a sound in the film. ref is a cue of the score that has a "sound", with an offset if the sound starts
  // before its hit ("cue:drop-0.3"). db: how loud its loudest moment is; 0 is as loud as the voice at its loudest.
  function put(b, ref, db = -6) {
    const id = cueOf(ref), cue = film.list.find(c => c.id === id);
    if (!cue) throw new Error(`a sound is put at "${ref}": it needs a cue of the score, so that there is something to see`);
    if (!cue.sound) throw new Error(`the cue "${id}" has a sound in sound.mjs but no "sound" in the score`);
    const p = peak(b); if (!Number.isFinite(p) || p === 0) throw new Error(`the sound at "${ref}" is ${p === 0 ? "silent" : "broken: it is not a number somewhere"}`);
    const t = film.at(ref), i0 = Math.round(t * SR), g = 10 ** (db / 20) / p;
    if (i0 + b.length <= 0 || i0 >= out.length) throw new Error(`the sound at "${ref}" is outside the film`);
    for (let i = Math.max(0, -i0); i < b.length && i0 + i < out.length; i++) out[i0 + i] += b[i] * g;
    // how strong this one sound is at its cue: other sounds at that moment must not speak for it
    const near = (a, z) => { let s = 0, n = 0; for (let i = Math.max(0, a * SR | 0); i < Math.min(out.length, z * SR | 0); i++, n++) s += ((b[i - i0] || 0) * g) ** 2; return Math.sqrt(s / (n || 1)); };
    puts.push({ id, t, db, secs: b.length / SR, heard: Math.max(near(cue.t - 0.05, cue.t + 0.05), near(cue.t + 0.05, cue.t + 0.3)) });
  }
  const { rand, ease, span, clamp, lerp } = k;
  return { ear: { SR, make, map, noise, tone, env, filter, body, knock, room, drive, mix, put, peak, rand, ease, span, clamp, lerp, cue: film.at ? id => film.at("cue:" + id) : null, at: film.at, beat: film.beat, words: film.words, duration: film.duration }, out, puts };
}
