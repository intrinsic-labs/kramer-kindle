/* Reader attaches the shared pointer policy only while a reading screen can act. */
var assert=require('assert'), fs=require('fs'), vm=require('vm'), attached, turned=0, full=false, menu=false;
var state={reads:true,note:'hidden'};
var ctx={Kit:{$:function(id){return id==='note'?{className:state.note}:id;}},KitMenu:{isOpen:function(){return menu;}},
 KitPages:{attach:function(el,o){attached=o;assert.equal(el,'box');}},
 Shell:{turn:function(by){turned+=by;},reads:function(){return state.reads;},full:function(){return full;},setFull:function(v){full=v;}}};
vm.runInNewContext(fs.readFileSync('apps/reader/static/touch.js','utf8')+';Touch.start();',ctx);
assert.ok(attached.enabled());assert.ok(attached.immersive);assert.equal(attached.number,'pageLabel');
attached.onTurn(1);assert.equal(turned,1);attached.onImmersive();assert.ok(full);attached.onImmersive();assert.ok(!full);
menu=true;assert.ok(!attached.enabled());menu=false;state.note='';assert.ok(!attached.enabled());state.note='hidden';state.reads=false;assert.ok(attached.enabled());attached.onImmersive();assert.ok(!full);
console.log('Reader touch: 11 checks passed (shared gesture binding, reading/overlay guards, immersive state)');
