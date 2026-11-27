/* Loom's page arithmetic, hold and thirds, off the device: node loom/tests/pages.test.js */
var assert = require('assert');
var P = require('../loomlib/web/static/pages.js');
var H = require('../../apps/kit/hold.js');
var I = require('../loomlib/web/static/immersive.js');

/* sums */
assert.strictEqual(P.lines(540, 54), 10);
assert.strictEqual(P.lines(541.4, 54), 10);                 // a pixel of rounding is not a line
assert.strictEqual(P.perPage(955, 54), 17);                 // whole lines only: 918px of 955
assert.strictEqual(P.perPage(10, 54), 1);
assert.strictEqual(P.count(0, 17), 1);
assert.strictEqual(P.count(17, 17), 1);
assert.strictEqual(P.count(18, 17), 2);
assert.strictEqual(P.count(51, 17), 3);
assert.deepStrictEqual(P.starts(40, 18), [0, 18, 36]);        // one page after another, none repeated
assert.deepStrictEqual(P.starts(20, 17), [0, 17]);
assert.deepStrictEqual(P.starts(5, 17), [0]);
assert.deepStrictEqual(P.starts(34, 17), [0, 17]);
assert.strictEqual(P.pageFor(0, [0, 17], 17), 0);
assert.strictEqual(P.pageFor(16, [0, 17], 17), 0);
assert.strictEqual(P.pageFor(17, [0, 17], 17), 1);
assert.strictEqual(P.pageFor(99, [0, 17], 17), 1);            // never past the last page
assert.strictEqual(P.pageFor(-3, [0, 17], 17), 0);
assert.strictEqual(P.clamp(5, 3), 2);
assert.strictEqual(P.clamp(-1, 3), 0);

/* the pager, on stand-in elements: a 1000px box, 54px lines, a 2500px text */
global.window = { getComputedStyle: function () { return { lineHeight: '54px' }; } };
function make(room, text) {
  var view = { style: {}, offsetHeight: room }, flow = { style: {}, offsetHeight: text }, seen = [];
  var pg = P.pager(view, flow, function (at, total) { seen.push(at + '/' + total); });
  // the view's height is set to the whole lines; the stylesheet's own height is what it is measured at
  Object.defineProperty(view.style, 'height', { set: function (v) { if (v !== '') { this._h = v; } }, get: function () { return this._h || ''; } });
  return { pg: pg, view: view, flow: flow, seen: seen };
}
var m = make(1000, 54 * 40);                                  // 18 lines a page, 40 lines: 3 pages
m.pg.layout();
assert.strictEqual(m.view.style.height, '972px');
assert.strictEqual(m.pg.total(), 3);
assert.strictEqual(m.pg.at(), 0);
m.pg.next(); m.pg.next(); m.pg.next();                         // no page past the last
assert.strictEqual(m.pg.at(), 2);
assert.strictEqual(m.flow.style.marginTop, (-36 * 54) + 'px');   // a short last page still sits on whole lines
m.pg.prev();
assert.strictEqual(m.pg.at(), 1);                               // back up works
m.pg.prev(); m.pg.prev();
assert.strictEqual(m.pg.at(), 0);
m.pg.seek(54 * 20);                                             // text that starts on line 20 is on page 2 (lines 18..35)
assert.strictEqual(m.pg.at(), 1);
m.pg.last();
assert.strictEqual(m.pg.at(), 2);
m.flow.offsetHeight = 54 * 10;                                  // the text became short: the page is kept if it still exists
m.pg.layout();
assert.strictEqual(m.pg.total(), 1);
assert.strictEqual(m.pg.at(), 0);
assert.strictEqual(m.flow.style.marginTop, '0px');

/* hold: the panel's pixels to the page's */

/* immersive: thirds of a 1072-wide screen */
assert.strictEqual(I.zone(0, 1072), -1);
assert.strictEqual(I.zone(356, 1072), -1);
assert.strictEqual(I.zone(536, 1072), 0);
assert.strictEqual(I.zone(716, 1072), 1);
assert.strictEqual(I.zone(1071, 1072), 1);
console.log('loom pages: ok');
global.window = { innerHeight: 1400 };
assert.strictEqual(H.pageY(1448), 1400);      // the status bar is above the page
assert.strictEqual(H.swallowed(), false);
