// Turns data-in / data-out on an element into CSS animations timed against the narration.
// A time is "N" (start of scene N), "N.K" (start of sentence K of scene N, counted from 0),
// "Ne" (end of scene N), each with an optional offset in seconds: "3.2+0.5", "4e-2.6".
// data-a = keyframes name (default fade), data-d = seconds (default 0.7),
// data-ease = a CSS easing such as "steps(24,end)" (data-lin = linear),
// data-moves = JSON list of [time, keyframes, seconds, easing]: later animations on the same element,
//   such as camera moves; each holds its end state.
// data-count = "from,to,time,seconds,decimals,suffix": a number that counts up, drawn by window.__seek.
(function () {
  var T = window.TIMING && window.TIMING[document.body.dataset.scene || 'video'];
  var S = (T && T.scenes) || [];
  function at(expr) {
    var m = /^(\d+)(?:\.(\d+)|(e))?([+-][\d.]+)?$/.exec(String(expr));
    if (!m) throw new Error('bad cue ' + expr);
    var sc = S[+m[1] - 1], t;
    if (!sc) return 0;
    if (m[2] !== undefined) t = sc.cues[+m[2]];
    else if (m[3]) t = sc.start + sc.dur;
    else t = sc.start;
    return t + (m[4] ? parseFloat(m[4]) : 0);
  }
  window.cue = at;
  var EASE = 'cubic-bezier(.2,.7,.2,1)', MOVE = 'cubic-bezier(.65,0,.35,1)';
  function anim(name, d, ease, delay, fill) { return name + ' ' + d + 's ' + ease + ' ' + delay + 's ' + fill; }
  document.querySelectorAll('[data-in]').forEach(function (el) {
    var ease = el.dataset.ease || (el.dataset.lin ? 'linear' : EASE);
    var list = [anim(el.dataset.a || 'fade', el.dataset.d || 0.7, ease, at(el.dataset.in), 'both')];
    if (el.dataset.moves) JSON.parse(el.dataset.moves).forEach(function (m) {
      list.push(anim(m[1], m[2] == null ? 1 : m[2], m[3] || MOVE, at(m[0]), 'forwards'));
    });
    if (el.dataset.out) list.push(anim('out', 0.5, 'ease', at(el.dataset.out) - 0.5, 'forwards'));
    el.style.animation = list.join(', ');
  });
  // Counters: drawn from the video time only, so every render gives the same frames.
  var counters = [].slice.call(document.querySelectorAll('[data-count]')).map(function (el) {
    var p = el.dataset.count.split(',');
    return { el: el, a: +p[0], b: +p[1], t0: at(p[2]), d: +p[3] || 1, dec: +p[4] || 0, suf: p.slice(5).join(',') };
  });
  if (counters.length) {
    window.__seek = function (t) {
      counters.forEach(function (c) {
        var k = Math.min(1, Math.max(0, (t - c.t0) / c.d)); k = 1 - Math.pow(1 - k, 3);
        c.el.textContent = (c.a + (c.b - c.a) * k).toFixed(c.dec) + c.suf;
      });
    };
    window.__seek(0);
    // In a browser preview, nothing calls __seek, so follow the page clock instead.
    if (!window.__rendering) (function loop() { window.__seek(document.timeline.currentTime / 1000); requestAnimationFrame(loop); })();
  }
})();
