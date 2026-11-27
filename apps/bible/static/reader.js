/* The reading screen: the chapter he is in, laid out as pages (flow.js), and
   the chapters either side laid out ahead, hidden. Shared thirds and swipes
   turn pages; footnotes and the existing held-verse sheet keep their own taps. */
var Reader = (function () {
  var $ = Kit.$, view = $('view'), cur = null, near = {}, timer = null, chrome = null;

  function label() {
    KitBar.set(chrome || { title:cur ? Books.title(cur.b, cur.c) : 'Bible', onTitle:Jump.open, onMenu:Menu.toggle,
      action:{ icon:'text-size', onTap:function () { if (!Menu.justShut()) { Look.bigger(); } } } });
    $('pageLabel').textContent = cur ? (cur.n + 1) + ' / ' + cur.pages : '';
  }

  /* the marks of a chapter on its verses: underlined, the number inverted for a note.
     A mark's `h` is its underline (it was a highlight once; the files keep the name). */
  function paintMarks(f) {
    var old = f.el.querySelectorAll('span.hl, span.nt'), marks = Store.marks(), prefix = f.key + '.', i, k, spans, cls;
    for (i = 0; i < old.length; i++) { old[i].className = old[i].className.replace(/ (hl|nt)/g, ''); }
    for (k in marks) {
      if (!marks.hasOwnProperty(k) || k.indexOf(prefix) !== 0) { continue; }
      cls = (marks[k].h ? ' hl' : '') + (marks[k].n ? ' nt' : '');
      spans = f.el.querySelectorAll('span.v' + k.slice(prefix.length));
      for (i = 0; i < spans.length; i++) { spans[i].className += cls; }
    }
  }
  function select(v, on) {
    var spans = cur.el.querySelectorAll('span.v' + v), i;
    for (i = 0; i < spans.length; i++) { spans[i].className = spans[i].className.replace(/ sel/g, '') + (on ? ' sel' : ''); }
  }

  function flowFor(b, c, data) {
    var key = b + '.' + c, f = near[key];
    if (!f) { f = near[key] = Flow.make(view, b, c, data); paintMarks(f); }
    return f;
  }
  function beside(key) {
    var a = cur && Books.step(cur.b, cur.c, 1), z = cur && Books.step(cur.b, cur.c, -1);
    return !!((a && a[0] + '.' + a[1] === key) || (z && z[0] + '.' + z[1] === key));
  }
  /* lay out the chapters either side, once this page is up; drop any others */
  function ahead() {
    clearTimeout(timer);
    timer = setTimeout(function () {
      var keep = {}, sides = [Books.step(cur.b, cur.c, 1), Books.step(cur.b, cur.c, -1)], i, k;
      keep[cur.key] = true;
      for (i = 0; i < sides.length; i++) { if (sides[i]) { keep[sides[i][0] + '.' + sides[i][1]] = true; } }
      for (k in near) { if (near.hasOwnProperty(k) && !keep[k]) { Flow.drop(near[k]); delete near[k]; } }
      for (i = 0; i < sides.length; i++) {
        if (!sides[i]) { continue; }
        (function (b, c) {
          Store.chapter(b, c, function (d) { if (beside(b + '.' + c)) { flowFor(b, c, d); } }, true);
        })(sides[i][0], sides[i][1]);
      }
    }, 400);
  }

  /* open(b, c, where[, jump]): where is a verse number, or 'last' for the last page */
  function open(b, c, where, jump) {
    Store.chapter(b, c, function (data) {
      var f = flowFor(b, c, data);
      if (cur && cur !== f) { Flow.show(cur, false); }
      cur = f;
      Flow.turn(f, where === 'last' ? f.pages - 1 : Flow.pageOfVerse(f, where || 1));
      Flow.show(f, true);
      label();
      Store.go(Books.ref(b, c, Flow.verseAt(f, f.n)), jump);
      ahead();
    });
  }
  function go(ref, jump) { var p = Books.parse(ref); if (p) { Sheet.close(); open(p.b, p.c, p.v, jump); } }

  function turned() { label(); Store.go(Books.ref(cur.b, cur.c, Flow.verseAt(cur, cur.n))); }
  function next() {
    if (!cur) { return; }
    if (cur.n < cur.pages - 1) { Flow.turn(cur, cur.n + 1); return turned(); }
    var s = Books.step(cur.b, cur.c, 1);
    if (s) { open(s[0], s[1], 1); }
  }
  function prev() {
    if (!cur) { return; }
    if (cur.n > 0) { Flow.turn(cur, cur.n - 1); return turned(); }
    var s = Books.step(cur.b, cur.c, -1);
    if (s) { open(s[0], s[1], 'last'); }
  }

  /* after a change of size or face: every chapter laid out again, on the same verse */
  function relayout() {
    var v, k;
    if (!cur) { return; }
    v = Flow.verseAt(cur, cur.n);
    for (k in near) { if (near.hasOwnProperty(k)) { Flow.layout(near[k]); } }
    Flow.turn(cur, Flow.pageOfVerse(cur, v));
    label();
  }
  function repaint() { var k; for (k in near) { if (near.hasOwnProperty(k)) { paintMarks(near[k]); } } }

  function verseOf(t) {
    var m;
    while (t && t !== view) {
      m = /(^| )v(\d+)( |$)/.exec(t.className || '');
      if (t.tagName === 'SPAN' && m) { return parseInt(m[2], 10); }
      t = t.parentNode;
    }
    return 0;
  }
  function tap(e) {
    var t = e.target, i, xs;
    if (Hold.swallowed()) { return; }       /* the click that comes with a hold or a drag is not a tap */
    if (Menu.justShut()) { return; }        /* the tap that shut the menu is not a tap on the page under it */
    if (!cur) { return; }
    if (Sheet.up()) { return Sheet.close(); }
    if (t.tagName === 'SUP' && t.className === 'f') { return Sheet.foot(cur, parseInt(t.textContent, 10) - 1); }
    if (t.tagName === 'SUP' && t.className === 'x') {
      xs = cur.el.querySelectorAll('sup.x');
      for (i = 0; i < xs.length; i++) { if (xs[i] === t) { return Sheet.cross(cur, i); } }
    }
  }
  /* a finger held on a verse */
  function held(t) {
    var v = t ? verseOf(t) : 0;
    if (cur && v && !Sheet.up() && t.tagName !== 'SUP') { Sheet.verse(cur, v); }
  }

  function start() { view.onclick = tap;
    KitPages.attach(view, { onTurn:function (by) { if (!Menu.justShut() && !Sheet.up() && !KitMenu.isOpen()) { if (by < 0) { prev(); } else { next(); } } },
      enabled:function () { return !Sheet.up() && !KitMenu.isOpen(); } });
    window.onresize = relayout;
    Hold.start(held, { url: function () { return Kit.keyedUrl(8383, '/api/hold'); }, refused: Kit.refreshKey }); }
  return { start: start, open: open, go: go, next: next, prev: prev, relayout: relayout, repaint: repaint, select: select,
           chrome:function (o, screen) {
             var ids = ['about', 'jump', 'list', 'edit'], i;
             for (i = 0; i < ids.length; i++) { if (ids[i] !== screen) { $(ids[i]).className = 'screen hidden'; } }
             chrome = o || null; label();
           }, now: function () { return cur; } };
})();
