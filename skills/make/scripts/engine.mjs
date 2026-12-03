// The browser-free engine: reads a scene page, works out the style of every timed element at a time t,
// and hands a still page to Takumi (a Rust renderer for HTML and CSS) to draw. The timing is the same
// as cue.js gives in a browser: data-in / data-out / data-moves / data-count, resolved against all.json,
// with the page's own @keyframes. Takumi only draws; this file does all the motion, so a frame depends on
// the time alone and every render gives the same frames.
import { readFileSync, existsSync } from "node:fs";
import { dirname, join, relative, resolve } from "node:path";
import { createRequire } from "node:module";
import { homedir } from "node:os";
import { fileURLToPath } from "node:url";

// ---- Takumi: $TAKUMI_PATH, then its install folder, then the working directory ----
// The renderer is installed once per machine, by references/commands.md "The renderer", into
// $XDG_CACHE_HOME/explainer-video/takumi (default ~/.cache/...). TAKUMI_PATH points elsewhere.
export const TAKUMI_HOME = join(process.env.XDG_CACHE_HOME || join(homedir(), ".cache"), "explainer-video", "takumi");
export function loadTakumi() {
  const dirs = [process.env.TAKUMI_PATH, TAKUMI_HOME, process.cwd()].filter(Boolean);
  for (const d of dirs) { try { return createRequire(resolve(d, "x.js"))("@takumi-rs/core"); } catch { /* next */ } }
  console.error(`The renderer (Takumi) is not installed. Ask the user first: it downloads about 8 MB from npm. Then:
  mkdir -p "${TAKUMI_HOME}" && cp "${join(dirname(fileURLToPath(import.meta.url)), "renderer")}"/package*.json "${TAKUMI_HOME}/"
  npm ci --ignore-scripts --no-audit --no-fund --prefix "${TAKUMI_HOME}"`);
  process.exit(1);
}

// ---- cues ----
export function cueClock(allPath) {
  const S = JSON.parse(readFileSync(allPath, "utf8")).video;
  const at = expr => {
    const m = /^(\d+)(?:\.(\d+)|(e))?([+-][\d.]+)?$/.exec(String(expr).trim());
    if (!m) throw new Error("bad cue " + expr);
    const sc = S.scenes[+m[1] - 1];
    if (!sc) throw new Error("no scene for cue " + expr);
    const t = m[2] !== undefined ? sc.cues[+m[2]] : m[3] ? sc.start + sc.dur : sc.start;
    if (t === undefined) throw new Error("no sentence for cue " + expr);
    return t + (m[4] ? parseFloat(m[4]) : 0);
  };
  return { at, duration: S.duration };
}

