var assert = require('assert'), world = require('./pager-world'), fs = require('fs');
var checks = 0;
function eq(a, b, why) { checks++; assert.deepStrictEqual(a, b, why); }
function chunks(specs) { var out = []; for (var i = 0; i < specs.length; i += 8) { out.push(JSON.stringify(specs.slice(i, i + 8))); } return out; }
function specs(pages) { var out = []; for (var i = 0; i < pages * 12; i++) { out.push({ height: 100, text: 'block' + i, attrs: i % 12 === 0 ? { 'data-m': 'm' + i } : {} }); } return out; }
[130, 200].forEach(function (n) {
  var data = specs(n), full = world(null, data), w = world(); full.pager.layout(false);
  w.pager.progressive(chunks(data));
  eq(w.visible().map(function (x) { return x.textContent; }), full.visible().map(function (x) { return x.textContent; }), 'page 1 full');
  eq(w.stats().forced, 5, 'bounded foreground layout flushes');
  eq(w.stats().inserted, 16, 'foreground DOM work independent of thread length');
  eq(w.label.textContent, '1 / …', 'unknown count honest');
  w.pager.next(); w.drain();
  eq(w.pager.at(), 1, 'queued arrow reaches page 2');
  full.pager.next(); eq(w.visible().map(function (x) { return x.textContent; }), full.visible().map(function (x) { return x.textContent; }), 'same page boundary');
  eq(w.label.textContent, '2 / ' + n, 'exact final count');
  w = world(); w.pager.progressive(chunks(data)); w.pager.go(100000); w.tick(); eq(w.pager.at(), 0, 'End does not chase each unfinished tail'); w.drain(); eq(w.pager.at(), n - 1, 'End waits for final page');
  w = world(); w.pager.progressive(chunks(data)); w.pager.next(); w.pager.prev(); w.drain(); eq(w.pager.at(), 0, 'Prev reverses pending next');
  w = world(); w.pager.progressive(chunks(data)); w.pager.cancel(); var before = w.stats().inserted; w.drain(); eq(w.stats().inserted, before, 'navigation cancels old work');
});
var restart = world(), original = specs(10);
restart.pager.progressive(chunks(original)); restart.pager.progressive(chunks(original)); restart.drain();
eq(restart.box.children.length, original.length, 'resize restart replaces partial DOM');
eq(restart.label.textContent, '1 / 10', 'resize restart retains the whole tail');
// A lead-in must move with its list; split long blocks must match synchronous paging.
var data = specs(4); data[11].cls = 'para keepnext'; data[16].height = 360;
var full = world(null, data), w = world(); full.pager.layout(false); w.pager.progressive(chunks(data)); w.drain();
eq(w.label.textContent, full.label.textContent, 'same split page count');
for (var p = 0; p < 5; p++) { full.pager.go(p); w.pager.go(p); eq(w.visible().map(function (x) { return x.textContent; }), full.visible().map(function (x) { return x.textContent; }), 'split page ' + p); }
// Publishing more pages, including the final slice, never repaints the visible image.
var flicker = specs(5); flicker[0].cls = 'pics whole';
w = world(); w.pager.progressive(chunks(flicker));
var visible = w.visible(), writes = visible.map(function (n) { return n.writes; });
w.tick(); eq(visible.map(function (n) { return n.writes; }), writes, 'no visible display/class writes in next slice');
w.drain(); eq(visible.map(function (n) { return n.writes; }), writes, 'no visible writes in final slice');
// Atomic controls and wrapped rows appear once across every page, never as slices.
['row go inset', 'boxed'].forEach(function (cls) {
  var rows = specs(3); rows[11] = { height: 300, text: 'shared document', cls: cls, nestedRow: cls === 'boxed', attrs: cls === 'boxed' ? {} : { 'data-tap': 'sharedDoc' } };
  [false, true].forEach(function (progressive) {
    var rowWorld = world(null, progressive ? [] : rows), seen = 0;
    if (progressive) { rowWorld.pager.progressive(chunks(rows)); rowWorld.drain(); } else { rowWorld.pager.layout(false); }
    eq(rowWorld.box.children.filter(function (n) { return n.textContent === 'shared document'; }).length, 1, 'row never cloned');
    for (var i = 0; i < 5; i++) { rowWorld.pager.go(i); if (rowWorld.pager.at() !== i) { break; } seen += rowWorld.visible().filter(function (n) { return n.textContent === 'shared document'; }).length; }
    eq(seen, 1, 'row on exactly one page');
  });
});
// NEW plus an empty/same speaker spacer must travel with actual message text.
[false, true].forEach(function (progressive) {
  var lead = [{ height: 1000, text: 'older', cls: 'row' }, { height: 100, text: 'NEW', cls: 'said newmark keepnext' },
    { height: 100, text: '', cls: 'said gap' }, { height: 140, text: 'message' }];
  var markWorld = world(null, progressive ? [] : lead);
  if (progressive) { markWorld.pager.progressive(chunks(lead)); markWorld.drain(); } else { markWorld.pager.layout(false); }
  eq(markWorld.visible().map(function (n) { return n.textContent; }), ['older'], 'NEW never ends a page over a spacer');
  markWorld.pager.next();
  eq(markWorld.visible().filter(function (n) { return n.textContent === 'NEW' || n.textContent === 'message'; }).length, 2, 'NEW and message share a page');
  markWorld.pager.layout('last'); markWorld.pager.go(1);
  eq(markWorld.visible().filter(function (n) { return n.textContent === 'NEW' || n.textContent === 'message'; }).length, 2, 'reverse fill keeps NEW too');
});
var stable = world(null, [{ height: 1000, text: 'older', cls: 'row' }, { height: 100, text: 'NEW' },
  { height: 100, cls: 'para' }, { height: 140, text: 'message' }]);
stable.pager.layout(false);
stable.box.children[1].className = 'said newmark keepnext'; stable.box.children[2].className = 'said same';
stable.pager.layout(true, undefined, true);
eq(stable.visible().map(function (n) { return n.textContent; }), ['older'], 'preserved cuts cannot strand NEW');
console.log('all ' + checks + ' progressive pager checks passed');
