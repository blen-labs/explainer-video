// Checks a film by looking at every frame of it. Exit 1 when it finds something.
//   node check.mjs <film> [--all] [--fps 15]     --all also prints the measurements; --fps looks at fewer frames, for
//                                                a slow or a 60 fps film
// STILL       nothing really moves for half a second or more (grain and noise do not count)
// SLOW HOOK   little happens in the first half second
// NO PICTURE  a sound with nothing to see at that moment
// NOT SHOWN   a narrated word that is not on screen when it is said ("captions": false in the score turns it off)
// COVERED     text under the buttons and texts that the apps put over a tall film
// SMALL, FAINT   text that a phone does not show well (dim is fine before it is said: it must be clear for 0.4 s, or half its time)
// The score can allow what is meant: "holds": [["cue:quiet", "cue:hit"]], "loose": ["text on an object"].
import { Crew } from "./host.mjs";
const dir = process.argv[2], all = process.argv.includes("--all"), crew = new Crew(dir), { film } = crew, { W, H, duration: D } = film, least = process.argv.indexOf("--fps");
const fps = least > 0 ? Math.min(film.fps, +process.argv[least + 1]) : film.fps;
const tall = H / W > 1.5, n = Math.max(1, Math.floor(D * fps)), bad = [], say = (kind, t, what) => bad.push(`${kind.padEnd(10)} ${t.toFixed(2)} s  ${what}`);
// The safe area: the parts that Reels and Shorts cover, as creator guides report them (the apps change it).
const SAFE = tall ? { x0: 0.06 * W, y0: 0.14 * H, x1: 0.88 * W, y1: 0.78 * H } : { x0: 0.03 * W, y0: 0.04 * H, x1: 0.97 * W, y1: 0.96 * H };
const LEAST = tall || W === H ? 44 : 30, bare = s => s.toLowerCase().replace(/[^\p{L}\p{M}\p{N}]/gu, "");
const loose = (film.score.loose || []).map(bare), holds = (film.score.holds || []).map(([a, b]) => [film.at(a), film.at(b)]);

const pics = [], texts = [];
try { await crew.run(Array.from({ length: n }, (_, i) => ({ t: i / fps, as: "probe" })), a => { const g = new Uint8Array(a.body.length / 4); for (let i = 0; i < g.length; i++) g[i] = (a.body[4 * i] * 54 + a.body[4 * i + 1] * 183 + a.body[4 * i + 2] * 19) >> 8; pics.push(g); texts.push(a.texts); }); }
catch (e) { console.error(e.message); crew.end(); process.exit(1); }
crew.end();
// the share of the picture that is clearly different between two frames
const change = (a, b, by = 5) => { a = pics[Math.max(0, Math.min(n - 1, a))]; b = pics[Math.max(0, Math.min(n - 1, b))]; let c = 0; for (let i = 0; i < a.length; i++) if (Math.abs(a[i] - b[i]) > by) c++; return c / a.length; };

const tenth = Math.round(fps / 10), moves = [];
for (let i = 0; i + tenth < n; i++) moves.push(change(i, i + tenth));
for (let i = 0; i < moves.length;) {
  if (moves[i] > 0.004) { i++; continue; }
  let j = i; while (j < moves.length && moves[j] <= 0.004) j++;
  const a = i / fps, b = (j + tenth) / fps;
  if (b - a >= 0.5 && !holds.some(([x, y]) => a >= x - 0.1 && b <= y + 0.1)) say("STILL", a, `nothing moves for ${(b - a).toFixed(1)} s`);
  i = j;
}
const hook = Math.max(...Array.from({ length: Math.min(n, Math.round(fps / 2)) }, (_, i) => change(0, i, 10)));
if (hook < 0.08) say("SLOW HOOK", 0, `only ${(100 * hook).toFixed(1)}% of the picture changes in the first half second (8% is the least)`);
for (const c of film.list) if (c.sound) {
  const i = Math.round(c.t * fps); let m = 0; for (let d = -2; d <= 4; d++) m = Math.max(m, change(i + d, i + d + 2, 8));
  if (m < 0.003) say("NO PICTURE", c.t, `the sound of "${c.id}" has no change to see`);
}
// a whole word, or one that the film draws in pieces: "no" is not shown by "now"
const shows = (on, word) => on.some((_, i) => { let s = ""; for (let j = i; j < on.length && word.startsWith(s); j++) if ((s += on[j]) === word) return true; return false; });
if (film.words.length && film.score.captions !== false) for (const w of film.words) {
  // with few frames a second, the nearest one can be from before the word starts, and the first one from while it fades in
  const i = Math.min(n - 1, Math.ceil(w.start * fps - 1e-6)), j = Math.min(n - 1, Math.max(i + 1, Math.round((w.start + Math.min(0.12, (w.end - w.start) / 2)) * fps)));
  const on = list => list.filter(x => x.alpha > 0.3 && x.x1 > 0 && x.y1 > 0 && x.x0 < W && x.y0 < H).flatMap(x => x.s.split(/\s+/).map(bare).filter(Boolean));
  if (!texts.slice(i, j + 1).some(list => shows(on(list), bare(w.w)))) say("NOT SHOWN", w.start, `"${w.w}"`);
}
// one report for each text, over the time it can be read
const seen = new Map();
texts.forEach((list, i) => list.forEach(x => { if (x.alpha < 0.5 || x.s.trim().length < 2 || x.x1 < 0 || x.y1 < 0 || x.x0 > W || x.y0 > H) return; const s = seen.get(x.s) || seen.set(x.s, []).get(x.s); s.push({ ...x, i }); }));
for (const [s, xs] of seen) {
  if (xs.length < 0.3 * fps || loose.some(l => bare(s) && l.includes(bare(s)))) continue;
  const mid = f => xs.map(f).sort((a, b) => a - b)[xs.length >> 1], t = xs[0].i / fps, name = `"${s.slice(0, 40)}"`;
  const out = xs.filter(x => x.x0 < SAFE.x0 - 2 || x.x1 > SAFE.x1 + 2 || x.y0 < SAFE.y0 - 2 || x.y1 > SAFE.y1 + 2).length;
  if (out > 0.6 * xs.length) say("COVERED", t, `${name} is outside the safe area (${[mid(x => x.x0), mid(x => x.y0), mid(x => x.x1), mid(x => x.y1)].map(Math.round).join(", ")})`);
  if (mid(x => x.size) < LEAST) say("SMALL", t, `${name} is ${mid(x => x.size).toFixed(0)} px (${LEAST} is the least)`);
  const clear = xs.filter(x => (x.contrast ?? 21) >= 3).length;
  if (clear < Math.min(xs.length / 2, 0.4 * fps)) say("FAINT", t, `${name} has a contrast of 3 or more for only ${(clear / fps).toFixed(2)} s of ${(xs.length / fps).toFixed(2)} s (most of the time ${mid(x => x.contrast ?? 21).toFixed(1)})`);
}
if (all) { console.log(`hook ${(100 * hook).toFixed(0)}% changed by 0.5 s; median change in a tenth of a second ${(100 * moves.toSorted((a, b) => a - b)[moves.length >> 1]).toFixed(1)}%; quietest ${(100 * Math.min(...moves)).toFixed(2)}%; ${seen.size} texts`); }
bad.sort((a, b) => parseFloat(a.slice(11)) - parseFloat(b.slice(11)));
console.log(bad.length ? bad.join("\n") : `clean: ${n} frames, ${film.list.length} cues, ${film.words.length} words`);
process.exitCode = bad.length ? 1 : 0;
