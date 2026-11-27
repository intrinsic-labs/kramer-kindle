// node apps/game2048/tests/game.test.js
var assert = require('assert'), Game = require('../static/game.js');
function seeded(n) { return function () { n = (n * 16807) % 2147483647; return (n - 1) / 2147483646; }; }
function game(cells, score) { return { cells: cells, score: score || 0, won: false, over: false }; }
function sq(line) { return Game.squeeze(line).line; }

// squeezing one line: joins once, front first
assert.deepStrictEqual(sq([2, 2, 2, 2]), [4, 4, 0, 0]);
assert.deepStrictEqual(sq([2, 2, 2, 0]), [4, 2, 0, 0]);
assert.deepStrictEqual(sq([0, 2, 0, 2]), [4, 0, 0, 0]);
assert.deepStrictEqual(sq([4, 2, 2, 0]), [4, 4, 0, 0]);
assert.deepStrictEqual(sq([2, 4, 2, 4]), [2, 4, 2, 4]);
assert.deepStrictEqual(sq([8, 8, 16, 0]), [16, 16, 0, 0], 'a joined tile does not join again in the same move');
assert.strictEqual(Game.squeeze([4, 4, 8, 8]).gained, 24);

// a new game: two tiles, each a 2 or a 4
var g = Game.make(seeded(5));
assert.strictEqual(g.cells.filter(Boolean).length, 2);
g.cells.forEach(function (v) { assert(v === 0 || v === 2 || v === 4); });
assert.strictEqual(g.score, 0);

// all four directions, with no spawn getting in the way (the board is nearly full)
function noRoom() { return 0; }
var row = game([2, 2, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]);
assert.strictEqual(Game.move(row, 'left', noRoom).cells[0], 4);
var m = Game.move(row, 'right', noRoom); assert.strictEqual(m.cells[3], 4); assert.strictEqual(m.score, 4);
var col = game([2, 0, 0, 0, 2, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]);
assert.strictEqual(Game.move(col, 'up', noRoom).cells[0], 4);
assert.strictEqual(Game.move(col, 'down', noRoom).cells[12], 4);

// nothing moves: no new game, no spawn
assert.strictEqual(Game.move(game([2, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]), 'left', noRoom), null);
assert.strictEqual(Game.move(game([2, 4, 8, 16, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]), 'left', seeded(1)), null);

// a move spawns one tile, reports the squares that changed, and leaves the old game alone
var before = game([2, 0, 0, 2, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]), snapshot = JSON.stringify(before);
var after = Game.move(before, 'left', seeded(9));
assert.strictEqual(JSON.stringify(before), snapshot, 'the game it was given is not changed');
assert.strictEqual(after.cells.filter(Boolean).length, 2, 'two tiles joined into one, one spawned');
after.changed.forEach(function (i) { assert(i >= 0 && i < 16); });
after.cells.forEach(function (v, i) { if (before.cells[i] !== v) { assert(after.changed.indexOf(i) >= 0, 'square ' + i + ' reported'); } });

// the tile count: every spawn is the only new tile, and the total of the tiles grows by it
var t = Game.make(seeded(2)), r = seeded(3), sum = function (c) { return c.reduce(function (a, b) { return a + b; }, 0); };
['left', 'down', 'right', 'up', 'left', 'down'].forEach(function (d) {
  var n = Game.move(t, d, r); if (!n) { return; }
  var grew = sum(n.cells) - sum(t.cells); assert(grew === 2 || grew === 4); t = n;
});

// winning and losing
var near = game([1024, 1024, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]);
var won = Game.move(near, 'left', seeded(4)); assert(won.won); assert(!won.over); assert.strictEqual(won.score, 2048);
var keep = Game.move(Game.clean(won), 'down', seeded(4)); assert(keep.won, 'keeps going after 2048, still marked won');
var end = game([2, 4, 2, 4, 4, 2, 4, 2, 2, 4, 2, 4, 2, 4, 2, 0]);
assert(Game.canMove(end.cells));
var rolls = [0, 0.95], last = Game.move(end, 'right', function () { return rolls.shift(); });   // the one free square, filled with a 4
assert(last, 'moves into the last gap');
assert(last.over && !Game.canMove(last.cells), 'full with no equal neighbours is over');
assert.strictEqual(Game.move(Game.clean(last), 'left', seeded(1)), null, 'nothing moves after the end');
assert(!Game.canMove([2, 4, 2, 4, 4, 2, 4, 2, 2, 4, 2, 4, 4, 2, 4, 2]));
assert(Game.canMove([2, 4, 2, 4, 4, 2, 4, 2, 2, 4, 2, 4, 4, 2, 2, 4]), 'two equal neighbours in a row');
assert(Game.canMove([2, 4, 2, 4, 4, 2, 4, 2, 2, 4, 2, 4, 2, 2, 4, 2].map(function (v, i) { return i === 12 ? 2 : v; })), 'two equal neighbours in a column');

// kept games are checked
assert(Game.valid(g)); assert(!Game.valid(null)); assert(!Game.valid({ cells: [2], score: 0 }));
assert(!Game.valid(game([3, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0])), 'a 3 is not a tile');
assert(!Game.valid(game([0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0], -4)));
assert.strictEqual(Game.clean({ cells: g.cells, score: 4, won: 'x', over: true, junk: 1 }).won, false);
console.log('ok');
