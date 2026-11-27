/* 2048's rules, no drawing. A game is { cells, score, won, over }: 16 numbers (0 is empty, else 2, 4, 8 ...),
   row by row. Nothing here changes a game it is given: move() answers with a new one, so keeping the
   one before (for UNDO) is just keeping the variable. Moves are 'up' 'down' 'left' 'right'. */
var Game = (function () {
  var N = 4, GOAL = 2048;

  function empty() { var c = [], i; for (i = 0; i < N * N; i++) { c.push(0); } return c; }
  function copy(g) { return { cells: g.cells.slice(), score: g.score, won: g.won, over: g.over }; }

  /* A new tile on a random empty square: a 2, or a 4 one time in ten. Returns its square, or -1. */
  function spawn(cells, random) {
    var free = [], i, at;
    for (i = 0; i < cells.length; i++) { if (!cells[i]) { free.push(i); } }
    if (!free.length) { return -1; }
    at = free[Math.floor(random() * free.length)];
    cells[at] = random() < 0.9 ? 2 : 4;
    return at;
  }

  /* One line, pushed to its front: equal neighbours join once, the one nearer the front first. */
  function squeeze(line) {
    var tiles = line.filter(function (v) { return v; }), out = [], gained = 0, i;
    for (i = 0; i < tiles.length; i++) {
      if (tiles[i] === tiles[i + 1]) { out.push(tiles[i] * 2); gained += tiles[i] * 2; i++; } else { out.push(tiles[i]); }
    }
    while (out.length < line.length) { out.push(0); }
    return { line: out, gained: gained };
  }

  /* The squares of line n (0..3), front first, for a move. */
  function lineAt(dir, n) {
    var at = [], k;
    for (k = 0; k < N; k++) {
      at.push(dir === 'left' ? n * N + k : dir === 'right' ? n * N + (N - 1 - k) : dir === 'up' ? k * N + n : (N - 1 - k) * N + n);
    }
    return at;
  }

  function canMove(cells) {
    var i;
    for (i = 0; i < cells.length; i++) {
      if (!cells[i]) { return true; }
      if (i % N < N - 1 && cells[i] === cells[i + 1]) { return true; }
      if (i + N < cells.length && cells[i] === cells[i + N]) { return true; }
    }
    return false;
  }

  function make(random) {
    var g = { cells: empty(), score: 0, won: false, over: false };
    spawn(g.cells, random); spawn(g.cells, random);
    return g;
  }

  /* The game after a move, with `changed`: the squares that now show something different. A move that
     moves nothing answers null (and spawns nothing), as in the original. */
  function move(g, dir, random) {
    var next = copy(g), changed = [], n, k, at, res, gained = 0, born;
    if (g.over) { return null; }
    for (n = 0; n < N; n++) {
      at = lineAt(dir, n);
      res = squeeze(at.map(function (i) { return g.cells[i]; }));
      gained += res.gained;
      for (k = 0; k < N; k++) {
        next.cells[at[k]] = res.line[k];
        if (res.line[k] !== g.cells[at[k]]) { changed.push(at[k]); }
      }
    }
    if (!changed.length) { return null; }
    born = spawn(next.cells, random);
    if (changed.indexOf(born) < 0) { changed.push(born); }
    next.score += gained;
    if (!next.won && next.cells.indexOf(GOAL) >= 0) { next.won = true; }
    next.over = !canMove(next.cells);
    next.changed = changed;
    return next;
  }

  /* Is this (from a kept note) a game this module could have made? */
  function valid(g) {
    var ok = !!g && typeof g === 'object' && g.cells && g.cells.length === N * N && typeof g.score === 'number' && g.score >= 0;
    if (!ok) { return false; }
    return g.cells.every(function (v) { return v === 0 || (typeof v === 'number' && v >= 2 && v % 2 === 0 && (v & (v - 1)) === 0); });
  }
  /* Only the fields a game has, with the flags made real booleans. */
  function clean(g) { return { cells: g.cells.slice(), score: g.score, won: g.won === true, over: g.over === true }; }

  return { N: N, make: make, move: move, canMove: canMove, squeeze: squeeze, valid: valid, clean: clean };
})();
if (typeof module !== 'undefined') { module.exports = Game; }
