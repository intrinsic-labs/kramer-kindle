// node apps/game2048/tests/app.test.js : the buttons, undo and what is kept, with the page and kit stood in for.
var fs = require('fs'), path = require('path'), vm = require('vm'), assert = require('assert');
var dir = path.join(__dirname, '..', 'static');
function read(f) { return fs.readFileSync(path.join(dir, f), 'utf8'); }

function boot(store, rolls) {
  var handlers = {}, seen = { scores: null, undo: null, said: '', swipe: null };
  var box = { console: { log: function () {} }, Date: Date, JSON: JSON };
  var n = rolls || 1;
  box.Math = Object.create(Math); box.Math.random = function () { n = (n * 16807) % 2147483647; return (n - 1) / 2147483646; };
  box.window = { localStorage: { getItem: function (k) { return store.hasOwnProperty(k) ? store[k] : null; }, setItem: function (k, v) { store[k] = String(v); } } };
  box.Kit = { $: function () { return {}; }, on: function (name, fn) { handlers[name] = fn; }, start: function () {}, quit: function () {} };
  box.Swipe = { recent: function () { return false; }, listen: function (fn) { seen.swipe = fn; } };
  box.View = { build: function () {}, board: function (c) { seen.cells = c.slice(); }, say: function (t) { seen.said = t; },
               scores: function (s, b) { seen.scores = [s, b]; }, undo: function (can) { seen.undo = can; } };
  vm.createContext(box);
  vm.runInContext(read('game.js') + '\n' + read('save.js'), box);
  vm.runInContext(read('app.js'), box);
  return { tap: function (name) { handlers[name](); }, seen: seen, box: box };
}
function same(x, y, m) { assert.strictEqual(JSON.stringify(x), JSON.stringify(y), m); }
function differ(x, y) { assert.notStrictEqual(JSON.stringify(x), JSON.stringify(y)); }
function sum(c) { return c.reduce(function (a, b) { return a + b; }, 0); }
function move(a) { var before = JSON.stringify(a.seen.cells); ['left', 'up', 'right', 'down'].some(function (d) { a.tap(d); return JSON.stringify(a.seen.cells) !== before; }); }

var store = {}, a = boot(store);
assert.strictEqual(a.seen.cells.filter(Boolean).length, 2, 'a first visit starts a game');
assert.strictEqual(a.seen.undo, false, 'nothing to take back yet');
var start = a.seen.cells.slice();
move(a);
differ(a.seen.cells, start);
assert.strictEqual(a.seen.undo, true);
var moved = a.seen.cells.slice();
a.tap('undo');
same(a.seen.cells, start, 'UNDO brings the board back');
assert.strictEqual(a.seen.undo, false, 'only one move can be taken back');
a.tap('undo');
same(a.seen.cells, start);

// kept across launches, with the move that can be taken back
move(a); var played = a.seen.cells.slice();
var b = boot(store, 99);
same(b.seen.cells, played, 'the next launch resumes the same board');
assert.strictEqual(b.seen.undo, true);
b.tap('undo'); same(b.seen.cells, start);

// the best score outlasts NEW
var c = boot(store); for (var i = 0; i < 60; i++) { move(c); }
var score = c.seen.scores[0]; assert(score > 0);
assert.strictEqual(c.seen.scores[1], score);
c.tap('fresh');
assert.strictEqual(c.seen.scores[0], 0); assert.strictEqual(c.seen.scores[1], score);
assert.strictEqual(c.seen.undo, false);
assert.strictEqual(boot(store).seen.scores[1], score);

// a damaged note is no saved game
store['2048.game'] = '{not json'; store['2048.best'] = 'x';
var d = boot(store); assert.strictEqual(d.seen.cells.filter(Boolean).length, 2); assert.strictEqual(d.seen.scores[1], 0);
store['2048.game'] = JSON.stringify({ game: { cells: [3], score: 0 } });
assert.strictEqual(boot(store).seen.cells.filter(Boolean).length, 2);

// a swipe moves like the arrow does
var e = boot({}); var s0 = JSON.stringify(e.seen.cells); ['left', 'up', 'right', 'down'].some(function (dir) { e.seen.swipe(dir); return JSON.stringify(e.seen.cells) !== s0; });
assert.notStrictEqual(JSON.stringify(e.seen.cells), s0);
console.log('ok');
