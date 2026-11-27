// node apps/sokoban/tests/progress.test.js : best counts and the kept game, with a fake localStorage.
var assert = require('assert'), store = {};
global.window = { localStorage: { getItem: function (k) { return store.hasOwnProperty(k) ? store[k] : null; }, setItem: function (k, v) { store[k] = String(v); } } };
global.Save = require('../static/save.js'); var Progress = require('../static/progress.js');

assert.deepStrictEqual(Progress.best(), {}); assert.strictEqual(Progress.resume(155), null);
assert.strictEqual(Progress.solved(3, 40), true); assert.strictEqual(Progress.solved(3, 52), false, 'worse is not kept');
assert.strictEqual(Progress.solved(3, 40), false, 'equal is not new'); assert.strictEqual(Progress.solved(3, 31), true);
Progress.solved(10, 8);
assert.deepStrictEqual(Progress.best(), { 3: 31, 10: 8 });
Progress.keep(4, 'urRd'); assert.deepStrictEqual(Progress.resume(155), { level: 4, moves: 'urRd' });
assert.strictEqual(Progress.resume(4), null, 'a level past the end of the set');
// damaged notes are none, and bad entries are dropped
store['sokoban.game'] = '{nope'; assert.strictEqual(Progress.resume(155), null);
store['sokoban.game'] = '{"level":"x","moves":""}'; assert.strictEqual(Progress.resume(155), null);
store['sokoban.best'] = '{"1":12,"2":-3,"3":"a","4":2.5}'; assert.deepStrictEqual(Progress.best(), { 1: 12 });
store['sokoban.best'] = 'null'; assert.deepStrictEqual(Progress.best(), {});
global.window.localStorage.setItem = function () { throw new Error('full'); };
Progress.keep(1, 'u'); assert.strictEqual(Progress.solved(1, 5), true, 'a write that fails does not stop the game');
console.log('ok');
