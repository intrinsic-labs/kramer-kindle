// node apps/sokoban/tests/path.test.js : walking to a square and pushing a tapped box.
var assert = require('assert'), Xsb = require('../static/xsb.js'); global.Game = require('../static/game.js'); var Path = require('../static/path.js'), Game = global.Game;
function mk(rows) { return Game.make(Xsb.parse(rows.join('\n'))); }
function play(g, dirs) { dirs.forEach(function (d) { assert(Game.step(g, d).length, 'step ' + d); }); }
var U = 0, R = 1, D = 2, L = 3;

var g = mk(['#######', '#@    #', '# ### #', '#   $.#', '#######']);
var to = 3 * 7 + 1, w = Path.walk(g, to);
assert(w && w.length === 2, 'shortest way down the left side');
play(g, w); assert.strictEqual(g.player, to); assert.strictEqual(g.pushes, 0);
assert.deepStrictEqual(Path.walk(g, g.player), [], 'already there');
assert.strictEqual(Path.walk(g, 0), null, 'a wall');
assert.strictEqual(Path.walk(g, 3 * 7 + 4), null, 'a box is not a place to walk to');

// never through a box: shut in by a box, a square past it is unreachable
var s = mk(['######', '#@$ .#', '######']);
assert.strictEqual(Path.walk(s, 1 * 6 + 3), null);
// a way round exists, and the path avoids the box
var o = mk(['#####', '#@$.#', '#   #', '#####']);
var around = Path.walk(o, 1 * 5 + 3); assert(around.length === 4); play(o, around); assert.strictEqual(o.pushes, 0);

// tapping a box: next to it, one push, from where the player stands
var p = mk(['######', '#@$ .#', '######']);
assert.deepStrictEqual(Path.pushes(p, 1 * 6 + 2), { walk: [], push: R });
// tapping a box that is not a box
assert.strictEqual(Path.pushes(p, 1 * 6 + 3), null);
// one way only: walk to its far side and push
var f = mk(['#######', '#  .  #', '# $   #', '#@    #', '#######']);
// box at (2,2): pushable from left (to right), above (down), right (left), below (up); the player's reach is everywhere = many
assert.deepStrictEqual(Path.pushes(f, 2 * 7 + 2), { many: true });
var one = mk(['######', '#@ $.#', '######']);   // box at (3,1): pushed right only, walk to (2,1)
var way = Path.pushes(one, 1 * 6 + 3); assert.deepStrictEqual(way, { walk: [R], push: R });
play(one, way.walk.concat([way.push])); assert(Game.won(one));
// a box that cannot be pushed: against the wall, or no free square beyond
var stuck = mk(['#####', '#@ $#', '#####']);
assert.strictEqual(Path.pushes(stuck, 1 * 5 + 3), null);
// where the player stands beside it wins over other sides
var near = mk(['#######', '#     #', '#  $@ #', '#     #', '#.....#', '#######']);
assert.deepStrictEqual(Path.pushes(near, 2 * 7 + 3), { walk: [], push: L });
console.log('ok');
