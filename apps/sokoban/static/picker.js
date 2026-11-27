/* The level picker's pages: which levels are on a page, and a page as table rows. A solved level has a heavy border and its
   fewest moves under its number; the level being played is in black. */
var Picker = (function () {
  var COLS = 6, ROWS = 8, PER = COLS * ROWS;

  function pages(count) { return Math.max(1, Math.ceil(count / PER)); }
  function pageOf(level) { return Math.floor(level / PER); }
  function html(page, count, current, best) {
    var out = '', r, c, n;
    for (r = 0; r < ROWS; r++) {
      out += '<tr>';
      for (c = 0; c < COLS; c++) {
        n = page * PER + r * COLS + c;
        if (n >= count) { out += '<td class="none"></td>'; continue; }
        out += '<td data-tap="level" data-n="' + n + '" class="' + (best[n + 1] ? 'done' : 'todo') + (n === current ? ' here' : '') + '"><b>' + (n + 1) + '</b><span>' +
               (best[n + 1] ? 'best ' + best[n + 1] : '&nbsp;') + '</span></td>';
      }
      out += '</tr>';
    }
    return out;
  }
  return { pages: pages, pageOf: pageOf, html: html, PER: PER };
})();
if (typeof module !== 'undefined') { module.exports = Picker; }
