var assert = require('assert'), fs = require('fs'), vm = require('vm');
var events = {}, dom = {}, requests = [], shown = 0, hidden = 0;
var ctx = { window: { kindle: { appmgr: {} }, addEventListener: function (n, fn) { events[n] = fn; } },
  RELAY_KEY: 'old',
  document: { createElement: function () { return {}; }, getElementsByTagName: function () { return [{ appendChild: function (s) { throw new Error('focus must not request a replacement key'); } }]; }, body: {}, getElementById: function () { return {}; }, addEventListener: function (n, fn) { dom[n] = fn; } },
  XMLHttpRequest: function () { requests.push(this); this.open = function (m, u) { this.url = u; }; this.send = function () {}; },
  setTimeout: function () {}, clearTimeout: function () {} };
vm.createContext(ctx); vm.runInContext(fs.readFileSync('apps/kit/kit.js', 'utf8'), ctx);
var k = ctx.Kit;
k.start(8381); k.onShow(function () { shown++; }); k.onHide(function () { hidden++; });
events.blur(); events.blur(); assert.equal(hidden, 1);
events.focus(); assert.equal(shown, 0, 'helper recovery precedes freshness');
assert.equal(requests[0].url, 'http://127.0.0.1:8382/resume?app=notes');
requests[0].readyState = 4; requests[0].onreadystatechange(); assert.equal(shown, 1);
assert.equal(ctx.RELAY_KEY, 'old', 'an open helper keeps its key on focus');
events.focus(); assert.equal(requests.length, 1, 'duplicate focus is ignored');
events.blur(); events.focus(); events.blur(); requests[1].readyState = 4; requests[1].onreadystatechange();
assert.equal(shown, 1, 'late recovery does not show a hidden page');
ctx.document.hidden = false; dom.visibilitychange(); requests[2].readyState = 4; requests[2].onreadystatechange();
assert.equal(shown, 2);
ctx.document.hidden = true; dom.visibilitychange(); assert.equal(hidden, 4);
ctx.window.kindle.appmgr.ongo(); requests[3].readyState = 4; requests[3].onreadystatechange(); assert.equal(shown, 3);
console.log('kit lifecycle: transition deduplication, recovery ordering, late replies, visibility and appmgr passed');
// The current route is fetched afresh, without resetting its page, including an unqualified Today route.
ctx.window.kindle = null;
var paints = [];
k.start(8378);
k.load('/api/today', function (d, again) { paints.push([d.date, again]); k.screen(); });
function reply(n, d) { var x = requests[n]; x.readyState = 4; x.status = 200; x.responseText = JSON.stringify(d); x.onreadystatechange(); }
reply(requests.length - 1, { date: '2026-11-18', stamp: 'a' });
assert.equal(k.refresh(), true);
assert.ok(/\/api\/today\?fresh=1/.test(requests[requests.length - 1].url));
reply(requests.length - 1, { date: '2026-11-19', stamp: 'b' });
assert.equal(paints[1][0], '2026-11-19'); assert.equal(paints[1][1], true);
k.screen(); assert.equal(k.refresh(), false, 'a screen drawn outside the load cannot refresh a previous route');
console.log('kit freshness: current route, date rollover and page preservation passed');
