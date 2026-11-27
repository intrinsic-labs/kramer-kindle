var assert = require('assert'), fs = require('fs'), vm = require('vm'), shown, calls = [];
var ctx = { location: { hash: '' }, Kit: { start: function () {}, seed: function () {}, on: function () {}, onShow: function (f) { shown = f; }, refresh: function () { calls.push('route'); } } };
('Shell Chrome Touch Sheet News Reading Comments Saved').split(' ').forEach(function (name) {
 ctx[name] = { start: function () {}, open: function () {}, refresh: function () { calls.push(name); } };
});
vm.createContext(ctx); vm.runInContext(fs.readFileSync('apps/reader/static/app.js', 'utf8'), ctx);
shown(); assert.deepEqual(calls, ['route', 'Reading', 'Saved']);
console.log('Reader refreshes loaded routes, saved reading and saved list on return');
