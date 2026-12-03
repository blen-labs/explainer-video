// node check.mjs <page.html> <all.json> <t1,t2,...>
// At each time: visible elements off the 1920x1080 frame, text cut by the frame in a camera world,
// text clipped by its box, visible text that intersects other visible text or a drawn block, and text
// in the caption zone (the middle of the bottom 150 px, where players draw captions), and text too
// small to read at a glance or in a small player (a line under 24 px on screen), and a picture that the
// camera or its box shows larger than its own pixels (it looks soft), and a camera shot that shows
// past the edge of its world. It prints
// "t=<time> ok" or the findings. It is a net, not a judge: an overlap drawn on purpose shows here too.
// Look at the frames as well. No browser: Takumi lays the page out, engine.mjs gives the time.
import { loadPage, makeRenderer, renderOptions, parseBody, parseStyle, cascade, loadTakumi } from "./engine.mjs";
loadTakumi();
import { coverage } from "./glyphs.mjs";
const [pagePath, allPath, timesArg] = process.argv.slice(2);
const page = loadPage(pagePath, allPath);
const r = await makeRenderer(page);
const INLINE = new Set(["span", "b", "i", "em", "strong", "br", "code", "a", "sup", "sub", "small", "mark", "u", "s", "abbr", "kbd", "q", "time", "wbr", "label"]);
const vars = new Map();
for (const rule of page.rules) if (rule.parts.length === 1 && rule.parts[0] === ":root") for (const [k, v] of rule.decl) vars.set(k, v);
for (const m of page.css.join("\n").matchAll(/:root\s*\{([^}]*)\}/g)) for (const [k, v] of parseStyle(m[1])) vars.set(k, v);
const resolveVar = v => String(v ?? "").replace(/var\((--[\w-]+)(?:,([^)]*))?\)/g, (_, n, d) => vars.get(n) ?? (d || "").trim());
const norm = v => resolveVar(v).replace(/\s+/g, "").toLowerCase();
const PAPER = norm(vars.get("--paper") || "#fff");
const CAPTIONS = { left: 240, right: 1680, top: 930, bottom: 1080 };
// a run's box is the font's full height; tight display type sets lines closer than that, so text against
// text is compared on the middle 76% of each box
const inner = q => { const d = (q.bottom - q.top) * 0.12; return { left: q.left, right: q.right, top: q.top + d, bottom: q.bottom - d }; };
const hit = (a, b) => a.left < b.right - 2 && b.left < a.right - 2 && a.top < b.bottom - 2 && b.top < a.bottom - 2;
const R = b => [b.left, b.top, b.right, b.bottom].map(Math.round).join(",");

function boxOf(tf, x, y, w, h) {
  const P = [[x, y], [x + w, y], [x, y + h], [x + w, y + h]].map(([u, v]) => [tf[0] * u + tf[2] * v + tf[4], tf[1] * u + tf[3] * v + tf[5]]);
  return { left: Math.min(...P.map(p => p[0])), right: Math.max(...P.map(p => p[0])), top: Math.min(...P.map(p => p[1])), bottom: Math.max(...P.map(p => p[1])) };
}

