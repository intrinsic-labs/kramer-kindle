// node apps/sokoban/tests/game.test.js : steps, pushes, blocked pushes, winning, undo, replay.
var assert = require('assert'), Xsb = require('../static/xsb.js'), Game = require('../static/game.js');
var U = 0, R = 1, D = 2, L = 3;
function lv(rows) { return Xsb.parse(rows.join('\n')); }
function at(g, x, y) { return y * g.cols + x; }

//  #####
//  #@$.#
//  #####
var g = Game.make(lv(['#####', '#@$.#', '#####']));
assert.strictEqual(g.player, at(g, 1, 1)); assert(!Game.won(g));
assert.deepStrictEqual(Game.step(g, U), [], 'a wall blocks a step');
assert.strictEqual(g.moves, 0);
assert.strictEqual(Game.can(g, R), 'push'); assert.strictEqual(Game.can(g, L), '');
var changed = Game.step(g, R);
assert.deepStrictEqual(changed.slice().sort(), [at(g, 1, 1), at(g, 2, 1), at(g, 3, 1)].sort(), 'player, its new square and the box');
assert(g.boxes[at(g, 3, 1)] && !g.boxes[at(g, 2, 1)]); assert.strictEqual(g.player, at(g, 2, 1));
assert.strictEqual(g.moves, 1); assert.strictEqual(g.pushes, 1); assert(Game.won(g), 'the box is on the goal');
assert.strictEqual(Game.can(g, R), '', 'a box against the wall does not move');
assert.deepStrictEqual(Game.step(g, R), []);
assert.strictEqual(Game.record(g), 'R');

// undo puts everything back, and a blocked push costs nothing
var back = Game.undo(g);
assert(back.length >= 3); assert.strictEqual(g.player, at(g, 1, 1)); assert(g.boxes[at(g, 2, 1)] && !g.boxes[at(g, 3, 1)]);
assert.strictEqual(g.moves, 0); assert.strictEqual(g.pushes, 0); assert(!Game.won(g));
assert.deepStrictEqual(Game.undo(g), [], 'nothing to undo at the start');

// two boxes in a row cannot be pushed; a box cannot be pushed into a wall
var b = Game.make(lv(['######', '#@$$.#', '######']));
assert.strictEqual(Game.can(b, R), '', 'a box behind a box');
var w = Game.make(lv(['####', '#@$#', '#.$#', '####']));
assert.strictEqual(Game.can(w, R), '', 'a box before a wall');
assert.strictEqual(Game.can(w, D), 'walk');

// unlimited undo, and a linked walk is taken back whole
var big = Game.make(lv(['#######', '#     #', '# $@. #', '#     #', '#######']));
var i; for (i = 0; i < 6; i++) { Game.step(big, i % 2 ? U : D); Game.step(big, i % 2 ? D : U); }
assert.strictEqual(big.moves, 12);
Game.step(big, L, false); Game.step(big, U, true); Game.step(big, R, true);
assert.strictEqual(big.moves, 15);
Game.undo(big); assert.strictEqual(big.moves, 12, 'the walk of three comes back as one');
var n = 0; while (Game.undo(big).length) { n++; } assert.strictEqual(n, 12); assert.strictEqual(big.player, at(big, 3, 2)); assert.strictEqual(big.moves, 0);

// winning needs every box home; a level with no boxes is never won
var two = Game.make(lv(['######', '#@$ .#', '# $ .#', '######']));
Game.step(two, R); Game.step(two, R); assert(!Game.won(two), 'one of two');
// replay: letters, upper case for pushes; a bad letter or a blocked move gives null
var level = lv(['#####', '#@$.#', '#####']);
var r = Game.replay(level, 'R'); assert(r && Game.won(r));
assert(Game.replay(level, '') && Game.replay(level, '').moves === 0);
assert.strictEqual(Game.replay(level, 'u'), null); assert.strictEqual(Game.replay(level, 'x'), null); assert.strictEqual(Game.replay(level, 'RR'), null);
assert.strictEqual(Game.record(Game.replay(level, 'r')), 'R', 'the record says which moves pushed');
// the level itself is not changed by playing
assert(level.boxes[at(g, 2, 1)] && level.player === at(g, 1, 1));
console.log('ok');
