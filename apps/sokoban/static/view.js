/* The board on the page: one table cell per square, redrawn one at a time so the e-ink screen only changes
   where the game did. Sizes are in em from the cell size (set on the table), so one stylesheet fits every level.
   Needs fit.js and picker.js. */
var View = (function () {
  var $ = Kit.$;
  var AREA = { left: 14, top: 104, width: 1044, height: 880 };

  function look(g, i) {
    var cls, html = '';
    if (g.walls[i]) { return { cls: 'w', html: '' }; }
    if (!g.floor[i]) { return { cls: 'o', html: '' }; }
    cls = g.goals[i] ? 'g' : 'f';
    if (g.player === i) { html = '<i class="me' + (g.goals[i] ? ' on' : '') + '"><b></b></i>'; }
    else if (g.boxes[i]) { html = '<i class="bx' + (g.goals[i] ? ' on' : '') + '"><b></b></i>'; }
    else if (g.goals[i]) { html = '<i class="mark"></i>'; }
    return { cls: cls, html: html };
  }
  function paint(g, i) {
    var el = $('c' + i), l = look(g, i);
    if (el.className !== l.cls) { el.className = l.cls; }
    if (el.innerHTML !== l.html) { el.innerHTML = l.html; }
  }
  /* A whole level: the table is built again, sized to fit and centred in the board's space. */
  function board(g) {
    AREA = window.innerWidth > window.innerHeight ? { left:32, top:152, width:850, height:760 } : { left:32, top:152, width:1008, height:820 };
    var s = Fit.cell(g.cols, g.rows, AREA.width, AREA.height), html = '', x, y, i, l, t = $('board');
    for (y = 0; y < g.rows; y++) {
      html += '<tr style="height:' + s + 'px">';
      for (x = 0; x < g.cols; x++) {
        i = y * g.cols + x; l = look(g, i);
        html += '<td id="c' + i + '" class="' + l.cls + '"' + (y ? '' : ' style="width:' + (s - 2) + 'px"') + ' data-tap="square" data-i="' + i + '">' + l.html + '</td>';
      }
      html += '</tr>';
    }
    t.style.width = s * g.cols + 'px';
    t.style.left = AREA.left + Math.floor((AREA.width - s * g.cols) / 2) + 'px';
    t.style.top = AREA.top + Math.floor((AREA.height - s * g.rows) / 2) + 'px';
    t.style.fontSize = s + 'px';
    t.innerHTML = html;
  }
  function say(text) { if ($('sub').innerHTML !== text) { $('sub').innerHTML = text; } }
  function text(id, words) { if ($(id).innerHTML !== words) { $(id).innerHTML = words; } }
  /* The picker in place of the board and pad, or the other way round. */
  function picking(on) {
    $('board').className = on ? 'hidden' : '';
    $('pad').className = on ? 'hidden' : '';
    $('acts').className = on ? 'hidden' : '';
    $('pick').className = on ? '' : 'hidden';
    $('pager').className = on ? 'bar' : 'bar hidden';
  }
  function page(n, pages, count, current, best) {
    $('pick').innerHTML = Picker.html(n, count, current, best);
    text('where', (n + 1) + ' / ' + pages);
  }
  return { board: board, paint: paint, say: say, text: text, picking: picking, page: page };
})();
