/* Sokoban by touch: the pad moves a step; a tap on an empty square walks there, a tap on a box that can be
   pushed walks to it and pushes it one step. UNDO takes back a step (or a whole walk), RESTART starts the
   level over, LEVELS opens the picker. The level and its moves are kept after every move. */
(function () {
  var count = Microban.length, no = 0, level, game, best = {}, picking = false, page = 0, sure = false, said = '';

  function plural(n, one, many) { return n + ' ' + (n === 1 ? one : many); }
  function status() {
    var b = best[no + 1];
    if (said) { return said; }
    if (Game.won(game)) { return 'Solved in ' + plural(game.moves, 'move', 'moves') + (b && b < game.moves ? ' (best ' + b + ')' : ' (best)') + '. Tap NEXT.'; }
    return (no + 1) + '/' + count + ' &middot; ' + plural(game.moves, 'move', 'moves') + ' &middot; ' + plural(game.pushes, 'push', 'pushes') + (b ? ' &middot; best ' + b : '');
  }
  function draw() { View.say(status()); View.text('fresh', sure ? 'SURE?' : 'RESTART'); }
  function load(n, letters) {
    no = n; level = Xsb.parse(Microban[n].x);
    game = (letters && Game.replay(level, letters)) || Game.make(level);
    sure = false; said = '';
    View.board(game); draw(); Progress.keep(no, Game.record(game));
  }
  /* Redraw the squares a move touched, once each, then keep the game and note a solved level. */
  function changed(squares) {
    var seen = {};
    squares.forEach(function (i) { if (!seen[i]) { seen[i] = true; View.paint(game, i); } });
    sure = false;
    if (Game.won(game)) { Progress.solved(no + 1, game.moves); best = Progress.best(); }
    Progress.keep(no, Game.record(game)); draw();
  }
  function run(dirs) {
    var all = [], i, c;
    for (i = 0; i < dirs.length; i++) { c = Game.step(game, dirs[i], i > 0); if (!c.length) { break; } all = all.concat(c); }
    said = '';
    changed(all);
  }
  function say(text) { said = text; draw(); }
  function pick(on) {
    picking = on; View.picking(on); Chrome.bar(on);
    if (!on) { View.board(game); }
    if (on) { page = Picker.pageOf(no); View.page(page, Picker.pages(count), count, no, best); }
  }
  function go(n) { load((n + count) % count); }

  Kit.on('dir', function (el) {
    if (Game.won(game)) { return; }
    if (!Game.can(game, Number(el.getAttribute('data-d')))) { say('Blocked.'); return; }
    run([Number(el.getAttribute('data-d'))]);
  });
  Kit.on('square', function (el) {
    var i = Number(el.getAttribute('data-i')), way;
    if (Game.won(game) || i === game.player) { return; }
    if (game.boxes[i]) {
      way = Path.pushes(game, i);
      if (!way) { say('That box cannot be pushed from anywhere you can reach.'); return; }
      if (way.many) { say('Pushable from more than one side: walk beside it first.'); return; }
      run(way.walk.concat([way.push]));
      return;
    }
    way = game.walls[i] || !game.floor[i] ? null : Path.walk(game, i);
    if (!way) { say(game.walls[i] || !game.floor[i] ? 'That is outside the warehouse.' : 'No way there without pushing a box.'); return; }
    run(way);
  });
  Kit.on('undo', function () {
    if (!game.history.length) { return; }
    said = ''; changed(Game.undo(game));
  });
  Kit.on('fresh', function () {
    if (game.history.length && !sure) { sure = true; draw(); return; }
    load(no);
  });
  Kit.on('prev', function () { go(no - 1); });
  Kit.on('next', function () { go(no + 1); });
  Kit.on('levels', function () { pick(true); });
  Kit.on('level', function (el) {
    var n = Number(el.getAttribute('data-n'));
    if (n !== no) { load(n); }
    pick(false);
  });
  Kit.on('pageprev', function () { page = (page + Picker.pages(count) - 1) % Picker.pages(count); View.page(page, Picker.pages(count), count, no, best); });
  Kit.on('pagenext', function () { page = (page + 1) % Picker.pages(count); View.page(page, Picker.pages(count), count, no, best); });
  Kit.on('back', function () { pick(false); });
  Kit.on('close', Kit.quit);
  Kit.start(0);
  window.addEventListener('resize', function () { if (!picking) { View.board(game); } }, false);

  best = Progress.best();
  (function begin() {
    var kept = Progress.resume(count), n = 0;
    if (kept) { load(kept.level, kept.moves); return; }
    while (n < count - 1 && best[n + 1]) { n++; }      /* nothing kept: the first level not yet solved */
    load(n);
  })();
})();
