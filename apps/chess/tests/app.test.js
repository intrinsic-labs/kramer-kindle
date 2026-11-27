/* node apps/chess/tests/app.test.js : the taps and the kept settings, with the page, kit and timers stood in for. */
var fs = require('fs'), path = require('path'), vm = require('vm'), assert = require('assert');
var dir = path.join(__dirname, '..', 'static');
function read(f) { return fs.readFileSync(path.join(dir, f), 'utf8'); }

function boot(store) {
  var handlers = {}, said = [], timers = [], els = {};
  var box = { console: { log: function () {} }, Date: Date, Math: Math, JSON: JSON };
  box.window = { localStorage: { getItem: function (k) { return store.hasOwnProperty(k) ? store[k] : null; },
                                 setItem: function (k, v) { store[k] = String(v); }, removeItem: function (k) { delete store[k]; } } };
  box.setTimeout = function (fn, ms) { timers.push({ fn: fn, ms: ms }); };
  box.Kit = { $: function (id) { return els[id] || (els[id] = { innerHTML: '', className: '', style: {}, getAttribute: function () { return null; }, setAttribute: function () {} }); },
              on: function (n, fn) { handlers[n] = fn; }, start: function () {}, quit: function () {} };
  vm.createContext(box);
  vm.runInContext(read('engine.js') + '\n' + read('game.js') + '\n' + read('save.js') + '\n' + read('prefs.js') + '\n' +
    'var View = { build: function () {}, board: function () {}, say: function (t) { SAID.push(t); }, text: function () {}, seg: function () {}, show: function () {}, square: function (a) { return a; } };', box);
  box.SAID = said;
  vm.runInContext(read('app.js'), box);
  function run() { var t; while ((t = timers.shift())) { t.fn(); } }
  return { tap: function (n, at, kind) { handlers[n]({ getAttribute: function (a) { return a === 'data-at' ? String(at) : kind; } }); },
           box: box, said: said, timers: timers, run: run, handlers: handlers };
}
function sq(name) { return (Number(name[1]) - 1) * 8 + 'abcdefgh'.indexOf(name[0]); }
function last(a) { return a[a.length - 1]; }

// kept settings outlast a fresh board and a finished game
var store = {}, a = boot(store);
a.tap('solo'); a.tap('level'); a.tap('level');
var p = JSON.parse(store['chess.prefs']);
assert(p.solo === true && p.level === 2);
assert(!store['chess.game']);                       // no moves yet, no game kept
var b = boot(store);
assert.strictEqual(last(b.said).indexOf('White to move'), 0);
b.tap('side');                                      // solo: choose black
assert.strictEqual(JSON.parse(store['chess.prefs']).black, true);
store['chess.prefs'] = '{not json';                 // a damaged note is no settings, not a crash
boot(store);

// UNDO and a stray tap during the promotion question only withdraw it
store = {}; a = boot(store);
var line = 'e2e4 a7a6 e4e5 d7d5 e5d6 a6a5 d6c7 a5a4'.split(' ');
line.forEach(function (m) { a.tap('square', sq(m.slice(0, 2))); a.tap('square', sq(m.slice(2))); });
a.tap('square', sq('c7')); a.tap('square', sq('b8'));
assert.strictEqual(last(a.said), 'Promote the pawn to&hellip;');
a.tap('undo');
assert.strictEqual(last(a.said).indexOf('White to move'), 0);
assert(JSON.parse(store['chess.game']).moves.length === 8, 'no move was taken back');
a.tap('square', sq('c7')); a.tap('square', sq('b8'));
a.tap('square', sq('h4'));                          // somewhere else
assert.strictEqual(last(a.said).indexOf('White to move'), 0);
a.tap('square', sq('c7')); a.tap('square', sq('b8')); a.tap('promote', 0, 'knight');
assert(JSON.parse(store['chess.game']).moves.length === 9);

// the Kindle's search: taps made meanwhile lapse, and a refused reply is said
store = {}; a = boot(store);
a.tap('solo');
a.tap('square', sq('e2')); a.tap('square', sq('e4'));       // thinking begins
assert.strictEqual(last(a.said), 'The Kindle is thinking&hellip;');
a.timers.shift().fn();                                      // the search ends
var n = JSON.parse(store['chess.game']).moves.length;
assert.strictEqual(n, 2);
a.tap('square', sq('d2')); a.tap('square', sq('d4'));       // queued taps arrive straight after
assert.strictEqual(JSON.parse(store['chess.game']).moves.length, 2, 'queued taps are ignored');
a.run();                                                    // the guard lifts
a.tap('square', sq('d2')); a.tap('square', sq('d4'));
assert.strictEqual(JSON.parse(store['chess.game']).moves.length, 3);

store = {}; a = boot(store);
a.tap('solo'); a.box.Game.reply = function () { return false; };
a.tap('square', sq('e2')); a.tap('square', sq('e4')); a.timers.shift().fn();
assert.strictEqual(last(a.said), 'The Kindle could not move. Tap UNDO or NEW.');

// resuming says so first, then replays
store['chess.game'] = '{"moves":' + JSON.stringify([{from:12,to:28,kind:'queen'}]) + '}';
a = boot(store);
assert.strictEqual(last(a.said), 'Resuming the game&hellip;');
a.run();
assert(/resumed|move/.test(last(a.said)));
console.log('ok');
