/* Cover: where a popup may sit so that its edges cut no words on the page
   under it. A popup centred on the page lands wherever the look happens to
   have a line of apps, and an edge through a line of words reads as a
   mistake. grow() widens the popup's box until every word and tile it
   overlaps is inside it, with a margin, so its edges fall in the gaps
   between lines; place() first moves it up or down to where that needs the
   least growing, and centred() keeps it where it is and grows it evenly.
   Words taller than BIG (a look's huge numeral) are scenery and may be cut. */
var Cover = (function () {
  var MARGIN = 14, BIG = 300, STEP = 4;

  /* A box is { l, t, r, b } in page pixels. */
  function overlaps(a, b) { return a.l < b.r && a.r > b.l && a.t < b.b && a.b > b.t; }
  function holds(a, b) { return b.l >= a.l && b.r <= a.r && b.t >= a.t && b.b <= a.b; }
  function clip(b, page) {
    return { l: Math.max(b.l, page.l), t: Math.max(b.t, page.t), r: Math.min(b.r, page.r), b: Math.min(b.b, page.b) };
  }

  /* grow(box, words, page): the smallest box, grown from box, that holds
     every word it overlaps (with MARGIN round it), kept within page. */
  function grow(box, words, page) {
    var b = clip(box, page), changed = true, rounds = 0, i, w;
    while (changed && rounds++ <= words.length) {
      changed = false;
      for (i = 0; i < words.length; i++) {
        w = clip(words[i], page);
        if (w.b - w.t > BIG || w.r <= w.l || w.b <= w.t || !overlaps(b, w) || holds(b, w)) { continue; }
        b = clip({ l: Math.min(b.l, w.l - MARGIN), t: Math.min(b.t, w.t - MARGIN),
          r: Math.max(b.r, w.r + MARGIN), b: Math.max(b.b, w.b + MARGIN) }, page);
        changed = true;
      }
    }
    return b;
  }

  /* place(box, words, page): box moved up or down the page to where it,
     grown as above, is smallest; of equal ones the nearest where it was. */
  function place(box, words, page) {
    var h = box.b - box.t, best = null, cost, bestCost = 0, away, bestAway = 0, t, g;
    for (t = page.t; t <= page.b - h; t += STEP) {
      g = grow({ l: box.l, t: t, r: box.r, b: t + h }, words, page);
      cost = (g.r - g.l) * (g.b - g.t); away = Math.abs(t - box.t);
      if (best === null || cost < bestCost || (cost === bestCost && away < bestAway)) { best = g; bestCost = cost; bestAway = away; }
    }
    return best || grow(box, words, page);
  }

  /* centred(box, words, page): box kept where it is, centred, and grown evenly
     round its centre until no edge cuts a word (a folder: Asher wants it in
     the middle of the screen, 2026-11-24). Even growth can meet new words, so
     it repeats until nothing changes. */
  function centred(box, words, page) {
    var cx = (box.l + box.r) / 2, cy = (box.t + box.b) / 2, b = clip(box, page), g, dx, dy, next, i;
    for (i = 0; i <= words.length; i++) {
      g = grow(b, words, page);
      dx = Math.max(cx - g.l, g.r - cx); dy = Math.max(cy - g.t, g.b - cy);
      next = clip({ l: cx - dx, t: cy - dy, r: cx + dx, b: cy + dy }, page);
      if (next.l === b.l && next.t === b.t && next.r === b.r && next.b === b.b) { break; }
      b = next;
    }
    return b;
  }

  /* words(ids): the boxes of the words shown inside the elements with these
     ids, each text measured as drawn (a Range) where the browser can, else
     its element, and of every tile among them whole (a name with its dotted
     line and page number is one thing to cover). */
  function words(ids) {
    var out = [], i, root;
    function box(r) { return { l: r.left, t: r.top, r: r.right, b: r.bottom }; }
    function walk(n) {
      var range, c;
      if (n.nodeType === 3) {
        if (!/\S/.test(n.nodeValue)) { return; }
        if (document.createRange) {
          range = document.createRange(); range.selectNodeContents(n);
          if (range.getBoundingClientRect) { out.push(box(range.getBoundingClientRect())); return; }
        }
        out.push(box(n.parentNode.getBoundingClientRect()));
        return;
      }
      if (n.nodeType !== 1 || window.getComputedStyle(n, null).display === 'none') { return; }
      if (/(^| )tile( |$)/.test(n.className)) { out.push(box(n.getBoundingClientRect())); }
      for (c = n.firstChild; c; c = c.nextSibling) { walk(c); }
    }
    for (i = 0; i < ids.length; i++) { root = document.getElementById(ids[i]); if (root) { walk(root); } }
    return out;
  }

  return { grow: grow, place: place, centred: centred, words: words };
})();
if (typeof module !== 'undefined') { module.exports = Cover; }
