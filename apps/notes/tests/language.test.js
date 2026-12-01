/* Notes' shipped page with synthetic helper routes. Never contacts a device or live data. */
var assert = require('assert'), fs = require('fs'), path = require('path'), cp = require('child_process');
var root = path.resolve(__dirname, '../../..'), base = path.join(root,'apps/notes/static');
var chromium = require('../../kit/tests/browser.js').find('Notes language');
if (!chromium) { process.exit(0); }
var count = 0;
function check(v, label) { assert.ok(v,label); count++; }
(async function () {
  var browser = await chromium.launch();
  try {
    var page = await browser.newPage({viewport:{width:1072,height:1348}}), errors = [], writes = [], reads = [];
    page.setDefaultTimeout(5000); page.on('pageerror', function (e) { errors.push(String(e)); });
    await page.route('**/*',async function (route) {
      var req=route.request(), u=new URL(req.url()), name=u.pathname.slice(1), answer;
      if (u.pathname.indexOf('/api/') === 0 || u.pathname === '/prefs') {
        reads.push(u.pathname+u.search);
        if (req.method() === 'POST') { writes.push([u.pathname,req.postDataJSON()]); }
        if (u.pathname === '/api/notes') { answer={notes:[{id:'sample.md',title:'Sample',line:'Words',tags:['study'],folder:'Work',at:1795017600}]}; }
        else if (u.pathname === '/api/shelves') { answer={all:1,folders:[{name:'Work',count:1}],loose:0,tags:[{tag:'study',count:1}],backup:null}; }
        else if (u.pathname === '/api/read') { answer={blocks:[{k:'title',x:'Sample'},{k:'para',x:'Words #study'}]}; }
        else if (u.pathname === '/api/note') { answer={id:'sample.md',text:'Sample\nWords #study'}; }
        else if (u.pathname === '/api/backup') { answer={said:'Backed up.'}; }
        else if (u.pathname === '/api/keyboard') { answer={connected:false}; }
        else if (u.pathname === '/prefs') { answer={icons:0}; }
        else { answer={}; }
        return route.fulfill({status:200,contentType:'application/json',body:JSON.stringify(answer),headers:{'Access-Control-Allow-Origin':'*'}});
      }
      if (!name) { name='index.html'; }
      if (name === 'key.js') { return route.fulfill({body:'var RELAY_KEY="fixture";'}); }
      var file=path.join(base,name), match=/^kit-(menu|icons|prefs|pages|card)\.js$/.exec(name);
      if (match) { file=path.join(root,'apps/kit',match[1]+'.js'); }
      if (name === 'kit-card.css') { file = path.join(root, 'apps/kit/card.css'); }
      if (name==='lang.css' || name.indexOf('icons/')===0) { file=path.join(root,'apps/kit',name); }
      if (!fs.existsSync(file)) { return route.fulfill({status:404,body:''}); }
      return route.fulfill({body:fs.readFileSync(file),contentType:name.endsWith('.js')?'application/javascript':name.endsWith('.css')?'text/css':name.endsWith('.svg')?'image/svg+xml':'text/html'});
    });
    await page.goto('http://notes.test/');
    await page.locator('#box .note').waitFor();
    check(await page.locator('.k-title').textContent()==='Notes','shared bar title');
    check(await page.locator('.k-act').textContent()==='NEW','list bar offers NEW');
    check(await page.locator('#pageLabel').textContent()==='1 / 1','single page number visible');
    count += await require('../../kit/tests/card-case')(page,'notes','#box');
    await require('../../kit/tests/shots')(page,'notes','portrait-closed');
    await page.locator('.k-mbtn').click();
    await page.locator('.k-section').last().waitFor();
    await require('../../kit/tests/shots')(page,'notes','portrait-open');
    check(await page.locator('.k-section').allTextContents().then(function (v) { return v.join() === 'Folders,Tags,This Kindle'; }),'real menu sections');
    check(await page.locator('.k-row').last().textContent()==='Close Notes','close at menu end');
    check(await page.locator('.k-row').allTextContents().then(function (v) { return v.some(function (s) { return /All notes.*1$/.test(s); }); }),'real count');
    await page.keyboard.press('ArrowDown'); await page.keyboard.press('Enter');
    check(await page.locator('.k-menu.k-hidden').count()===1,'keyboard menu activation');
    await page.locator('.k-mbtn').click(); await page.locator('.k-row').filter({hasText:'Work'}).click();
    check(reads.some(function (s) { return /folder=Work/.test(s); }),'folder filter');
    await page.locator('.k-back').click();
    await page.waitForFunction(function(){return document.querySelector('.k-title').textContent==='Notes';});
    check(await page.locator('.k-back').isHidden(),'folder Back restores root filter and hides Back');
    await page.locator('.k-mbtn').click(); await page.locator('.k-row').filter({hasText:'#study'}).click();
    check(reads.some(function (s) { return /tag=study/.test(s); }),'tag filter');
    await page.locator('.k-mbtn').click(); await page.locator('.k-row').filter({hasText:'Search'}).click();
    check(await page.locator('.k-back').isVisible(),'search prompt shows Back');
    await require('../../kit/tests/shots')(page,'notes','search');
    await page.locator('#askBox').fill('needle'); await page.locator('.k-act').click();
    await page.waitForFunction(function () { return document.querySelector('.k-title').textContent.indexOf('needle')>=0; });
    check(reads.some(function (s) { return /q=needle/.test(s); }),'search');
    await page.locator('.k-mbtn').click(); await page.locator('.k-row').filter({hasText:'New folder'}).click();
    await page.locator('#askBox').fill('Scratch'); await page.locator('.k-act').click();
    await page.waitForFunction(function () { return /hidden/.test(document.getElementById('ask').className); });
    check(writes.some(function (w) { return w[0]==='/api/folder' && w[1].name==='Scratch'; }),'new folder');
    await page.locator('.k-mbtn').click(); await page.locator('.k-row').filter({hasText:'Back up to the Mac'}).click();
    await page.locator('#note').filter({hasText:'Backed up.'}).waitFor();
    check(writes.some(function (w) { return w[0]==='/api/backup'; }),'backup');
    await page.locator('[data-tap=kitNoteClose]').click();
    await page.locator('#box .note').click(); await page.locator('#read:not(.hidden)').waitFor();
    check(await page.locator('.k-back').isVisible(),'reading shows shared bar Back');
    await require('../../kit/tests/shots')(page,'notes','note');
    await page.locator('.k-mbtn').click();
    check(await page.locator('.k-ch.on').count()===3,'note text and orientation settings retained');
    await page.locator('.k-row').filter({hasText:'Size'}).locator('.k-ch').last().click();
    check(await page.locator('html').evaluate(function (e) { return /z-l/.test(e.className); }),'existing size preference applied');
    await page.keyboard.press('Escape');
    check(await page.locator('.k-act').textContent()==='Edit','note bar survives preference redraw');
    await page.locator('.k-mbtn').click();
    await page.keyboard.press('Escape');
    await page.setViewportSize({width:1448,height:972});
    await page.locator('.k-mbtn').click();
    check(await page.locator('#readBox').evaluate(function(e){var r=e.getBoundingClientRect();return r.left===0 && r.right===innerWidth-690;}),'note reflows left beside right drawer');
    await page.keyboard.press('Escape');
    await page.setViewportSize({width:1072,height:1348});
    await page.locator('.k-back').click();
    await page.locator('.k-bar .k-act').click();
    check(await page.locator('#edit:not(.hidden)').count()===1,'New in the bar opens a new note');
    await require('../../kit/tests/shots')(page,'notes','writing');
    check(errors.length===0,'no page errors: '+errors.join());
    console.log('Notes language: '+count+' checks passed');
  } finally { await browser.close(); }
})().catch(function (e) { console.error(e); process.exit(1); });
