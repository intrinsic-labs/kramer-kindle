/* Keep Notes' editor, reader and modal precedence around the shared menu policy. */
var assert=require('assert'),fs=require('fs'),vm=require('vm');
var editor=false, reading=false, modal='', menu=false, events=[], prevented=0;
var ctx={document:{activeElement:null},Kit:{$:function(){return {};},fire:function(n){events.push(n);},call:function(){}},
  Sheets:{up:function(n){return n==='menu'?menu:modal===n;},closeType:function(){events.push('cancel ask');}},
  Editor:{up:function(){return editor;},menu:function(){events.push('edit menu');},soft:function(){return false;}},
  Read:{up:function(){return reading;},menu:function(){events.push('read menu');},turn:function(n){events.push('read '+n);}},
  KitMenu:{keys:function(e,open){if(e.keyCode===77||e.keyCode===93){if(menu){menu=false;}else{open();menu=true;}return true;}return false;},turn:function(n){events.push('menu '+n);}}};
vm.createContext(ctx);vm.runInContext(fs.readFileSync('apps/notes/static/keys.js','utf8'),ctx);ctx.Keys.start();
function key(k,mods){ctx.document.onkeydown(Object.assign({keyCode:k,preventDefault:function(){prevented++;}},mods||{}));}
key(77);assert.equal(menu,true);key(93);assert.equal(menu,false);assert.deepEqual(events,['navL']);
events=[];reading=true;key(77);assert.deepEqual(events,['read menu']);key(93);key(32);assert.equal(events.pop(),'read 1');
reading=false;events=[];key(77,{altKey:true});assert.deepEqual(events,[]);
editor=true;key(77);assert.equal(menu,false);key(77,{ctrlKey:true});assert.equal(events.pop(),'edit menu');
modal='ask';key(77);assert.equal(menu,false);key(27);assert.equal(events.pop(),'cancel ask');
console.log('Notes keys: 10 assertions passed');
