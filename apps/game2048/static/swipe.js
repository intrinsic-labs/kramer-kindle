/* Swipes. This WebKit reports a finger as touches or as a mouse (the reader hears both), so both are heard,
   and the mouse event that follows a touch is ignored by the quiet time. A swipe is a 60 px drag that is
   clearly along one axis; taps are not swipes and are left to Kit. */
var Swipe = (function () {
  var MIN = 60, QUIET = 400;

  /* 'left' 'right' 'up' 'down', or '' when the drag is short or diagonal. */
  function direction(dx, dy) {
    var ax = Math.abs(dx), ay = Math.abs(dy);
    if (Math.max(ax, ay) < MIN || Math.max(ax, ay) < 1.5 * Math.min(ax, ay)) { return ''; }
    return ax > ay ? (dx < 0 ? 'left' : 'right') : (dy < 0 ? 'up' : 'down');
  }

  var last = 0;
  function recent() { return new Date().getTime() - last < QUIET; }

  function point(e) { var t = e.changedTouches && e.changedTouches[0] ? e.changedTouches[0] : e; return { x: t.clientX, y: t.clientY }; }

  /* listen(fn): fn(direction) for each swipe anywhere on the page while the menu is closed. */
  function listen(fn) {
    var down = null;
    function press(e) { down = typeof KitMenu !== 'undefined' && KitMenu.isOpen() ? null : point(e); }
    function lift(e) {
      var up, dir;
      if (!down) { return; }
      up = point(e); dir = direction(up.x - down.x, up.y - down.y); down = null;
      if (!dir || recent()) { return; }
      last = new Date().getTime();
      fn(dir);
    }
    function still(e) { if (down) { e.preventDefault(); } }      /* no dragging the page */
    var names = { touchstart: press, mousedown: press, touchend: lift, mouseup: lift, touchmove: still }, n;
    for (n in names) { document.addEventListener(n, names[n], false); }
  }

  return { direction: direction, recent: recent, listen: listen };
})();
if (typeof module !== 'undefined') { module.exports = Swipe; }
