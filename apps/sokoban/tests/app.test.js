// node apps/sokoban/tests/app.test.js : the taps and the kept game, with the page, kit and storage stood in for.
var fs = require('fs'), path = require('path'), vm = require('vm'), assert = require('assert');
var dir = path.join(__dirname, '..', 'static');
function read(f) { return fs.readFileSync(path.join(dir, f), 'utf8'); }

function boot(store) {
  var handlers = {}, said = [], box = { console: console, Math: Math, JSON: JSON }, state = { picking: null, page: null, drawn: 0, painted: [] };
  box.window = { addEventListener: function () {}, localStorage: { getItem: function (k) { return store.hasOwnProperty(k) ? store[k] : null; }, setItem: function (k, v) { store[k] = String(v); } } };
  box.Chrome = { bar:function (on) { state.barBack = on; } };
  box.Kit = { on: function (n, fn) { handlers[n] = fn; }, start: function () {}, quit: function () { state.quit = true; }, $: function () { return {}; } };
  vm.createContext(box);
  ['levels.js', 'xsb.js', 'game.js', 'path.js', 'save.js', 'progress.js', 'picker.js'].forEach(function (f) { vm.runInContext(read(f), box); });
  box.SAID = said; box.STATE = state;
  vm.runInContext('var View = { board: function () { STATE.drawn++; }, paint: function (g, i) { STATE.painted.push(i); }, say: function (t) { SAID.push(t); },' +
    ' text: function (id, t) { STATE[id] = t; }, picking: function (on) { STATE.picking = on; }, page: function (n) { STATE.page = n; } };', box);
  vm.runInContext(read('app.js'), box);
  function el(attrs) { return { getAttribute: function (a) { return attrs[a]; } }; }
  return { tap: function (n, attrs) { handlers[n](el(attrs || {})); }, said: said, state: state, box: box,
           last: function () { return said[said.length - 1]; } };
}
var U = 0, R = 1, D = 2, L = 3, store = {};

// level 1 (6 x 7): the player at (2,3) beside a box on a goal at (1,3), the other box at (3,4)
var a = boot(store);
assert(/^1\/155/.test(a.last()) && /0 moves/.test(a.last()));
a.tap('dir', { 'data-d': U }); assert(/1 move /.test(a.last()));
a.tap('dir', { 'data-d': U }); a.tap('dir', { 'data-d': U }); assert(a.last() === 'Blocked.', 'a wall in the way');
// tap-to-walk: back to (2,3) then over to (4,3)
a.state.painted.length = 0;
a.tap('square', { 'data-i': String(3 * 6 + 4) }); assert(/moves/.test(a.last()));
assert(a.state.painted.length > 0 && a.state.painted.length <= 8, 'only the squares touched are painted');
a.tap('square', { 'data-i': String(0) }); assert(/outside/.test(a.last()));
a.tap('undo'); assert(/2 moves/.test(a.last()), 'undo takes a whole walk back at once'); a.tap('undo'); a.tap('undo');
assert(/0 moves/.test(a.last()));
assert.strictEqual(JSON.parse(store['sokoban.game']).moves, '');

// RESTART asks once
a.tap('dir', { 'data-d': D }); a.tap('fresh'); assert.strictEqual(a.state.fresh, 'SURE?');
a.tap('fresh'); assert.strictEqual(a.state.fresh, 'RESTART'); assert(/0 moves/.test(a.last()));

// solve level 1 by script: kept as best, and the next launch starts on level 2
var solve = require('./solver.js'), X = require('../static/xsb.js'), M = require('../static/levels.js');
var letters = solve(X.parse(M[0].x), 20000), ds = { u: U, r: R, d: D, l: L };
assert(letters);
letters.split('').forEach(function (c) { a.tap('dir', { 'data-d': ds[c.toLowerCase()] }); });
assert(/^Solved in \d+ moves \(best\)/.test(a.last()), a.last());
assert.deepStrictEqual(JSON.parse(store['sokoban.best']), { 1: letters.length });
a.tap('dir', { 'data-d': U }); assert(/^Solved/.test(a.last()), 'a solved board takes no more moves');
var b = boot(store);
assert(/Solved in/.test(b.last()), 'the solved position was kept');
b.tap('next'); assert(/^2\/155/.test(b.last()));
b.tap('dir', { 'data-d': U }); var c = boot(store); assert(/^2\/155/.test(c.last()) && /1 move /.test(c.last()), 'a game under way resumes');

// the picker: open, a level, pages
c.tap('levels'); assert.strictEqual(c.state.picking, true); assert.strictEqual(c.state.page, 0);
c.tap('pagenext'); assert.strictEqual(c.state.page, 1); c.tap('pageprev'); c.tap('pageprev'); assert.strictEqual(c.state.page, 3, 'pages wrap');
c.tap('level', { 'data-n': '99' }); assert.strictEqual(c.state.picking, false); assert(/^100\/155/.test(c.last()));
c.tap('levels'); assert.strictEqual(c.state.page, 2); c.tap('back'); assert.strictEqual(c.state.picking, false);
c.tap('prev'); c.tap('prev'); assert(/^98\//.test(c.last()));
var w = boot({}); w.tap('prev'); assert(/^155\//.test(w.last()), 'previous wraps to the end');
w.tap('next'); assert(/^1\//.test(w.last()), 'next wraps to the start');

// a damaged kept game starts fresh; with no game kept it starts on the first unsolved level
var d = boot({ 'sokoban.game': '{"level":3,"moves":"zzz"}' }); assert(/^4\/155/.test(d.last()) && /0 moves/.test(d.last()));
var e = boot({ 'sokoban.best': '{"1":10,"2":10}' }); assert(/^3\/155/.test(e.last()));
// a box tap: level 1, the box at (3,4) pushed from beside
var f = boot({}); f.tap('square', { 'data-i': String(4 * 6 + 3) }); assert(/box|push|side/.test(f.last()) || /push/.test(f.last()));
a.tap('close'); assert(a.state.quit);
console.log('ok');
