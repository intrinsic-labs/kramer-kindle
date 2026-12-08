// Real launcher module with only Kindle/DOM/network boundaries replaced.
var assert = require('assert'), fs = require('fs'), vm = require('vm');
function fixture(throws) {
  var run, foot = {}, calls = [], requests = [], timers = [], handlers = {}, events = {};
  function xhr() { requests.push(this); }
  xhr.prototype.open = function (method, url) { this.url = url; };
  xhr.prototype.send = function () { if (throws) { throw new Error('unreachable'); } };
  xhr.prototype.abort = function () { this.readyState = 4; this.status = 0; this.onreadystatechange(); };
  var noop = function () {}, context = {
    window: { kindle: { appmgr: { start: function (url) { calls.push(url); } } }, addEventListener: function (n, f) { events[n] = f; } },
    document: { addEventListener: function (n, f) { events[n] = f; } },
    XMLHttpRequest: xhr, setTimeout: function (f, ms) { timers.push({ f: f, ms: ms }); return timers.length; }, clearTimeout: noop,
    Kit: { $: function () { return foot; }, esc: function (s) { return s; }, on: function (k, f) { handlers[k] = f; }, start: noop },
    Looks: { start: noop }, Folder: { start: noop }, Fresh: { start: noop }, Turn: { start: noop }, Today: { start: noop },
    Controls: { start: function (f) { run = f; }, refresh: noop }
  };
  vm.createContext(context);
  vm.runInContext(fs.readFileSync(__dirname + '/../static/apps.js', 'utf8'), context);
  vm.runInContext(fs.readFileSync(__dirname + '/../static/app.js', 'utf8'), context);
  return { run: function (s) { run('Test', s); }, calls: calls, requests: requests, timers: timers, events: events, foot: foot };
}
var registry = {};
vm.runInNewContext(fs.readFileSync(__dirname + '/../static/apps.js', 'utf8'), registry);
var web = registry.APP_ENTRIES;
Object.keys(web).forEach(function (script) {
  var f = fixture(); f.run(script);
  assert.strictEqual(f.calls.length, 0, script);
  assert.strictEqual(f.requests.length, 1, script);
  assert(f.requests[0].url.indexOf('http://127.0.0.1:8382/open?app=' + web[script]) === 0);
  f.run('Terminal.sh'); assert.strictEqual(f.calls.length, 0, 'double tap shield');
  var x = f.requests[0]; x.readyState = 4; x.status = 200; x.onreadystatechange();
  f.timers.filter(function (t) { return t.ms !== 8000; }).forEach(function (t) { t.f(); });
  assert.strictEqual(f.calls.length, 0, 'answered request never falls back');
});
['Terminal.sh', 'Doom.sh', 'Freedoom.sh', 'Freedoom2.sh', 'Snake.sh', 'Puzzles.sh', 'BTManager.sh', 'jobman.sh', '/mnt/us/klinux/device/home/amazon.sh', 'Unknown.sh', '/tmp/Notes.sh', 'toString', 'constructor'].forEach(function (script) {
  var f = fixture(); f.run(script);
  assert.strictEqual(f.requests[0].url, 'http://127.0.0.1:8382/switch');
  assert.strictEqual(f.calls.length, 0, 'runner waits for retained page closure');
  var x = f.requests[0]; x.readyState = 4; x.status = 200; x.onreadystatechange();
  assert.strictEqual(f.calls[0], 'app://tech.hackerdude.shell_integration.launcher' + (script.charAt(0) === '/' ? script : '/mnt/us/documents/' + script));
});
['error', 'timeout', 'throw'].forEach(function (mode) {
  var f = fixture(mode === 'throw');
  f.run('Notes.sh'); var x = f.requests[0];
  if (mode === 'timeout') { f.timers.filter(function (t) { return t.ms !== 8000; }).forEach(function (t) { t.f(); }); }
  else if (mode !== 'throw') { x.readyState = 4; x.status = 0; x.onreadystatechange(); x.onreadystatechange(); }
  assert.strictEqual(f.calls.length, 1, 'one fallback on ' + mode);
  assert.strictEqual(f.calls[0], 'app://tech.hackerdude.shell_integration.launcher/mnt/us/documents/Notes.sh');
});
console.log('launcher transport passed');

// Back on the launcher after the app opened: taps work at once, not after the 8 s guard.
(function () {
  var f = fixture(); f.run('Notes.sh');
  f.run('Bible.sh'); assert.strictEqual(f.requests.length, 1, 'still opening: a second tap does nothing');
  f.events.blur(); f.events.focus();
  f.run('Bible.sh'); assert.strictEqual(f.requests.length, 2, 'back on the launcher: the next tap opens');
  // A focus without having left (the open never took the screen) keeps the guard.
  var g = fixture(); g.run('Notes.sh'); g.events.focus(); g.run('Bible.sh');
  assert.strictEqual(g.requests.length, 1, 'never left: still guarded');
  console.log('launcher takes taps again once it is back in front');
})();

// Books must never fall through to Amazon when switching is refused or unconfirmed.
['busy', 'error', 'timeout', 'throw'].forEach(function (mode) {
  var f = fixture(mode === 'throw'); f.run('/mnt/us/klinux/device/home/amazon.sh');
  var x = f.requests[0];
  if (mode === 'timeout') { f.timers.filter(function (t) { return t.ms === 15000; }).forEach(function (t) { t.f(); }); }
  else if (mode !== 'throw') {
    x.readyState = 4; x.status = mode === 'busy' ? 409 : 0;
    x.responseText = 'Loom is busy: open it and press Stop'; x.onreadystatechange(); x.onreadystatechange();
  }
  assert.strictEqual(f.calls.length, 0, 'Books cannot bypass the gate on ' + mode);
  assert.strictEqual(f.foot.innerHTML, mode === 'busy' ? 'Loom is busy: open it and press Stop' : 'Cannot switch apps. Try again');
  f.run('Notes.sh'); assert.strictEqual(f.requests.length, 2, 'refusal releases tap shield');
});
console.log('runner entries require switch success; Books refusals preserve the message');
