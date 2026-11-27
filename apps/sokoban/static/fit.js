/* How big a square is drawn: as large as lets the whole level fit its space, but never huge. */
var Fit = (function () {
  var MOST = 104, LEAST = 8;
  function cell(cols, rows, width, height) {
    var s = Math.floor(Math.min(width / cols, height / rows, MOST));
    return s < LEAST ? LEAST : s;
  }
  return { cell: cell };
})();
if (typeof module !== 'undefined') { module.exports = Fit; }
