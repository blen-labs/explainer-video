// The score: one list of events that the picture, the captions, the sound and the checks all read.
// An event says when it happens by pointing at something heard: a word, a line, a beat, or another event.
//   "word:falls"  the first "falls" starts      "word:falls#2"  the second one      "word:falls!"  it ends
//   "line:3"  "line:3!"      "beat:4.5"  (needs "bpm")      "cue:drop"      "end"      12.4  (seconds)
//   each with an optional offset in seconds: "word:falls-0.1"
import { readFileSync, existsSync } from "node:fs";
import { join } from "node:path";

export const SIZES = { "9:16": [1080, 1920], "4:5": [1080, 1350], "1:1": [1080, 1080], "16:9": [1920, 1080] };
const bare = s => s.toLowerCase().normalize("NFKD").replace(/[\u0300-\u036f]/g, "").replace(/[’]/g, "'").replace(/[^\p{L}\p{M}\p{N}'%$.]/gu, "").replace(/^[.']+|[.']+$/g, "");

const REF = /^(?:(word|line|beat|cue):(.+?)|(end))(!)?([+-]\d*\.?\d+)?$/;
// the cue that a reference such as "cue:drop-0.3" names
export const cueOf = ref => { const m = REF.exec(String(ref).trim()); return m?.[1] === "cue" && !m[4] ? m[2] : undefined; };

// With no recording yet, words get a time from their length, so pictures can be planned before the voice.
function guess(score) {
  let t = score.lead ?? 0.12; const words = [];
  (score.lines || []).forEach((ln, line) => {
    for (const w of ln.text.split(/\s+/).filter(x => /[\p{L}\p{N}]/u.test(x))) {
      const d = 0.09 + 0.052 * bare(w).length;
      words.push({ w, line, start: +t.toFixed(3), end: +(t + d).toFixed(3) });
      t += d + 0.045 + (/[,;:]$/.test(w) ? 0.14 : 0);
    }
    t += ln.gap ?? 0.2;
  });
  return { words, duration: t + (score.tail ?? 0.6), voice: null };
}

export function resolveScore(score, spoken) {
  const [W, H] = Array.isArray(score.size) ? score.size : SIZES[score.size] || [];
  if (!W || W % 2 || H % 2) throw new Error(`"size" is one of ${Object.keys(SIZES).join(", ")}, or [width, height] in even pixels`);
  if (score.lines?.length && spoken) {                          // "from": the parts of the score that the recording was made with
    if (!spoken.from?.lines) throw new Error("the recording does not say what it was made from: record it again");
    for (const [part, was] of Object.entries(spoken.from)) if (JSON.stringify(was) !== JSON.stringify(score[part] ?? null)) throw new Error(`the recording was made with other "${part}" than the score has now: record it again`);
  }
  const v = score.lines?.length ? spoken || guess(score) : { words: [], duration: 0, voice: null };
  const words = v.words.map((w, i) => ({ ...w, i, key: false }));
  const duration = score.duration ?? v.duration;
  if (!(duration > 0)) throw new Error('a film with no lines needs a "duration" in seconds');
  if (spoken && words.length && duration < words.at(-1).end) throw new Error(`"duration" is ${duration} s, and the last word ends at ${words.at(-1).end.toFixed(2)} s`);
  const beat = n => { if (!score.bpm) throw new Error('"beat:" needs "bpm" in the score'); return (score.offset || 0) + n * 60 / score.bpm; };
  const cues = {}, raw = Object.fromEntries((score.cues || []).map(c => [c.id, c]));
  if (Object.keys(raw).length !== (score.cues || []).length) throw new Error("two cues have the same id");
  for (const id in raw) if (cueOf(`cue:${id}`) !== id) throw new Error(`the cue id "${id}" reads as another cue with an offset: do not end it with "!" or with - or + and a number`);
  const open = new Set();
  function at(ref) {
    if (typeof ref === "number") return ref;
    const m = REF.exec(String(ref).trim());
    if (!m) throw new Error(`cannot read the time "${ref}"`);
    const off = +(m[5] || 0), stop = !!m[4];
    if (m[3]) return duration + off;
    if (m[1] === "beat") return beat(+m[2]) + off;
    if (m[1] === "cue") return cue(m[2]) + off;
    if (m[1] === "line") {
      const ws = words.filter(w => w.line === +m[2] - 1);
      if (!ws.length) throw new Error(`"${ref}": there is no line ${m[2]}`);
      return (stop ? ws.at(-1).end : ws[0].start) + off;
    }
    const [name, nth] = m[2].split("#"), hits = words.filter(w => bare(w.w) === bare(name));
    const w = hits[(+nth || 1) - 1];
    if (!w) throw new Error(`"${ref}": the narration says "${name}" ${hits.length} times`);
    return (stop ? w.end : w.start) + off;
  }
  function cue(id) {
    if (id in cues) return cues[id];
    if (!raw[id]) throw new Error(`there is no cue "${id}" in the score`);
    if (open.has(id)) throw new Error(`the cue "${id}" waits for itself`);
    open.add(id);
    return (cues[id] = at(raw[id].at));
  }
  for (const id in raw) cue(id);
  for (const ref of score.keys || []) {
    const [name, nth] = ref.split("#"), w = words.filter(x => bare(x.w) === bare(name))[(+nth || 1) - 1];
    if (!w) throw new Error(`the key word "${ref}" is not in the narration`);
    w.key = true;
  }
  const list = Object.values(raw).map(c => ({ ...c, t: cues[c.id] })).sort((a, b) => a.t - b.t);
  for (const c of list) if (c.t < 0 || c.t > duration) throw new Error(`the cue "${c.id}" is at ${c.t.toFixed(2)} s, outside the film`);
  return { W, H, fps: score.fps || 30, duration, words, cues, list, phrases: phrases(words, score.captions || {}), at, beat, bpm: score.bpm || 0, voice: v.voice, audio: v.audio, score };
}

// Captions: a few words at a time. A phrase ends at a line's end or at punctuation. A longer stretch is
// split where the parts come out most even, and not after a small word that belongs to the next one.
const LEAN = /^(a|an|the|of|on|in|at|to|for|from|by|with|and|or|but|its|your|our|my|is|are|it|that|this|as|if)$/i;
function phrases(words, { chars = 24, most = 5 } = {}) {
  const runs = []; let cur = [];
  for (const w of words) { if (cur.length && cur[0].line !== w.line) { runs.push(cur); cur = []; } cur.push(w); if (/[.,!?;:]$/.test(w.w)) { runs.push(cur); cur = []; } }
  if (cur.length) runs.push(cur);
  const out = runs.flatMap(r => {
    const size = (i, j) => r.slice(i, j).reduce((n, x) => n + x.w.length + 1, -1), full = size(0, r.length);
    const parts = Math.max(1, Math.ceil(full / chars), Math.ceil(r.length / most)), aim = full / parts, best = [{ c: 0 }];
    for (let j = 1; j <= r.length; j++) for (let i = 0; i < j; i++) {
      if (!best[i] || (j - i > 1 && (size(i, j) > chars || j - i > most))) continue;
      const c = best[i].c + ((size(i, j) - aim) / 6) ** 2 + (j < r.length && LEAN.test(r[j - 1].w) ? 6 : 0) + 1;
      if (!best[j] || c < best[j].c) best[j] = { c, i };
    }
    const cut = []; for (let j = r.length; j; j = best[j].i) cut.unshift(r.slice(best[j].i, j)); return cut;
  });
  return out.map((ws, i) => ({ words: ws, start: ws[0].start, end: Math.min(ws.at(-1).end + 0.6, out[i + 1]?.[0].start ?? Infinity) }));
}

export function readFilm(dir) {
  const score = JSON.parse(readFileSync(join(dir, "score.json"), "utf8"));
  const f = join(dir, "audio", "words.json");
  return resolveScore(score, existsSync(f) ? JSON.parse(readFileSync(f, "utf8")) : null);
}
