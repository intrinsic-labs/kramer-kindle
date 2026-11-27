/* Minesweeper's rules, no drawing: a board of cells, and what opening,
   flagging and chording a cell change. Each call returns the cells to redraw. */
var Board = (function () {
  function make(cols, rows, mines) {
    var cells = [], i;
    for (i = 0; i < cols * rows; i++) { cells.push({ mine: false, open: false, flag: false, near: 0 }); }
    return { cols: cols, rows: rows, mines: mines, cells: cells, laid: false, over: '', left: cols * rows - mines, flags: 0, hit: -1 };
  }
  function around(b, i) {
    var x = i % b.cols, y = (i - x) / b.cols, out = [], dx, dy;
    for (dy = -1; dy <= 1; dy++) {
      for (dx = -1; dx <= 1; dx++) {
        if ((dx || dy) && x + dx >= 0 && x + dx < b.cols && y + dy >= 0 && y + dy < b.rows) { out.push(i + dy * b.cols + dx); }
      }
    }
    return out;
  }
  /* Mines go down on the first dig, never on that cell or beside it. */
  function lay(b, safe, random) {
    var clear = around(b, safe).concat([safe]), free = [], i, pick;
    for (i = 0; i < b.cells.length; i++) { if (clear.indexOf(i) < 0) { free.push(i); } }
    for (i = 0; i < b.mines && free.length; i++) {
      pick = free.splice(Math.floor(random() * free.length), 1)[0];
      b.cells[pick].mine = true;
      around(b, pick).forEach(function (n) { b.cells[n].near++; });
    }
    b.laid = true;
  }
  function all(b) { return b.cells.map(function (c, i) { return i; }); }
  function open(b, i, random) {
    var changed = [], todo = [i], c, at;
    if (b.over || b.cells[i].open || b.cells[i].flag) { return changed; }
    if (!b.laid) { lay(b, i, random || Math.random); }
    if (b.cells[i].mine) { b.over = 'lost'; b.hit = i; return all(b); }
    while (todo.length) {
      at = todo.pop(); c = b.cells[at];
      if (c.open || c.flag) { continue; }
      c.open = true; b.left--; changed.push(at);
      if (!c.near) { todo = todo.concat(around(b, at)); }
    }
    if (!b.left) { b.over = 'won'; return all(b); }
    return changed;
  }
  function flag(b, i) {
    var c = b.cells[i];
    if (b.over || c.open) { return []; }
    c.flag = !c.flag; b.flags += c.flag ? 1 : -1;
    return [i];
  }
  /* On an open number with that many flags beside it: open the rest. */
  function chord(b, i) {
    var c = b.cells[i], near = around(b, i), flags = 0, changed = [], seen = {};
    if (b.over || !c.open || !c.near) { return changed; }
    near.forEach(function (n) { if (b.cells[n].flag) { flags++; } });
    if (flags !== c.near) { return changed; }
    near.forEach(function (n) { open(b, n).forEach(function (k) { if (!seen[k]) { seen[k] = true; changed.push(k); } }); });
    return changed;
  }
  return { make: make, around: around, open: open, flag: flag, chord: chord };
})();
if (typeof module !== 'undefined') { module.exports = Board; }
