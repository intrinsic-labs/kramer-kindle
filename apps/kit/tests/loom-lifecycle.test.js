var assert = require('assert'), fs = require('fs'), vm = require('vm');
var hide, show, requests = [], timers = {}, serial = 0, elements = {}, quitCount = 0, closeLoom;
var ctx = { Kit: { start: function () {}, onHide: function (f) { hide = f; }, onShow: function (f) { show = f; }, quit: function () { quitCount++; } },
  KitMenu: {close:function () {}}, LoomChrome: {init:function (o) { closeLoom = o.quit; }},
  document: { body: {}, getElementById: function (id) { return elements[id] || (elements[id] = {}); } },
  XMLHttpRequest: function () { requests.push(this); this.open = function (m, u) { this.url = u; }; this.send = function () {}; this.abort = function () { this.aborted = true; }; },
  /* the page's other scripts, as far as app.js touches them here */
  LoomReading: { init: function () {} }, Hold: { start: function () {}, swallowed: function () { return false; } }, LoomNodeMenu: { isOpen: function () { return false; } },
  setTimeout: function (f) { timers[++serial] = f; return serial; }, clearTimeout: function (n) { delete timers[n]; } };
elements.immersive = { className: 'screen hidden' };
vm.createContext(ctx); vm.runInContext(fs.readFileSync('loom/loomlib/web/static/app.js', 'utf8'), ctx);
function fail(x) { x.readyState = 4; x.status = 0; x.onreadystatechange(); }
fail(requests[0]); assert.equal(Object.keys(timers).length, 1);
hide(); assert.equal(Object.keys(timers).length, 0, 'retry removed on hide');
fail(requests[0]); assert.equal(Object.keys(timers).length, 0, 'late failure cannot restart hidden retry');
show(); assert.equal(requests.length, 2, 'return asks helper afresh');
fail(requests[1]); assert.equal(Object.keys(timers).length, 1, 'visible failure retries again');
console.log('Loom hidden retry and resume passed');

function lastTimer() { return timers[Math.max.apply(null, Object.keys(timers).map(Number))]; }
// Close puts the model down, then goes home once: on the helper's answer...
closeLoom();
assert.equal(requests[requests.length - 1].url, 'http://127.0.0.1:8377/api/do/rest', 'Close asks the helper to put the model down');
var guard = lastTimer();
var rest = requests[requests.length - 1]; rest.readyState = 4; rest.status = 200; rest.responseText = '{}'; rest.onreadystatechange();
assert.equal(quitCount, 1, 'home on the helper answering');
guard(); assert.equal(quitCount, 1, 'and only once');
// ...on its failure...
quitCount = 0; closeLoom();
fail(requests[requests.length - 1]); assert.equal(quitCount, 1, 'home when the helper is gone');
// ...or, with no answer at all (starting, stuck), after the fallback: Close never keeps him in Loom.
quitCount = 0; closeLoom();
lastTimer()(); assert.equal(quitCount, 1, 'home when the helper never answers');
