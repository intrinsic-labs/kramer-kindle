/* What opens over the text, at the top or the bottom, whichever leaves the
   verse in sight: a verse's actions (underline, note), a footnote, and a
   cross-reference's places (each one a jump). Each has its own close; a tap on the text
   closes it too. */
var Sheet = (function () {
  var $ = Kit.$, esc = Kit.esc, open = null;     /* {f, v} of the verse sheet that is up */

  function place(f, v) {
    var spans = v ? f.el.querySelectorAll('span.v' + v) : [], r, mid = $('view').clientHeight / 2 + $('view').offsetTop;
    r = spans.length && spans[0].getClientRects().length ? spans[0].getClientRects()[0] : null;
    return r && r.top > mid ? 'top' : 'bottom';
  }
  function show(where, html) {
    var s = $('sheet');
    s.innerHTML = html;
    s.className = where;
  }
  /* the top line: what it is, and its own close */
  function label(text) { return '<div class="sh"><span class="st">' + esc(text) + '</span><span class="sx" data-tap="shut"><span class="x">&times;</span>Close</span></div>'; }
  function acts(list) {      /* [[label, handler]]: plain words */
    var html = '<div class="sa">', i;
    for (i = 0; i < list.length; i++) { html += '<span data-tap="' + list[i][1] + '">' + esc(list[i][0]) + '</span>'; }
    return html + '</div>';
  }

  function verse(f, v) {
    var ref = Books.ref(f.b, f.c, v), m = Store.marks()[ref] || {};
    open = { f: f, v: v, ref: ref };
    Reader.select(v, true);
    show(place(f, v), label(Books.title(f.b, f.c) + ':' + v) +
      (m.n ? '<div class="sb note">' + esc(m.n) + '</div>' : '') +
      acts([[m.h ? 'Remove underline' : 'Underline', 'hl'], [m.n ? 'Edit note' : 'Note', 'nt']]));
  }
  function foot(f, i) {
    var n = f.data.f[i];
    if (!n) { return; }
    show(place(f, n[0]), label('Footnote ' + (i + 1) + ' · ' + Books.title(f.b, f.c) + ':' + n[0]) +
      '<div class="sb">' + n[1] + '</div>');      /* n[1]: HTML the build escaped */
  }
  function cross(f, i) {
    var x = f.data.x[i], html = '', j, part;
    if (!x) { return; }
    for (j = 0; j < x[2].length; j++) {
      part = x[2][j];
      html += typeof part === 'string' ? esc(part) : (part[1] ? '<span class="ref" data-tap="xref" data-r="' + esc(part[1]) + '">' + esc(part[0]) + '</span>' : esc(part[0]));
    }
    show(place(f, x[0]), label('Cross-references · ' + Books.title(f.b, f.c) + ':' + x[0] + ' ' + x[1]) +
      '<div class="sb refs">' + html + '</div>');
  }
  function close() {
    if (open) { Reader.select(open.v, false); open = null; }
    $('sheet').className = 'hidden';
  }
  function up() { return $('sheet').className !== 'hidden'; }

  function start() {
    Kit.on('shut', close);
    Kit.on('hl', function () {
      var o = open, m = Store.marks()[o.ref] || {};
      close();
      Store.mark(o.ref, { h: !m.h }, Reader.repaint);
    });
    Kit.on('nt', function () { var o = open; close(); Editor.open(o.f, o.v); });
    Kit.on('xref', function (t) { var r = t.getAttribute('data-r'); close(); Reader.go(r, true); });
  }
  return { start: start, verse: verse, foot: foot, cross: cross, close: close, up: up };
})();
