/* Minesweeper: three sizes, DIG or FLAG for what a tap does, and a tap on an
   open number opens around it once its flags are down. */
(function () {
  var SIZES = [{ cols: 9, rows: 9, mines: 10 }, { cols: 12, rows: 12, mines: 24 }, { cols: 16, rows: 16, mines: 40 }];
  var size = 0, flagging = false, game, clock;

  function now() { return new Date().getTime(); }
  function status() {
    if (game.over === 'won') { return 'Cleared in ' + Clock.text(clock, now()) + '.'; }
    if (game.over === 'lost') { return 'Boom. Tap New for another go.'; }
    return (game.mines - game.flags) + ' mines left to flag';
  }
  function fresh() {
    var s = SIZES[size];
    game = Board.make(s.cols, s.rows, s.mines);
    clock = Clock.make();
    View.board(game);
    View.size(size);
    View.say(status());
  }
  Kit.on('cell', function (el) {
    var i = Number(el.getAttribute('data-i')), changed;
    if (game.over) { return; }                  /* a finished board stays as it is */
    if (game.cells[i].open) { changed = Board.chord(game, i); }
    else if (flagging) { changed = Board.flag(game, i); }
    else { changed = Board.open(game, i); if (changed.length) { Clock.start(clock, now()); } }
    if (game.over) { Clock.stop(clock, now()); }
    changed.forEach(function (k) { View.paint(game, k); });
    View.say(status());
  });
  Kit.on('dig', function () { flagging = false; View.mode(flagging); });
  Kit.on('flag', function () { flagging = true; View.mode(flagging); });
  Kit.on('fresh', fresh);
  Kit.on('size', function (el) { var n = el.getAttribute('data-size'); size = n === null ? (size + 1) % SIZES.length : Number(n); fresh(); });
  Kit.on('close', Kit.quit);
  Kit.start(0);
  window.addEventListener('resize', function () { View.board(game); game.cells.forEach(function (c, i) { View.paint(game, i); }); }, false);
  View.mode(flagging);
  fresh();
})();
