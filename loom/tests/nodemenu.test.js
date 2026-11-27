/* The node menu underlines the node it acts on, off the device: node loom/tests/nodemenu.test.js */
var assert = require('assert');
var els = {};
['text', 'nodeMenu', 'nodePanel', 'nmStar'].forEach(function (id) { els[id] = { className: '', style: {}, offsetHeight: 1348, offsetWidth: 1072, textContent: '' }; });
els.nodeMenu.className = 'hidden';
els.text.className = '';
global.document = { getElementById: function (id) { return els[id] || null; } };
var M = require('../loomlib/web/static/nodemenu.js');

assert.strictEqual(els.text.className, '');
M.open(500, 600, false);
assert.strictEqual(M.isOpen(), true);
assert.strictEqual(els.text.className, 'held');             // the node's own span, and only it
M.close();
assert.strictEqual(M.isOpen(), false);
assert.strictEqual(els.text.className, '');                 // gone on every close (Close, an action, a tap elsewhere all call close())
M.open(10, 10, true);
M.close();
assert.strictEqual(els.text.className, '');
console.log('loom nodemenu: ok');
