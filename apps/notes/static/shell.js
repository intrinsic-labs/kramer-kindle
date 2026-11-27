/* The frame the list screens are drawn in: a slim head (left button, title,
   right button), the paged box, the page bar. Screens are functions that
   paint; go() opens one over the last, back() returns. */
var Shell = (function () {
  var $ = Kit.$, esc = Kit.esc, pager = Kit.pager($('box'), $('pageLabel')), stack = [], cur = null, timer = null, made = 0, last = null;

  /* row({t, s, l, n, tap, data, cls, chip}) */
  function row(o) {
    var data = '', k;
    for (k in (o.data || {})) { if (o.data.hasOwnProperty(k)) { data += ' data-' + k + '="' + esc(String(o.data[k])) + '"'; } }
    return '<div class="row' + (o.n !== undefined ? ' has-n' : '') + (o.cls ? ' ' + o.cls : '') + '"' + (o.tap ? ' data-tap="' + o.tap + '"' : '') + data + '>' +
      '<div class="t">' + (o.chip ? '<span class="chip">' + esc(o.chip) + '</span>' : '') + esc(o.t) + '</div>' +
      (o.l ? '<div class="l">' + esc(o.l) + '</div>' : '') + (o.s ? '<div class="s">' + esc(o.s) + '</div>' : '') +
      (o.n !== undefined ? '<div class="n">' + esc(String(o.n)) + '</div>' : '') + '</div>';
  }
  function eyebrow(t) { return '<div class="eyebrow">' + esc(t) + '</div>'; }

  function bar() {
    if (Sheets.up('ask')) { return; }
    if (Read.up()) { Read.bar(); return; }
    if (Editor.up()) { Editor.bar(); return; }
    if (last) {
      KitBar.set({title:last.title, onBack:stack.length ? back : null, onMenu:Shelves.open,
        action:last.right ? {label:last.right, onTap:function () { Kit.fire('navR'); }} : null});
    }
  }
  /* paint({title, sub, html, right, keep}) */
  function paint(o) {
    last = o; bar();
    $('sub').textContent = o.sub || '';
    $('box').innerHTML = o.html; made++;
    pager.layout(o.keep === true); number();
  }
  function number() { if (!$('pageLabel').textContent) { $('pageLabel').textContent = '1 / 1'; } }
  function layout() { pager.layout(true); number(); }
  function turn(by) { if (by < 0) { pager.prev(); } else { pager.next(); } number(); }
  function rows() {
    var all = $('box').querySelectorAll('.row[data-tap]'), out = [], i;
    for (i = 0; i < all.length; i++) { if (all[i].offsetHeight) { out.push(all[i]); } }
    return out;
  }
  /* a keyboard's ↑ ↓: the chosen row on the page that is up */
  function move(by) {
    var list = rows(), at = -1, i;
    for (i = 0; i < list.length; i++) { if (/ sel/.test(list[i].className)) { at = i; list[i].className = list[i].className.replace(' sel', ''); } }
    if (!list.length) { return; }
    at = at < 0 ? (by > 0 ? 0 : list.length - 1) : at + by;
    if (at >= list.length) { pager.next(); list = rows(); at = 0; } else if (at < 0) { pager.prev(); list = rows(); at = list.length - 1; }
    if (list[at]) { list[at].className += ' sel'; }
  }
  function chosen() { var list = rows(), i; for (i = 0; i < list.length; i++) { if (/ sel/.test(list[i].className)) { return list[i]; } } return null; }

  function go(fn) { if (cur) { stack.push(cur); } cur = fn; fn(false); }
  function root(fn) { stack = []; cur = fn; fn(false); }
  function back() { if (stack.length) { cur = stack.pop(); bar(); cur(false); } }
  function redraw() { bar(); if (cur) { cur(true); } }
  function start(menu) {
    Kit.on('pagePrev', function () { turn(-1); });
    Kit.on('pageNext', function () { turn(1); });
    Kit.on('navL', menu);
    KitPages.attach($('box'), { onTurn:turn, immersive:false });
    window.onresize = function () { clearTimeout(timer); timer = setTimeout(function () { layout(); Paper.follow(); Paper.fitBox(Kit.$('soft')); }, 400); };
  }
  return { bar:bar, paint: paint, row: row, eyebrow: eyebrow, go: go, root: root, back: back, redraw: redraw, start: start, move: move, chosen: chosen,
           layout:layout, deep: function () { return stack.length; }, made: function () { return made; } };
})();
