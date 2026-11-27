/* Shared hold polling: real script, controlled XHR, clock and lifecycle. */
var assert = require('assert'), fs = require('fs'), vm = require('vm');
var requests = [], timers = [], hides = [], shows = [], held = [], clock = 1000;
function XHR() { requests.push(this); }
XHR.prototype.open = function (method, url) { this.url = url; };
XHR.prototype.send = function () {};
function DateStub() {}
DateStub.prototype.getTime = function () { return clock; };
var element = {}, point;
var ctx = { XMLHttpRequest: XHR, Date: DateStub, window: { innerHeight: 1348 },
  document: { elementFromPoint: function (x, y) { point = [x, y]; return element; } },
  Kit: { onHide: function (fn) { hides.push(fn); }, onShow: function (fn) { shows.push(fn); } },
  setTimeout: function (fn, delay) { timers.push({ fn: fn, delay: delay }); } };
vm.createContext(ctx); vm.runInContext(fs.readFileSync('apps/kit/hold.js', 'utf8'), ctx);
function answer(status, body) {
  var x = requests[requests.length - 1];
  x.status = status; x.responseText = body; x.readyState = 4; x.onreadystatechange();
}
function next() { timers.shift().fn(); }
ctx.Hold.start(function (el, x, y) { held.push([el, x, y]); });
assert.equal(requests[0].url, '/api/hold');
answer(200, '{"kind":"hold","x":300,"y":700}');
assert.deepEqual(point, [300, 600]); assert.deepEqual(held, [[element, 300, 600]]);
assert.equal(ctx.Hold.swallowed(), true);
clock = 2499; assert.equal(ctx.Hold.swallowed(), true);
clock = 2500; assert.equal(ctx.Hold.swallowed(), false);
next(); answer(200, '{"kind":"drag","x":400,"y":700}');
assert.equal(held.length, 1); assert.equal(ctx.Hold.swallowed(), true);
next(); hides[0](); answer(200, '{"kind":"hold","x":1,"y":2}');
assert.equal(held.length, 1); assert.equal(timers.length, 0);
shows[0](); answer(500, 'bad'); assert.equal(timers[0].delay, 3000);
next(); answer(200, '{}'); assert.equal(held.length, 1);
hides[0](); next();
ctx.Hold.start(function () {}, { base: 'http://127.0.0.1:8377' });
assert.equal(requests[requests.length - 1].url, 'http://127.0.0.1:8377/api/hold');
answer(200, '{}'); hides[1](); next();
var refused = 0;
ctx.Hold.start(function () {}, { url: function () { return 'keyed'; }, refused: function () { refused++; } });
assert.equal(requests[requests.length - 1].url, 'keyed');
answer(403, '{}'); assert.equal(refused, 1);
console.log('shared hold: ok');
/* Bible's authenticated poll uses Kit's URL and key refresh, still plain XHR. */
var world = require('./raw-world'), w = world();
w.ctx.Kit.onHide = function () {}; w.ctx.Kit.onShow = function () {};
w.load('apps/kit/hold.js');
w.ctx.Hold.start(function () {}, {
  url: function () { return w.ctx.Kit.keyedUrl(8383, '/api/hold'); }, refused: w.ctx.Kit.refreshKey
});
assert.ok(w.requests[0].url.endsWith('/api/hold?k=old'));
w.answer(w.requests[0], 403, {});
assert.equal(w.ctx.Kit.hasKey(), false);
w.key('fresh');
w.timers.filter(function (t) { return t.ms === 3000 && !t.off; })[0].fn();
assert.ok(w.requests[1].url.endsWith('/api/hold?k=fresh'));
w.answer(w.requests[1], 200, {});
console.log('Bible hold rekeys through Kit: ok');
