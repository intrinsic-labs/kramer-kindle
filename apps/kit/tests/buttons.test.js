var assert=require('assert'),fs=require('fs'),path=require('path');
var chromium=require('./browser.js').find('Language buttons');
if(!chromium){process.exit(0);}
(async function(){
 var browser=await chromium.launch(),count=0;
 function check(v,label){assert.ok(v,label);count++;}
 try {
  var page=await browser.newPage();
  await page.setContent('<style>'+fs.readFileSync(path.join(__dirname,'../lang.css'),'utf8')+'</style><button class="k-btn">Plain</button><button class="k-btn k-outline">Outline</button><button class="k-btn k-filled">Filled</button>');
  var styles=await page.locator('.k-btn').evaluateAll(function(els){return els.map(function(e){var s=getComputedStyle(e);return {h:e.offsetHeight,fs:s.fontSize,weight:s.fontWeight,caps:s.textTransform,border:s.borderTopWidth,radius:s.borderRadius,bg:s.backgroundColor,color:s.color};});});
  styles.forEach(function(s){check(s.h>=88 && s.fs==='26px' && s.weight==='400' && s.caps==='uppercase' && s.radius==='0px','standard button metrics');});
  check(styles[0].bg==='rgb(255, 255, 255)','plain rests white');
  check(styles[1].border==='2px' && styles[1].bg==='rgb(255, 255, 255)','outline rests white');
  check(styles[2].bg==='rgb(0, 0, 0)' && styles[2].color==='rgb(255, 255, 255)','filled rests black');
  for(var i=0;i<2;i++){
   await page.locator('.k-btn').nth(i).hover();await page.mouse.down();
   check(await page.locator('.k-btn').nth(i).evaluate(function(e){var s=getComputedStyle(e);return s.backgroundColor==='rgb(0, 0, 0)'&&s.color==='rgb(255, 255, 255)';}),'brief pressed inversion');
   await page.mouse.up();
   check(await page.locator('.k-btn').nth(i).evaluate(function(e){return getComputedStyle(e).backgroundColor==='rgb(255, 255, 255)';}),'release restores rest');
  }
  console.log('Language buttons: '+count+' checks passed');
 } finally {await browser.close();}
})().catch(function(e){console.error(e);process.exit(1);});
