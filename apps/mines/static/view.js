/* The board on the page: one table cell per square, redrawn one at a time so
   the e-ink screen only changes where the game did. */
var View = (function () {
  var $ = Kit.$;

  function look(b, i) {
    var c = b.cells[i];
    if (c.open) { return { cls: 'open', html: c.near ? String(c.near) : '' }; }
    if (b.over === 'lost' && c.mine) { return { cls: i === b.hit ? 'open hit' : 'open', html: c.flag ? '<i class="flag"></i>' : '<i class="mine"></i>' }; }
    if (b.over === 'lost' && c.flag) { return { cls: 'shut wrong', html: '<i class="flag"></i>' }; }
    if (c.flag || (b.over === 'won' && c.mine)) { return { cls: 'shut', html: '<i class="flag"></i>' }; }
    return { cls: 'shut', html: '' };
  }
  function paint(b, i) {
    var el = $('c' + i), l = look(b, i);
    if (el.className !== l.cls) { el.className = l.cls; }
    if (el.innerHTML !== l.html) { el.innerHTML = l.html; }
  }
  function board(b) {
    var size = Math.floor((window.innerWidth > window.innerHeight ? 810 : 972) / b.cols), html = '', x, y;
    for (y = 0; y < b.rows; y++) {
      html += '<tr style="height:' + size + 'px">';
      for (x = 0; x < b.cols; x++) { html += '<td id="c' + (y * b.cols + x) + '" class="shut" style="width:' + (size - 3) + 'px" data-tap="cell" data-i="' + (y * b.cols + x) + '"></td>'; }
      html += '</tr>';
    }
    $('board').className = 's' + b.cols;
    $('board').style.width = size * b.cols + 'px';
    $('board').style.fontSize = Math.floor(size * 0.62) + 'px';
    $('board').style.lineHeight = (size - 6) + 'px';
    $('board').innerHTML = html;
  }
  function say(text) { if ($('sub').innerHTML !== text) { $('sub').innerHTML = text; } }
  function mode(flagging) {
    $('dig').className = flagging ? 'k-ch k-first' : 'k-ch k-first on';
    $('flag').className = flagging ? 'k-ch on' : 'k-ch';
  }
  function size(n) {
    var all = $('size').children;
    for (var i = 0; i < all.length; i++) { all[i].className = 'k-ch' + (i === 0 ? ' k-first' : '') + (i === n ? ' on' : ''); }
  }
  return { size:size, board: board, paint: paint, say: say, mode: mode };
})();