// ---- easing ----
function bezier(x1, y1, x2, y2) {
  const cx = 3 * x1, bx = 3 * (x2 - x1) - cx, ax = 1 - cx - bx, cy = 3 * y1, by = 3 * (y2 - y1) - cy, ay = 1 - cy - by;
  const X = t => ((ax * t + bx) * t + cx) * t, Y = t => ((ay * t + by) * t + cy) * t, dX = t => (3 * ax * t + 2 * bx) * t + cx;
  return x => {
    if (x <= 0) return 0; if (x >= 1) return 1;
    let t = x;
    for (let i = 0; i < 8; i++) { const e = X(t) - x, d = dX(t); if (Math.abs(e) < 1e-6) break; if (Math.abs(d) < 1e-6) break; t -= e / d; }
    if (Math.abs(X(t) - x) > 1e-4) { let lo = 0, hi = 1; for (let i = 0; i < 40; i++) { t = (lo + hi) / 2; X(t) < x ? lo = t : hi = t; } }
    return Y(t);
  };
}
const NAMED = { linear: x => x, ease: bezier(.25, .1, .25, 1), "ease-in": bezier(.42, 0, 1, 1), "ease-out": bezier(0, 0, .58, 1), "ease-in-out": bezier(.42, 0, .58, 1) };
export function easing(s) {
  s = String(s || "ease").trim();
  if (NAMED[s]) return NAMED[s];
  let m = /^cubic-bezier\(([^)]*)\)$/.exec(s);
  if (m) return bezier(...m[1].split(",").map(Number));
  m = /^steps\(\s*(\d+)\s*(?:,\s*([\w-]+))?\s*\)$/.exec(s);
  if (m) {
    const n = +m[1], pos = m[2] || "end";
    if (pos === "start" || pos === "jump-start") return x => x >= 1 ? 1 : Math.min(1, Math.floor(x * n + 1) / n);
    // steps(1, jump-none) is invalid CSS (it would divide by zero): read it as jump-end
    if (pos === "jump-none" && n > 1) return x => x >= 1 ? 1 : Math.floor(x * n) / (n - 1);
    return x => x >= 1 ? 1 : Math.floor(x * n) / n;
  }
  if (s === "step-start") return easing("steps(1,start)");
  if (s === "step-end") return easing("steps(1,end)");
  m = /^linear\((.*)\)$/.exec(s);
  if (m) {
    // linear(0, 0.6 20%, 1.08 45%, 1): points with optional positions; missing ones are spread evenly
    const pts = m[1].split(",").map(p => p.trim().split(/\s+/)).map(([v, ...ps]) => ({ v: +v, p: ps.length ? parseFloat(ps[0]) / 100 : null }));
    pts[0].p ??= 0; pts[pts.length - 1].p ??= 1;
    for (let i = 1; i < pts.length; i++) if (pts[i].p === null) {
      let j = i; while (pts[j].p === null) j++;
      for (let k = i; k < j; k++) pts[k].p = pts[i - 1].p + (pts[j].p - pts[i - 1].p) * (k - i + 1) / (j - i + 1);
    }
    return x => {
      if (x <= pts[0].p) return pts[0].v;
      for (let i = 1; i < pts.length; i++) if (x <= pts[i].p) { const a = pts[i - 1], b = pts[i]; return b.p === a.p ? b.v : a.v + (b.v - a.v) * (x - a.p) / (b.p - a.p); }
      return pts[pts.length - 1].v;
    };
  }
  throw new Error("easing not understood: " + s);
}

// ---- values ----
const NUM = /-?\d*\.?\d+(?:e-?\d+)?/gi;
// "#7c5cff" has digits that are not numbers: write colours as rgba() before mixing
const hex = v => String(v).replace(/#([0-9a-f]{3,8})\b/gi, (m, h) => {
  if (h.length === 3 || h.length === 4) h = [...h].map(c => c + c).join("");
  if (h.length !== 6 && h.length !== 8) return m;
  const n = i => parseInt(h.slice(i, i + 2), 16);
  return `rgba(${n(0)},${n(2)},${n(4)},${h.length === 8 ? +(n(6) / 255).toFixed(3) : 1})`;
});
function mixString(a, b, k) {
  a = hex(a); b = hex(b);
  const ta = a.split(NUM), tb = b.split(NUM);
  if (ta.join("\u0000") !== tb.join("\u0000")) return k < 0.5 ? a : b;
  const na = a.match(NUM) || [], nb = b.match(NUM) || [];
  let out = ta[0];
  for (let i = 0; i < na.length; i++) out += String(+(+na[i] + (nb[i] - na[i]) * k).toFixed(4)) + ta[i + 1];
  return out;
}
// a missing function in a list mixes from its identity value, as CSS does
const IDENTITY = { translate: "0px,0px", translatex: "0px", translatey: "0px", scale: "1", scalex: "1", scaley: "1", rotate: "0deg", skewx: "0deg", skewy: "0deg",
  blur: "0px", brightness: "1", contrast: "1", saturate: "1", grayscale: "0", sepia: "0", invert: "0", "hue-rotate": "0deg" };
