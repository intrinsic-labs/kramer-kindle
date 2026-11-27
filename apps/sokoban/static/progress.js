/* What the player has done, kept between visits: the fewest moves each solved level took, and the one
   game under way (its level and its moves as letters). Needs save.js. */
var Progress = (function () {
  var BEST = 'sokoban.best', GAME = 'sokoban.game';

  /* { "<level number>": fewest moves }, whole numbers only. */
  function best() {
    var d = Save.get(BEST), out = {}, k;
    if (!d || typeof d !== 'object') { return out; }
    for (k in d) { if (d.hasOwnProperty(k) && typeof d[k] === 'number' && d[k] > 0 && d[k] % 1 === 0) { out[k] = d[k]; } }
    return out;
  }
  /* Notes a solved level; true when it is a new best. */
  function solved(level, moves) {
    var all = best(), old = all[level];
    if (old && old <= moves) { return false; }
    all[level] = moves; Save.put(BEST, all);
    return true;
  }
  function keep(level, letters) { Save.put(GAME, { level: level, moves: letters }); }
  /* The game under way, or null when none is kept or it is unreadable. */
  function resume(levels) {
    var d = Save.get(GAME);
    if (!d || typeof d.level !== 'number' || d.level % 1 !== 0 || d.level < 0 || d.level >= levels || typeof d.moves !== 'string') { return null; }
    return { level: d.level, moves: d.moves };
  }
  return { best: best, solved: solved, keep: keep, resume: resume };
})();
if (typeof module !== 'undefined') { module.exports = Progress; }
