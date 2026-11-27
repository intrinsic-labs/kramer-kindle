/* node apps/mines/tests/clock.test.js : the game's time starts at the first real opening and stops at the end. */
var assert = require('assert'), Clock = require('../static/clock.js');
var c = Clock.make();
Clock.stop(c, 5000);                                  // nothing started: nothing to stop
Clock.start(c, 10000); Clock.start(c, 20000);         // the first start stands
assert.strictEqual(Clock.text(c, 75000), '1:05');
Clock.stop(c, 100000); Clock.stop(c, 200000);         // the first stop stands
assert.strictEqual(Clock.text(c, 100000), '1:30');
assert.strictEqual(Clock.text(c, 999999), '1:30');    // later looks do not move it
console.log('ok');
