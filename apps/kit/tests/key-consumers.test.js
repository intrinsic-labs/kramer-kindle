var assert = require('assert'), world = require('./raw-world');
['notes'].forEach(function (app) {
  var w = world();
  w.load('apps/' + app + '/static/prefs.js');
  assert.equal(w.requests[0].async, false, 'first preferences read stays synchronous');
  w.answer(w.requests[0], 403, {});
  w.ctx.Prefs.set('font', 'chosen');
  w.key('fresh');
  var reads = w.requests.filter(function (x) { return x.method === 'GET'; });
  w.answer(reads[1], 200, { font: 'old', other: true });
  assert.equal(w.ctx.Prefs.get('font'), 'chosen', 'late prefs never overwrite a local setting');
  assert.equal(w.ctx.Prefs.get('other'), true);
  var writes = w.requests.filter(function (x) { return x.method === 'POST'; });
  assert.ok(writes[0].url.endsWith('k=fresh'), 'queued setting uses refreshed key');
});
