/* Which way up the launcher is: upright, or on its side for a keyboard on a
   desk. The Kindle's window manager turns the whole screen, status bar
   included, when an app's window asks (the helper marks the window:
   device/home/turn.sh). The side is kept on the Kindle (klinux/home-side) and
   put on each new copy of the page by show.sh; the helper's answer says it
   (`side`), and the page's storage keeps a copy so that a page kept on its
   side does not paint upright first: its first drawing waits for the turn, six
   seconds at most, then the page turns itself. The page is drawn again when
   its size changes. */
var Turn = (function () {
  var KEY = 'home.turn', WAIT = 6000, timer = null, hold = null, side = null, redraw = null, ask = null, asked = false;
  function kept() { try { return window.localStorage.getItem(KEY) === 'R'; } catch (e) { return false; } }
  function keep(on) { try { window.localStorage.setItem(KEY, on ? 'R' : 'U'); } catch (e) { /* it still turns, it just isn't kept here */ } }
  function wide() { return window.innerWidth > window.innerHeight; }
  function path(on) { return '/turn?to=' + (on ? 1 : 0); }
  function holding() { return hold !== null; }
  function release() { if (hold !== null) { clearTimeout(hold); hold = null; redraw(); } }
  function once(on) { if (!asked) { asked = true; ask(path(on)); } }      /* the page turns itself at most once */
  function flip() { var on = !wide(); keep(on); return path(on); }
  /* heard(state): the helper's answer. A Kindle that has kept no side yet
     (before show.sh turned the page) is turned the old way, which keeps it. */
  function heard(state) {
    if (!state) { return; }
    if (state.side === 0 || state.side === 1) {
      side = state.side; keep(side === 1);
      if (side === 0) { release(); }
    } else if (kept() && !wide()) { once(true); }
  }
  function start(draw, asker) {
    redraw = draw; ask = asker;
    window.onresize = function () {
      clearTimeout(timer);
      timer = setTimeout(function () { if (hold !== null) { clearTimeout(hold); hold = null; } redraw(); }, 400);
    };
    if (kept() && !wide()) {
      hold = setTimeout(function () { hold = null; redraw(); if (side === 1 && !wide()) { once(true); } }, WAIT);
    }
  }
  return { wide: wide, flip: flip, heard: heard, holding: holding, start: start };
})();
