/* 2048 by touch: swipe anywhere, or tap the four arrows. UNDO takes back the last move (one), NEW starts over.
   The game, the move that can be taken back and the best score are kept for the next visit. */
(function () {
  var game, back = null, best = Save.best();

  function say() {
    if (game.over) { return 'No moves left. Tap NEW for another game.'; }
    if (game.won) { return 'You made 2048! Keep going.'; }
    return 'Join the tiles to make 2048.';
  }
  function show() {
    if (game.score > best) { best = game.score; Save.putBest(best); }
    View.board(game.cells);
    View.scores(game.score, best);
    View.undo(!!back);
    View.say(say());
    Save.putGame(game, back);
  }
  function go(dir) {
    var next = Game.move(game, dir, Math.random);
    if (!next) { return; }
    back = game; game = Game.clean(next);
    show();
  }
  function fresh() { game = Game.make(Math.random); back = null; show(); }

  ['up', 'down', 'left', 'right'].forEach(function (dir) {
    Kit.on(dir, function () { if (!Swipe.recent()) { go(dir); } });
  });
  Kit.on('undo', function () { if (!back) { return; } game = back; back = null; show(); });
  Kit.on('fresh', fresh);
  Kit.on('close', Kit.quit);
  Kit.start(0);
  Swipe.listen(go);
  View.build();
  var kept = Save.game();
  if (kept) { game = kept.game; back = kept.back; show(); } else { fresh(); }
})();
