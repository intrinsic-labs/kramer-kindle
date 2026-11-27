var assert = require('assert'), fs = require('fs'), vm = require('vm');
var ctx = {}; vm.createContext(ctx);
vm.runInContext(fs.readFileSync('apps/kit/menu.js', 'utf8'), ctx);
/* Test the actual key policy independently of geometry and pointer listeners. */
var source = fs.readFileSync('apps/kit/menu.js', 'utf8');
var body = source.slice(source.indexOf('  function keys('), source.indexOf('  return { set:', source.indexOf('  function keys(')));
var log = [], prevented = 0;
Object.assign(ctx, {opened:false, close:function(){ctx.opened=false;log.push('close');},
  move:function(n){log.push('move '+n);}, turn:function(n){log.push('turn '+n);}, KitBar:{back:function(){return false;}}, KitMenu:{pick:function(){log.push('pick');}}});
vm.runInContext(body, ctx);
function key(n) { return ctx.keys({keyCode:n,preventDefault:function(){prevented++;}},function(){ctx.opened=true;log.push('open');}); }
[27,38,40,13,37,39,65].forEach(function(n){assert.equal(key(n),false);});
assert.equal(prevented,0);
key(77); key(40); key(38); key(13); key(37); key(39); assert.equal(key(65),false); key(27);
key(93); key(77); key(77); key(93);
assert.deepEqual(log,['open','move 1','move -1','pick','turn -1','turn 1','close','open','close','open','close']);
assert.equal(prevented,11);
console.log('kit menu keys: 11 assertions passed');
