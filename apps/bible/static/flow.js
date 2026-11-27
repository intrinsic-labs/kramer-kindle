/* One chapter laid out as pages: the text in columns one screen wide, moved
   sideways a page at a time. A turn is one style change (no layout, one
   repaint); the columns break the text where the screen does, as a book would.
   Where each verse starts is measured once per layout, so the place and the
   page of a verse are lookups. */
var Flow = (function () {
  var M = 40, TOP = 0, FOOT = 6;       /* margins inside the view */

  function make(view, b, c, data) {
    var el = document.createElement('div'), html = data.html;
    el.className = 'flow';
    el.style.visibility = 'hidden';
    /* a mark at the very end: its page is the last one */
    html = html.slice(0, html.length - 4) + '<span class="end">&#8203;</span></p>';
    el.innerHTML = '<h1 class="ch">' + (c === 1 ? '<span class="bk">' + Kit.esc(Books.name(b)) + '</span>' : '') + c + '</h1>' + html;
    view.appendChild(el);
    var f = { b: b, c: c, key: b + '.' + c, data: data, el: el, view: view, n: 0, pages: 1, starts: [] };
    layout(f);
    return f;
  }

  function layout(f) {
    var count = KitPages.columns(f.view), margin = count === 2 ? 48 : M, gap = margin * 2;
    var W = f.view.clientWidth, H = f.view.clientHeight - TOP - FOOT, s = f.el.style;
    s.top = TOP + 'px'; s.left = '0px';
    s.width = (W - 2 * margin) + 'px'; s.height = H + 'px';
    s.paddingLeft = s.paddingRight = margin + 'px';
    s.webkitColumnCount = s.columnCount = count;
    s.webkitColumnWidth = s.columnWidth = ((W - 2 * margin - (count - 1) * gap) / count) + 'px';
    s.webkitColumnGap = s.columnGap = gap + 'px';
    measure(f);
    turn(f, Math.min(f.n, f.pages - 1));
  }

  /* the page a node starts on */
  function pageOf(f, node, base, W) {
    var r = node.getClientRects();
    return r.length ? Math.max(0, Math.floor((r[0].left - base + 1) / W)) : 0;
  }
  function measure(f) {
    var W = f.view.clientWidth, base = f.el.getBoundingClientRect().left, nums = f.el.getElementsByTagName('b'), i, v, seen = {};
    f.starts = [];          /* [verse, page] in order */
    for (i = 0; i < nums.length; i++) {
      v = parseInt(nums[i].textContent, 10);
      if (nums[i].className === 'vn' && !seen[v]) {
        seen[v] = true;
        f.starts.push([v, pageOf(f, nums[i].getClientRects().length ? nums[i] : (f.el.getElementsByClassName('v' + v)[0] || nums[i]), base, W)]);
      }
    }
    var end = f.el.getElementsByClassName('end');
    f.pages = end.length ? pageOf(f, end[0], base, W) + 1 : 1;
    f.W = W;
  }

  function turn(f, n) {
    f.n = Math.max(0, Math.min(n, f.pages - 1));
    f.el.style.left = (-f.n * f.W) + 'px';
  }
  /* the verse he is reading on page n: the first that starts there, else the one running on from before */
  function verseAt(f, n) {
    var i, best = f.starts.length ? f.starts[0][0] : 1;
    for (i = 0; i < f.starts.length; i++) {
      if (f.starts[i][1] === n) { return f.starts[i][0]; }
      if (f.starts[i][1] < n) { best = f.starts[i][0]; }
    }
    return best;
  }
  /* the page a verse starts on (a verse the text leaves out: the one before it) */
  function pageOfVerse(f, v) {
    var i, page = 0;
    for (i = 0; i < f.starts.length; i++) { if (f.starts[i][0] <= v) { page = f.starts[i][1]; } }
    return page;
  }
  function show(f, on) { f.el.style.visibility = on ? 'visible' : 'hidden'; }
  function drop(f) { if (f.el.parentNode) { f.el.parentNode.removeChild(f.el); } }
  return { make: make, layout: layout, turn: turn, verseAt: verseAt, pageOfVerse: pageOfVerse, show: show, drop: drop };
})();
