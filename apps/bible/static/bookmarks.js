/* Two bookmarks. Each records the verse at the top of the page when it is set
   (the first verse that starts on the page: the same one the place is kept as,
   so opening it brings back that page). Kept by store.js; shown in the menu and
   on the books screen. */
var Bookmarks = (function () {
  /* the verse at the top of the page now, as a ref ('JHN.12.25'), or null */
  function here() {
    var f = Reader.now();
    return f ? Books.ref(f.b, f.c, Flow.verseAt(f, f.n)) : null;
  }
  /* 'John 12:25' */
  function name(ref) { var p = Books.parse(ref); return p ? Books.title(p.b, p.c) + ':' + p.v : ''; }
  /* 'John 12:25' as the grid's short names have it: 'Jn 12:25' */
  function short(ref) { var p = Books.parse(ref); return p ? Books.short(p.b, p.c) + ':' + p.v : ''; }
  function set(n) { var ref = here(); if (ref) { Store.bookmark(n, ref); } return ref; }
  function get(n) { return Store.bookmarks()[n - 1] || null; }
  return { here: here, name: name, short: short, set: set, get: get };
})();
