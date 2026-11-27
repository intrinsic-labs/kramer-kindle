/* Destination geometry and real pointer dispatch, using the public kit. */
var assert=require('assert'), path=require('path');
var chromium=require('./browser').find('kit tabs');
if (!chromium) { process.exit(0); }
var count=0;
function check(v,why) { assert.ok(v,why); count++; }
(async function () {
 var browser=await chromium.launch();
 try {
  var page=await browser.newPage({viewport:{width:1072,height:1348}});
  await page.setContent('<div id="note" class="hidden"></div>');
  await page.addStyleTag({path:path.resolve('apps/kit/kit.css')});
  await page.addStyleTag({path:path.resolve('apps/kit/lang.css')});
  await page.route('**:8382/prefs*',function(r){return r.fulfill({contentType:'application/json',body:'{"icons":true}'});});
  for (var f of ['kit.js','prefs.js','icons.js','tabs.js']) { await page.addScriptTag({path:path.resolve('apps/kit',f)}); }
  await page.evaluate(function(){
   window.taps=[]; window.layouts=0;
   var names=['today','week','recipes','pantry','shop'], icons=['sun','calendar-days','book-open','package','list-checks'];
   KitTabs.set({tabs:names.map(function(id,i){return {id:id,label:id,icon:icons[i],onTap:function(){taps.push(id);}};}),on:'recipes',onLayout:function(){layouts++;}});
   Kit.start(8378);
  });
  async function iconState(selected) {
   return page.locator('.k-tab').evaluateAll(function(els, id) {
    return els.every(function(el) {
     var active=el.id==='tab-'+id, img=el.querySelector('img'), style=getComputedStyle(el.querySelector('span'));
     return /-fill[.]svg$/.test(img.getAttribute('src'))===active &&
      style.fontWeight===(active?'700':'400') && style.fontSize==='20px' &&
      getComputedStyle(el).backgroundColor==='rgba(0, 0, 0, 0)' &&
      getComputedStyle(el).color==='rgb(0, 0, 0)' && getComputedStyle(img).webkitFilter==='none' &&
      (!active || getComputedStyle(el,':before').display==='none');
    });
   }, selected);
  }
  for (var look of ['a','b']) {
   check(await page.locator('.k-tab').count()===5,look+' five columns');
   check(await page.locator('.k-tab-on').getAttribute('id')==='tab-recipes',look+' chosen');
   check(await page.locator('.k-tabs').evaluate(function(e){var r=e.getBoundingClientRect();return r.left===32&&r.right===innerWidth-32&&r.bottom===innerHeight-24;}),look+' page inset');
   check(await page.locator('.k-tabs').evaluate(function(e){var r=e.getBoundingClientRect();return Array.prototype.every.call(e.children,function(t,i){var b=t.getBoundingClientRect();return Math.abs(b.width-r.width/5)<1&&Math.abs(b.left-r.left-r.width*i/5)<1&&b.height===r.height;});}),look+' full equal columns');
   check(await page.locator('.k-tabs').evaluate(function(e){return e.offsetHeight===(e.className.indexOf('k-tabs-icons')>=0?112:96);}),look+' height');
   if(look==='a') {
    check(await page.locator('img').count()===0,'A no icons');
    check(await page.locator('.k-tab-on').evaluate(function(e){var s=getComputedStyle(e,':before');return s.width==='96px'&&s.height==='5px'&&s.bottom==='12px'&&s.marginLeft==='-48px'&&Math.abs(parseFloat(s.left)-e.getBoundingClientRect().width/2)<1;}),'A centred underline');
   } else {
    check(await page.locator('img').count()===5,'B icons');
    check(await iconState('recipes'),'B filled selected icon and bold label, outline and regular others; no block, inversion or underline');
   }
   await page.evaluate(function(){taps=[];});
   for(var i=0;i<5;i++) {
    var r=await page.locator('.k-tab').nth(i).boundingBox();
    await page.mouse.click(r.x+2,r.y+2); await page.mouse.click(r.x+r.width-2,r.y+r.height-2);
   }
   check(await page.evaluate(function(){return taps.join()==='today,today,week,week,recipes,recipes,pantry,pantry,shop,shop';}),look+' both corners fire each callback once');
   await page.evaluate(function(){KitTabs.select('pantry');});
   check(await page.locator('.k-tab-on').getAttribute('id')==='tab-pantry',look+' select moves mark');
   if(look==='b') { check(await iconState('pantry'),'B select moves filled icon and bold label'); }
   await page.evaluate(function(){KitTabs.select('recipes');});
   if(look==='a') {
    await page.evaluate(function(){KitPrefs.load(function(){KitTabs.refresh();});});
    await page.locator('.k-tabs-icons').waitFor();
    check(await page.evaluate(function(){return layouts===2;}),'preference callback redraws and lays out');
   }
  }
  await page.evaluate(function(){KitPrefs.set('icons',false);KitTabs.refresh();KitTabs.refresh();});
  check(await page.locator('img').count()===0,'switch back to words');
  check(await page.evaluate(function(){return layouts===3;}),'unchanged preference avoids repaint');
  await page.evaluate(function(){KitPrefs.set('icons',true);KitTabs.set({tabs:[{id:'search',label:'Search',icon:'search'}],on:'search'});});
  check(await page.locator('#tab-search img').getAttribute('src')==='icons/search.svg','unregistered fill falls back to outline');
  console.log('kit tabs: '+count+' checks passed');
 } finally {await browser.close();}
})().catch(function(e){console.error(e);process.exit(1);});
