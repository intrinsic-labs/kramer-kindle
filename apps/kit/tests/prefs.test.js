var assert = require('assert'), fs = require('fs'), vm = require('vm');
var requests = [], timers = [], saved = '{"icons":true}', calls = 0, count = 0;
function check(v, why) { assert.ok(v, why); count++; }
var ctx = { window:{ localStorage:{ getItem:function () { return saved; }, setItem:function (k,v) { saved = v; } } },
  XMLHttpRequest:function () { requests.push(this); this.open=function (m,u,async) { this.url=u; this.async=async; }; this.send=function () {}; this.abort=function () { this.aborted=true; }; },
  setTimeout:function (fn, ms) { timers.push({fn:fn,ms:ms}); return timers.length; }, clearTimeout:function () {} };
vm.createContext(ctx); vm.runInContext(fs.readFileSync('apps/kit/prefs.js','utf8'),ctx);
check(ctx.KitPrefs.get('icons') === true, 'cache available without request');
check(requests.length === 0, 'first paint never requests');
ctx.KitPrefs.load(function () { calls++; });
check(requests[0].async && /8382\/prefs$/.test(requests[0].url), 'loopback asynchronous helper');
check(timers[0].ms === 5000, '5s watchdog');
function reply(x, body) { x.status=200; x.readyState=4; x.responseText=body; x.onreadystatechange(); }
reply(requests[0], '{"icons":0}');
check(!ctx.KitPrefs.get('icons') && JSON.parse(saved).icons === false, 'helper answer replaces cache');
check(calls === 1, 'load callback');
ctx.KitPrefs.set('icons', true);
check(ctx.KitPrefs.get('icons') && /\?icons=1$/.test(requests[1].url), 'optimistic cached setting and helper write');
ctx.KitPrefs.load(function () { calls++; }); timers[timers.length-1].fn();
check(requests[2].aborted && calls === 2, 'timeout completes once');
reply(requests[2], '{"icons":0}');
check(ctx.KitPrefs.get('icons') && calls === 2, 'late answer ignored');
saved = '{}'; vm.runInContext(fs.readFileSync('apps/kit/prefs.js','utf8'),ctx);
check(ctx.KitPrefs.get('icons') === false, 'off without cache/helper');
/* watch: loads now and again when the page returns to the front (a retained app resumed after Settings) */
var shows = [], focus = [], seen = 0, clock = 0;
ctx.Kit = { onShow:function (fn) { shows.push(fn); } };
ctx.window.addEventListener = function (name, fn) { if (name === 'focus') { focus.push(fn); } };
ctx.Date = function () { this.getTime = function () { return clock; }; };
requests = []; clock = 5000;
ctx.KitPrefs.watch(function (p) { seen++; });
check(requests.length === 1 && shows.length === 1 && focus.length === 1, 'watch loads now and listens for return');
reply(requests[0], '{"icons":1}');
check(seen === 1 && ctx.KitPrefs.get('icons') === true, 'watch callback after first load');
clock = 9000; shows[0](); focus[0]();
check(requests.length === 2, 'one return reported twice loads once');
reply(requests[1], '{"icons":0}');
check(seen === 2 && ctx.KitPrefs.get('icons') === false, 'a setting changed in Settings reaches the resumed page');
console.log('kit prefs: ' + count + ' checks passed');
