// node render.js <page.html> <all.json> <outDir> stills <t1,t2,...>     -> <outDir>/frame_<t>.png
// node render.js <page.html> <all.json> <outDir> video                  -> <outDir>/video.mp4 (30 fps, no sound)
// The page's CSS animations are paused and stepped frame by frame, so the video is exact and repeatable.
const { chromium } = require('./_playwright')();
const fs = require('fs'), path = require('path'), { spawn } = require('child_process');
const [pagePath, timingPath, outDir, mode, timesArg] = process.argv.slice(2);
const TIMING = JSON.parse(fs.readFileSync(timingPath, 'utf8'));
const FPS = 30;
fs.mkdirSync(outDir, { recursive: true });
(async () => {
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: 1920, height: 1080 }, deviceScaleFactor: 1 });
  const blocked = [];
  await ctx.route('**/*', r => { const u = r.request().url(); if (/^(file|data|about|blob):/.test(u)) return r.continue(); blocked.push(u); return r.abort(); });
  // route() does not see WebSockets. Close them here and report them with the other blocked requests.
  if (typeof ctx.routeWebSocket !== 'function') throw new Error('Playwright 1.48 or later is needed: older versions cannot block WebSockets');
  await ctx.routeWebSocket(/.*/, ws => { blocked.push(ws.url()); ws.close(); });
  await ctx.addInitScript(t => { window.TIMING = t; window.__rendering = true; }, TIMING);
  const page = await ctx.newPage();
  await page.goto('file://' + path.resolve(pagePath));
  await page.evaluate(() => document.fonts.ready);
  if (blocked.length) console.error('blocked ' + blocked.length + ' remote request(s); the page must use local files only: ' + [...new Set(blocked)].slice(0, 5).join(' '));
  const failed = await page.evaluate(() => [...document.fonts].filter(f => f.status === 'error').map(f => f.family));
  if (failed.length) throw new Error('fonts failed to load: ' + failed.join(', '));
  const key = await page.evaluate(() => document.body.dataset.scene || 'video');
  const dur = TIMING[key].duration;
  const spans = await page.evaluate(() => document.getAnimations().map(a => { a.pause(); a.currentTime = 0; const c = a.effect.getComputedTiming(); return [c.delay, c.endTime]; }));
  // window.__seek(seconds), if the page defines it, draws what CSS cannot (counters, canvas) from the
  // video time alone. Such a page changes on every frame, so every frame is drawn.
  const hook = await page.evaluate(() => typeof window.__seek === 'function');
  const seek = t => page.evaluate(ms => { document.getAnimations().forEach(a => { a.currentTime = ms; }); if (window.__seek) window.__seek(ms / 1000); }, t);
  if (mode === 'stills') {
    for (const t of (timesArg ? timesArg.split(',').map(Number) : [dur - 0.1])) {
      await seek(t * 1000);
      await page.screenshot({ path: path.join(outDir, `frame_${t.toFixed(1)}.png`) });
    }
  } else {
    const n = Math.round(dur * FPS);
    const ff = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', String(FPS), '-c:v', 'mjpeg', '-i', '-',
      '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuv420p', '-r', String(FPS), path.join(outDir, 'video.mp4')], { stdio: ['pipe', 'inherit', 'inherit'] });
    let last = null, shots = 0;
    for (let f = 0; f < n; f++) {
      const ms = f * 1000 / FPS;
      // a frame is drawn again only while an animation runs; a still picture repeats the last frame
      if (!last || hook || spans.some(([a, b]) => ms >= a - 40 && ms <= b + 70)) { await seek(ms); last = await page.screenshot({ type: 'jpeg', quality: 92 }); shots++; }
      if (!ff.stdin.write(last)) await new Promise(r => ff.stdin.once('drain', r));
    }
    ff.stdin.end();
    await new Promise((res, rej) => ff.on('close', c => c === 0 ? res() : rej(new Error('ffmpeg ' + c))));
    console.log('frames', n, 'drawn', shots, 'seconds', dur);
  }
  await browser.close();
})().catch(e => { console.error(e); process.exit(1); });
