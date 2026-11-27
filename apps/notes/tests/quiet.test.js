var assert = require('assert'), world = require('../../kit/tests/raw-world');
var w = world(), saved = [], failures = [];
w.load('apps/notes/static/quiet.js');
w.ctx.Quiet.send('POST', '/api/save', { id: 'throwaway', text: 'warm draft' }, function (d) { saved.push(d); }, function (status, d) { failures.push([status, d]); });
w.answer(w.requests[0], 403, { error: 'This page is out of date' });
assert.equal(failures.length, 0, 'old-key refusal never reaches the editor or opens the out-of-date notice');
assert.equal(w.scripts.length, 1, 'autosave asks for key.js without user action');
w.key('new');
assert.equal(w.requests.length, 2); assert.ok(w.requests[1].url.endsWith('?k=new'));
assert.equal(w.requests[1].body, w.requests[0].body, 'the pending draft survives');
w.answer(w.requests[1], 200, { id: 'throwaway' });
assert.equal(saved[0].id, 'throwaway'); assert.equal(failures.length, 0);
assert.deepStrictEqual(w.elements, {}, 'quiet save never paints notice or busy UI');

w = world(); w.load('apps/notes/static/quiet.js'); failures = [];
w.ctx.Quiet.send('POST', '/api/save', {}, null, function (s, d) { failures.push([s, d]); });
w.answer(w.requests[0], 403, { error: 'old' }); w.key('new');
w.answer(w.requests[1], 403, { error: 'still refused' });
assert.equal(failures.length, 1); assert.equal(failures[0][0], 403); assert.equal(failures[0][1].error, 'still refused', 'editor keeps NOT SAVED and the final error');

w = world(); w.load('apps/notes/static/quiet.js'); failures = [];
w.ctx.Quiet.send('POST', '/api/save', {}, function () { assert.fail('late answer'); }, function (s) { failures.push(s); });
w.timers.filter(function (t) { return t.ms === 60000 && !t.off; })[0].fn();
w.answer(w.requests[0], 200, {}); assert.deepStrictEqual(failures, [0], 'minute deadline ignores a late answer');
console.log('Notes quiet autosave: warm key recovery, final failure, and deadline passed');
