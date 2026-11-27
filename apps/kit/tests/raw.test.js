var assert = require('assert'), world = require('./raw-world');
var w = world(), done = [], failed = [];
assert.equal(typeof w.ctx.Kit.raw, 'function', 'Kit owns quiet key recovery');
w.ctx.Kit.raw('POST', 8381, '/api/save?id=a', { text: 'draft' }, function (d) { done.push(d); }, function (s) { failed.push(s); });
assert.ok(w.requests[0].url.endsWith('&k=old'));
w.answer(w.requests[0], 403, { error: 'stale' });
assert.equal(failed.length, 0); assert.equal(w.scripts.length, 1); assert.equal(w.ctx.Kit.hasKey(), false);
w.key('new key');
assert.ok(w.requests[1].url.endsWith('&k=new%20key'));
assert.equal(w.requests[1].body, w.requests[0].body);
w.answer(w.requests[1], 200, { saved: true });
assert.equal(done[0].saved, true); assert.equal(failed.length, 0);
assert.deepStrictEqual(w.elements, {}, 'raw requests never touch notice/busy UI');

w = world(); failed = [];
w.ctx.Kit.raw('POST', 8381, '/api/save', {}, null, function (s) { failed.push(s); });
w.answer(w.requests[0], 403, {}); w.key('fresh'); w.answer(w.requests[1], 403, {});
assert.deepStrictEqual(failed, [403]); assert.equal(w.requests.length, 2); assert.equal(w.scripts.length, 1, 'one rekey only');

w = world(); var h = w.ctx.Kit.raw('GET', 8379, '/api/wait', null, function () { assert.fail('aborted callback'); });
w.answer(w.requests[0], 403, {}); h.abort(); w.key('fresh');
assert.equal(w.requests.length, 1, 'abort cancels the queued retry');

w = world(); delete w.ctx.RELAY_KEY;
h = w.ctx.Kit.raw('GET', 8381, '/api/prefs', null, function () { assert.fail('timed out callback'); }, function (s) { assert.equal(s, 0); }, { timeout: 60000 });
assert.equal(w.requests.length, 0, 'wait for initial key');
w.timers.filter(function (t) { return t.ms === 60000 && !t.off; })[0].fn(); w.key('fresh');
assert.equal(w.requests.length, 0, 'deadline cancels even a key wait');

w = world(); failed = [];
w.ctx.Kit.raw('POST', 8381, '/api/save', {}, null, function (s) { failed.push(s); });
w.answer(w.requests[0], 0, null);
assert.deepStrictEqual(failed, [0]); assert.equal(w.requests.length, 1, 'unanswered writes are never retried');
console.log('raw: rekey, bounded retry, cancellation, key wait deadline, ambiguous write checks passed');

w = world(); done = [];
w.ctx.XMLHttpRequest = function () {
  this.open = function (m, u, async) { assert.equal(async, false); };
  this.send = function () { this.readyState = 4; this.status = 200; this.responseText = '{"font":"large"}'; };
};
w.ctx.Kit.raw('GET', 8381, '/api/prefs', null, function (d) { done.push(d.font); }, null, { sync: true });
assert.deepStrictEqual(done, ['large'], 'sync prefs delivered before raw returns even without an event');

w = world(); done = [];
w.ctx.Kit.raw('GET', 8381, '/api/prefs', null, function (d) { done.push(d); });
w.ctx.RELAY_KEY = 'already-new';
w.answer(w.requests[0], 403, {});
assert.equal(w.scripts.length, 0, 'late refusal cannot invalidate an already refreshed key');
assert.ok(w.requests[1].url.endsWith('k=already-new'));
w.answer(w.requests[1], 200, {}); assert.equal(done.length, 1);
console.log('raw: synchronous prefs and concurrent refresh checks passed');
