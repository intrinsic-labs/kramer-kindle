/* Where a tap on the board can take the player, by shortest path over free squares: never through a
   wall or a box, so a walk pushes nothing. Needs game.js. */
var Path = (function () {
  /* Distance and the first-found way into every square the player can walk to. */
  function reach(g) {
    var dist = [], via = [], todo = [g.player], head = 0, i, at, d, n;
    for (i = 0; i < g.cols * g.rows; i++) { dist.push(-1); via.push(-1); }
    dist[g.player] = 0;
    while (head < todo.length) {
      at = todo[head++];
      for (d = 0; d < 4; d++) {
        n = Game.next(g, at, d);
        if (Game.free(g, n) && dist[n] < 0) { dist[n] = dist[at] + 1; via[n] = d; todo.push(n); }
      }
    }
    return { dist: dist, via: via };
  }
  function route(g, r, to) {
    var out = [], at = to;
    while (at !== g.player) { out.unshift(r.via[at]); at = Game.next(g, at, (r.via[at] + 2) % 4); }
    return out;
  }
  /* The directions that walk the player to to, [] if already there, null if it cannot be reached. */
  function walk(g, to) {
    var r = reach(g);
    return r.dist[to] < 0 ? null : route(g, r, to);
  }
  /* A tap on a box: the walk to the square to push it from and the push, one step. { walk, push } when
     there is one way to do it (or the player is already beside it), { many: true } when there are
     several and none is where the player stands, null when it cannot be pushed from where the player can get to. */
  function pushes(g, box) {
    var r = reach(g), found = [], d, from, to;
    for (d = 0; d < 4; d++) {
      from = Game.next(g, box, (d + 2) % 4); to = Game.next(g, box, d);
      if (g.boxes[box] && from >= 0 && r.dist[from] >= 0 && Game.free(g, to)) { found.push({ at: from, push: d }); }
    }
    if (!found.length) { return null; }
    for (d = 0; d < found.length; d++) { if (found[d].at === g.player) { return { walk: [], push: found[d].push }; } }
    if (found.length > 1) { return { many: true }; }
    return { walk: route(g, r, found[0].at), push: found[0].push };
  }
  return { reach: reach, walk: walk, pushes: pushes };
})();
if (typeof module !== 'undefined') { module.exports = Path; }
