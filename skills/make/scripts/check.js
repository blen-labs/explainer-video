// node check.js <page.html> <all.json> <t1,t2,...>
// At each time: visible elements off the 1920x1080 frame, text clipped by its box, visible text that
// intersects other visible text or a drawn block, and text in the caption zone (the middle of the
// bottom 150 px, where players draw captions). It prints "t=<time> ok" or the findings.
// It is a net, not a judge: an overlap you drew on purpose shows here too. Look at the frames as well.
const { chromium } = require('./_playwright')();
const fs = require('fs'), path = require('path');
const [pagePath, timingPath, timesArg] = process.argv.slice(2);
const TIMING = JSON.parse(fs.readFileSync(timingPath, 'utf8'));
(async () => {
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: 1920, height: 1080 } });
  const blocked = [];
  await ctx.route('**/*', r => { const u = r.request().url(); if (/^(file|data|about|blob):/.test(u)) return r.continue(); blocked.push(u); return r.abort(); });
  // route() does not see WebSockets. Close them here and report them with the other blocked requests.
  if (typeof ctx.routeWebSocket !== 'function') throw new Error('Playwright 1.48 or later is needed: older versions cannot block WebSockets');
  await ctx.routeWebSocket(/.*/, ws => { blocked.push(ws.url()); ws.close(); });
  await ctx.addInitScript(t => { window.TIMING = t; window.__rendering = true; }, TIMING);
  const page = await ctx.newPage();
  await page.goto('file://' + path.resolve(pagePath));
  await page.waitForLoadState('load');
  if (blocked.length) console.log('BLOCKED ' + blocked.length + ' remote request(s): ' + [...new Set(blocked)].slice(0, 5).join(' '));
  await page.evaluate(() => document.fonts.ready);
  await page.evaluate(() => document.getAnimations().forEach(a => a.pause()));
  for (const t of timesArg.split(',').map(Number)) {
    await page.evaluate(ms => { document.getAnimations().forEach(a => { a.currentTime = ms; }); if (window.__seek) window.__seek(ms / 1000); }, t * 1000);
    const r = await page.evaluate(() => {
      const paper = getComputedStyle(document.body).backgroundColor;
      const all = [...document.querySelectorAll('section *')];
      const op = el => { let o = 1; for (let e = el; e && e !== document.body; e = e.parentElement) o *= +getComputedStyle(e).opacity; return o; };
      // In a camera world, what is wholly outside the frame is simply not in the shot: skip it.
      const inFrame = b => b.right > 0 && b.bottom > 0 && b.left < 1920 && b.top < 1080;
      const vis = all.filter(e => op(e) > 0.15 && e.getBoundingClientRect().width > 0 && (!e.closest('.world') || inFrame(e.getBoundingClientRect())));
      const out = [];
      const name = e => (e.className && e.className.baseVal === undefined ? e.className + ' ' : '') + (e.textContent || '').trim().slice(0, 40);
      for (const e of vis) {
        const b = e.getBoundingClientRect();
        const cut = b.left < -1 || b.top < -1 || b.right > 1921 || b.bottom > 1081;
        if (cut && !e.closest('.world')) out.push('OFF ' + name(e) + ' ' + [b.left, b.top, b.right, b.bottom].map(Math.round));
        else if (e.closest('.world') && [...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim())) {
          // Text can sit between child spans (syntax colours, highlights), so measure the text itself, not only leaf elements.
          const rg = document.createRange(); rg.selectNodeContents(e); const q = rg.getBoundingClientRect();
          if (q.left < -1 || q.top < -1 || q.right > 1921 || q.bottom > 1081) out.push('CUT BY THE FRAME ' + name(e) + ' ' + [q.left, q.top, q.right, q.bottom].map(Math.round));
        }
        if (e.children.length === 0 && e.textContent.trim() && e.scrollWidth > e.clientWidth + 1 && getComputedStyle(e).overflow !== 'visible') out.push('CLIP ' + name(e) + ' ' + e.scrollWidth + '>' + e.clientWidth);
      }
      all.forEach(e => { e.style.pointerEvents = 'auto'; });
      // a text leaf counts only if no opaque panel that comes later in the page covers the centre of its text
      const covers = vis.filter(c => { const s = getComputedStyle(c); const q = c.getBoundingClientRect();
        return s.backgroundColor !== 'rgba(0, 0, 0, 0)' && q.width >= 150 && q.height >= 60 && op(c) > 0.5; });
      const rect = e => { const rg = document.createRange(); rg.selectNodeContents(e); return rg.getBoundingClientRect(); };
      const onTop = e => { const q = rect(e); const cx = q.left + q.width / 2, cy = q.top + q.height / 2;
        return !covers.some(c => c !== e && !c.contains(e) && !e.contains(c) && (e.compareDocumentPosition(c) & Node.DOCUMENT_POSITION_FOLLOWING)
          && (b => cx > b.left && cx < b.right && cy > b.top && cy < b.bottom)(c.getBoundingClientRect())); };
      const leaves = vis.filter(e => [...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim()) && op(e) > 0.5 && onTop(e));
      const R = leaves.map(e => [e, rect(e)]);
      // drawn blocks: bars and boxes with no text; panels in the page colour are covers, not blocks
      const blocks = vis.filter(e => { const s = getComputedStyle(e);
        if (s.backgroundColor === 'rgba(0, 0, 0, 0)' && s.backgroundImage === 'none' || s.backgroundColor === paper || e.textContent.trim() || op(e) <= 0.5) return false;
        const q = e.getBoundingClientRect(); const h = document.elementFromPoint(Math.min(1919, q.left + q.width / 2), Math.min(1079, q.top + Math.min(q.height / 2, 3)));
        return h && (e.contains(h) || h.contains(e)); });
      const hit = (a, b) => a.left < b.right - 2 && b.left < a.right - 2 && a.top < b.bottom - 2 && b.top < a.bottom - 2;
      // Video players draw captions in the middle of the bottom of the frame: keep text out of that zone.
      const CAPTIONS = {left: 240, right: 1680, top: 930, bottom: 1080};
      for (const [e, r] of R) if (hit(r, CAPTIONS)) out.push('IN THE CAPTION ZONE ' + name(e) + ' ' + [r.left, r.top, r.right, r.bottom].map(Math.round));
      for (let i = 0; i < R.length; i++) {
        const [a, ra] = R[i];
        for (let j = i + 1; j < R.length; j++) {
          const [b, rb] = R[j];
          if (!a.contains(b) && !b.contains(a) && hit(ra, rb)) out.push('TEXT×TEXT ' + name(a) + ' | ' + name(b));
        }
        for (const bl of blocks) {
          if (bl.contains(a) || a.contains(bl)) continue;
          const rb = bl.getBoundingClientRect();
          if (hit(ra, rb)) out.push('TEXT×BLOCK ' + name(a) + ' | block ' + [rb.left, rb.top, rb.width, rb.height].map(Math.round) + (all.indexOf(bl) > all.indexOf(a) ? ' (block on top)' : ''));
        }
      }
      return out;
    });
    console.log(`t=${t}`, r.length ? '\n  ' + r.join('\n  ') : 'ok');
  }
  await browser.close();
})().catch(e => { console.error(e); process.exit(1); });
