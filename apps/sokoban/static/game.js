/* Sokoban's rules, no drawing. A game is a parsed level (Xsb.parse) with its boxes and player moved on;
   directions are 0 up, 1 right, 2 down, 3 left. Each call returns the squares to redraw. History keeps
   every step so undo is unlimited; a step with link set belongs to the same tap as the one before it
   (a walk), and undo takes the whole tap back. */
var Game = (function () {
  var DX = [0, 1, 0, -1], DY = [-1, 0, 1, 0], KEYS = 'urdl';

  function make(level) {
    return { cols: level.cols, rows: level.rows, walls: level.walls, goals: level.goals, floor: level.floor, boxes: level.boxes.slice(),
             player: level.player, moves: 0, pushes: 0, history: [] };
  }
  /* The square beside at in direction d, or -1 off the board. */
  function next(g, at, d) {
    var x = at % g.cols + DX[d], y = (at - at % g.cols) / g.cols + DY[d];
    return x < 0 || x >= g.cols || y < 0 || y >= g.rows ? -1 : y * g.cols + x;
  }
  function free(g, at) { return at >= 0 && !g.walls[at] && !g.boxes[at]; }
  /* Whether a step that way pushes a box and is allowed: 'walk', 'push' or '' for blocked. */
  function can(g, d) {
    var to = next(g, g.player, d);
    if (to < 0 || g.walls[to]) { return ''; }
    if (!g.boxes[to]) { return 'walk'; }
    return free(g, next(g, to, d)) ? 'push' : '';
  }
  function step(g, d, link) {
    var way = can(g, d), from = g.player, to, changed;
    if (!way) { return []; }
    to = next(g, from, d); changed = [from, to];
    if (way === 'push') {
      g.boxes[to] = false; g.boxes[next(g, to, d)] = true; changed.push(next(g, to, d)); g.pushes++;
    }
    g.player = to; g.moves++;
    g.history.push({ d: d, push: way === 'push', link: !!link });
    return changed;
  }
  function back(g) {
    var e = g.history.pop(), at = g.player, from = next(g, at, (e.d + 2) % 4), ahead = next(g, at, e.d), changed = [at, from];
    if (e.push) { g.boxes[ahead] = false; g.boxes[at] = true; changed.push(ahead); g.pushes--; }
    g.player = from; g.moves--;
    return { changed: changed, linked: e.link };
  }
  /* One tap's worth of undo: a lone step, or the walk it was part of. */
  function undo(g) {
    var changed = [], more = g.history.length > 0, r;
    while (more) { r = back(g); changed = changed.concat(r.changed); more = r.linked && g.history.length > 0; }
    return changed;
  }
  function won(g) {
    var i, any = false;
    for (i = 0; i < g.boxes.length; i++) { if (g.boxes[i]) { any = true; if (!g.goals[i]) { return false; } } }
    return any;
  }
  /* The moves so far as letters, lower case for a step and upper case for a push (u r d l). */
  function record(g) {
    var out = '', i, e;
    for (i = 0; i < g.history.length; i++) { e = g.history[i]; out += e.push ? KEYS.charAt(e.d).toUpperCase() : KEYS.charAt(e.d); }
    return out;
  }
  /* A game rebuilt from its letters, or null when they do not play out on this level. */
  function replay(level, letters) {
    var g = make(level), i, d;
    for (i = 0; i < String(letters).length; i++) {
      d = KEYS.indexOf(letters.charAt(i).toLowerCase());
      if (d < 0 || !step(g, d).length) { return null; }
    }
    return g;
  }
  return { make: make, next: next, free: free, can: can, step: step, undo: undo, won: won, record: record, replay: replay };
})();
if (typeof module !== 'undefined') { module.exports = Game; }
