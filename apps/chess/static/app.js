/* Chess for two on one Kindle (the board turns to face whoever is to move) or
   against the Kindle. Tap a piece, then where it goes. */
(function () {
  var LEVELS = [{ name: 'EASY', depth: 1 }, { name: 'MEDIUM', depth: 2 }, { name: 'HARD', depth: 3 }, { name: 'EXPERT', depth: 4 }];
  var game, solo = false, black = false, level = 0, turning = true;
  var picked = -1, targets = [], promoting = null, thinking = false, settling = false, refused = false, sure = false, resumed = false;

  function flip() { return solo ? black : (turning && Game.blackToPlay(game)); }
  function mover() { return Game.blackToPlay(game) ? 'Black' : 'White'; }
  function status() {
    var end = Game.over(game);
    if (end === 'mate') { return 'Checkmate. ' + (Game.blackToPlay(game) ? 'White' : 'Black') + ' wins.'; }
    if (end === 'stalemate') { return 'Stalemate: a draw.'; }
    if (end === 'draw') { return 'A draw.'; }
    if (thinking) { return 'The Kindle is thinking&hellip;'; }
    if (refused) { return 'The Kindle could not move. Tap UNDO or NEW.'; }
    if (promoting) { return 'Promote the pawn to&hellip;'; }
    return (resumed ? 'Game resumed. ' : '') + mover() + ' to move' + (Game.check(game) ? ': check.' : '.') + (game.said.length ? ' Last: ' + game.said[game.said.length - 1] : '');
  }
  function draw() {
    View.board(game, flip(), picked, targets);
    View.say(status());
    View.text('fresh', sure ? 'SURE?' : 'NEW');
    View.show('pick', !!promoting);
  }
  function drop() { picked = -1; targets = []; promoting = null; }
  /* Keep the game as it stands, or nothing once it is over or not begun. */
  function keep() {
    if (!Game.count(game) || Game.over(game)) { Save.clear(); return; }
    Save.put({ moves: Game.moves(game) });
  }
  /* The way of playing, kept whether or not a game is under way. */
  function remember() { Prefs.put({ solo: solo, black: black, level: level, turning: turning }); }
  function recall(data) {
    var p = Prefs.get(LEVELS.length) || (data && data.moves ? { solo: data.solo === true, black: data.black === true, turning: data.turning !== false,
                                                                 level: data.level >= 0 && data.level < LEVELS.length ? Math.floor(data.level) : 0 } : null);
    if (p) { solo = p.solo; black = p.black; level = p.level; turning = p.turning; }
  }
  /* Pick up the kept game, if it is sound; false leaves everything as it was. */
  function resume() {
    var data = Save.get(), g = data && Game.replay(data.moves);
    if (!g || !g.said.length || Game.over(g)) { return false; }
    game = g;
    resumed = true; thinking = false; drop(); draw(); answer();
    return true;
  }
  function kindleToMove() { return solo && !Game.over(game) && Game.blackToPlay(game) !== black; }
  function answer() {
    if (!kindleToMove()) { return; }
    thinking = true; draw();
    setTimeout(function () {          /* after the screen has shown the player's move */
      if (kindleToMove()) { refused = !Game.reply(game, LEVELS[level].depth); resumed = false; }
      thinking = false; settling = true; keep(); draw();
      setTimeout(function () { settling = false; }, 400);      /* taps made during the search arrive now: let them lapse */
    }, 600);
  }
  function played() { resumed = false; keep(); drop(); draw(); answer(); }
  function fresh() { game = Game.make(); resumed = false; thinking = false; keep(); drop(); draw(); answer(); }

  function tap(name, fn) {
    Kit.on(name, function (el) {
      if (thinking || settling) { return; }
      refused = false;
      if (name !== 'fresh') { sure = false; }
      fn(el);
    });
  }
  tap('square', function (el) {
    var pos = View.square(Number(el.getAttribute('data-at')), flip());
    if (promoting) {                       /* a tap anywhere but the square it goes to puts the pawn back */
      if (pos !== promoting.to) { drop(); draw(); }
      return;
    }
    if (picked >= 0 && targets.indexOf(pos) >= 0) {
      if (Game.promotes(game, picked, pos)) { promoting = { from: picked, to: pos }; draw(); return; }
      Game.move(game, picked, pos); played(); return;
    }
    targets = Game.targets(game, pos);
    picked = targets.length ? pos : -1;
    draw();
  });
  tap('promote', function (el) {
    if (!promoting) { return; }
    Game.move(game, promoting.from, promoting.to, el.getAttribute('data-kind')); played();
  });
  tap('undo', function () {
    if (promoting) { drop(); draw(); return; }      /* UNDO while asked what to promote to only withdraws the question */
    Game.back(game, solo && Game.blackToPlay(game) === black && Game.count(game) > 1 ? 2 : 1); resumed = false; keep(); drop(); draw(); answer();
  });
  tap('fresh', function () {
    if (Game.count(game) && !Game.over(game) && !sure) { sure = true; draw(); return; }
    sure = false; fresh();
  });
  tap('two', function () { solo = false; remember(); keep(); drop(); draw(); });
  tap('solo', function () { solo = true; remember(); keep(); drop(); draw(); answer(); });
  tap('side', function () { if (solo) { black = !black; } else { turning = !turning; } remember(); keep(); drop(); draw(); answer(); });
  tap('level', function () { level = (level + 1) % LEVELS.length; remember(); keep(); draw(); });
  Kit.on('close', Kit.quit);
  Kit.start(0);
  View.build();
  recall(Save.get());
  remember();
  if (Save.get()) {                        /* replaying a long game takes a while: say so first, then do it */
    thinking = true; View.say('Resuming the game&hellip;');
    setTimeout(function () { thinking = false; if (!resume()) { fresh(); } }, 60);
  } else { fresh(); }
})();
