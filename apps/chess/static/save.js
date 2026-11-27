/* The one game kept between visits: a JSON note in localStorage under one key.
   Anything unreadable counts as no saved game. */
var Save = (function () {
  var KEY = 'chess.game';

  function get() {
    var data;
    try { data = JSON.parse(window.localStorage.getItem(KEY)); } catch (e) { return null; }
    return data && data.moves && typeof data.moves.length === 'number' ? data : null;
  }
  function put(data) { try { window.localStorage.setItem(KEY, JSON.stringify(data)); } catch (e) { /* full or unavailable: play on */ } }
  function clear() { try { window.localStorage.removeItem(KEY); } catch (e) { /* nothing to clear */ } }

  return { get: get, put: put, clear: clear };
})();
