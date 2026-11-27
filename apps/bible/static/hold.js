/* A finger held on the text. The page cannot see one (this browser hands it nothing from a touch that lasts half
   a second), so the helper reads the touch panel (apps/relay/panel.py) and this asks it, with a long poll open
   whenever the page is in front. A hold is given to the callback as fn(element, x, y), in the page's own pixels;
   a hold or a drag makes the click that may follow it not a tap (swallowed()). A tap, or a finger dragged along
   the text to keep his place, opens nothing. Old-WebKit JavaScript. */
var Hold = (function () {
  var API = '', options = {}, SCREEN_H = 1448, QUIET = 1500;
  var on = false, asking = false, swallowUntil = 0, onHold = null;

  function now() { return new Date().getTime(); }
  /* the panel's screen pixels, to the page's: the status bar is above the page */
  function pageY(y) { return y - (SCREEN_H - window.innerHeight); }

  function answer(d) {
    if (!on || !d || !d.kind) { return; }
    swallowUntil = now() + QUIET;
    if (d.kind === 'hold' && onHold) {
      var y = pageY(d.y);
      onHold(document.elementFromPoint(d.x, y), d.x, y);
    }
  }
  function ask() {
    if (!on || asking) { return; }
    asking = true;
    var x = new XMLHttpRequest();
    x.open('GET', options.url ? options.url() : API + '/api/hold', true);
    x.onreadystatechange = function () {
      if (x.readyState !== 4) { return; }
      asking = false;
      var d = null;
      if (x.status === 200) { try { d = JSON.parse(x.responseText); } catch (e) { d = null; } }
      if (x.status === 403 && options.refused) { options.refused(); }
      answer(d);
      if (on) { setTimeout(ask, x.status === 200 ? 0 : 3000); }
    };
    x.send(null);
  }
  /* start(fn, opts): fn(element, x, y) in page pixels. base defaults to this
     origin; Bible supplies url/refused hooks so Kit owns relay key recovery. */
  function start(fn, opts) {
    options = opts || {}; API = options.base || '';
    onHold = fn; on = true; ask();
    Kit.onHide(function () { on = false; });
    Kit.onShow(function () { on = true; ask(); });
  }
  /* true while the click that follows a hold or a drag may still come */
  function swallowed() { return now() < swallowUntil; }
  return { start: start, swallowed: swallowed, pageY: pageY };
})();
if (typeof module !== 'undefined') { module.exports = Hold; }
