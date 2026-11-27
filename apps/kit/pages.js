/* Mouse events are the Kindle's pointer API. A hold or text drag is never a tap. */
var KitPages = (function () {
  function attach(el, options) {
    var down = null, swallow = false, blockClick = false, moved = false, opts = options || {};
    function control(t, tagsOnly) {
      while (t && t !== el) {
        if (/^(A|BUTTON|INPUT|TEXTAREA|SELECT|SUP)$/.test(t.tagName) || (!tagsOnly && t.getAttribute('data-tap'))) { return true; }
        t = t.parentNode;
      }
      return false;
    }
    function point(e) { return { x: e.clientX, y: e.clientY, at: new Date().getTime() }; }
    function enabled() { return !opts.enabled || opts.enabled(); }
    function turn(by) { if (enabled() && by && opts.onTurn) { opts.onTurn(by); } }
    function start(e) { swallow = false; blockClick = false; if (enabled() && !control(e.target, true)) { down = point(e); moved = false; } else { down = null; } }
    function move(e) { if (down && (Math.abs(e.clientX - down.x) > 12 || Math.abs(e.clientY - down.y) > 12)) { moved = true; } }
    function end(e) {
      if (!down) { return; }
      var dx = e.clientX - down.x, dy = e.clientY - down.y, age = new Date().getTime() - down.at;
      swallow = true; blockClick = moved || age >= 600 || Math.abs(dx) >= 12 || Math.abs(dy) >= 12;
      if (typeof Hold !== 'undefined' && Hold.swallowed()) { down = null; blockClick = true; return; }
      if (age < 600 && Math.abs(dx) > 80 && Math.abs(dx) > Math.abs(dy) * 2) { turn(dx < 0 ? 1 : -1); }
      else if (age < 600 && !moved && Math.abs(dx) < 12 && Math.abs(dy) < 12) { thirds(e); }
      down = null;
    }
    function thirds(e) {
      if (control(e.target) || (typeof Hold !== 'undefined' && Hold.swallowed())) { return; }
      var rect = el.getBoundingClientRect(), x = e.clientX - rect.left;
      turn(x < (rect.right - rect.left) / 3 ? -1 : (x > (rect.right - rect.left) * 2 / 3 ? 1 : 0));
    }
    function click(e) {
      if (swallow) {
        swallow = false;
        if (blockClick) { e.preventDefault(); e.stopPropagation(); }
        return;
      }
      thirds(e);
    }
    el.addEventListener('mousedown', start, false);
    el.addEventListener('mousemove', move, false);
    el.addEventListener('mouseup', end, false);
    el.addEventListener('click', click, true);
    var number = opts.number || document.querySelector('.k-page-number');
    function immersive() {
      if (!opts.immersive || !enabled()) { return; }
      if (opts.onImmersive) { opts.onImmersive(); return; }
      var b = document.body;
      b.className = /\bk-immersive\b/.test(b.className) ? b.className.replace(/\s*k-immersive\b/, '') : b.className + ' k-immersive';
      if (opts.onLayout) { opts.onLayout(); }
    }
    if (number) { number.addEventListener('click', immersive, false); }
    return { detach: function () {
      el.removeEventListener('mousedown', start, false); el.removeEventListener('mousemove', move, false);
      el.removeEventListener('mouseup', end, false); el.removeEventListener('click', click, true);
      if (number) { number.removeEventListener('click', immersive, false); }
    } };
  }
  function columns(el) { return window.innerWidth > window.innerHeight && el.clientWidth > 1000 ? 2 : 1; }
  return { attach: attach, columns:columns };
})();
