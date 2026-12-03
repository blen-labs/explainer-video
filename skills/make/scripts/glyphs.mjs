// Which characters a font can draw: reads the cmap table of a WOFF2, TTF or OTF file. The renderer does
// not use the system's fonts, so a character that no font of the page has is drawn as an empty box.
import { brotliDecompressSync } from "node:zlib";

function sfntTables(buf) {
  const n = buf.readUInt16BE(4), T = {};
  for (let i = 0; i < n; i++) {
    const o = 12 + i * 16;
    T[buf.toString("latin1", o, o + 4)] = buf.subarray(buf.readUInt32BE(o + 8), buf.readUInt32BE(o + 8) + buf.readUInt32BE(o + 12));
  }
  return T;
}
function woff2Tables(buf) {
  const n = buf.readUInt16BE(12);
  let p = 48;
  const base128 = () => { let v = 0; for (let i = 0; i < 5; i++) { const b = buf[p++]; v = v * 128 + (b & 127); if (!(b & 128)) return v; } throw new Error("bad woff2"); };
  const dir = [];
  for (let i = 0; i < n; i++) {
    const flags = buf[p++], idx = flags & 63, version = flags >> 6;
    const tag = idx === 63 ? buf.toString("latin1", p, (p += 4)) : idx === 0 ? "cmap" : idx === 10 ? "glyf" : idx === 11 ? "loca" : "#" + idx;
    const orig = base128();
    const transformed = (tag === "glyf" || tag === "loca") ? version === 0 : version !== 0;
    dir.push({ tag, len: transformed ? base128() : orig });
  }
  const data = brotliDecompressSync(buf.subarray(p, p + buf.readUInt32BE(20)));
  const T = {}; let off = 0;
  for (const d of dir) { T[d.tag] = data.subarray(off, off + d.len); off += d.len; }
  return T;
}
export function coverage(buf) {
  buf = Buffer.from(buf);
  const sig = buf.toString("latin1", 0, 4);
  const cmap = (sig === "wOF2" ? woff2Tables(buf) : sfntTables(buf)).cmap;
  if (!cmap) return () => false;
  const subs = [];
  for (let i = 0; i < cmap.readUInt16BE(2); i++) {
    const pid = cmap.readUInt16BE(4 + i * 8), eid = cmap.readUInt16BE(6 + i * 8), off = cmap.readUInt32BE(8 + i * 8);
    if (pid === 0 || (pid === 3 && (eid === 1 || eid === 10))) subs.push(cmap.subarray(off));
  }
  const tests = [];
  for (const s of subs) {
    const fmt = s.readUInt16BE(0);
    if (fmt === 4) {
      const seg = s.readUInt16BE(6) / 2, ends = 14, starts = 16 + seg * 2, deltas = starts + seg * 2, ranges = deltas + seg * 2;
      tests.push(c => {
        if (c > 0xffff) return false;
        for (let k = 0; k < seg; k++) {
          if (c > s.readUInt16BE(ends + k * 2)) continue;
          const st = s.readUInt16BE(starts + k * 2); if (c < st) return false;
          const ro = s.readUInt16BE(ranges + k * 2);
          if (!ro) return ((c + s.readInt16BE(deltas + k * 2)) & 0xffff) !== 0;
          const g = s.readUInt16BE(ranges + k * 2 + ro + (c - st) * 2);
          return g !== 0;
        }
        return false;
      });
    } else if (fmt === 12) {
      const groups = s.readUInt32BE(12);
      tests.push(c => { for (let k = 0; k < groups; k++) { const o = 16 + k * 12; if (c >= s.readUInt32BE(o) && c <= s.readUInt32BE(o + 4)) return true; } return false; });
    }
  }
  return c => tests.some(t => t(c));
}
