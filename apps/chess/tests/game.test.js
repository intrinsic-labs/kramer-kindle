/* node apps/chess/tests/game.test.js : the wrapper against the engine. */
var fs = require('fs'), path = require('path'), vm = require('vm'), assert = require('assert');
var dir = path.join(__dirname, '..', 'static');
var box = { console: { log: function () {} } };
vm.createContext(box);
vm.runInContext(fs.readFileSync(path.join(dir, 'engine.js'), 'utf8') + '\n' + fs.readFileSync(path.join(dir, 'game.js'), 'utf8') + '\nthis.Game = Game;', box);
var Game = box.Game;
function same(a, b) { assert.strictEqual(a.slice().sort().join(','), b.slice().sort().join(',')); }
function sq(name) { return (Number(name[1]) - 1) * 8 + 'abcdefgh'.indexOf(name[0]); }
function play(g, moves) { moves.split(' ').forEach(function (m) { assert(Game.move(g, sq(m.slice(0, 2)), sq(m.slice(2, 4)), 'queen'), m); }); }

var g = Game.make();
same(Game.targets(g, sq('e2')), [sq('e3'), sq('e4')]);
same(Game.targets(g, sq('g1')), [sq('f3'), sq('h3')]);
same(Game.targets(g, sq('e7')), []);            // not black's turn
assert(!Game.move(g, sq('e2'), sq('e5')));

play(g, 'f2f3 e7e5 g2g4 d8h4');                                    // fool's mate
assert.strictEqual(Game.over(g), 'mate');
same(Game.targets(g, sq('e2')), []);
Game.back(g, 1);
assert.strictEqual(Game.over(g), '');
assert.strictEqual(Game.count(g), 3);
assert(Game.blackToPlay(g));

g = Game.make();                                                   // a pinned piece may not move; castling
play(g, 'e2e4 e7e5 g1f3 b8c6 f1b5 d7d6');
same(Game.targets(g, sq('e1')), [sq('e2'), sq('f1'), sq('g1')]);
play(g, 'e1g1');
assert.strictEqual(Game.piece(g, sq('f1')).kind, 'rook');
same(Game.targets(g, sq('c6')), []);             // pinned to the king by the bishop

g = Game.make();                                                   // en passant and promotion
play(g, 'e2e4 a7a6 e4e5 d7d5');
assert(Game.targets(g, sq('e5')).indexOf(sq('d6')) >= 0);
play(g, 'e5d6');
assert.strictEqual(Game.piece(g, sq('d5')), null);
play(g, 'a6a5 d6c7 a5a4');
assert(Game.promotes(g, sq('c7'), sq('b8')));
assert(Game.move(g, sq('c7'), sq('b8'), 'knight'));
assert.strictEqual(Game.piece(g, sq('b8')).kind, 'knight');
box.promoted = g;

g = Game.make();                                                   // the computer answers with a legal move
play(g, 'e2e4');
assert(Game.reply(g, 2));
assert.strictEqual(Game.count(g), 2);
assert(!Game.blackToPlay(g));
// a game written down as moves plays back the same, promotion and en passant included
var again = Game.replay(JSON.parse(JSON.stringify(Game.moves(box.promoted))));
assert.strictEqual(Game.piece(again, sq('b8')).kind, 'knight');
assert.strictEqual(Game.count(again), Game.count(box.promoted));
assert.strictEqual(again.state.to_play, box.promoted.state.to_play);
assert.strictEqual(Game.replay([]).state.history.length, 0);
assert.strictEqual(Game.replay([{ from: sq('e2'), to: sq('e5'), kind: 'queen' }]), null);   // illegal
assert.strictEqual(Game.replay([{ from: 99, to: 3, kind: 'queen' }]), null);
assert.strictEqual(Game.replay([{ from: sq('e2'), to: sq('e4'), kind: 'toString' }]), null);
assert.strictEqual(Game.replay([null]), null);
console.log('ok');
