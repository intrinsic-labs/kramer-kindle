/* The page: 16 table cells, each redrawn only when its number changed, so the e-ink screen
   changes only where the game did. A tile's look is its number and its border (greys and
   the border grow with the number); nothing depends on colour. */
var View = (function () {
  var $ = Kit.$, shown = [];

  function level(v) { var n = 0; while (v > 1) { v /= 2; n++; } return n; }
  function digits(v) { return v >= 10000 ? 'd5' : v >= 1000 ? 'd4' : v >= 100 ? 'd3' : v >= 10 ? 'd2' : 'd1'; }
  function look(v) { return v ? 'tile l' + Math.min(level(v), 12) + ' ' + digits(v) : 'hole'; }

  function build() {
    var html = '', y, x;
    for (y = 0; y < Game.N; y++) {
      html += '<tr>';
      for (x = 0; x < Game.N; x++) { html += '<td id="c' + (y * Game.N + x) + '" class="hole"></td>'; }
      html += '</tr>';
    }
    $('board').innerHTML = html;
    shown = [];
  }
  function paint(cells, i) {
    var el = $('c' + i), v = cells[i], cls = look(v), text = v ? String(v) : '';
    if (el.className !== cls) { el.className = cls; }
    if (el.innerHTML !== text) { el.innerHTML = text; }
    shown[i] = v;
  }
  /* Only the squares that differ from what is on the page. */
  function board(cells) {
    var i;
    for (i = 0; i < cells.length; i++) { if (shown[i] !== cells[i]) { paint(cells, i); } }
  }
  function text(id, value) { var el = $(id); if (el.innerHTML !== value) { el.innerHTML = value; } }
  function say(t) { text('sub', t); }
  function scores(score, best) { text('score', String(score)); text('best', String(best)); }
  /* UNDO looks switched off when there is no move to take back. */
  function undo(can) { var cls = can ? 'k-btn' : 'k-btn off'; if ($('undo').className !== cls) { $('undo').className = cls; } }

  return { build: build, board: board, say: say, scores: scores, undo: undo };
})();
