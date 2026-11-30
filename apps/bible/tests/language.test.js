var assert=require('assert'), driver=require('../../kit/tests/reading-browser.js');
var chromium=require('../../kit/tests/browser.js').find('Bible language');
if (!chromium) { process.exit(0); }
var count=0;
function check(v,label) { assert.ok(v,label); count++; }
function chapter() {
  var html='',i;
  for(i=1;i<=80;i++) { html+='<p class="p"><span class="v'+i+'"><b class="vn">'+i+'</b> A quiet morning opens over the garden. The path follows the trees and the river, while the reader pauses to consider the words on this page.</span></p>'; }
  return {html:html,f:[],x:[]};
}
(async function () {
 var browser=await chromium.launch();
 try {
  var page=await browser.newPage({viewport:{width:1072,height:1348}}), writes=[],errors=[], holdAnswer=null, state={at:'GEN.1.1',prefs:{size:'m',face:'cardo',vn:true,xr:false},marks:{},bookmarks:[null,null]};
  page.on('pageerror',function(e){errors.push(String(e));}); page.setDefaultTimeout(5000);
  await driver.install(page,'bible',function(p,q,req){
   if(p==='/api/hold') {var h=holdAnswer;holdAnswer=null;return h||{};}
   if(p==='/prefs') {return {icons:0};}
   if(p==='/api/chapter') {return chapter();}
   if(p==='/api/state') {return state;}
   if(p==='/api/prefs') {Object.assign(state.prefs,req.postDataJSON());}
   if(p==='/api/mark') {var b=req.postDataJSON();state.marks[b.r]={h:b.h,n:b.n};return {marks:state.marks};}
   return {};
  },writes);
  await page.goto('http://bible.test/'); await page.locator('.k-title').filter({hasText:'Genesis 1'}).waitFor();
  count += await require('../../kit/tests/card-case')(page,'bible','#view .flow[style*="visible"]');
  await require('../../kit/tests/shots')(page,'bible','portrait-closed');
  check(await page.locator('.k-back').isHidden(),'reading has no Back');
  await page.keyboard.press('m'); check(await page.locator('.k-menu:not(.k-hidden)').count()===1,'MENU key opens');
  await page.keyboard.press('m'); await page.waitForTimeout(650); check(await page.locator('.k-menu.k-hidden').count()===1,'MENU key closes');
  check(await page.locator('.k-bar').evaluate(function(e){return e.offsetHeight===96;}),'shared 96px bar');
  check(await page.locator('.k-aa, .k-bar.k-has-action').count()===0,'reading options stay in the menu without a separate Aa action');
  await page.locator('#pageLabel').click(); check(!await page.locator('body').evaluate(function(e){return /immersive|full/.test(e.className);}), 'Bible has no immersive');
  await page.locator('.k-mbtn').click();
  await require('../../kit/tests/shots')(page,'bible','portrait-open');
  check((await page.locator('.k-row .k-label').allTextContents()).join('|')==='Underlines & notes|About|Text size|Face|Verse numbers|Cross-references|Bookmark 1 here|Bookmark 2 here|Close Bible','exact mockup rows');
  check(await page.locator('.k-ch.on').allTextContents().then(function(a){return a.join()==='M,Cardo,Shown,Off';}),'preferences from real store');
  await page.locator('.k-row').filter({hasText:'Text size'}).locator('.k-ch').last().click();
  check(await page.evaluate(function(){return Store.prefs().size==='xl';}),'size applied');
  await page.locator('.k-row').filter({hasText:'Face'}).locator('.k-ch').last().click();
  check(await page.evaluate(function(){return Store.prefs().face==='bookerly';}),'Bookerly retained');
  await page.locator('.k-row').filter({hasText:'Verse numbers'}).locator('.k-ch').last().click();
  check(await page.locator('html').evaluate(function(e){return /nov/.test(e.className);}), 'numbers hidden');
  await page.locator('.k-row').filter({hasText:'Cross-references'}).locator('.k-ch').last().click();
  check(await page.evaluate(function(){return Store.prefs().xr===true;}),'references on');
  await page.locator('.k-row').filter({hasText:'Bookmark 1 here'}).click();
  check(writes.some(function(w){return w[0]==='/api/bookmark' && w[1].n===1 && w[1].at==='GEN.1.1';}),'bookmark one real place');
  check(await page.locator('.k-row').filter({hasText:'Bookmark 1 set'}).count()===1,'bookmark feedback keeps menu open');
  await page.locator('.k-row').filter({hasText:'Bookmark 2 here'}).click();
  check(writes.some(function(w){return w[0]==='/api/bookmark' && w[1].n===2;}),'bookmark two');
  await page.locator('.k-mbtn').click(); await page.waitForTimeout(650);
  await page.mouse.click(1000,650);check(await page.evaluate(function(){return Reader.now().n===1;}),'right third once');
  await page.mouse.click(540,650);check(await page.evaluate(function(){return Reader.now().n===1;}),'middle does nothing');
  await page.mouse.click(70,650);check(await page.evaluate(function(){return Reader.now().n===0;}),'left third');
  await driver.swipe(page,800,650,-250,5);check(await page.evaluate(function(){return Reader.now().n===1;}),'swipe once');
  await driver.swipe(page,800,650,25,40);check(await page.evaluate(function(){return Reader.now().n===1;}),'text drag ignored');
  holdAnswer={kind:'hold',x:250,y:300};
  await page.locator('#sheet:not(.hidden)').waitFor();
  check(await page.locator('#sheet').textContent().then(function(t){return /Underline/.test(t);}), 'real hold poll opens verse actions');
  await page.locator('[data-tap=hl]').click(); check(writes.some(function(w){return w[0]==='/api/mark' && w[1].h===true;}),'hold sheet underline still writes');
  await page.evaluate(function(){ Sheet.verse(Reader.now(),Flow.verseAt(Reader.now(),Reader.now().n)); });
  await page.locator('[data-tap=nt]').click();await page.locator('#editBox').fill('A synthetic note');
  await require('../../kit/tests/shots')(page,'bible','verse-note-editor');
  await page.locator('.k-act').click();
  check(writes.some(function(w){return w[0]==='/api/mark' && w[1].n==='A synthetic note';}), 'note editor saves');
  await page.setViewportSize({width:1448,height:972});
  await page.waitForFunction(function(){return Reader.now().el.style.webkitColumnCount==='2';});
  check(await page.locator('.flow').first().evaluate(function(e){return e.style.webkitColumnCount==='2';}),'landscape two columns');
  await page.locator('.k-mbtn').click();
  await require('../../kit/tests/shots')(page,'bible','landscape-open');
  check(await page.locator('#view').evaluate(function(e){return e.getBoundingClientRect().left===0;}),'drawer reflow');
  check(await page.locator('.flow').first().evaluate(function(e){return e.style.webkitColumnCount==='1';}),'drawer single column');
  check(await page.locator('.k-row').last().textContent()==='Close Bible','close ends page one in landscape');
  check(await page.locator('.k-menu-number').textContent()==='1 / 2','drawer paginated');
  await page.locator('.k-menu-number').click();check(await page.locator('.k-rows').textContent().then(function(t){return /Bookmark/.test(t);}), 'later rows reachable');
  await page.evaluate(function(){KitMenu.close();KitPrefs.get=function(){return true;};Menu.open();});
  check(await page.locator('.k-ico').count()>0,'icons from shared preference');
  check(await page.locator('.k-row').filter({hasText:'Verse numbers'}).locator('.k-label').evaluate(function(e){return e.scrollWidth<=e.clientWidth+1;}),'landscape choice label is not clipped with icons');
  await page.locator('.k-row').filter({hasText:'About'}).click();
  check(await page.locator('#about').isVisible(),'About still opens');
  await require('../../kit/tests/shots')(page,'bible','about');
  await page.locator('.k-back').click();
  await page.locator('.k-title').click();check(await page.locator('#jump').isVisible(),'title still opens book grid');
  check(await page.locator('.k-back').isVisible(),'Books Back shown');
  await page.locator('[data-tap=book][data-r=GEN]').click();
  check(await page.locator('.k-title').textContent()==='Genesis','chapter picker title');
  await require('../../kit/tests/shots')(page,'bible','chapter-picker');
  await page.locator('.k-back').click();
  check(await page.locator('.k-title').textContent()==='Books','chapters Back to Books');
  await page.keyboard.press('Escape');
  check(await page.locator('#jump').isHidden() && await page.locator('.k-back').isHidden(),'Books Esc returns to reading');
  await page.locator('.k-title').click();
  await page.evaluate(function(){Menu.open();});
  await page.locator('.k-row').filter({hasText:'About'}).click();
  check(await page.locator('#about').isVisible() && await page.locator('#jump').isHidden(),'menu navigation replaces previous Bible screen');
  await page.locator('.k-back').click();
  check(await page.locator('#about').isHidden() && await page.locator('#jump').isHidden(),'sub-screen Back leaves only reading');
  await page.evaluate(function(){Kit.quit=function(){window.closedApp=true;};Menu.open();});
  await page.locator('.k-row').last().click();check(await page.evaluate(function(){return closedApp && !KitMenu.isOpen();}),'Close Bible dispatches quit');
  check(errors.length===0,errors.join());
  console.log('Bible language: '+count+' checks passed');
 } finally {await browser.close();}
})().catch(function(e){console.error(e);process.exit(1);});
