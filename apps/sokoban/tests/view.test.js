// node apps/sokoban/tests/view.test.js : the cell size at the biggest and smallest levels, and the picker's pages.
var assert = require('assert'), Fit = require('../static/fit.js'), Picker = require('../static/picker.js'), Microban = require('../static/levels.js'), Xsb = require('../static/xsb.js');
// biggest level in the set, the smallest, and the area they share (1044 x 880)
Microban.forEach(function (m, n) {
  var l = Xsb.parse(m.x), s = Fit.cell(l.cols, l.rows, 1044, 880);
  [[1008,820],[850,760]].forEach(function(a){ var fit=Fit.cell(l.cols,l.rows,a[0],a[1]); assert(fit*l.cols<=a[0] && fit*l.rows<=a[1], 'level '+(n+1)+' fits language layout'); });
  assert(s * l.cols <= 1044 && s * l.rows <= 880, 'level ' + (n + 1) + ' fits');
  assert(s >= 30 && s <= 104, 'level ' + (n + 1) + ' is ' + s + 'px a square');
});
assert.strictEqual(Fit.cell(4, 4, 1044, 880), 104, 'a tiny level is not blown up');
assert.strictEqual(Fit.cell(60, 60, 1044, 880), 14); assert.strictEqual(Fit.cell(500, 500, 1044, 880), 8, 'never smaller than 8');
assert.strictEqual(Picker.pages(155), 4); assert.strictEqual(Picker.pages(48), 1); assert.strictEqual(Picker.pages(49), 2); assert.strictEqual(Picker.pages(0), 1);
assert.strictEqual(Picker.pageOf(0), 0); assert.strictEqual(Picker.pageOf(47), 0); assert.strictEqual(Picker.pageOf(48), 1); assert.strictEqual(Picker.pageOf(154), 3);
var h = Picker.html(3, 155, 150, { 145: 33 });
assert.strictEqual((h.match(/data-tap="level"/g) || []).length, 155 - 144, 'the last page holds the last 11');
assert(h.indexOf('data-n="144"') >= 0 && h.indexOf('data-n="154"') >= 0 && h.indexOf('data-n="155"') < 0);
assert(/data-n="144" class="done"><b>145<\/b><span>best 33/.test(h), 'a solved level shows its best');
assert(/data-n="150" class="todo here"/.test(h), 'the level in play is marked');
console.log('ok');
