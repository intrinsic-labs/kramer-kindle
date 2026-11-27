/* The board on the page: one table cell per square, repainted only where it
   changed. `flip` shows it from black's side. */
var View = (function () {
  var $ = Kit.$;

  function cell(pos, flip) {            /* where square 0..63 sits: row from the top, column from the left */
    var file = pos % 8, rank = Math.floor(pos / 8);
    return flip ? { row: rank, col: 7 - file } : { row: 7 - rank, col: file };
  }
  function build() {
    var html = '', r, c;
    for (r = 0; r < 8; r++) {
      html += '<tr>';
      for (c = 0; c < 8; c++) { html += '<td id="s' + (r * 8 + c) + '" data-tap="square" data-at="' + (r * 8 + c) + '"></td>'; }
      html += '</tr>';
    }
    $('board').innerHTML = html;
  }
  /* The square a tapped cell stands for. */
  function square(at, flip) {
    var row = Math.floor(at / 8), col = at % 8;
    return flip ? row * 8 + (7 - col) : (7 - row) * 8 + col;
  }
  function board(game, flip, picked, targets) {
    var pos, where, el, p, cls, html;
    for (pos = 0; pos < 64; pos++) {
      where = cell(pos, flip);
      el = $('s' + (where.row * 8 + where.col));
      p = Game.piece(game, pos);
      cls = ((pos % 8) + Math.floor(pos / 8)) % 2 ? '' : 'dark';
      if (pos === picked) { cls += ' sel'; }
      else if (targets.indexOf(pos) >= 0) { cls += ' to'; }
      else if (game.last && (game.last[0] === pos || game.last[1] === pos)) { cls += ' last'; }
      html = p ? '<img src="pieces/' + (p.black ? 'black_' : 'white_') + p.kind + '.png" onerror="this.style.display=\'none\';this.nextSibling.style.display=\'inline-block\'"><span style="display:none" class="piece ' + (p.black ? 'black' : 'white') + '">' + ({ king: 'K', queen: 'Q', rook: 'R', bishop: 'B', knight: 'N', pawn: 'P' })[p.kind] + '</span>' : (targets.indexOf(pos) >= 0 ? '<i></i>' : '');
      if (el.className !== cls) { el.className = cls; }
      if (el.getAttribute('data-shows') !== html) { el.innerHTML = html; el.setAttribute('data-shows', html); }
    }
  }
  function say(text) { if ($('sub').innerHTML !== text) { $('sub').innerHTML = text; } }
  function text(id, words) { if ($(id).innerHTML !== words) { $(id).innerHTML = words; } }
  function show(id, on) { $(id).style.display = on ? '' : 'none'; }
  return { build: build, board: board, square: square, say: say, text: text, show: show };
})();
