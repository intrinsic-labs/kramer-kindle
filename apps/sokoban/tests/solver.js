/* A small breadth-first Sokoban solver for the tests: searches over pushes (the player's place counted only by
   the region it can reach), and returns the moves as game letters, or null past `limit` states. */
global.Game = global.Game || require('../static/game.js');
global.Path = global.Path || require('../static/path.js');
var Game = global.Game, Path = global.Path;

function key(g, r) {
  var boxes = [], low = g.player, i;
  for (i = 0; i < g.boxes.length; i++) { if (g.boxes[i]) { boxes.push(i); } if (r.dist[i] >= 0 && i < low) { low = i; } }
  return low + ':' + boxes.join(',');
}
function solve(level, limit) {
  var start = Game.make(level), seen = {}, queue = [{ g: start, from: null, letters: '' }], head = 0, node, r, d, box, g2, to, w, i, letters, n2;
  seen[key(start, Path.reach(start))] = true;
  while (head < queue.length) {
    node = queue[head++]; r = Path.reach(node.g);
    if (Game.won(node.g)) { return node.letters; }
    for (box = 0; box < node.g.boxes.length; box++) {
      if (!node.g.boxes[box]) { continue; }
      for (d = 0; d < 4; d++) {
        to = Game.next(node.g, box, (d + 2) % 4);
        if (to < 0 || r.dist[to] < 0 || !Game.free(node.g, Game.next(node.g, box, d))) { continue; }
        g2 = Game.replay(level, node.letters);
        w = Path.walk(g2, to); letters = '';
        for (i = 0; i < w.length; i++) { Game.step(g2, w[i]); }
        Game.step(g2, d);
        n2 = key(g2, Path.reach(g2));
        if (seen[n2]) { continue; }
        seen[n2] = true;
        if (queue.length > limit) { return null; }
        queue.push({ g: g2, letters: Game.record(g2) });
      }
    }
  }
  return null;
}
module.exports = solve;
