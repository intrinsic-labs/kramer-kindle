/* A provisional opening owes a completed draw, including when its wait ends empty. */
var assert = require('assert'), world = require('./raw-world');
['same', 'failure', 'expiry'].forEach(function (ending) {
  var w = world(), k = w.ctx.Kit, paints = [], path = '/api/chat?thread=t&limit=20';
  var opening = path + '&opening=1&since=100', copy = { stamp: 'old', stale: true, provisional: true };
  k.load(path, function (d) { paints.push(d); k.screen(); }, false, null, false, opening);
  w.answer(w.requests[0], 200, copy);
  assert.strictEqual(paints.length, 1);
  var wait = w.requests[1];
  assert.ok(/wait=1&have=old/.test(wait.url));
  if (ending === 'expiry') {
    w.timers.filter(function (t) { return !t.off && t.ms === 60000; })[0].fn();
  } else { w.answer(wait, ending === 'failure' ? 502 : 200, { same: true }); }
  assert.strictEqual(w.requests.length, 3, ending + ': provisional wait must have a replacement');
  assert.ok(w.requests[2].url.indexOf(opening + '&fresh=1') >= 0, 'fresh read preserves the visit marker and history');
  assert.strictEqual(paints.length, 1, 'waiting itself does not repaint');
  w.answer(w.requests[2], 200, { stamp: 'old' });
  assert.strictEqual(paints.length, 2, 'same stamp still resolves provisional controls');
  assert.ok(!paints[1].provisional, 'Earlier can now be enabled');
  assert.strictEqual(w.requests.length, 3, 'one fallback, no request loop');
  // A completed stale copy may wait, but the identical replacement must not repaint.
  k.load(path, function (d) { paints.push(d); k.screen(); });
  w.answer(w.requests[3], 200, { stamp: 'old', stale: true });
  var before = paints.length;
  w.answer(w.requests[4], 200, { stamp: 'old' });
  assert.strictEqual(paints.length, before, 'identical completed answer does not repaint');
});
console.log('provisional load: same, failure and expiry resolve with one fresh read');
/* The fresh read that resolves a provisional opening can itself fail (a 502, or no answer in 60 s): it is asked
   again on a backing-off schedule while that screen stands, with the usual notice once, so the visit recovers
   once the Mac answers. Leaving the screen ends the retries. */
['failure', 'expiry'].forEach(function (ending) {
  [false, true].forEach(function (leave) {
    var w = world(), k = w.ctx.Kit, paints = [], path = '/api/chat?thread=t&limit=20';
    var opening = path + '&opening=1&since=100';
    k.load(path, function (d) { paints.push(d); k.screen(); }, false, null, false, opening);
    w.answer(w.requests[0], 200, { stamp: 'old', stale: true, provisional: true });
    w.answer(w.requests[1], 200, { same: true });
    var fresh = w.requests[2], due = w.timers.length;
    if (ending === 'expiry') { w.timers.filter(function (t) { return !t.off && t.ms === 60000; }).pop().fn(); }
    else { w.answer(fresh, 502, { error: 'Bad gateway' }); }
    var retry = w.timers.slice(due).filter(function (t) { return !t.off && t.ms !== 60000; });
    assert.strictEqual(retry.length, 1, ending + ': a failed fresh read schedules another');
    assert.ok(/noteClose/.test(w.elements.note.innerHTML || ''), ending + ': the failure shows the usual notice');
    if (leave) {
      k.moved(); retry[0].fn();
      assert.strictEqual(w.requests.length, 3, ending + ': leaving the screen ends the retries');
      return;
    }
    k.note(''); retry[0].fn();
    assert.strictEqual(w.requests.length, 4, ending + ': the retry asks again');
    assert.ok(w.requests[3].url.indexOf(opening + '&fresh=1') >= 0, 'the retry is the same fresh opening');
    w.answer(w.requests[3], 502, { error: 'Bad gateway' });
    var again = w.timers.filter(function (t) { return !t.off && t.ms !== 60000; }).pop();
    assert.ok(again.ms > retry[0].ms, 'a second failure backs off');
    assert.ok(!/noteClose/.test(w.elements.note.innerHTML || ''), 'the notice is shown once, not on every retry');
    again.fn();
    w.answer(w.requests[4], 200, { stamp: 'old' });
    assert.strictEqual(paints.length, 2, ending + ': the recovered answer resolves the provisional paint');
    assert.ok(!paints[1].provisional);
    assert.strictEqual(w.requests.length, 5, 'recovered: no further reads');
  });
});
console.log('provisional load: a failed fresh read retries until it answers, and stops when he leaves');
