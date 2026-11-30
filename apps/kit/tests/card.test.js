/* Real event dispatch and loopback stand-in; no external service. */
var assert=require('assert'),fs=require('fs'),path=require('path');
var chromium=require('./browser').find('Controls card');
if(!chromium){process.exit(0);}
(async function(){
 var browser=await chromium.launch(),count=0,requests=[],unavailable=false;
 function check(v,why){assert.ok(v,why);count++;}
 try {
  var page=await browser.newPage({viewport:{width:1072,height:1348}});
  var state={light:12,max:24,wifi:1,bt:0,plane:0,dark:0,awake:0};
  await page.route('http://127.0.0.1:8382/**',async function(r){
   var u=new URL(r.request().url()); requests.push(u.pathname+u.search);
   var k=u.pathname.slice(1);if(u.searchParams.has('to')){state[k==='frontlight'?'light':k]=Number(u.searchParams.get('to'));}
   await r.fulfill({json:unavailable ? null : state,headers:{'Access-Control-Allow-Origin':'*'}});
  });
  await page.setContent('<style>'+fs.readFileSync(path.join(__dirname,'../card.css'))+'</style><div id="page"><textarea id="draft">An unfinished thought</textarea><button id="own">Own action</button></div>');
  await page.addScriptTag({path:path.join(__dirname,'../kit.js')});
  await page.addScriptTag({path:path.join(__dirname,'../card.js')});
  await page.evaluate(function(){window.keys=[];window.taps=0;document.addEventListener('keydown',function(e){keys.push(e.keyCode);});document.getElementById('own').onclick=function(){taps++;};});
  await page.locator('#draft').focus();await page.locator('#draft').press('End');await page.keyboard.type(' kept x');
  check(await page.locator('#draft').inputValue()==='An unfinished thought kept x','closed card permits lowercase x (keypress 120)');
  await page.keyboard.press('ArrowLeft');await page.locator('#own').click();
  check(await page.evaluate(function(){return keys.indexOf(37)>=0 && taps===1;}),'closed card leaves app keys and taps alone');
  check(requests.length===0,'closed app makes no control requests');
  check(await page.evaluate(function(){var e=document.createEvent('Event');e.initEvent('keypress',true,true);Object.defineProperty(e,'keyCode',{value:120});document.getElementById('draft').dispatchEvent(e);return !e.defaultPrevented;}),'WebKit character-code 120 is not F9');
  await page.locator('#draft').focus();
  var before=await page.locator('#draft').evaluate(function(e){return [e.value,e.selectionStart,e.selectionEnd];});
  await page.keyboard.down('F9');await page.keyboard.down('F9');await page.keyboard.up('F9');
  await page.waitForFunction(function(){return KitCard.state();});
  check(await page.locator('#controls').isVisible(),'F9 opens once, even with key repeat');
  check(await page.locator('#turn, #more').count()===0,'ordinary apps omit Rotate and Settings');
  var n=await page.evaluate(function(){return keys.length;});
  await page.keyboard.press('ArrowRight');await page.keyboard.type('x');await page.keyboard.press('Escape');
  check(await page.locator('#controls').isHidden(),'Esc closes');
  check(await page.evaluate(function(){return keys.length;})===n,'modal keys never reach app');
  check(JSON.stringify(await page.locator('#draft').evaluate(function(e){return [e.value,e.selectionStart,e.selectionEnd];}))===JSON.stringify(before),'text and caret preserved');
  check(await page.locator('#draft').evaluate(function(e){return document.activeElement===e;}),'editor focus preserved');
  await page.keyboard.press('F9');await page.locator('#scrim').click({position:{x:30,y:300}});
  check(await page.locator('#controls').isHidden(),'scrim closes');
  await page.keyboard.press('F9');await page.locator('#shut').click();
  check(await page.locator('#controls').isHidden(),'cross closes');
  /* The dots are an X window above the page: their touch never reaches it, so a scrim tap
     at the page's top is an ordinary close and the next F9 opens the card again. */
  await page.keyboard.press('F9');await page.mouse.click(536,30);
  check(await page.locator('#controls').isHidden(),'scrim tap at the top closes');
  await page.keyboard.press('F9');
  check(await page.locator('#controls').isVisible(),'next F9 opens again');
  await page.keyboard.press('F9');
  await page.keyboard.press('F9');await page.keyboard.press('F9');
  check(await page.locator('#controls').isHidden(),'F9 toggles closed');
  await page.keyboard.press('F9');
  for(var pair of [['dim','/light?to=10&'],['lift','/light?to=12&'],['wifi','/wifi?to=0&'],['bt','/bt?to=1&'],['plane','/plane?to=1&'],['dark','/dark?to=1&'],['awake','/awake?to=1&'],['frontlight','/frontlight?to=0&']]){
   await page.locator('#'+pair[0]).click();
   await page.waitForFunction(function (p) {
    var u = new URL('http://fixture' + p), field = u.pathname.slice(1);
    return KitCard.state()[field === 'frontlight' ? 'light' : field] === Number(u.searchParams.get('to'));
   }, pair[1]);
   check(requests.some(function(p){return p.indexOf(pair[1])===0;}),'same Home path '+pair[1]);
  }
  check(requests.every(function(p){return /[?&]n=/.test(p); }),'all calls cache-busted on 8382');
  var rect=await page.locator('#controls').boundingBox();check(rect.x===176&&rect.y===389,'portrait centred');
  await page.setViewportSize({width:1448,height:972});rect=await page.locator('#controls').boundingBox();check(rect.x===364&&rect.y===201,'landscape centred');
  unavailable=true;await page.keyboard.press('F9');await page.keyboard.press('F9');
  await page.waitForFunction(function(){return KitCard.state()===null;});
  var beforeWrites=requests.filter(function(p){return p.indexOf('/state?')!==0;}).length;
  await page.locator('#plane').click();
  check(requests.filter(function(p){return p.indexOf('/state?')!==0;}).length===beforeWrites,'unknown state refreshes instead of blindly switching a radio');
  for (var ownCard of [false, true]) {
   await page.goto('about:blank');
   await page.setContent('<iframe style="width:500px;height:500px"></iframe>');
   await page.evaluate(function(){window.ShellHost={};window.cardToggles=0;window.KitCard={toggle:function(){cardToggles++;}};});
   var frame=page.frames()[1];
   await frame.addScriptTag({path:path.join(__dirname,'../kit.js')});
   if(ownCard){await frame.addScriptTag({path:path.join(__dirname,'../card.js')});}
   await frame.evaluate(function(){window.focus();});
   await page.keyboard.down('F9');await page.keyboard.down('F9');await page.keyboard.up('F9');
   check(await page.evaluate(function(){return cardToggles===1;}),'hosted F9 forwards once with own card='+ownCard);
   await page.keyboard.press('F9');
   check(await page.evaluate(function(){return cardToggles===2;}),'hosted next F9 forwards again with own card='+ownCard);
  }
  console.log('Controls card: '+count+' checks passed');
 }finally{await browser.close();}
})().catch(function(e){console.error(e);process.exit(1);});
