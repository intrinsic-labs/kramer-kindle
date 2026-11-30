var assert=require('assert'), driver=require('../../kit/tests/reading-browser.js');
var chromium=require('../../kit/tests/browser.js').find('Reader language');
if(!chromium){process.exit(0);}
var count=0;
function check(v,label){assert.ok(v,label);count++;}
(async function(){
 var browser=await chromium.launch();
 try {
  var page=await browser.newPage({viewport:{width:1072,height:1348}}),writes=[],errors=[],position={},blocks=[],i;
  for(i=0;i<16;i++){blocks.push({k:'p',t:new Array(10).join('A quiet morning opens over the garden, and the path follows the trees beside the river. ')});}
  blocks.splice(2,0,{k:'table',head:['Name','Value'],rows:Array.from({length:24},function(_,n){return ['Row '+n,'A useful value'];}),align:['left','right']});
  var article={id:'sample',title:'A reading page with tables',site:'Example',from:'kindle',blocks:blocks};
  page.on('pageerror',function(e){errors.push(String(e));});page.setDefaultTimeout(5000);
  await driver.install(page,'reader',function(p,q,req){
   if(p==='/prefs'){return {icons:0};}
   if(p==='/api/news'){return {stories:Array.from({length:30},function(_,n){return {id:n+1,title:article.title,url:'https://example.test',site:'Example',points:5,comments:2};})};}
   if(p==='/api/comments'){return {title:'Comments',shown:0,count:0,points:5,blocks:[]};}
   if(p==='/api/saved'){return {items:[{id:'sample',title:article.title,site:'Example'}]};}
   if(p==='/api/position'){position=req.postDataJSON();return {};}
   if(p==='/api/read'||p==='/api/article'){return Object.assign({},article,position);}
   if(p==='/api/refresh'){return {blocks:blocks};}
   return {};
  },writes);
  async function openType() {
   await page.locator('.k-mbtn').click();
   await page.locator('.k-row').filter({hasText:'Text & type'}).click();
  }
  await page.goto('http://reader.test/');await page.locator('#box .row').first().waitFor();
  await require('../../kit/tests/shots')(page,'reader','portrait-closed');
  await page.locator('.k-mbtn').click();
  await require('../../kit/tests/shots')(page,'reader','portrait-open');
  await page.keyboard.press('Escape');
  check(await page.locator('.k-title').textContent()==='Reader','shared title');
  await driver.swipe(page,800,650,-250,5);check(await page.evaluate(function(){return Shell.page()===1;}),'list swipe preserves pagination');
  await page.keyboard.press('ArrowLeft');
  await page.locator('#box .row').first().click();await page.locator('.ahead').waitFor();
  await page.waitForFunction(function(){return Shell.showing().bar==='readBar';});
  check(await page.locator('.k-back').isVisible(),'article has bar Back');
  count += await require('../../kit/tests/card-case')(page,'reader','#box');
  await require('../../kit/tests/shots')(page,'reader','article');
  check(await page.locator('.k-bar').evaluate(function(e){return e.offsetHeight===96;}),'96px bar');
  await openType();
  check(await page.locator('.k-label').allTextContents().then(function(a){return a.join()==='Text size,Face';}),'Aa exact rows');
  check(await page.locator('.k-menu').evaluate(function(e){return e.getBoundingClientRect().bottom<400;}),'Aa rule snaps to a line without a paragraph-sized blank');
  check(await page.locator('.k-bar.k-has-action').count()===0 && await page.locator('.k-burger').count()===1,'type options use the menu without a separate Aa action');
  check(await page.locator('.k-ch.on').allTextContents().then(function(a){return a.join()==='M,Bookerly';}),'real stored prefs');
  await page.locator('.k-row').filter({hasText:'Text size'}).locator('.k-ch').last().click();
  check(await page.evaluate(function(){return Look.size()==='xl';}),'size choice applied');
  await page.locator('.k-row').filter({hasText:'Face'}).locator('.k-ch').first().click();
  check(await page.evaluate(function(){return Look.face()==='cardo';}),'Cardo applied');
  await page.locator('.k-row').filter({hasText:'Face'}).locator('.k-ch').last().click();
  check(await page.evaluate(function(){return Look.face()==='bookerly';}),'Bookerly applied');
  await page.keyboard.press('Escape');
  await page.mouse.click(1000,650);check(await page.evaluate(function(){return Shell.page()===1;}),'right third once');
  await page.mouse.click(540,650);check(await page.evaluate(function(){return Shell.page()===1;}),'middle ignored');
  await openType();check(await page.evaluate(function(){return Shell.page()===1;}),'opening Aa keeps the page');await page.keyboard.press('Escape');check(await page.evaluate(function(){return Shell.page()===1;}),'closing Aa keeps the page');
  await page.locator('.k-mbtn').click();check(await page.evaluate(function(){return Shell.page()===1;}),'opening the menu keeps the page');await page.locator('.k-mbtn').click();
  await page.mouse.click(70,650);check(await page.evaluate(function(){return Shell.page()===0;}),'left third');
  await driver.swipe(page,800,650,-250,5);check(await page.evaluate(function(){return Shell.page()===1;}),'swipe');
  await driver.swipe(page,800,650,25,40);check(await page.evaluate(function(){return Shell.page()===1;}),'short drag ignored');
  await page.locator('#pageLabel').click();check(await page.locator('.k-bar').isHidden(),'immersive hides bar');
  await page.locator('#pageLabel').click();check(await page.locator('.k-bar').isVisible(),'page number restores bar');
  await page.locator('.k-mbtn').click();
  check(await page.locator('.k-row .k-label').allTextContents().then(function(a){return a.join()==='Comments,Save,Text & type,News,Saved,Close Reader';}),'article actions retained with automatic Close');
  await page.keyboard.press('Escape');await page.keyboard.press('ArrowRight');check(await page.evaluate(function(){return Shell.page()>0;}),'keyboard page turn');
  await page.setViewportSize({width:1448,height:972});
  await page.waitForFunction(function(){return Array.prototype.some.call(Kit.$('box').children,function(e){return e.offsetHeight>0 && parseFloat(e.style.left)===724;});});
  check(await page.evaluate(function(){var b=Kit.$('box'),a=Array.prototype.filter.call(b.children,function(e){return e.offsetHeight>0;});return a.some(function(e){return parseFloat(e.style.left)===724;});}),'two columns with unchanged text size');
  check(await page.evaluate(function(){return Look.size()==='xl';}),'same landscape size');
  count += await require('../../kit/tests/card-case')(page,'reader','#box','landscape-controls-card');
  await openType();check(await page.locator('#box').evaluate(function(e){return e.getBoundingClientRect().left===0;}),'drawer reflows left');
  await require('../../kit/tests/shots')(page,'reader','landscape-aa-open');
  await page.keyboard.press('Escape'); await page.locator('.k-mbtn').click();
  await require('../../kit/tests/shots')(page,'reader','landscape-open');
  await page.locator('.k-mbtn').click(); await openType();
  check(await page.locator('.k-menu-number').isHidden(),'Aa drawer fits without number');
  await page.evaluate(function(){KitPrefs.get=function(){return true;};KitMenu.refresh();});check(await page.locator('.k-ico-aa').count()===1,'Aa icon registry');
  await page.keyboard.press('Escape');await page.locator('.k-mbtn').click();await page.locator('.k-row').filter({hasText:'Saved'}).click();
  await page.locator('#box .row').first().click();await page.locator('.ahead').waitFor();
  await page.locator('.k-mbtn').click();check(await page.locator('.k-label').allTextContents().then(function(a){return a.indexOf('Refresh')>=0&&a.indexOf('Remove')>=0;}),'saved actions preserved');
  await page.keyboard.press('Escape');
  check(await page.locator('.tbl').count()>0,'pipe table blocks still tables');
  await page.keyboard.press('ArrowRight');
  await page.waitForFunction(function(){return Shell.page()===1;});
  await page.waitForTimeout(100);
  check(writes.some(function(w){return w[0]==='/api/position' && w[1].page===1 && w[1].sig;}),'saved position write retains layout signature');
  await page.evaluate(function(){Reading.saved('sample',Saved.open);});
  await page.waitForFunction(function(){return Shell.page()===1;});
  check(await page.evaluate(function(){return Shell.page()===1;}),'saved page reopens at exact position');
  await page.evaluate(function(){News.open();});
  await page.waitForFunction(function(){return Shell.showing().bar==='tabs';});
  await page.locator('#box .row').first().click();
  await page.waitForFunction(function(){return Shell.showing().bar==='readBar';});
  await page.locator('.k-back').click();
  await page.waitForFunction(function(){return Shell.showing().bar==='tabs';});
  check(await page.locator('.k-back').isHidden(),'article Back returns to root list');
  await page.locator('#box .row').first().click();
  await page.waitForFunction(function(){return Shell.showing().bar==='readBar';});
  await page.locator('.k-mbtn').click();
  await page.locator('.k-row').filter({hasText:'Comments'}).click();
  await page.waitForFunction(function(){return Shell.showing().bar==='talkBar';});
  check(await page.locator('.k-back').isVisible(),'comments Back shown');
  await page.locator('.k-back').click();
  await page.waitForFunction(function(){return Shell.showing().bar==='readBar';});
  check(await page.locator('.k-back').isVisible(),'comments Back returns to the article it came from');
  await page.locator('.k-back').click();
  await page.waitForFunction(function(){return Shell.showing().bar==='tabs';});
  check(await page.locator('.k-back').isHidden(),'then article Back returns to the list');
  await page.evaluate(function(){Kit.quit=function(){window.closedApp=true;};Chrome.open();});
  await page.locator('.k-row').last().click();check(await page.evaluate(function(){return closedApp && !KitMenu.isOpen();}),'Close Reader dispatches quit');
  check(errors.length===0,errors.join());
  console.log('Reader language: '+count+' checks passed');
 }finally{await browser.close();}
})().catch(function(e){console.error(e);process.exit(1);});
