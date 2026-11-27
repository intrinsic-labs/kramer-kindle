// node apps/home/tests/cover.test.js
var assert = require('assert'), Cover = require('../static/cover.js');
var page = { l: 0, t: 0, r: 1072, b: 1348 };
function line(t, l, r) { return { l: l || 400, t: t, r: r || 670, b: t + 50 }; }

// nothing under it: the box stays as it is
assert.deepStrictEqual(Cover.grow({ l: 100, t: 100, r: 500, b: 500 }, [line(700)], page), { l: 100, t: 100, r: 500, b: 500 });
// a word wholly inside is left alone
assert.deepStrictEqual(Cover.grow({ l: 100, t: 100, r: 800, b: 500 }, [line(200)], page), { l: 100, t: 100, r: 800, b: 500 });
// an edge through a line: the box grows past it with a margin
var g = Cover.grow({ l: 100, t: 100, r: 800, b: 500 }, [line(480)], page);
assert.strictEqual(g.b, 544); assert.strictEqual(g.t, 100);
// growing into the next line takes that one too
g = Cover.grow({ l: 100, t: 100, r: 800, b: 500 }, [line(480), line(540)], page);
assert.strictEqual(g.b, 604);
// a side cut grows sideways
g = Cover.grow({ l: 300, t: 100, r: 800, b: 500 }, [line(200, 200, 400)], page);
assert.strictEqual(g.l, 186);
// scenery taller than BIG is not covered, and nothing leaves the page
assert.deepStrictEqual(Cover.grow({ l: 100, t: 100, r: 800, b: 500 }, [{ l: 0, t: -100, r: 900, b: 400 }], page), { l: 100, t: 100, r: 800, b: 500 });
g = Cover.grow({ l: 100, t: 1200, r: 800, b: 1348 }, [line(1320)], page);
assert.strictEqual(g.b, 1348);

// place: moves rather than grows when a same-size spot is near
var p = Cover.place({ l: 100, t: 400, r: 800, b: 900 }, [line(880), line(1000)], page);
assert.strictEqual(p.b - p.t, 500, 'not grown');
assert(p.b <= 880 && p.t >= 0, 'clear of the line it cut: ' + JSON.stringify(p));
assert(Math.abs(p.t - 400) <= 24, 'the nearest clear spot');
// placed boxes cut nothing
[p].forEach(function (b) {
  [line(880), line(1000)].forEach(function (w) {
    var over = w.l < b.r && w.r > b.l && w.t < b.b && w.b > b.t, inside = w.l >= b.l && w.r <= b.r && w.t >= b.t && w.b <= b.b;
    assert(!over || inside);
  });
});

// centred: stays centred, grown evenly when an edge cuts a line
var c = Cover.centred({ l: 200, t: 400, r: 872, b: 900 }, [line(880)], page);
assert.strictEqual((c.t + c.b) / 2, 650, 'still centred: ' + JSON.stringify(c));
assert(c.b >= 944, 'past the line it cut, with the margin');
c = Cover.centred({ l: 200, t: 400, r: 872, b: 900 }, [line(1000)], page);
assert.deepStrictEqual(c, { l: 200, t: 400, r: 872, b: 900 }, 'nothing cut: unchanged');
// what centred returns cuts nothing
c = Cover.centred({ l: 200, t: 400, r: 872, b: 900 }, [line(880), line(340), line(960)], page);
[line(880), line(340), line(960)].forEach(function (w) {
  var over = w.l < c.r && w.r > c.l && w.t < c.b && w.b > c.t, inside = w.l >= c.l && w.r <= c.r && w.t >= c.t && w.b <= c.b;
  assert(!over || inside, JSON.stringify(c));
});