// Text that no font of the page can draw comes out as empty boxes: say which characters, once.
const fontCovers = page.fonts.map(f => coverage(f.data));
const missing = new Map();
(function walk(el) { for (const c of el.children) {
  if (c.tag) { if (!c.svgRoot || c.tag === "text" || c.tag === "tspan") walk(c); continue; }
  const NAMED = { amp: "&", lt: "<", gt: ">", quot: '"', apos: "'", nbsp: " ", rarr: "\u2192", larr: "\u2190", mdash: "\u2014", ndash: "\u2013", hellip: "\u2026", middot: "\u00b7", times: "\u00d7", check: "\u2713" };
  // entities are characters too: &rarr; draws an arrow, and needs a font that has one
  const txt = c.text.replace(/&#x([0-9a-f]+);/gi, (_, h) => String.fromCodePoint(parseInt(h, 16))).replace(/&#(\d+);/g, (_, d) => String.fromCodePoint(+d))
    .replace(/&([a-z]+);/gi, (_, n) => NAMED[n.toLowerCase()] ?? "\ufffd");
  for (const ch of txt) { const cp = ch.codePointAt(0); if (cp > 32 && !fontCovers.some(f => f(cp))) missing.set(ch, (missing.get(ch) || new Set()).add(txt.trim().slice(0, 40))); }
} })(page.doc.root);
for (const [ch, where] of missing) console.log(`NO FONT HAS ${JSON.stringify(ch)} (U+${ch.codePointAt(0).toString(16).toUpperCase().padStart(4, "0")}): ${[...where].slice(0, 3).join(" | ")}`);

// the video's pixels for each layout pixel: 2 (3840x2160), or 1 at QUALITY=draft (1920x1080)
const OUT = process.env.QUALITY === "draft" ? 1 : 2;
// the pixel size of a raster image of the page (PNG, JPEG, GIF, WebP); an SVG has none and is never soft
const sizes = new Map();
function imageSize(src) {
  if (sizes.has(src)) return sizes.get(src);
  const d = page.images.find(i => i.src === src)?.data; let px = null;
  if (d && d.readUInt32BE(0) === 0x89504e47) px = [d.readUInt32BE(16), d.readUInt32BE(20)];
  else if (d && d.toString("ascii", 0, 3) === "GIF") px = [d.readUInt16LE(6), d.readUInt16LE(8)];
  else if (d && d.toString("ascii", 8, 12) === "WEBP") {
    const c = d.toString("ascii", 12, 16);
    if (c === "VP8X") px = [1 + d.readUIntLE(24, 3), 1 + d.readUIntLE(27, 3)];
    else if (c === "VP8 ") px = [d.readUInt16LE(26) & 0x3fff, d.readUInt16LE(28) & 0x3fff];
    else if (c === "VP8L") { const b = d.readUInt32LE(21); px = [1 + (b & 0x3fff), 1 + ((b >> 14) & 0x3fff)]; }
  } else if (d && d[0] === 0xff && d[1] === 0xd8) {
    for (let i = 2; i + 9 < d.length;) {
      if (d[i] !== 0xff) { i++; continue; }
      const mk = d[i + 1];
      if (mk >= 0xc0 && mk <= 0xcf && ![0xc4, 0xc8, 0xcc].includes(mk)) { px = [d.readUInt16BE(i + 7), d.readUInt16BE(i + 5)]; break; }
      i += 2 + d.readUInt16BE(i + 2);
    }
  }
  sizes.set(src, px); return px;
}

for (const t of timesArg.split(",").map(Number)) {
  const html = page.frame(t);
  const doc = parseBody(html);
  const measured = await r.measure(html, renderOptions(page, t));
  const out = [];
  // the computed style an element needs here: the page's rules, then its own (timed) style
  const st = el => { if (!el._st) { el._st = cascade(page.rules, el); for (const [k, v] of parseStyle(el.attrs.style)) el._st.set(k, v); } return el._st; };
  const isBox = el => {
    if (el.svgRoot && el !== el.svgRoot) return false;
    if (!INLINE.has(el.tag)) return true;
    // a flex or grid item is a box whatever its tag, as in CSS
    if (el.parent && el.parent.tag && /flex|grid/.test(st(el.parent).get("display") || "")) return true;
    const s = st(el); return /^(absolute|fixed)$/.test(s.get("position") || "") || /block|flex|grid/.test(s.get("display") || "");
  };
  // pair the markup's boxes with the layout's nodes, level by level
  const section = doc.root.children.find(c => c.tag === "section");
  let unmatched = 0;
  (function pair(el, node) {
    el.node = node; el.runs = [...node.runs.map(q => [node.transform, q])];
    // in a flex or grid container each piece of bare text is a box of its own: its runs are this element's text
    const flex = /flex|grid/.test(st(el).get("display") || "");
    const kids = el.children.filter(c => c.tag ? isBox(c) : flex && c.text.trim());
    if (kids.length !== node.children.length) { unmatched++; if (process.env.CHECK_DEBUG) console.error("MISMATCH", el.raw?.slice(0, 90), kids.map(k => k.tag ? k.tag + "." + (k.attrs.class || "") : "#text").join(" "), "layout:", node.children.length); return; }
    kids.forEach((c, i) => c.tag ? pair(c, node.children[i]) : el.runs.push(...node.children[i].runs.map(q => [node.children[i].transform, q])));
  })(section, measured);
  const all = [];
  (function walk(el) { for (const c of el.children) if (c.tag) { all.push(c); walk(c); } })(section);
  const opacity = el => { let o = 1; for (let e = el; e && e.tag && e.tag !== "#root"; e = e.parent) { const v = st(e).get("opacity"); if (v !== undefined && !isNaN(+v)) o *= +v; } return o; };
  const inWorld = el => { for (let e = el; e && e.tag; e = e.parent) if ((e.attrs.class || "").split(/\s+/).includes("world")) return true; return false; };
  const contains = (a, b) => { for (let e = b; e; e = e.parent) if (e === a) return true; return false; };
  const textOf = el => el.children.map(c => c.text !== undefined ? c.text : c.tag ? textOf(c) : "").join("");
  const name = el => ((el.attrs.class || "") + " " + textOf(el).replace(/\s+/g, " ").trim().slice(0, 40)).trim();
  const inFrame = b => b.right > 0 && b.bottom > 0 && b.left < 1920 && b.top < 1080;
  for (const el of all) {
    const n = el.node; if (!n) continue;
    el.box = boxOf(n.transform, 0, 0, n.width, n.height);
    el.op = opacity(el);
    // the element's own text: its runs (inline children are runs of this box too)
    const runs = el.runs.filter(([, q]) => q.text.trim());
    el.tbox = runs.length ? runs.map(([tf, q]) => boxOf(tf, q.x, q.y, q.width, q.height))
      .reduce((a, b) => ({ left: Math.min(a.left, b.left), top: Math.min(a.top, b.top), right: Math.max(a.right, b.right), bottom: Math.max(a.bottom, b.bottom) })) : null;
  }
  // class "deco": light, grain, a vignette, a comet: drawn over or under everything on purpose, never checked
  const deco = el => { for (let e = el; e && e.tag; e = e.parent) if ((e.attrs.class || "").split(/\s+/).includes("deco")) return true; return false; };
  // text in a layer that is out of focus (filter: blur of 6 px or more, as in a rack focus) is background, not text to read
  const soft = el => { for (let e = el; e && e.tag; e = e.parent) { const m = /blur\(([\d.]+)px\)/.exec(st(e).get("filter") || ""); if (m && +m[1] >= 6) return true; } return false; };
  // hidden by a clip: a wipe that has not started (clip-path inset of 99% or more), or a box that sits
  // wholly outside a parent with overflow:hidden (a word still under its mask)
  const pct = v => { const m = /(-?[\d.]+)%/.exec(v || ""); return m ? +m[1] : 0; };
  const clipped = el => {
    for (let e = el; e && e.tag && e.tag !== "#root"; e = e.parent) {
      const m = /inset\(([^)]*)\)/.exec(st(e).get("clip-path") || "");
      if (m) { const [t, r = t, b = t, l = r] = m[1].trim().split(/\s+/).map(pct); if (t + b >= 99 || l + r >= 99) return true; }
      const p = e.parent;
      if (p && p.tag && p.box && e.box && /hidden|clip/.test(st(p).get("overflow") || "") && !hit(e.box, p.box)) return true;
    }
    return false;
  };
  const vis = all.filter(e => e.node && !deco(e) && !soft(e) && !clipped(e) && e.op > 0.15 && e.box.right - e.box.left > 0 && (!inWorld(e) || inFrame(e.box)));
  for (const e of vis) {
    const b = e.box;
    const cut = b.left < -1 || b.top < -1 || b.right > 1921 || b.bottom > 1081;
    if (cut && !inWorld(e)) out.push("OFF " + name(e) + " " + R(b));
    else if (inWorld(e) && e.tbox) {
      const q = e.tbox;
      if (q.left < -1 || q.top < -1 || q.right > 1921 || q.bottom > 1081) out.push("CUT BY THE FRAME " + name(e) + " " + R(q));
    }
    const ov = st(e).get("overflow");
    if (e.tbox && ov && ov !== "visible" && (e.tbox.right > b.right + 1 || e.tbox.bottom > b.bottom + 1)) out.push("CLIP " + name(e));
    // a clip-path inset that cuts the top or the bottom of the glyphs (a wipe or a typed line cuts across
    // on purpose, and is not reported): line-height 1 puts descenders below the box
    if (e.tbox) for (let a = e; a && a.tag && a.tag !== "#root"; a = a.parent) {
      const m = a.box && /inset\(([^)]*)\)/.exec(st(a).get("clip-path") || "");
      if (!m) continue;
      // an inset is a percentage of the box or a length in the box's own pixels, which the camera scales
      const h = a.box.bottom - a.box.top, k = a.node.height ? h / a.node.height : 1;
      const len = v => /%$/.test(v) ? h * parseFloat(v) / 100 : (parseFloat(v) || 0) * k;
      const [ct, , cb = ct] = m[1].trim().split(/\s+/).map(len);
      if (e.tbox.top < a.box.top + ct - 1 || e.tbox.bottom > a.box.bottom - cb + 1) { out.push("CLIP (clip-path cuts the glyphs) " + name(e)); break; }
    }
  }
  // a picture shown larger than its pixels looks soft: the box (with the camera's zoom and the output
  // scale: the video is drawn at twice the layout's pixels, once at QUALITY=draft) against the image
  for (const e of vis) {
    if (e.op < 0.5 || !inFrame(e.box)) continue;
    const s = st(e), src = e.tag === "img" ? e.attrs.src : (/url\(\s*['"]?([^"')]+)/.exec((s.get("background-image") || "") + " " + (s.get("background") || "")) || [])[1];
    const px = src && imageSize(src); if (!px) continue;
    const w = e.box.right - e.box.left, h = e.box.bottom - e.box.top;
    const fit = e.tag === "img" ? s.get("object-fit") || "" : (s.get("background-size") || "") + " " + (/url\(/.test(s.get("background") || "") ? s.get("background") : "");
    const k = OUT * (/contain/.test(fit) ? Math.min(w / px[0], h / px[1]) : Math.max(w / px[0], h / px[1]));
    if (k > 1.2) out.push(`SOFT IMAGE (${src} is ${px[0]}x${px[1]}, shown ${k.toFixed(2)}x larger; give it at least ${Math.ceil(px[0] * k)}x${Math.ceil(px[1] * k)}) ` + name(e));
  }
  const bg = e => { const s = st(e); return norm(s.get("background-color") || s.get("background") || ""); };
  // a see-through fill (glass, a tint) hides nothing: only a fill with alpha 0.9 or more counts
  const painted = e => { const v = bg(e); if (!v || v === "none" || v === "transparent") return false;
    const a = [...v.matchAll(/rgba\([^)]*?,([\d.]+)\)/g)].map(m => +m[1]); return !a.length || Math.min(...a) >= 0.9; };
  // a text leaf counts only if no opaque panel that comes later in the page covers the centre of its text
  const covers = vis.filter(c => painted(c) && c.box.right - c.box.left >= 150 && c.box.bottom - c.box.top >= 60 && c.op > 0.5);
  const later = (a, b) => all.indexOf(b) > all.indexOf(a) && !contains(a, b) && !contains(b, a);
  // the camera stays on its world: a shot that shows past the world's edge shows where the desk, its
  // grid or its paper stops, and a strip of bare background beyond it
  // (unless an opaque card that comes later, such as a chapter card, covers the whole frame)
  const fills = c => c.box.left <= 1 && c.box.top <= 1 && c.box.right >= 1919 && c.box.bottom >= 1079;
  for (const w of all) if (w.box && w.op > 0.15 && (w.attrs.class || "").split(/\s+/).includes("world")
    && !vis.some(c => painted(c) && c.op > 0.9 && later(w, c) && fills(c))) {
    const b = w.box, past = [b.left > 1 && "left", b.top > 1 && "top", b.right < 1919 && "right", b.bottom < 1079 && "bottom"].filter(Boolean);
    if (past.length) out.push(`PAST THE WORLD'S EDGE (the frame's ${past.join(", ")} shows past the world, which ends at ${R(b)}; make the world larger or the shot smaller)`);
  }
  const onTop = e => { const q = e.tbox, cx = (q.left + q.right) / 2, cy = (q.top + q.bottom) / 2;
    return !covers.some(c => c !== e && later(e, c) && cx > c.box.left && cx < c.box.right && cy > c.box.top && cy < c.box.bottom); };
  const leaves = vis.filter(e => e.tbox && e.op > 0.5 && onTop(e));
  // drawn blocks: bars and boxes with no text; panels in the page colour are covers, not blocks
  const blocks = vis.filter(e => painted(e) && bg(e) !== PAPER && !textOf(e).trim() && e.op > 0.5 && !e.svgRoot &&
    !covers.some(c => c !== e && later(e, c) && (q => q.left >= c.box.left && q.right <= c.box.right && q.top >= c.box.top && q.bottom <= c.box.bottom)(e.box)));
  for (const e of leaves) if (hit(e.tbox, CAPTIONS)) out.push("IN THE CAPTION ZONE " + name(e) + " " + R(e.tbox));
  // a line that a camera shot or a small size leaves under 24 px on screen (an 18 px font) cannot be read at a
  // glance, and in a player shrunk to half size it is a smudge: a wide shot shows names, a close-up the detail
  for (const e of leaves) {
    const hs = e.runs.filter(([, q]) => q.text.trim()).map(([tf, q]) => { const b = boxOf(tf, q.x, q.y, q.width, q.height); return b.bottom - b.top; });
    if (hs.length && Math.max(...hs) < 24) out.push(`TOO SMALL TO READ (${Math.round(Math.max(...hs))} px) ` + name(e));
  }
  for (let i = 0; i < leaves.length; i++) {
    const a = leaves[i];
    for (let j = i + 1; j < leaves.length; j++) { const b = leaves[j]; if (!contains(a, b) && !contains(b, a) && hit(inner(a.tbox), inner(b.tbox))) out.push("TEXT×TEXT " + name(a) + " | " + name(b)); }
    for (const bl of blocks) {
      if (contains(bl, a) || contains(a, bl)) continue;
      if (hit(a.tbox, bl.box)) out.push("TEXT×BLOCK " + name(a) + " | block " + R(bl.box) + (all.indexOf(bl) > all.indexOf(a) ? " (block on top)" : ""));
    }
  }
  if (unmatched) out.push(`(layout and markup differ in ${unmatched} place(s): elements there were not checked)`);
  console.log(`t=${t}`, out.length ? "\n  " + out.join("\n  ") : "ok");
}
