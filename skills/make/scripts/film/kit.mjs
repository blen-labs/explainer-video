// What a film's drawing code gets to work with: time, physics, depth, type and texture. Nothing here has
// a colour, a font or a finished object in it. A default look would turn every film into the same film,
// so each function asks for what it needs, and the film decides.
export function makeKit({ C, film, fonts }) {
  const { W, H, fps, duration } = film;
  const k = { W, H, fps, duration, words: film.words, phrases: film.phrases, list: film.list, bpm: film.bpm };
  k.at = film.at;                                  // k.at("word:falls+0.1") -> seconds
  k.cue = id => { if (!(id in film.cues)) throw new Error(`no cue "${id}" in score.json`); return film.cues[id]; };
  k.beat = film.beat;

  // ---- numbers ----
  const clamp = k.clamp = (x, a = 0, b = 1) => x < a ? a : x > b ? b : x;
  const lerp = k.lerp = (a, b, u) => a + (b - a) * u;
  k.map = (x, a, b, c = 0, d = 1) => lerp(c, d, clamp((x - a) / (b - a)));
  k.ease = {
    in: (u, p = 3) => clamp(u) ** p, out: (u, p = 3) => 1 - (1 - clamp(u)) ** p,
    inOut: (u, p = 3) => (u = clamp(u)) < 0.5 ? (2 * u) ** p / 2 : 1 - (2 - 2 * u) ** p / 2,
    smooth: u => (u = clamp(u)) * u * (3 - 2 * u),
    // goes back before it goes, and past before it settles: anticipation and overshoot in one curve
    swing: (u, back = 0.12, over = 0.08) => { u = clamp(u); const s = u * u * (3 - 2 * u); return s - back * Math.sin(Math.PI * clamp(u / 0.35)) * (1 - u) + over * Math.sin(Math.PI * clamp((u - 0.6) / 0.4)); },
  };
  // 0 to 1 between two times, eased
  k.span = (t, a, b, e = k.ease.smooth) => e(clamp((t - a) / (b - a)));
  // A real spring let go at dt = 0. hz: swings a second. damp: under 1 it overshoots, 1 it does not.
  k.spring = (dt, { hz = 2.5, damp = 0.45, v0 = 0 } = {}) => {
    if (dt <= 0) return 0;
    const w = 2 * Math.PI * hz;
    if (damp >= 1) return 1 - Math.exp(-w * dt) * (1 + (w - v0) * dt);
    const wd = w * Math.sqrt(1 - damp * damp);
    return 1 - Math.exp(-damp * w * dt) * (Math.cos(wd * dt) + (damp * w - v0) / wd * Math.sin(wd * dt));
  };
  k.hit = (dt, fall = 0.15) => dt < 0 ? 0 : Math.exp(-dt / fall);                                // 1 at the hit, then dies away
  k.ring = (dt, hz = 6, fall = 0.2) => dt < 0 ? 0 : Math.exp(-dt / fall) * Math.sin(2 * Math.PI * hz * dt);   // a struck thing trembles
  // A thing falls from height h (px) and bounces: {y: height above the floor, squash, hits: [times]}
  k.drop = (dt, { h, g = 9000, bounce = 0.35, most = 4 }) => {
    let v = 0, t0 = Math.sqrt(2 * h / g); const hits = [t0];
    for (let i = 1, vv = g * t0 * bounce; i < most; i++, vv *= bounce) hits.push(hits.at(-1) + 2 * vv / g);
    if (dt < 0) return { y: h, squash: 0, hits };
    if (dt < t0) return { y: h - g * dt * dt / 2, squash: 0, hits };
    v = g * t0; let y = 0, squash = 0;
    for (let i = 0; i < most; i++) {
      v *= bounce; const a = hits[i], b = hits[i + 1];
      if (dt >= a) squash = k.hit(dt - a, 0.06) * (v / (g * t0 * bounce));
      if (b !== undefined && dt >= a && dt < b) y = v * (dt - a) - g * (dt - a) ** 2 / 2;
    }
    return { y: Math.max(0, y), squash, hits };
  };
  // keys(t, [[time, value, ease of the way here], ...]): values may be numbers or arrays of numbers
  k.keys = (t, list) => {
    if (t <= list[0][0]) return list[0][1];
    for (let i = 1; i < list.length; i++) if (t < list[i][0]) {
      const [a, x] = list[i - 1], [b, y, e = k.ease.inOut] = list[i], u = e((t - a) / (b - a));
      return Array.isArray(x) ? x.map((v, j) => lerp(v, y[j], u)) : lerp(x, y, u);
    }
    return list.at(-1)[1];
  };

  // ---- chance: always the same for the same numbers, so every render gives the same film ----
  const rand = k.rand = (...n) => { let h = 2166136261; for (const x of n) { h ^= Math.floor(x * 4096) | 0; h = Math.imul(h, 16777619); h ^= h >>> 13; h = Math.imul(h, 1540483477); h ^= h >>> 15; } return (h >>> 0) / 4294967296; };
  const fade = u => u * u * u * (u * (u * 6 - 15) + 10);
  k.noise = (x, y = 0, z = 0) => {                 // smooth, -1 to 1
    const X = Math.floor(x), Y = Math.floor(y), Z = Math.floor(z), u = fade(x - X), v = fade(y - Y), w = fade(z - Z);
    const c = (a, b, d) => rand(X + a, Y + b, Z + d + 0.5);
    const f = d => lerp(lerp(c(0, 0, d), c(1, 0, d), u), lerp(c(0, 1, d), c(1, 1, d), u), v);
    return 2 * lerp(f(0), f(1), w) - 1;
  };
  k.fbm = (x, y = 0, z = 0, oct = 4) => { let s = 0, a = 0.5; for (let i = 0; i < oct; i++) { s += a * k.noise(x, y, z + i * 17); x *= 2.03; y *= 2.03; a /= 2; } return s; };

  // ---- textures: drawn once, then used as a picture ----
  const cache = new Map();
  k.canvas = (w, h) => C.createCanvas(Math.ceil(w), Math.ceil(h));
  k.once = (key, w, h, paint) => {
    if (!cache.has(key)) { const c = k.canvas(w, h); paint(c.getContext("2d"), w, h); cache.set(key, c); }
    return cache.get(key);
  };
  // a texture from numbers: f(x, y) -> [r, g, b, a] in 0..255
  k.pixels = (key, w, h, f) => k.once(key, w, h, g => {
    const im = g.createImageData(w, h), d = im.data;
    for (let y = 0, i = 0; y < h; y++) for (let x = 0; x < w; x++, i += 4) { const c = f(x, y); d[i] = c[0]; d[i + 1] = c[1]; d[i + 2] = c[2]; d[i + 3] = c[3] ?? 255; }
    g.putImageData(im, 0, 0);
  });
  // a layer of its own, so one shadow, blur, blend or fade covers the whole group. Redrawn on every call.
  const spare = new Map();
  k.layer = (g, { blur = 0, alpha = 1, blend = "source-over", shadow = null, mask = null, w = W, h = H } = {}, paint) => {
    const depth = k.layer.depth = (k.layer.depth || 0) + 1, id = `${depth}:${w}x${h}`;
    if (!spare.has(id)) spare.set(id, [k.canvas(w, h), mask && k.canvas(w, h)]);
    const pair = spare.get(id), c = pair[0], x = c.getContext("2d");
    x.reset(); x.save(); if (w === W && h === H) x.setTransform(g.getTransform()); paint(x); x.restore();
    if (mask) {
      const m = pair[1] ||= k.canvas(w, h), y = m.getContext("2d");
      y.reset(); y.save(); if (w === W && h === H) y.setTransform(g.getTransform()); mask(y); y.restore();
      x.save(); x.setTransform(1, 0, 0, 1, 0, 0); x.globalCompositeOperation = "destination-in"; x.drawImage(m, 0, 0); x.restore();
    }
    k.layer.depth--;
    g.save(); if (w === W && h === H) g.setTransform(1, 0, 0, 1, 0, 0);
    g.globalAlpha *= alpha; g.globalCompositeOperation = blend;
    if (blur > 0.05) g.filter = `blur(${blur}px)`;
    if (shadow) { g.shadowColor = shadow.color; g.shadowBlur = shadow.blur; g.shadowOffsetX = shadow.x || 0; g.shadowOffsetY = shadow.y || 0; }
    g.drawImage(c, 0, 0); g.restore();
  };

  // ---- lines and shapes, as lists of points ----
  k.trace = (pts, close = false) => { const p = new C.Path2D(); pts.forEach(([x, y], i) => i ? p.lineTo(x, y) : p.moveTo(x, y)); if (close) p.closePath(); return p; };
  k.curve = (pts, close = false) => {              // a smooth line through every point
    const p = new C.Path2D(), n = pts.length, q = i => close ? pts[(i + n) % n] : pts[clamp(i, 0, n - 1)];
    p.moveTo(...pts[0]);
    for (let i = 0; i < (close ? n : n - 1); i++) { const [a, b, c, d] = [q(i - 1), q(i), q(i + 1), q(i + 2)]; p.bezierCurveTo(b[0] + (c[0] - a[0]) / 6, b[1] + (c[1] - a[1]) / 6, c[0] - (d[0] - b[0]) / 6, c[1] - (d[1] - b[1]) / 6, c[0], c[1]); }
    if (close) p.closePath(); return p;
  };
  k.length = pts => { let s = 0; for (let i = 1; i < pts.length; i++) s += Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]); return s; };
  k.resample = (pts, n) => {                       // n points at equal steps along the line
    const at = [0]; for (let i = 1; i < pts.length; i++) at.push(at[i - 1] + Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]));
    const L = at.at(-1), out = []; let j = 0;
    for (let i = 0; i < n; i++) { const s = L * i / (n - 1); while (j < pts.length - 2 && at[j + 1] < s) j++; const u = at[j + 1] > at[j] ? (s - at[j]) / (at[j + 1] - at[j]) : 0; out.push([lerp(pts[j][0], pts[j + 1][0], u), lerp(pts[j][1], pts[j + 1][1], u)]); }
    return out;
  };
  k.part = (pts, a, b, n = pts.length) => { const r = k.resample(pts, Math.max(n, 2)), m = r.length - 1, out = []; const get = s => { const i = Math.min(m - 1, Math.floor(s * m)), u = s * m - i; return [lerp(r[i][0], r[i + 1][0], u), lerp(r[i][1], r[i + 1][1], u)]; }; a = clamp(a); b = clamp(b); if (b <= a) return [get(a)]; out.push(get(a)); for (let i = Math.ceil(a * m + 1e-6); i < b * m; i++) out.push(r[i]); out.push(get(b)); return out; };
  k.morph = (a, b, u, n = 160) => { const p = k.resample(a, n), q = k.resample(b, n); return p.map((v, i) => [lerp(v[0], q[i][0], u), lerp(v[1], q[i][1], u)]); };
  k.circle = (x, y, r, n = 72, from = 0) => Array.from({ length: n + 1 }, (_, i) => { const a = from + i / n * 2 * Math.PI; return [x + r * Math.cos(a), y + r * Math.sin(a)]; });

  // ---- depth: a camera in a room. x to the right, y up, z towards the viewer. ----
  const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]], dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
  const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]], unit = a => { const l = Math.hypot(...a) || 1; return a.map(v => v / l); };
  k.v3 = { sub, dot, cross, unit, add: (a, b) => a.map((v, i) => v + b[i]), mul: (a, s) => a.map(v => v * s),
    turn: (p, axis, ang) => { const u = unit(axis), c = Math.cos(ang), s = Math.sin(ang), d = dot(u, p), x = cross(u, p); return p.map((v, i) => v * c + x[i] * s + u[i] * d * (1 - c)); } };
  k.camera = ({ eye, look, fov = 40, roll = 0, cx = W / 2, cy = H / 2 }) => {
    const f = unit(sub(look, eye)), r0 = unit(cross(f, [0, 1, 0])), u0 = cross(r0, f), c = Math.cos(roll), s = Math.sin(roll);
    const r = r0.map((v, i) => v * c + u0[i] * s), u = u0.map((v, i) => v * c - r0[i] * s), F = Math.max(W, H) / 2 / Math.tan(fov * Math.PI / 360), near = 1e-3;
    const cam = { eye, scale: z => F / z, see: p => { const d = sub(p, eye), z = Math.max(near, dot(d, f)); return [cx + F * dot(d, r) / z, cy - F * dot(d, u) / z, z]; } };
    cam.path = (pts, close = true) => k.trace(pts.map(cam.see), close);
    cam.faces = (a, b, c3) => dot(cross(sub(b, a), sub(c3, a)), sub(eye, a)) > 0;        // is this side of a, b, c turned to us?
    return cam;
  };
  // Puts a picture on four points of the room (top left, top right, bottom right, bottom left), in true
  // perspective: the canvas itself can only slant a picture, so this lays it down in small pieces.
  k.lay = (g, img, corners, cam, { n = 20, m = n } = {}) => {
    const [a, b, c, d] = corners, iw = img.width, ih = img.height;
    const at = (u, v) => cam.see([0, 1, 2].map(i => lerp(lerp(a[i], b[i], u), lerp(d[i], c[i], u), v)));
    const P = Array.from({ length: m + 1 }, (_, j) => Array.from({ length: n + 1 }, (_, i) => at(i / n, j / m)));
    const tri = (p, q, r, s0, s1, s2) => {
      const det = (s1[0] - s0[0]) * (s2[1] - s0[1]) - (s2[0] - s0[0]) * (s1[1] - s0[1]);
      const A = ((q[0] - p[0]) * (s2[1] - s0[1]) - (r[0] - p[0]) * (s1[1] - s0[1])) / det, B = ((q[1] - p[1]) * (s2[1] - s0[1]) - (r[1] - p[1]) * (s1[1] - s0[1])) / det;
      const Cc = ((r[0] - p[0]) * (s1[0] - s0[0]) - (q[0] - p[0]) * (s2[0] - s0[0])) / det, D = ((r[1] - p[1]) * (s1[0] - s0[0]) - (q[1] - p[1]) * (s2[0] - s0[0])) / det;
      const mx = (p[0] + q[0] + r[0]) / 3, my = (p[1] + q[1] + r[1]) / 3, out = v => { const dx = v[0] - mx, dy = v[1] - my, l = Math.hypot(dx, dy) || 1; return [v[0] + dx / l * 0.8, v[1] + dy / l * 0.8]; };   // a little larger, so no seam shows
      g.save(); g.clip(k.trace([p, q, r].map(out), true)); g.transform(A, B, Cc, D, p[0] - A * s0[0] - Cc * s0[1], p[1] - B * s0[0] - D * s0[1]); g.drawImage(img, 0, 0); g.restore();
    };
    for (let j = 0; j < m; j++) for (let i = 0; i < n; i++) {
      const s = (x, y) => [x / n * iw, y / m * ih];
      tri(P[j][i], P[j][i + 1], P[j + 1][i + 1], s(i, j), s(i + 1, j), s(i + 1, j + 1)); tri(P[j][i], P[j + 1][i + 1], P[j + 1][i], s(i, j), s(i + 1, j + 1), s(i, j + 1));
    }
  };

  // ---- type ----
  k.font = (name, file) => fonts(name, file);       // k.font("title", "libre-franklin/libre-franklin-latin-800-normal.woff2"), or a file in the film's folder
  const outlines = new Map(), rule = k.canvas(8, 8).getContext("2d");
  k.measure = (text, font, spacing = 0) => { rule.font = font; rule.letterSpacing = `${spacing}px`; const m = rule.measureText(text); return { w: m.width, up: m.actualBoundingBoxAscent, down: m.actualBoundingBoxDescent, left: m.actualBoundingBoxLeft, right: m.actualBoundingBoxRight }; };
  // The text as one outline (a Path2D with its start at 0, 0 on the baseline): to cut, fill, clip or combine.
  k.outline = (text, face, size) => {
    const id = `${face}|${size}|${text}`; if (outlines.has(id)) return outlines.get(id);
    const f = fonts.known(face), esc = x => x.replace(/[&<>"]/g, c => `&#${c.charCodeAt(0)};`), p = new C.Path2D();
    const svg = C.convertSVGTextToPath(Buffer.from(`<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100"><text x="0" y="0" font-family="${esc(f.family)}" font-weight="${f.weight}" font-style="${f.style}" font-size="${size}">${esc(text)}</text></svg>`)).toString();
    for (const m of svg.matchAll(/<path(?: transform="translate\(([-\d.e]+)[ ,]*([-\d.e]+)?\)")?[^>]* d="([^"]+)"/g)) p.addPath(new C.Path2D(m[3]), new C.DOMMatrix([1, 0, 0, 1, +(m[1] || 0), +(m[2] || 0)]));
    outlines.set(id, p); return p;
  };
  k.join = (a, b, how = "Union") => { const p = new C.Path2D(a); return p.op(b, C.PathOp[how]) || p; };          // Union, Difference, Intersect, XOR
  k.fit = (text, face, width, most = 1e4) => Math.min(most, 100 * width / k.measure(text, `100px "${face}"`).w);     // the size at which the text is this wide
  k.letters = (text, font, spacing = 0) => {       // each letter with its own place, kerning kept
    let out = [], s = ""; for (const ch of text) { const x = k.measure(s + ch, font, spacing).w - k.measure(ch, font, spacing).w; s += ch; out.push({ ch, x, w: k.measure(ch, font, spacing).w }); } return out;
  };
  // The words of the caption on screen at t, with what each one is doing: "next", "now" or "said".
  // How it looks is the film's business.
  k.caption = t => {
    const p = k.phrases.findLast(x => t >= x.start - 0.06); if (!p || t > p.end) return null;
    return { age: t - p.start, left: p.end - t, words: p.words.map((w, i) => ({ ...w, age: t - w.start, state: t < w.start - 0.03 ? "next" : t < (p.words[i + 1]?.start ?? w.end + 0.1) ? "now" : "said" })) };
  };
  return k;
}
