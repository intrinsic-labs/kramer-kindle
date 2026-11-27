/* Reads a level in the standard XSB text format: # wall, space or - or _ floor, . goal, $ box,
   * box on a goal, @ player, + player on a goal. Rows may be ragged: the grid is as wide as the
   * longest. floor is every square the player can ever stand on or a box sit on (what the walls
   * enclose, found from the player outwards); leaks says whether that reached the edge, which
   * a closed level never does. */
var Xsb = (function () {
  var KINDS = { '#': 'w', '.': 'g', '$': 'b', '*': 'B', '@': 'p', '+': 'P' };

  function parse(text) {
    var lines = String(text).replace(/\r/g, '').split('\n'), rows = [], cols = 0, level, i, x, y, ch, k, c;
    for (i = 0; i < lines.length; i++) { if (lines[i].replace(/\s+$/, '').length) { rows.push(lines[i].replace(/\s+$/, '')); } }
    for (i = 0; i < rows.length; i++) { if (rows[i].length > cols) { cols = rows[i].length; } }
    level = { cols: cols, rows: rows.length, walls: [], goals: [], boxes: [], player: -1, players: 0, floor: [], leaks: false, unknown: 0 };
    for (y = 0; y < rows.length; y++) {
      for (x = 0; x < cols; x++) {
        ch = rows[y].charAt(x) || ' '; k = KINDS[ch]; c = y * cols + x;
        level.walls[c] = k === 'w'; level.goals[c] = k === 'g' || k === 'B' || k === 'P'; level.boxes[c] = k === 'b' || k === 'B';
        if (k === 'p' || k === 'P') { level.player = c; level.players++; }
        if (!k && ' -_'.indexOf(ch) < 0) { level.unknown++; }
      }
    }
    enclose(level);
    return level;
  }
  /* The squares reached from the player without crossing a wall. */
  function enclose(level) {
    var todo = level.player < 0 ? [] : [level.player], at, x, y, d, n, DX = [0, 1, 0, -1], DY = [-1, 0, 1, 0], c;
    for (c = 0; c < level.cols * level.rows; c++) { level.floor[c] = false; }
    while (todo.length) {
      at = todo.pop();
      if (level.floor[at]) { continue; }
      level.floor[at] = true; x = at % level.cols; y = (at - x) / level.cols;
      for (d = 0; d < 4; d++) {
        if (x + DX[d] < 0 || x + DX[d] >= level.cols || y + DY[d] < 0 || y + DY[d] >= level.rows) { level.leaks = true; continue; }
        n = at + DY[d] * level.cols + DX[d];
        if (!level.walls[n] && !level.floor[n]) { todo.push(n); }
      }
    }
  }
  function count(list) { var n = 0, i; for (i = 0; i < list.length; i++) { if (list[i]) { n++; } } return n; }
  /* What is wrong with a level, in words: empty when it is a sound one. */
  function problems(level) {
    var out = [], boxes = count(level.boxes), goals = count(level.goals);
    if (level.players !== 1) { out.push(level.players + ' players'); }
    if (level.unknown) { out.push(level.unknown + ' unknown characters'); }
    if (level.leaks) { out.push('walls not closed'); }
    if (!boxes) { out.push('no boxes'); }
    if (boxes !== goals) { out.push(boxes + ' boxes, ' + goals + ' goals'); }
    return out;
  }
  return { parse: parse, problems: problems, count: count };
})();
if (typeof module !== 'undefined') { module.exports = Xsb; }
