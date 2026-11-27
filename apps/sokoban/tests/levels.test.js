// node apps/sokoban/tests/levels.test.js : every level of the set is sound, and the first ones solve.
var assert = require('assert'), Xsb = require('../static/xsb.js'), Microban = require('../static/levels.js'), solve = require('./solver.js'), Game = require('../static/game.js');
assert.strictEqual(Microban.length, 155);
var widest = 0, tallest = 0;
Microban.forEach(function (m, n) {
  var l = Xsb.parse(m.x);
  assert.deepStrictEqual(Xsb.problems(l), [], 'level ' + (n + 1));
  assert(!m.t || typeof m.t === 'string');
  if (l.cols > widest) { widest = l.cols; } if (l.rows > tallest) { tallest = l.rows; }
});
assert.strictEqual(widest, 30); assert.strictEqual(tallest, 17);
// solver check, small levels only (the search is breadth-first)
var solved = 0;
Microban.slice(0, 40).forEach(function (m, n) {
  var l = Xsb.parse(m.x), s = solve(l, 40000), g;
  if (s === null) { return; }
  g = Game.replay(l, s); assert(g && Game.won(g), 'solution of level ' + (n + 1) + ' wins');
  solved++;
});
assert(solved >= 30, 'the solver finds ' + solved + ' of the first 40');
console.log('ok, ' + solved + ' of the first 40 solved by the test solver');
