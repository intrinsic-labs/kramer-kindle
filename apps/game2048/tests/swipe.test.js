// node apps/game2048/tests/swipe.test.js
var assert = require('assert'), Swipe = require('../static/swipe.js');
assert.strictEqual(Swipe.direction(-120, 10), 'left');
assert.strictEqual(Swipe.direction(120, -30), 'right');
assert.strictEqual(Swipe.direction(5, -140), 'up');
assert.strictEqual(Swipe.direction(-20, 140), 'down');
assert.strictEqual(Swipe.direction(30, 20), '', 'too short: a tap');
assert.strictEqual(Swipe.direction(100, 90), '', 'diagonal: not a swipe');
assert.strictEqual(Swipe.direction(0, 0), '');
console.log('ok');
