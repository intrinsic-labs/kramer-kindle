/* A table that spans pages repeats its header. The pager gives a table's rows to pages and knows nothing of
   headers, and a header drawn on a page it did not measure would run under the bar; so the pages are found
   first, the rows that start a page after the table's own first (the pager's first() says which row a page
   starts on) are marked hdr (header shown, its height counted), and the pages are cut again until the rows that
   start them stop changing. Only an article with a table pays for this. */
var Tables = (function () {
  var MAX = 5;

  function rowsOf(box) { return box.querySelectorAll('.trow'); }
  function clear(box) {
    var rows = rowsOf(box), i;
    for (i = 0; i < rows.length; i++) { rows[i].className = rows[i].className.replace(/ ?hdr/g, ''); }
  }
  function key(set) { var k = [], n; for (n in set) { if (set.hasOwnProperty(n)) { k.push(n); } } return k.sort().join(','); }

  /* the rows (by data-n) that begin a page, but not as their table's first row */
  function starts(pager, byN, lo, hi) {
    var out = {}, p, last, n, columns, c;
    pager.seek(lo); p = pager.at(); pager.seek(hi); last = pager.at();
    for (; p <= last; p++) {
      pager.go(p); columns = pager.firsts ? pager.firsts() : [pager.first()];
      for (c = 0; c < columns.length; c++) {
        n = columns[c];
        if (byN.hasOwnProperty(n) && byN[n].className.indexOf(' first') < 0) { out[n] = true; }
      }
    }
    return out;
  }
  function mark(byN, set) {
    var n;
    for (n in byN) {
      if (byN.hasOwnProperty(n)) {
        byN[n].className = byN[n].className.replace(/ ?hdr/g, '') + (set[n] ? ' hdr' : '');
      }
    }
  }

  function settle(pager, box) {
    var rows = rowsOf(box), byN = {}, i, n, lo = 1e9, hi = -1, entry = pager.at(), seen = '', set, all = {}, pass;
    if (!rows.length) { return; }
    for (i = 0; i < rows.length; i++) {
      n = parseInt(rows[i].getAttribute('data-n'), 10); byN[n] = rows[i];
      lo = Math.min(lo, n); hi = Math.max(hi, n);
    }
    for (pass = 0; pass < MAX; pass++) {
      set = starts(pager, byN, lo, hi);
      for (n in set) { if (set.hasOwnProperty(n)) { all[n] = true; } }
      if (key(set) === seen) { break; }
      seen = key(set);
      mark(byN, set); pager.layout(true);
      if (pass === MAX - 1) { mark(byN, all); pager.layout(true); }      /* not settling: every row that ever began a page has its header, none runs under the bar */
    }
    pager.go(entry);
  }

  return { settle: settle, clear: clear };
})();
