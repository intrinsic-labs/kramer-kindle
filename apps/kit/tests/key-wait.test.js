var assert = require('assert'), fs = require('fs'), vm = require('vm');
var timers = [], requests = [], elapsed = 0, scripts = 0;
var ctx = {
  window: {}, document: { getElementById: function () { return {}; },
    createElement: function () { return {}; }, getElementsByTagName: function () {
      return [{ appendChild: function (s) { scripts++; if (s.onerror) { s.onerror(); } } }];
    } },
  XMLHttpRequest: function () { requests.push(this); this.open = function (m, u) { this.url = u; }; this.send = function () {}; },
  setTimeout: function (f, ms) { timers.push([f, ms]); }, clearTimeout: function () {}
};
vm.createContext(ctx); vm.runInContext(fs.readFileSync('apps/kit/kit.js', 'utf8'), ctx);
ctx.Kit.call('GET', '/api/state', null, function () {});
while (elapsed < 270000) {
  assert.ok(timers.length, 'key wait must still be scheduled after two minutes');
  var t = timers.shift(); assert.ok(t[1] <= 5000, 'backoff is bounded'); elapsed += t[1]; t[0]();
}
assert.equal(requests.length, 0, 'never send an unkeyed request');
assert.ok(scripts > 50);
ctx.RELAY_KEY = 'finally-quiet'; timers.shift()[0]();
assert.equal(requests.length, 1); assert.ok(/k=finally-quiet/.test(requests[0].url));
console.log('key wait survives a 270 second write with bounded polling');

// Off the screen (retained behind the launcher) the wait slows to once a minute; back on it, it looks at once.
timers = []; requests = []; scripts = 0; delete ctx.RELAY_KEY;
var events = {};
ctx.window = { kindle: null, addEventListener: function (n, fn) { events[n] = fn; } };
ctx.document.addEventListener = function () {}; ctx.document.body = {};
vm.runInContext(fs.readFileSync('apps/kit/kit.js', 'utf8'), ctx);
ctx.Kit.start(8381);
ctx.Kit.call('GET', '/api/state', null, function () {});
assert.ok(timers.length && timers[timers.length - 1][1] <= 5000, 'visible: the usual pace');
events.blur();
timers.pop()[0]();
assert.equal(timers[timers.length - 1][1], 60000, 'hidden: once a minute, not every five seconds');
var before = scripts;
events.focus();
assert.equal(scripts, before + 1, 'shown again: looks for the key at once');
assert.ok(timers[timers.length - 1][1] <= 5000, 'and back to the visible pace');
console.log('key wait slows while hidden and resumes on show');
