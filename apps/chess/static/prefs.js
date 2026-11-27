/* How the player likes to play, kept apart from the game so it outlasts one: a
   JSON note in localStorage under its own key. Anything unreadable counts as
   none, and a bad field falls back to the default. */
var Prefs = (function () {
  var KEY = 'chess.prefs';

  function get(levels) {
    var d;
    try { d = JSON.parse(window.localStorage.getItem(KEY)); } catch (e) { return null; }
    if (!d || typeof d !== 'object') { return null; }
    return { solo: d.solo === true, black: d.black === true, turning: d.turning !== false,
             level: typeof d.level === 'number' && d.level >= 0 && d.level < levels ? Math.floor(d.level) : 0 };
  }
  function put(p) { try { window.localStorage.setItem(KEY, JSON.stringify(p)); } catch (e) { /* full or unavailable: play on */ } }

  return { get: get, put: put };
})();
