// Starts locked worker processes, shares the frames out among them, and gives them back in order.
import { spawn } from "node:child_process";
import { availableParallelism, setPriority, tmpdir, totalmem, userInfo } from "node:os";
import { lstatSync, mkdirSync, realpathSync } from "node:fs";
import { dirname, join } from "node:path";
import { CANVAS_HOME, FONTS, HERE, loadCanvas } from "./canvas.mjs";
import { readFilm } from "./score.mjs";

export const NET_BLOCKED = process.allowedNodeEnvironmentFlags.has("--allow-net");      // Node 25 and later: blocked unless this flag is given
// Other people's work runs on this computer too: half its cores, a quarter of its memory, and a low priority.
const SHARE = totalmem() / 4, LEAST = 1.5 * 2 ** 30;
// Several films are often made at once, and each crew on its own would take that share again: one full crew draws at a
// time, and the others wait. The system holds the lock on this file and drops it when the process ends, also in a
// crash, so there is never an old lock to judge or to clear.
const TURN = join(tmpdir(), `explainer-video-lock-${userInfo().uid}`);
let mine = null;
async function myTurn() {
  if (mine) return;
  const warn = process.emitWarning; process.emitWarning = () => {};                            // Node 24 calls its SQLite experimental
  const { DatabaseSync } = await import("node:sqlite"); process.emitWarning = warn;
  const db = new DatabaseSync(TURN, { timeout: 0 });
  for (let told = false; !mine;) {
    try { db.exec("BEGIN EXCLUSIVE"); mine = db; }
    catch (e) {
      if (e.errcode !== 5) throw e;                                                            // 5: another process holds it
      if (!told) console.error("another film is being drawn on this computer: waiting for it to finish"); told = true;
      await new Promise(r => setTimeout(r, 500));
    }
  }
}
// The only way to a file that this program writes. A film folder can come from someone else, and a link in it
// would send the picture over a file somewhere else.
export function outFile(dir, ...path) {
  const file = join(realpathSync(dir), ...path), folder = dirname(file); mkdirSync(folder, { recursive: true });
  if (realpathSync(folder) !== folder) throw new Error(`"${folder}" is a link: the film writes only in its own folder`);
  if (lstatSync(file, { throwIfNoEntry: false })?.isSymbolicLink()) throw new Error(`"${file}" is a link: the film writes only in its own folder`);
  return file;
}
const crews = new Set();
// a worker in the middle of a frame does not see that this program has gone
for (const [s, n] of [["SIGINT", 130], ["SIGTERM", 143], ["SIGHUP", 129]]) process.once(s, () => { for (const c of crews) c.end(); process.exit(n); });
export class Crew {
  constructor(dir, size = Math.max(1, Math.min(8, availableParallelism() >> 1, Math.floor(SHARE / LEAST))), mode = "draw") {
    loadCanvas(); this.mode = mode; this.dir = realpathSync(dir); this.film = readFilm(this.dir); this.size = size; this.men = []; crews.add(this);
    this.limit = +process.env.EXPLAINER_VIDEO_WAIT || (mode === "draw" ? 300 : 1200);           // seconds for one answer
  }
  hire() {
    const reads = [this.dir, HERE, FONTS, CANVAS_HOME].map(p => `--allow-fs-read=${realpathSync(p)}`);
    const p = spawn(process.execPath, ["--permission", "--allow-addons", ...reads, "--no-warnings", join(HERE, "worker.mjs"), this.dir, this.mode, String(Math.max(LEAST, SHARE / this.size))],
      { stdio: ["pipe", "pipe", "inherit"], env: { CANVAS_PATH: CANVAS_HOME } });           // no keys or tokens reach the film's code
    try { setPriority(p.pid, 10); } catch { /* it has already stopped, and says why itself */ }
    const man = { p, buf: [], have: 0, wait: new Map() };
    man.ready = new Promise((ok, no) => { man.ok = ok; man.no = no; });
    man.watch = () => { clearTimeout(man.timer); man.timer = setTimeout(() => {
      fail(new Error(`no answer for ${this.limit} s: the film's code may be in a loop that never ends (EXPLAINER_VIDEO_WAIT=<seconds> waits longer)`)); p.kill("SIGKILL");
    }, this.limit * 1000); };
    const fail = e => { clearTimeout(man.timer); man.dead ??= e; man.no(e); for (const w of man.wait.values()) w.no(e); man.wait.clear(); };
    p.stdout.on("data", d => { man.buf.push(d); man.have += d.length; this.read(man, fail); });
    p.on("error", fail); p.on("close", c => fail(new Error(`a drawing process stopped (${c})`))); p.stdin.on("error", () => {});
    man.watch(); this.men.push(man); return man;
  }
  read(man, fail) {
    for (;;) {
      if (man.have < (man.need || 4)) return;
      const all = man.buf.length > 1 ? Buffer.concat(man.buf) : man.buf[0]; man.buf = [all];
      const h = all.readUInt32LE(0); if (all.length < 4 + h) { man.need = 4 + h; return; }
      const head = JSON.parse(all.toString("utf8", 4, 4 + h)), end = 4 + h + head.size;
      if (all.length < end) { man.need = end; return; }
      man.need = 4; const body = all.subarray(4 + h, end), rest = all.subarray(end); man.buf = rest.length ? [rest] : []; man.have = rest.length;
      if (head.error) return fail(new Error(head.error));
      clearTimeout(man.timer); if (head.ready) { man.ok(); continue; }
      const w = man.wait.get(head.n); man.wait.delete(head.n); w.ok({ ...head, body });
    }
  }
  // asks: [{t, as, blur, ...}]; each(answer, index) runs in order and may be async
  async run(asks, each) {
    if (this.size > 1) await myTurn();
    const done = new Map(); let give = 0, next = 0, stop = null, wake = () => {};
    while (this.men.length < Math.min(this.size, asks.length)) this.hire();
    const work = async man => {
      await man.ready;
      while (give < asks.length && !stop) {
        if (give > next + this.size * 3) { await new Promise(r => setTimeout(r, 4)); continue; }
        const n = give++; if (man.dead) throw man.dead;
        done.set(n, await new Promise((ok, no) => { man.wait.set(n, { ok, no }); man.watch(); man.p.stdin.write(JSON.stringify({ ...asks[n], n }) + "\n"); })); wake();
      }
    };
    const crew = Promise.all(this.men.map(work)).catch(e => { stop = e; wake(); });
    while (next < asks.length) {
      if (stop) { this.end(); throw stop; }
      if (!done.has(next)) { await new Promise(r => { wake = r; }); continue; }
      const a = done.get(next); done.delete(next); await each(a, next); next++;
    }
    await crew;
  }
  end() { for (const m of this.men) { clearTimeout(m.timer); m.wait.clear(); m.no = () => {}; m.p.stdin.end(); m.p.kill(); } this.men = []; }
}