function fnList(s) { return [...String(s).matchAll(/([a-zA-Z-]+)\(([^()]*(?:\([^()]*\)[^()]*)*)\)/g)].map(m => [m[1], m[2]]); }
function mixFns(a, b, k) {
  const A = a === "none" ? null : fnList(a), B = b === "none" ? null : fnList(b);
  const ident = L => L.map(([f, args]) => [f, IDENTITY[f.toLowerCase()] ?? args]);
  let fa = A || ident(B || []), fb = B || ident(A || []);
  // blur(4px) to blur(0px) brightness(1.4): pad the shorter list with identities when it is a prefix
  if (fa.length !== fb.length && fa.every(([f], i) => !fb[i] || fb[i][0] === f) && fb.every(([f], i) => !fa[i] || fa[i][0] === f)) {
    const long = fa.length > fb.length ? fa : fb;
    const pad = L => L.concat(ident(long.slice(L.length)));
    fa = pad(fa); fb = pad(fb);
  }
  if (fa.length !== fb.length || fa.some(([f], i) => f !== fb[i][0])) return k < 0.5 ? a : b;
  return fa.map(([f, args], i) => `${f}(${mixString(args, fb[i][1], k)})`).join(" ") || "none";
}
function mix(prop, a, b, k) {
  if (prop === "transform" || prop === "filter" || prop === "backdrop-filter") {
    const v = mixFns(a, b, k);
    // a spring overshoots: a blur or a scale factor below zero is not a value
    return prop === "transform" ? v : v.replace(/\b(blur|brightness|contrast|saturate|grayscale|sepia|invert|opacity)\(-[\d.]+/g, "$1(0");
  }
  const v = mixString(a, b, k);
  return prop === "opacity" ? String(Math.min(1, Math.max(0, +v))) : v;
}
// the value a property has when no animation sets it
const BASE = { opacity: "1", transform: "none", "stroke-dashoffset": "0", "clip-path": "inset(0% 0% 0% 0%)", "offset-distance": "0%", filter: "blur(0px)" };

// ---- CSS ----
export function parseKeyframes(css) {
  const K = {};
  for (const m of css.matchAll(/@keyframes\s+([\w-]+)\s*\{((?:[^{}]*\{[^{}]*\})*)\s*\}/g)) {
    const frames = [];
    for (const f of m[2].matchAll(/([^{}]+)\{([^{}]*)\}/g)) {
      const decl = {};
      for (const d of f[2].split(";")) { const i = d.indexOf(":"); if (i > 0) decl[d.slice(0, i).trim().toLowerCase()] = d.slice(i + 1).trim(); }
      for (const o of f[1].split(",").map(x => x.trim()))
        frames.push({ o: o === "from" ? 0 : o === "to" ? 1 : parseFloat(o) / 100, decl });
    }
    frames.sort((a, b) => a.o - b.o);
    K[m[1]] = frames;
  }
  return K;
}
function keyframeValue(frames, prop, p, base) {
  // the frames that name this property, with the element's own value at 0 and 1 where no frame names it
  const pts = frames.filter(f => prop in f.decl).map(f => ({ o: f.o, v: f.decl[prop] }));
  if (!pts.length) return undefined;
  if (pts[0].o > 0) pts.unshift({ o: 0, v: base });
  if (pts[pts.length - 1].o < 1) pts.push({ o: 1, v: base });
  // an easing such as a spring goes past 0 or 1: carry on along the first or the last segment
  if (p < 0 && pts[1].o > pts[0].o) return mix(prop, pts[0].v, pts[1].v, (p - pts[0].o) / (pts[1].o - pts[0].o));
  if (p <= pts[0].o) return pts[0].v;
  for (let i = 1; i < pts.length; i++) if (p <= pts[i].o) {
    const a = pts[i - 1], b = pts[i];
    return b.o === a.o ? b.v : mix(prop, a.v, b.v, (p - a.o) / (b.o - a.o));
  }
  const a = pts[pts.length - 2], b = pts[pts.length - 1];
  return b.o > a.o ? mix(prop, a.v, b.v, (p - a.o) / (b.o - a.o)) : b.v;
}

// ---- a small cascade: style rules, matched by tag, class, id, descendant and child selectors ----
export function cssRules(css) {
  const flat = css.replace(/\/\*[\s\S]*?\*\//g, "").replace(/@keyframes\s+[\w-]+\s*\{(?:[^{}]*\{[^{}]*\})*\s*\}/g, "").replace(/@font-face\s*\{[^}]*\}/g, "");
  const rules = []; let order = 0;
  for (const m of flat.matchAll(/([^{}@]+)\{([^{}]*)\}/g)) {
    const decl = parseStyle(m[2]);
    for (const sel of m[1].split(",").map(x => x.trim()).filter(Boolean)) {
      const parts = sel.replace(/\s*>\s*/g, " > ").split(/\s+/);
      if (parts.some(q => !/^(?:\*|[a-zA-Z][\w-]*)?(?:[.#][\w-]+)*$/.test(q) && q !== ">")) continue; // pseudo-classes, attributes: not handled
      const spec = parts.reduce((a, q) => q === ">" ? a : a + (q.match(/#/g) || []).length * 100 + (q.match(/\./g) || []).length * 10 + (/^[a-zA-Z]/.test(q) ? 1 : 0), 0);
      rules.push({ parts, decl, spec, order: order++ });
    }
  }
  return rules;
}
function compound(q, el) {
  if (!el || !el.tag || el.tag === "#root") return false;
  const tag = /^[a-zA-Z][\w-]*/.exec(q); if (tag && tag[0].toLowerCase() !== el.tag) return false;
  const cls = new Set((el.attrs.class || "").split(/\s+/));
  for (const c of q.matchAll(/\.([\w-]+)/g)) if (!cls.has(c[1])) return false;
  for (const c of q.matchAll(/#([\w-]+)/g)) if (el.attrs.id !== c[1]) return false;
  return true;
}
export function matches(parts, el) {
  let i = parts.length - 1;
  if (!compound(parts[i], el)) return false;
  let cur = el.parent;
  for (i--; i >= 0; i--) {
    if (parts[i] === ">") { i--; if (!compound(parts[i], cur)) return false; cur = cur.parent; continue; }
    while (cur && !compound(parts[i], cur)) cur = cur.parent;
    if (!cur) return false;
    cur = cur.parent;
  }
  return true;
}
export function cascade(rules, el) {
  const out = new Map();
  for (const r of rules.filter(r => matches(r.parts, el)).sort((a, b) => a.spec - b.spec || a.order - b.order)) for (const [k, v] of r.decl) out.set(k, v);
  return out;
}

// ---- markup ----
const VOID = new Set(["br", "img", "hr", "input", "meta", "link", "source", "wbr", "col", "area", "base", "embed", "param", "track"]);
export function parseBody(src) {
  const toks = src.match(/<!--[\s\S]*?-->|<\/?[a-zA-Z][^>]*>|[^<]+/g) || [];
  const root = { tag: "#root", children: [], i: -1, attrs: {} }, stack = [root], els = [];
  toks.forEach((tok, i) => {
    if (tok.startsWith("<!--")) return;
    const top = stack[stack.length - 1];
    if (tok.startsWith("</")) { const t = tok.slice(2, -1).trim().toLowerCase(); while (stack.length > 1) { const e = stack.pop(); e.end = i; if (e.tag === t) break; } return; }
    if (tok.startsWith("<")) {
      const tag = /^<([a-zA-Z][\w-]*)/.exec(tok)[1].toLowerCase();
      const el = { tag, i, end: i, raw: tok, attrs: attrs(tok), children: [], parent: top };
      el.svgRoot = tag === "svg" ? el : top.svgRoot;
      top.children.push(el); els.push(el);
      if (!VOID.has(tag) && !tok.endsWith("/>")) stack.push(el);
      return;
    }
    top.children.push({ text: tok, i });
  });
  return { toks, root, els };
}
function attrs(tag) {
  const A = {};
  for (const m of tag.matchAll(/([\w:-]+)\s*=\s*(?:"([^"]*)"|'([^']*)')/g)) A[m[1].toLowerCase()] = (m[2] ?? m[3]).replace(/&quot;/g, '"').replace(/&#39;/g, "'").replace(/&amp;/g, "&");
  return A;
}
export function parseStyle(s) {
  const M = new Map();
  for (const d of (s || "").split(/;(?![^(]*\))/)) { const i = d.indexOf(":"); if (i > 0) M.set(d.slice(0, i).trim().toLowerCase(), d.slice(i + 1).trim()); }
  return M;
}
const styleText = M => [...M].map(([k, v]) => `${k}:${v}`).join(";");
function setAttr(tok, name, value) {
  const re = new RegExp(`\\s${name}\\s*=\\s*(?:"[^"]*"|'[^']*')`);
  const a = value === null ? "" : ` ${name}="${value.replace(/"/g, "&quot;")}"`;
  if (re.test(tok)) return tok.replace(re, a);
  return value === null ? tok : tok.replace(/\s*(\/?)>$/, `${a}$1>`);
}

// ---- geometry of SVG paths: length, and the point at a share of the length ----
export function pathSampler(d) {
  const tk = d.match(/[a-zA-Z]|-?\d*\.?\d+(?:e-?\d+)?/gi) || [];
  let i = 0, cmd = "", x = 0, y = 0, sx = 0, sy = 0;
  const n = () => +tk[i++];
  const pts = [[0, 0]]; let started = false;
  const pushCurve = f => { for (let k = 1; k <= 48; k++) pts.push(f(k / 48)); };
  while (i < tk.length) {
    if (/[a-zA-Z]/.test(tk[i])) cmd = tk[i++];
    const rel = cmd === cmd.toLowerCase(), C = cmd.toUpperCase(), ox = rel ? x : 0, oy = rel ? y : 0;
    if (C === "M") { x = ox + n(); y = oy + n(); sx = x; sy = y; if (!started) { pts[0] = [x, y]; started = true; } else pts.push(null, [x, y]); cmd = rel ? "l" : "L"; }
    else if (C === "L") { x = ox + n(); y = oy + n(); pts.push([x, y]); }
    else if (C === "H") { x = ox + n(); pts.push([x, y]); }
    else if (C === "V") { y = oy + n(); pts.push([x, y]); }
    else if (C === "C") { const [x0, y0] = [x, y], x1 = ox + n(), y1 = oy + n(), x2 = ox + n(), y2 = oy + n(); x = ox + n(); y = oy + n(); const X = x, Y = y;
      pushCurve(t => { const u = 1 - t; return [u * u * u * x0 + 3 * u * u * t * x1 + 3 * u * t * t * x2 + t * t * t * X, u * u * u * y0 + 3 * u * u * t * y1 + 3 * u * t * t * y2 + t * t * t * Y]; }); }
    else if (C === "Q") { const [x0, y0] = [x, y], x1 = ox + n(), y1 = oy + n(); x = ox + n(); y = oy + n(); const X = x, Y = y;
      pushCurve(t => { const u = 1 - t; return [u * u * x0 + 2 * u * t * x1 + t * t * X, u * u * y0 + 2 * u * t * y1 + t * t * Y]; }); }
    else if (C === "Z") { x = sx; y = sy; pts.push([x, y]); }
    else throw new Error("path command not supported: " + cmd);
  }
  const cum = [0];
  for (let k = 1; k < pts.length; k++) {
    const a = pts[k - 1], b = pts[k];
    cum.push(cum[k - 1] + (a && b ? Math.hypot(b[0] - a[0], b[1] - a[1]) : 0));
  }
  const L = cum[cum.length - 1];
  return {
    length: L,
    at(share) {
      const s = Math.max(0, Math.min(1, share)) * L;
      for (let k = 1; k < pts.length; k++) if (s <= cum[k] && pts[k] && pts[k - 1]) {
        const seg = cum[k] - cum[k - 1], u = seg ? (s - cum[k - 1]) / seg : 0;
        return [pts[k - 1][0] + (pts[k][0] - pts[k - 1][0]) * u, pts[k - 1][1] + (pts[k][1] - pts[k - 1][1]) * u];
      }
      return pts[pts.length - 1];
    },
  };
}
function shapeLength(el) {
  const a = el.attrs, f = k => +(a[k] || 0);
  if (el.tag === "rect") return 2 * (f("width") + f("height"));
  if (el.tag === "circle") return 2 * Math.PI * f("r");
  if (el.tag === "line") return Math.hypot(f("x2") - f("x1"), f("y2") - f("y1"));
  if (el.tag === "polyline" || el.tag === "polygon") {
    const p = (a.points || "").trim().split(/[\s,]+/).map(Number); let L = 0;
    for (let i = 2; i < p.length; i += 2) L += Math.hypot(p[i] - p[i - 2], p[i + 1] - p[i - 1]);
    return L;
  }
  if (el.tag === "path") return pathSampler(a.d || "").length;
  return 0;
}

// ---- the page ----
const EASE = "cubic-bezier(.2,.7,.2,1)", MOVE = "cubic-bezier(.65,0,.35,1)";
export function loadPage(pagePath, allPath) {
  const dir = dirname(resolve(pagePath));
  const html = readFileSync(pagePath, "utf8");
  const { at, duration } = cueClock(allPath);
  // Every file the page names must be a relative path inside the scene folder: no scheme (http:, file:),
  // no "//host", no absolute path, no "../" out of the folder. Anything else stops the render.
  const local = ref => {
    const r = String(ref).trim();
    if (/^data:/i.test(r)) return null;
    if (/^[a-z][\w+.-]*:/i.test(r) || r.startsWith("/") || r.startsWith("\\") || relative(dir, resolve(dir, r)).startsWith(".."))
      throw new Error(`the page names a file outside its folder or on the network (${r.slice(0, 80)}); scene pages use files in their own folder only`);
    return join(dir, r);
  };
  const cssFiles = [...html.matchAll(/<link\b[^>]*\bhref=["']([^"']+)["'][^>]*>/gi)].map(m => m[1]);
  let css = cssFiles.map(f => { const p = local(f); return existsSync(p) ? readFileSync(p, "utf8") : ""; });
  css = css.concat([...html.matchAll(/<style\b[^>]*>([\s\S]*?)<\/style>/gi)].map(m => m[1]));
  if (css.some(c => /@import/i.test(c))) throw new Error("the page uses @import; link each stylesheet in the page instead");
  for (const m of html.matchAll(/\b(?:src|href)=["']([^"']+)["']/gi)) local(m[1]);
  for (const c of css.concat(html)) for (const m of c.matchAll(/url\(\s*['"]?([^)'"]+)/gi)) local(m[1]);
  const K = parseKeyframes(css.join("\n"));
  const fonts = [];
  for (const c of css) for (const f of c.matchAll(/@font-face\s*\{([^}]*)\}/g)) {
    const fam = /font-family\s*:\s*["']?([^;"']+)/.exec(f[1]), src = /url\(\s*['"]?([^)'"]+)/.exec(f[1]);
    // the renderer has no system fonts: a face must name its family and a font file in the scene folder
    if (!fam || !src) throw new Error(`an @font-face needs a font-family and a url() to a font file in the scene folder: @font-face {${f[1].trim().slice(0, 120)}}`);
    const name = fam[1].trim(), url = src[1];
    fonts.push({ name, data: readFileSync(local(url)), weight: +((/font-weight\s*:\s*(\d+)/.exec(f[1]) || [0, 400])[1]), style: (/font-style\s*:\s*(\w+)/.exec(f[1]) || [0, "normal"])[1] });
  }
  css = css.map(c => c.replace(/@font-face\s*\{[^}]*\}/g, ""));
  const body = /<section>([\s\S]*)<\/section>/.exec(html);
  if (!body) throw new Error("no <section> in " + pagePath);
  const src = `<section>${body[1]}</section>`;
  const images = [];
  for (const m of (src + css.join("")).matchAll(/(?:src=["']|url\(\s*['"]?)([^"')]+?\.(?:png|jpe?g|svg|webp|gif))/gi))
    if (!images.find(i => i.src === m[1]) && !/^data:/.test(m[1])) {
      const p = local(m[1]);
      if (!existsSync(p)) throw new Error("image not found: " + m[1]);
      images.push({ src: m[1], data: readFileSync(p) });
    }
  const doc = parseBody(src);

  // Takumi applies a rule inside an <svg> only when the selector starts inside it, so rules such as
  // ".node rect" are written into the shapes' own style here (the shape's inline style still wins).
  const rules = cssRules(css.join("\n"));
  for (const el of doc.els) if (el.svgRoot && el !== el.svgRoot) {
    const c = cascade(rules, el);
    if (!c.size) continue;
    for (const [k, v] of parseStyle(el.attrs.style)) c.set(k, v);
    el.attrs.style = styleText(c);
    doc.toks[el.i] = setAttr(doc.toks[el.i], "style", el.attrs.style);
  }

  // every timed element: its animations, as cue.js would set them
  const timed = [], spans = [], moves = [];
  for (const el of doc.els) {
    const A = el.attrs;
    const style = parseStyle(A.style);
    const anims = [];
    if (A["data-in"] !== undefined) {
      const ease = A["data-ease"] || (A["data-lin"] ? "linear" : EASE);
      anims.push({ name: A["data-a"] || "fade", d: +(A["data-d"] || 0.7), ease: easing(ease), delay: at(A["data-in"]), fill: "both" });
      if (A["data-moves"]) for (const m of JSON.parse(A["data-moves"])) anims.push({ name: m[1], d: m[2] ?? 1, ease: easing(m[3] || MOVE), delay: at(m[0]), fill: "forwards" });
      if (A["data-out"]) anims.push({ name: "out", d: 0.5, ease: easing("ease"), delay: at(A["data-out"]) - 0.5, fill: "forwards" });
      for (const a of anims) { if (!K[a.name]) throw new Error(`no @keyframes ${a.name} (element ${el.raw.slice(0, 80)})`); spans.push([a.delay, a.delay + a.d]); if (K[a.name].some(f => "transform" in f.decl || "offset-distance" in f.decl)) moves.push([a.delay, a.delay + a.d]); }
    }
    let count = null;
    if (A["data-count"]) {
      const p = A["data-count"].split(",");
      count = { a: +p[0], b: +p[1], t0: at(p[2]), d: +p[3] || 1, dec: +p[4] || 0, suf: p.slice(5).join(",") };
      spans.push([count.t0, count.t0 + count.d]);
    }
    const len = A.pathlength === "1" ? shapeLength(el) : null;
    const path = /offset-path\s*:\s*path\(\s*['"]([^'"]+)['"]\s*\)/.exec(A.style || "");
    if (anims.length || count || len !== null || path) timed.push({ el, style, anims, count, len, path: path ? pathSampler(path[1]) : null });
  }

  // the style of one element at time t (seconds): later animations win, as in CSS
  function styleAt(x, t) {
    const out = new Map(x.style), done = new Set();
    for (let k = x.anims.length - 1; k >= 0; k--) {
      const a = x.anims[k], local = (t - a.delay) / a.d;
      let p;
      if (local < 0) { if (a.fill !== "both" && a.fill !== "backwards") continue; p = 0; }
      else if (local >= 1) { if (a.fill !== "both" && a.fill !== "forwards") continue; p = 1; }
      else p = local;
      const e = a.ease(p);
      const props = new Set(K[a.name].flatMap(f => Object.keys(f.decl)));
      for (const prop of props) {
        if (done.has(prop)) continue;
        done.add(prop);
        const base = x.style.get(prop) ?? BASE[prop];
        if (base === undefined && prop === "width") { // "type": no layout here, so reveal with a clip instead
          // "from{width:0}" has no unit and "100%" has one: mixString would jump between them at the
          // half, so read every width as a percentage first
          const pct = K[a.name].map(f => "width" in f.decl ? { ...f, decl: { ...f.decl, width: `${parseFloat(f.decl.width)}%` } } : f);
          const v = keyframeValue(pct, prop, e, "100%"); const w = parseFloat(v);
          // the clip cuts across only: a line box is often shorter than its glyphs (line-height 1 leaves
          // the descenders of g, p and y below it), so the clip reaches a full box above and below, and
          // once the line is typed there is no clip at all
          if (w < 100 || isNaN(w)) out.set("clip-path", `inset(-100% ${100 - (isNaN(w) ? 0 : w)}% -100% 0)`);
          continue;
        }
        const v = keyframeValue(K[a.name], prop, e, base ?? "0");
        if (v !== undefined) out.set(prop, v);
      }
    }
    if (x.len !== null) {
      out.set("stroke-dasharray", `${x.len.toFixed(2)}`);
      const off = parseFloat(out.get("stroke-dashoffset") ?? "0");
      out.set("stroke-dashoffset", `${(off * x.len).toFixed(2)}`);
    }
    if (x.path) {
      const share = parseFloat(out.get("offset-distance") ?? "0") / 100, [px, py] = x.path.at(share);
      out.delete("offset-path"); out.delete("offset-distance");
      // offset-rotate: auto turns the element along the path (a comet's tail points back along its wire)
      x.rot ??= /auto/.test(out.get("offset-rotate") || cascade(rules, x.el).get("offset-rotate") || "");
      out.delete("offset-rotate");
      let turn = "";
      if (x.rot) { const [ax, ay] = x.path.at(Math.max(0, share - 0.004)), [bx, by] = x.path.at(Math.min(1, share + 0.004)); turn = ` rotate(${(Math.atan2(by - ay, bx - ax) * 180 / Math.PI).toFixed(2)}deg)`; }
      const tr = out.get("transform"); out.set("transform", `translate(${px.toFixed(2)}px,${py.toFixed(2)}px)` + turn + (tr && tr !== "none" ? " " + tr : ""));
    }
    return out;
  }

  function opacityAt(el, t) { // the element's own opacity from its animations (1 when none)
    const x = timed.find(q => q.el === el);
    if (!x || !x.anims.length) { const s = parseStyle(el.attrs.style).get("opacity"); return s === undefined ? 1 : +s; }
    const v = styleAt(x, t).get("opacity"); return v === undefined ? 1 : +v;
  }

  // the page at time t, as markup with every timed style written inline
  function frame(t) {
    const toks = doc.toks.slice();
    for (const x of timed) {
      let tok = setAttr(toks[x.el.i], "style", styleText(styleAt(x, t)));
      if (x.len !== null) tok = setAttr(tok, "pathLength", null);
      toks[x.el.i] = tok;
      if (x.count) {
        const c = x.count, k = Math.min(1, Math.max(0, (t - c.t0) / c.d)), e = 1 - Math.pow(1 - k, 3);
        const txt = (c.a + (c.b - c.a) * e).toFixed(c.dec) + c.suf;
        const kids = x.el.children; const first = kids.find(c2 => c2.text !== undefined);
        if (first) { toks[first.i] = txt.replace(/&/g, "&amp;").replace(/</g, "&lt;"); for (const c2 of kids) if (c2 !== first && c2.text !== undefined) toks[c2.i] = ""; }
        else toks[x.el.i] = toks[x.el.i] + txt;
      }
    }
    return toks.join("");
  }
  const busy = t => spans.some(([a, b]) => t >= a - 0.04 && t <= b + 0.07);
  // something changes place at t: the renderer blurs the frame along the motion, as a film camera does
  const moving = t => moves.some(([a, b]) => t > a && t < b);
  // how far, in pixels on screen, the fastest moving thing travels between t0 and t1 (translate,
  // scale of a large element, place on an offset-path); the renderer takes more pictures for more pixels
  const nums = v => (String(v || "").match(/-?\d*\.?\d+/g) || []).map(Number);
  const place = (x, t) => {
    const st = styleAt(x, t), tf = String(st.get("transform") || "");
    const tr = /translate\(([^)]*)\)/.exec(tf), sc = /scale\(([^)]*)\)/.exec(tf), ty = /translateY\(([^)]*)\)/.exec(tf), tx = /translateX\(([^)]*)\)/.exec(tf);
    const [a = 0, b = 0] = tr ? nums(tr[1]) : [];
    return { x: a + (tx ? nums(tx[1])[0] : 0), y: b + (ty ? nums(ty[1])[0] : 0), s: sc ? nums(sc[1])[0] : 1, o: x.path ? x.path.at(Math.min(1, Math.max(0, parseFloat(st.get("offset-distance") || 0) / 100))) : null };
  };
  // a move inside the camera's world is that many times larger on screen as the world is scaled
  const world = timed.find(x => (x.el.attrs.class || "").split(/\s+/).includes("world"));
  const inWorld = x => { for (let e = x.el.parent; e; e = e.parent) if (world && e === world.el) return true; return false; };
  function travel(t0, t1) {
    let m = 0;
    const zoom = world ? Math.max(place(world, t0).s, place(world, t1).s) : 1;
    for (const x of timed) {
      if (!x.anims.some(a => t1 > a.delay && t0 < a.delay + a.d)) continue;
      const A = place(x, t0), B = place(x, t1), k = inWorld(x) ? zoom : 1;
      m = Math.max(m, k * Math.hypot(B.x - A.x, B.y - A.y) + Math.abs(B.s - A.s) * 1920);
      if (A.o && B.o) m = Math.max(m, k * Math.hypot(B.o[0] - A.o[0], B.o[1] - A.o[1]));
    }
    return m;
  }
  return { dir, css, rules, fonts, images, doc, frame, busy, moving, travel, duration, timed, styleAt, opacityAt, at };
}

export async function makeRenderer(page) {
  const { Renderer } = loadTakumi();
  const r = new Renderer();
  for (const f of page.fonts) await r.registerFont({ name: f.name, data: f.data, weight: f.weight, style: f.style });
  return r;
}
// The page is laid out at 1920x1080 CSS pixels whatever the output size: `scale` draws each CSS pixel
// with scale x scale device pixels (2 gives 3840x2160), so the layout, the checks and the cues do not change.
export const renderOptions = (page, t, format, scale = 1) => ({ width: 1920 * scale, height: 1080 * scale, devicePixelRatio: scale, format, timeMs: Math.round(t * 1000), css: page.css, images: page.images });
