/* How the text looks: its size, its face, whether the cross-reference
   letters show, and whether the verse numbers do. Classes on <html> that style.css reads; kept by the helper. */
var Look = (function () {
  var SIZES = ['s', 'm', 'l', 'xl'], FACES = [['cardo', 'Cardo'], ['bookerly', 'Bookerly']];
  function apply() {
    var p = Store.prefs();
    document.documentElement.className = 'z-' + p.size + (p.face === 'bookerly' ? ' f-bookerly' : '') + (p.xr ? ' xr' : '') + (p.vn === false ? ' nov' : '');
  }
  function set(name, value) { Store.prefer(name, value); apply(); Reader.relayout(); }
  /* the next size up, and round to the smallest */
  function bigger() {
    var i = 0, now = Store.prefs().size;
    while (i < SIZES.length && SIZES[i] !== now) { i++; }
    set('size', SIZES[(i + 1) % SIZES.length]);
  }
  return { apply: apply, set: set, bigger: bigger, SIZES: SIZES, FACES: FACES };
})();
