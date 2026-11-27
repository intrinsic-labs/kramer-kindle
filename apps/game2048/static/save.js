/* What is kept between visits, in localStorage: the game in play with the one move it can take back,
   and the best score under its own key so it outlasts a game. Anything unreadable counts as nothing kept. */
var Save = (function () {
  var GAME = '2048.game', BEST = '2048.best';

  function read(key) { try { return JSON.parse(window.localStorage.getItem(key)); } catch (e) { return null; } }
  function write(key, data) { try { window.localStorage.setItem(key, JSON.stringify(data)); } catch (e) { /* full or unavailable: play on */ } }

  /* { game, back } with back a game or null; null when nothing usable is kept. */
  function game() {
    var d = read(GAME);
    if (!d || !Game.valid(d.game)) { return null; }
    return { game: Game.clean(d.game), back: Game.valid(d.back) ? Game.clean(d.back) : null };
  }
  function putGame(g, back) { write(GAME, { game: g, back: back }); }
  function best() { var b = read(BEST); return typeof b === 'number' && b > 0 ? Math.floor(b) : 0; }
  function putBest(n) { write(BEST, n); }

  return { game: game, putGame: putGame, best: best, putBest: putBest };
})();
