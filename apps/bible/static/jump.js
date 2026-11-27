/* Going somewhere: one tap on the title opens every book on one screen (Old
   and New Testament, short names) with three recent places and his bookmarks on top; a book
   opens its chapters on one screen; a chapter opens the text. */
var Jump = (function () {
  var $ = Kit.$, esc = Kit.esc, book = null, COLS = 6;

  function shut() { $('jump').className = 'screen hidden'; book = null; Reader.chrome(); }
  function back() { if (book) { books(); } else { shut(); } }
  function head(title, sub) { Reader.chrome({title:title, onBack:back, onMenu:Menu.toggle}, 'jump'); $('jumpTitle').textContent = title; $('jumpSub').textContent = sub || ''; }
  /* a grid of cells; cells: [[label, tap, data-r, on]] */
  function grid(cells, cols, h, cls) {
    var html = '<table class="grid ' + cls + '">', i, c;
    for (i = 0; i < Math.ceil(cells.length / cols) * cols; i++) {
      if (i % cols === 0) { html += '<tr style="height:' + h + 'px">'; }
      c = cells[i];
      html += c ? '<td data-tap="' + c[1] + '" data-r="' + esc(c[2]) + '"' + (c[3] ? ' class="on"' : '') + '><span class="u">' + esc(c[0]) + '</span></td>' : '<td class="blank"></td>';
      if (i % cols === cols - 1) { html += '</tr>'; }
    }
    return html + '</table>';
  }
  function eyebrow(t) { return '<div class="eyebrow">' + t + '</div>'; }      /* t is HTML: escaped by the caller */

  /* the top row: three recent places, then bookmark 1 and 2 in wider cells (a slot not set is empty) */
  function lately(chips, marks, h) {
    var html = '<table class="grid books lately"><tr style="height:' + h + 'px">', i, ref;
    for (i = 0; i < 3; i++) {
      html += chips[i] ? '<td style="width:170px" data-tap="place" data-r="' + esc(chips[i][2]) + '"><span class="u">' + esc(chips[i][0]) + '</span></td>' : '<td style="width:170px"></td>';
    }
    for (i = 0; i < 2; i++) {
      ref = marks[i];
      html += ref ? '<td style="width:257px" data-tap="place" data-r="' + esc(ref) + '"><span class="bn">' + (i + 1) + '</span><span class="u">' + esc(Bookmarks.short(ref)) + '</span></td>' : '<td style="width:257px"></td>';
    }
    return html + '</tr></table>';
  }

  function books() {
    var now = Books.parse(Store.at()) || { b: '' }, recent = Store.recent(), cells = [[], []], html = '', i, r, chips = [], marks = Store.bookmarks(), anyMark = !!(marks[0] || marks[1]), box = $('jumpBox'), h;
    book = null;
    for (i = 0; i < BOOKS.length; i++) { cells[i < Books.OLD ? 0 : 1].push([BOOKS[i][2], 'book', BOOKS[i][0], BOOKS[i][0] === now.b]); }
    for (i = 0; i < recent.length && chips.length < 3; i++) {
      r = Books.parse(recent[i]);
      if (r && !(r.b === now.b && r.c === now.c)) { chips.push([Books.short(r.b, r.c), 'place', recent[i], false]); }
    }
    $('jump').className = 'screen';
    head('Books', Books.title(now.b, now.c || 1));
    /* twelve rows of books and, if he has been elsewhere, one of places in the same columns: all on one screen */
    h = Math.max(60, Math.min(100, Math.floor((box.clientHeight - (chips.length || anyMark ? 3 : 2) * 58) / (chips.length || anyMark ? 13 : 12))));
    if (chips.length || anyMark) { html += eyebrow('Recent' + (anyMark ? '<span class="bmLabel">Bookmarks</span>' : '')) + lately(chips, marks, h); }
    html += eyebrow(esc('Old Testament')) + grid(cells[0], COLS, h, 'books') + eyebrow(esc('New Testament')) + grid(cells[1], COLS, h, 'books');
    box.innerHTML = html;
  }
  function chapters(code) {
    var n = Books.chapters(code), now = Books.parse(Store.at()) || {}, cells = [], i, cols, rows, box = $('jumpBox');
    if (n === 1) { return to(code, 1); }
    book = code;
    for (i = 1; i <= n; i++) { cells.push([String(i), 'chapter', code + '.' + i, now.b === code && now.c === i]); }
    cols = n <= 20 ? 5 : n <= 42 ? 6 : n <= 80 ? 8 : 10;
    rows = Math.ceil(n / cols);
    head(Books.name(code), n + ' chapters');
    box.innerHTML = grid(cells, cols, Math.min(132, Math.floor((box.clientHeight - 30) / rows)), 'chapters');
  }
  function to(code, c) { shut(); Reader.open(code, c, 1, true); }

  function start() {
    Kit.on('jump', books);
    Kit.on('jumpBack', back);
    Kit.on('book', function (t) { chapters(t.getAttribute('data-r')); });
    Kit.on('chapter', function (t) { var p = t.getAttribute('data-r').split('.'); to(p[0], parseInt(p[1], 10)); });
    Kit.on('place', function (t) { shut(); Reader.go(t.getAttribute('data-r'), true); });
  }
  return { start: start, open: books, shut: shut, up: function () { return $('jump').className === 'screen'; } };
})();
