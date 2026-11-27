// node apps/sokoban/tests/xsb.test.js
var assert = require('assert'), Xsb = require('../static/xsb.js');
var l = Xsb.parse('####\n# .#\n#  ###\n#*@  #\n#  $ #\n#  ###\n####');
assert.strictEqual(l.cols, 6); assert.strictEqual(l.rows, 7);
assert.strictEqual(l.player, 3 * 6 + 2); assert.strictEqual(l.players, 1);
assert.strictEqual(Xsb.count(l.boxes), 2); assert.strictEqual(Xsb.count(l.goals), 2);
assert(l.boxes[4 * 6 + 3], 'a $ is a box'); assert(l.boxes[3 * 6 + 1] && l.goals[3 * 6 + 1], 'a * is a box on a goal');
assert(l.walls[0] && !l.walls[6 + 1]);
assert.deepStrictEqual(Xsb.problems(l), []);
assert(!l.floor[0] && l.floor[6 + 1], 'floor is what the walls enclose');
// + is the player on a goal, - and _ are floor, ragged rows are padded, CRLF is fine
var p = Xsb.parse('#####\r\n#+$-#\r\n#_###\r\n####');
assert(p.goals[6] && p.player === 6 && p.cols === 5 && p.rows === 4);
assert.deepStrictEqual(Xsb.problems(p), []);
// what is wrong with a level
assert.deepStrictEqual(Xsb.problems(Xsb.parse('####\n#@$#\n####')), ['1 boxes, 0 goals']);
assert(Xsb.problems(Xsb.parse('####\n#$.#\n####')).indexOf('0 players') >= 0);
assert(Xsb.problems(Xsb.parse('#####\n#@$.#\n#@  #\n#####')).indexOf('2 players') >= 0);
assert(Xsb.problems(Xsb.parse('####\n#@$.\n####')).indexOf('walls not closed') >= 0, 'a gap in the walls');
assert(Xsb.problems(Xsb.parse('####\n#@x.#\n####')).indexOf('1 unknown characters') >= 0);
assert(Xsb.problems(Xsb.parse('#####\n#@ .#\n#####')).indexOf('no boxes') >= 0);
console.log('ok');
