// Turns data-in / data-out on an element into a CSS animation timed against the narration.
// A time is "N" (start of scene N), "N.K" (start of sentence K of scene N, counted from 0),
// "Ne" (end of scene N), each with an optional offset in seconds: "3.2+0.5", "4e-2.6".
// data-a = keyframes name (default fade), data-d = seconds (default 0.7), data-lin = linear easing.
(function () {
  var T = window.TIMING && window.TIMING[document.body.dataset.scene || 'video'];
  var S = (T && T.scenes) || [];
  function at(expr) {
    var m = /^(\d+)(?:\.(\d+)|(e))?([+-][\d.]+)?$/.exec(expr);
    var sc = S[+m[1] - 1], t;
    if (!sc) return 0;
    if (m[2] !== undefined) t = sc.cues[+m[2]];
    else if (m[3]) t = sc.start + sc.dur;
    else t = sc.start;
    return t + (m[4] ? parseFloat(m[4]) : 0);
  }
  document.querySelectorAll('[data-in]').forEach(function (el) {
    var name = el.dataset.a || 'fade', d = el.dataset.d || 0.7;
    var ease = el.dataset.lin ? 'linear' : 'cubic-bezier(.2,.7,.2,1)';
    var a = name + ' ' + d + 's ' + ease + ' ' + at(el.dataset.in) + 's both';
    if (el.dataset.out) a += ', out 0.5s ease ' + (at(el.dataset.out) - 0.5) + 's forwards';
    el.style.animation = a;
  });
})();
