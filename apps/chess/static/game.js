/* One game of chess over the p4wn engine (engine.js): what stands where, where
   a piece may go, moving, taking back, and the computer's reply. Squares here
   are 0..63, a1 = 0, h8 = 63. */
var Game = (function () {
  var KINDS = { 2: 'pawn', 4: 'rook', 6: 'knight', 8: 'bishop', 10: 'king', 12: 'queen' };
  var PROMOTE = { queen: P4_QUEEN, rook: P4_ROOK, bishop: P4_BISHOP, knight: P4_KNIGHT };

  function at(sq) { return (Math.floor(sq / 8) + 2) * 10 + (sq % 8) + 1; }
  function square(i) { return (Math.floor(i / 10) - 2) * 8 + (i % 10) - 1; }

  function make() { return { state: p4_new_game(), last: null, flags: 0, said: [] }; }
  function blackToPlay(g) { return g.state.to_play === 1; }
  function count(g) { return g.state.history.length; }

  function piece(g, sq) {
    var v = g.state.board[at(sq)];
    return KINDS[v & 14] ? { kind: KINDS[v & 14], black: (v & 1) === 1 } : null;
  }

  /* The squares the piece on `from` may go to without leaving its king in check. */
  function targets(g, from) {
    var s = g.state, colour = s.to_play, out = [], moves, i, change;
    var mine = piece(g, from);
    if (!mine || mine.black !== (colour === 1) || over(g)) { return out; }
    p4_prepare(s);
    moves = p4_parse(s, colour, s.enpassant, 0);
    for (i = 0; i < moves.length; i++) {
      if (moves[i][1] !== at(from)) { continue; }
      change = p4_make_move(s, moves[i][1], moves[i][2], P4_QUEEN);
      if (!p4_check_check(s, colour)) { out.push(square(moves[i][2])); }
      p4_unmake_move(s, change);
    }
    s.prepared = false;
    return out;
  }

  function promotes(g, from, to) {
    var p = piece(g, from);
    return !!p && p.kind === 'pawn' && (to >= 56 || to < 8);
  }

  function done(g, from, to, result) {
    if (!result.ok) { return false; }
    g.last = [from, to]; g.flags = result.flags; g.said.push(result.string);
    return true;
  }
  function move(g, from, to, kind) { return done(g, from, to, p4_move(g.state, at(from), at(to), PROMOTE[kind || 'queen'])); }

  /* The computer's move for whoever is to play; depth is how far it looks. */
  function reply(g, depth) {
    var found = p4_findmove(g.state, depth);
    return done(g, square(found[0]), square(found[1]), p4_move(g.state, found[0], found[1], P4_QUEEN));
  }

  function back(g, moves) {
    var n = Math.min(moves, count(g)), h;
    if (!n) { return; }
    p4_jump_to_moveno(g.state, g.state.moveno - n);
    g.said.length = count(g);
    h = g.state.history[count(g) - 1];
    g.last = h ? [square(h[0]), square(h[1])] : null;
    g.flags = p4_check_check(g.state, g.state.to_play) ? P4_MOVE_FLAG_CHECK : 0;
  }

  /* The game so far as a list of {from, to, kind}, enough to play it again from the start. */
  function moves(g) {
    var out = [], i, h, kind;
    for (i = 0; i < count(g); i++) {
      h = g.state.history[i];
      for (kind in PROMOTE) { if (PROMOTE[kind] === h[2]) { break; } }
      out.push({ from: square(h[0]), to: square(h[1]), kind: kind });
    }
    return out;
  }

  /* A new game with `list` (as moves() gives it) played through the engine; null if any move is not legal. */
  function replay(list) {
    var g = make(), i, m;
    for (i = 0; i < list.length; i++) {
      m = list[i];
      if (!m || !(m.from >= 0 && m.from < 64 && m.to >= 0 && m.to < 64) || !PROMOTE.hasOwnProperty(m.kind) ||
          !move(g, Math.floor(m.from), Math.floor(m.to), m.kind)) { return null; }
    }
    return g;
  }

  /* '' while play goes on; otherwise how it ended. */
  function over(g) {
    if (g.flags & P4_MOVE_FLAG_MATE) { return (g.flags & P4_MOVE_FLAG_CHECK) ? 'mate' : 'stalemate'; }
    return (g.flags & P4_MOVE_FLAG_DRAW) ? 'draw' : '';
  }
  function check(g) { return (g.flags & P4_MOVE_FLAG_CHECK) !== 0; }

  return { make: make, piece: piece, targets: targets, promotes: promotes, move: move, reply: reply, back: back,
           over: over, check: check, blackToPlay: blackToPlay, count: count, moves: moves, replay: replay };
})();
