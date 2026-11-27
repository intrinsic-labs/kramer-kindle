// node apps/mines/tests/board.test.js
var assert = require('assert'), Board = require('../static/board.js');
function seeded(n) { return function () { n = (n * 16807) % 2147483647; return (n - 1) / 2147483646; }; }
var b = Board.make(9, 9, 10), first = Board.open(b, 40, seeded(7));
assert(first.length > 1, 'the first dig opens an area');
assert.strictEqual(b.cells.filter(function (c) { return c.mine; }).length, 10);
Board.around(b, 40).concat([40]).forEach(function (i) { assert(!b.cells[i].mine, 'no mine at or beside the first dig'); });
b.cells.forEach(function (c, i) {
  assert.strictEqual(c.near, Board.around(b, i).filter(function (n) { return b.cells[n].mine; }).length);
});
var shut = b.cells.map(function (c, i) { return i; }).filter(function (i) { return !b.cells[i].open && !b.cells[i].mine; });
assert.deepStrictEqual(Board.flag(b, shut[0]), [shut[0]]);
assert.deepStrictEqual(Board.open(b, shut[0]), [], 'a flagged square does not open');
Board.flag(b, shut[0]);
shut.forEach(function (i) { Board.open(b, i); });
assert.strictEqual(b.over, 'won');
var l = Board.make(9, 9, 10); Board.open(l, 0, seeded(3));
var mine = l.cells.map(function (c, i) { return i; }).filter(function (i) { return l.cells[i].mine; })[0];
assert.strictEqual(Board.open(l, mine).length, 81); assert.strictEqual(l.over, 'lost'); assert.strictEqual(l.hit, mine);
assert.deepStrictEqual(Board.open(l, 80), [], 'nothing opens after the end');
var c = Board.make(9, 9, 10); Board.open(c, 40, seeded(11));
var num = c.cells.map(function (x, i) { return i; }).filter(function (i) { return c.cells[i].open && c.cells[i].near === 1; })[0];
assert.deepStrictEqual(Board.chord(c, num), [], 'no chord before the flags are down');
Board.around(c, num).forEach(function (n) { if (c.cells[n].mine) { Board.flag(c, n); } });
Board.chord(c, num);
Board.around(c, num).forEach(function (n) { assert(c.cells[n].open || c.cells[n].flag); });
assert.notStrictEqual(c.over, 'lost');
console.log('ok');
