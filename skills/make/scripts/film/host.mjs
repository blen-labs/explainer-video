// Starts locked worker processes, shares the frames out among them, and gives them back in order.
import { spawn, spawnSync } from "node:child_process";
import { availableParallelism, setPriority, tmpdir, totalmem, userInfo } from "node:os";
import { linkSync, readFileSync, realpathSync, renameSync, rmSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { CANVAS_HOME, FONTS, HERE, loadCanvas } from "./canvas.mjs";
import { readFilm } from "./score.mjs";

export const NET_BLOCKED = process.allowedNodeEnvironmentFlags.has("--allow-net");      // Node 25 and later: blocked unless this flag is given
// Other people's work runs on this computer too: half its cores, a quarter of its memory, and a low priority.
const SHARE = totalmem() / 4, LEAST = 1.5 * 2 ** 30;
// Several films are often made at once, and each crew on its own would take that share again: one full crew draws at a
// time, and the others wait. The note names a process and when it started, so one left by a crash counts for nothing.
const TURN = join(tmpdir(), `explainer-video-turn-${userInfo().uid}`);
const born = pid => String(spawnSync("ps", ["-o", "lstart=", "-p", pid], { env: { PATH: process.env.PATH, LC_ALL: "C" } }).stdout || "").trim();
let mine = false;
async function myTurn() {
  const own = `${TURN}-${process.pid}`;
  for (let told = false; !mine;) {
    writeFileSync(own, `${process.pid} ${born(String(process.pid))}`);
    try { linkSync(own, TURN); mine = true; process.on("exit", () => rmSync(TURN, { force: true })); }
    catch (e) {
      if (e.code !== "EEXIST") throw e;
      let note = ""; try { note = readFileSync(TURN, "utf8"); } catch { continue; }           // it was given back just now
      const [, pid, when] = /^(\d+) (.*)$/s.exec(note) || [];
      if (!pid || born(pid) !== when) {
        // Another film may have cleared the same old note and put its own there while ps ran. A rename has one winner,
        // and it shows what was really taken away: a living film's note goes back.
        const old = `${own}-old`;
        try { if (readFileSync(TURN, "utf8") === note) { renameSync(TURN, old); if (readFileSync(old, "utf8") !== note) linkSync(old, TURN); } } catch (x) { if (!["ENOENT", "EEXIST"].includes(x.code)) throw x; }
        rmSync(old, { force: true }); continue;
      }
      if (!told) console.error("another film is being drawn on this computer: waiting for it to finish"); told = true;
      await new Promise(r => setTimeout(r, 500));
    } finally { rmSync(own, { force: true }); }
  }
}
export class Crew {
  constructor(dir, size = Math.max(1, Math.min(8, availableParallelism() >> 1, Math.floor(SHARE / LEAST))), mode = "draw") {
    loadCanvas(); this.mode = mode; this.dir = realpathSync(dir); this.film = readFilm(this.dir); this.size = size; this.men = [];
  }
  hire() {
    const reads = [this.dir, HERE, FONTS, CANVAS_HOME].map(p => `--allow-fs-read=${realpathSync(p)}`);
    const p = spawn(process.execPath, ["--permission", "--allow-addons", ...reads, "--no-warnings", join(HERE, "worker.mjs"), this.dir, this.mode, String(Math.max(LEAST, SHARE / this.size))],
      { stdio: ["pipe", "pipe", "inherit"], env: { CANVAS_PATH: CANVAS_HOME } });           // no keys or tokens reach the film's code
    try { setPriority(p.pid, 10); } catch { /* it has already stopped, and says why itself */ }
    const man = { p, buf: [], have: 0, wait: new Map() };
    man.ready = new Promise((ok, no) => { man.ok = ok; man.no = no; });
    const fail = e => { man.dead = e; man.no(e); for (const w of man.wait.values()) w.no(e); man.wait.clear(); };
    p.stdout.on("data", d => { man.buf.push(d); man.have += d.length; this.read(man, fail); });
    p.on("error", fail); p.on("close", c => fail(new Error(`a drawing process stopped (${c})`))); p.stdin.on("error", () => {});
    this.men.push(man); return man;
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
      if (head.ready) { man.ok(); continue; }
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
        done.set(n, await new Promise((ok, no) => { man.wait.set(n, { ok, no }); man.p.stdin.write(JSON.stringify({ ...asks[n], n }) + "\n"); })); wake();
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
  end() { for (const m of this.men) { m.wait.clear(); m.no = () => {}; m.p.stdin.end(); m.p.kill(); } this.men = []; }
}
