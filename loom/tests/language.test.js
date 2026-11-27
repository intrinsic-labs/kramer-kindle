/* Shipped Loom against synthetic routes only. No helper, network or device. */
var assert = require('assert'), fs = require('fs'), path = require('path');
var root = path.resolve(__dirname, '../..'), browserKit = require('../../apps/kit/tests/browser.js');
var chromium = browserKit.find('Loom language');
if (!chromium) { process.exit(0); }
var count = 0, shots = process.env.SHOTS;
function check(v, why) { assert.ok(v, why); count++; }
(async function () {
  var browser = await chromium.launch();
  try {
    var page = await browser.newPage({viewport:{width:1072,height:1348}}), writes = [], errors = [], nextHold = null;
    var state = {v:1,id:'part3',title:'the-rigs-i-hear',position:3,siblings:3, before:'Sometimes, when the fog rolls in thick and heavy,\n',
      text:'the lights blur into crimson halos, and the groaning metal sounds so close I swear the rigs are wading toward the shore, dragging their',
      branches:3,tokens:160,engine:'Fake storyteller',system:true,children:0};
    page.on('pageerror', function (e) { errors.push(e.message); });
    await page.route('**/*', async function (route) {
      var req=route.request(), u=new URL(req.url()), name=u.pathname.slice(1), file, m;
      if (name.indexOf('api/')===0 || name==='prefs') {
        if (req.method()==='POST') { writes.push([name,req.postDataJSON()]); }
        var data = name==='api/state' || name.indexOf('api/do/')===0 ? state : {};
        if (name==='api/hold') { await new Promise(function(r){setTimeout(r,250);}); data=nextHold || {}; nextHold=null; }
        if (name==='api/below') { data={id:'part3',below:2,is_root:false}; }
        if (name==='api/models') { data={rows:[{label:'Storyteller',value:'fake',current:true}]}; }
        if (name==='api/model') { data={id:'fake',name:'Storyteller',facts:[['Context','4096']],says:'A synthetic model.',current:false}; }
        if (name==='api/system') { data={on:true,text:'Continue the story.'}; }
        return route.fulfill({contentType:'application/json',body:JSON.stringify(data),headers:{'Access-Control-Allow-Origin':'*'}});
      }
      {
        name=name || 'index.html'; file=path.join(root,'loom/loomlib/web/static',name);
        m=/^kit-(menu|icons|prefs|pages)\.js$/.exec(name);
        if(m){file=path.join(root,'apps/kit',m[1]+'.js');}
        if(name==='lang.css'||name.indexOf('icons/')===0){file=path.join(root,'apps/kit',name);}
      }
      if (name.endsWith('DepartureMono-Regular.ttf')) { file=path.join(root,'apps/kit/fonts/DepartureMono-Regular.ttf'); }
      if(!fs.existsSync(file)){return route.fulfill({status:404,body:''});}
      return route.fulfill({body:fs.readFileSync(file),contentType:file.endsWith('.js')?'application/javascript':file.endsWith('.css')?'text/css':file.endsWith('.ttf')?'font/ttf':'text/html'});
    });
    await page.goto('http://127.0.0.1:8377/');
    await page.waitForFunction(function(){return document.getElementById('title').textContent==='the-rigs-i-hear';});
    await page.waitForTimeout(800);
    count += await require('../../apps/kit/tests/card-case')(page,'loom','#story');
    check(await page.locator('.k-bar').count()===1,'one kit bar');
    check(await page.locator('#nav .k-btn').count()===6,'six kit tools');
    check(await page.locator('#gen').evaluate(function(e){var s=getComputedStyle(e);return /Departure Mono/.test(s.fontFamily)&&s.textTransform==='uppercase'&&s.borderTopColor==='rgba(0, 0, 0, 0)';}),'mono caps plain tools');
    if(shots){fs.mkdirSync(shots,{recursive:true});await page.screenshot({path:path.join(shots,'portrait-closed.png')});}
    await page.locator('.k-mbtn').click();
    check(await page.locator('.k-rows').textContent().then(function(t){return /Fake storyteller/.test(t)&&/3 × 160 tokens/.test(t)&&/System prompt.*On/.test(t)&&/Close Loom/.test(t);}), 'menu values from real state and automatic Close');
    check(await page.locator('#more').count()===0,'old menu removed');
    if(shots){await page.screenshot({path:path.join(shots,'portrait-open.png')});}
    await page.keyboard.press('Escape');
    await page.locator('#strip').click();
    check(await page.locator('.k-bar').isVisible()===false,'number hides chrome');
    check(await page.locator('#iPage').isVisible(),'immersive number reachable');
    await page.locator('#iPage').click();
    check(await page.locator('.k-bar').isVisible(),'number restores chrome');
    await page.locator('#gen').click();
    await page.waitForTimeout(50);
    check(writes.filter(function(w){return w[0]==='api/do/generate';}).length===1,'one generate request');
    await page.locator('#write').click(); await page.locator('#box').fill('Next part.'); await page.locator('.k-act').click();
    await page.waitForFunction(function(){return document.getElementById('compose').className.indexOf('hidden')>=0;});
    check(writes.filter(function(w){return w[0]==='api/do/write'&&w[1].text==='Next part.';}).length===1,'one write request');
    await page.setViewportSize({width:1448,height:972}); await page.waitForTimeout(100);
    check(await page.locator('#nav').evaluate(function(e){var r=e.getBoundingClientRect();return r.width===400&&r.left===1016&&r.top===200;}),'landscape rail');
    check(await page.locator('#story').evaluate(function(e){return e.clientWidth===936;}),'landscape reading measure');
    if(shots){await page.screenshot({path:path.join(shots,'landscape-closed.png')});}
    await page.locator('.k-mbtn').click();
    check(await page.locator('#story').evaluate(function(e){var r=e.getBoundingClientRect();return r.left===40&&r.right===innerWidth-730;}),'drawer reflows text into left half');
    if(shots){await page.screenshot({path:path.join(shots,'landscape-open.png')});}
    await page.keyboard.press('Escape');
    async function choose(label) {
      if (!await page.evaluate(function(){return KitMenu.isOpen();})) { await page.locator('.k-mbtn').click(); }
      for (var i=0;i<4;i++) {
        var row=page.locator('.k-row').filter({has:page.locator('.k-label').getByText(label,{exact:true})});
        if (await row.count()) { await row.click(); return; }
        await page.evaluate(function(){KitMenu.turn(1);});
      }
      throw new Error('Missing menu destination: '+label);
    }
    await choose('Edit title');
    if(shots){await page.screenshot({path:path.join(shots,'title-edit.png')});}
    await page.locator('#titleBox').fill('renamed-tree'); await page.locator('.k-act').click();
    await page.waitForTimeout(80);
    check(writes.filter(function(w){return w[0]==='api/do/title'&&w[1].text==='renamed-tree';}).length===1,'title edit still dispatches');
    await choose('Model');
    await page.locator('#list:not(.hidden)').waitFor();
    check(await page.locator('.k-back').isVisible(),'model list Back shown');
    if(shots){await page.screenshot({path:path.join(shots,'model-list.png')});}
    await page.locator('#listRows [data-row="0"]').click();
    await page.waitForFunction(function(){return document.getElementById('cardName').textContent==='Storyteller';});
    check(await page.locator('#cardName').textContent()==='Storyteller','model card reachable');
    check(await page.locator('.k-back').isVisible(),'model card Back shown');
    if(shots){await page.screenshot({path:path.join(shots,'model-card.png')});}
    await page.locator('.k-back').click();
    check(await page.locator('#list').isVisible(),'model card Back returns to model list');
    await page.locator('#listRows [data-row="0"]').click();
    await page.locator('#cardUse').click(); await page.waitForTimeout(80);
    check(writes.filter(function(w){return w[0]==='api/do/model'&&w[1].id==='fake';}).length===1,'model selection still dispatches');
    await choose('System prompt');
    await page.locator('#sysBox').fill('A changed system prompt.'); await page.locator('.k-act').click();
    await page.waitForTimeout(80);
    check(writes.filter(function(w){return w[0]==='api/do/system'&&w[1].text==='A changed system prompt.';}).length===1,'system prompt still dispatches');
    await choose('Delete'); await page.waitForTimeout(80);
    check(writes.filter(function(w){return w[0]==='api/do/delete';}).length===0,'first delete only asks');
    await choose('Delete'); await page.waitForTimeout(80);
    check(writes.filter(function(w){return w[0]==='api/do/delete'&&w[1].id==='part3';}).length===1,'confirmed delete bound to node');
    for (var action of ['parent','prev','next','child']) { await page.locator('[data-do="'+action+'"]').click(); await page.waitForTimeout(30); }
    check(['parent','prev','next','child'].every(function(a){return writes.filter(function(w){return w[0]==='api/do/'+a;}).length===1;}),'four node arrows dispatch once');
    nextHold={kind:'hold',x:300,y:650};
    await page.waitForFunction(function(){return LoomNodeMenu.isOpen();});
    check(await page.locator('#text').evaluate(function(e){return e.className==='held';}),'helper hold underlines node');
    await page.waitForTimeout(1600); await page.locator('#nmStar').click(); await page.waitForTimeout(80);
    check(writes.filter(function(w){return w[0]==='api/do/star';}).length===1,'held Star still dispatches once');
    // Long paragraphs remain paged after resize and entering/leaving full page.
    state.text=new Array(240).join('A long story continues over whole lines. '); state.v++;
    await page.reload(); await page.waitForTimeout(800);
    check(await page.locator('#pageNo').textContent().then(function(t){return Number(t.split('/')[1])>1;}),'long story paged');
    await page.locator('#strip').click();
    check(await page.locator('#iPage').textContent().then(function(t){return Number(t.split('/')[1])>1;}),'long immersive story paged');
    await page.mouse.move(900,400); await page.mouse.down(); await page.mouse.move(500,405); await page.mouse.up();
    check(await page.locator('#iPage').textContent().then(function(t){return /^2 \/ /.test(t);}), 'immersive swipe turns once');
    await page.locator('#iPage').click();
    check(errors.length===0,'no browser errors: '+errors.join('; '));
    console.log('Loom language: '+count+' checks passed');
  } finally {await browser.close();}
})().catch(function(e){console.error(e);process.exit(1);});
