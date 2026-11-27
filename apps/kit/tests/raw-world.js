/* An isolated page: key.js and XHR answers are supplied explicitly, never a socket. */
var fs = require('fs'), vm = require('vm'), cp = require('child_process');
module.exports = function () {
  var requests = [], scripts = [], timers = [], elements = {};
  var ctx = {
    RELAY_KEY: 'old', window: {},
    document: { getElementById: function (id) { return elements[id] || (elements[id] = {}); },
      createElement: function () { return {}; },
      getElementsByTagName: function () { return [{ appendChild: function (s) { scripts.push(s); } }]; } },
    setTimeout: function (fn, ms) { var t = { fn: fn, ms: ms }; timers.push(t); return t; },
    clearTimeout: function (t) { if (t) { t.off = true; } },
    XMLHttpRequest: function () {
      this.open = function (method, url, async) { this.method = method; this.url = url; this.async = async; };
      this.send = function (body) { this.body = body; requests.push(this); };
      this.abort = function () { this.aborted = true; };
    }
  };
  vm.createContext(ctx);
  function load(file) {
    var source = process.env.WARM_BASELINE ? cp.execFileSync('git', ['show', 'd909f6b:' + file], { encoding: 'utf8' }) : fs.readFileSync(file, 'utf8');
    vm.runInContext(source, ctx, { filename: file });
  }
  load('apps/kit/kit.js');
  return { ctx: ctx, requests: requests, scripts: scripts, timers: timers, elements: elements, load: load,
    key: function (value) { ctx.RELAY_KEY = value; scripts[scripts.length - 1].onload(); },
    answer: function (x, status, data) { x.readyState = 4; x.status = status; x.responseText = JSON.stringify(data); x.onreadystatechange(); } };
};
