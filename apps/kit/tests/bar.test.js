/* Shared bar geometry and Back routing, without a helper or device. */
var assert = require('assert'), path = require('path');
var chromium = require('./browser.js').find('kit bar');
if (!chromium) { process.exit(0); }
var count = 0;
function check(v, why) { assert.ok(v, why); count++; }
(async function () {
  var browser = await chromium.launch();
  try {
    var page = await browser.newPage({viewport:{width:1072,height:1348}});
    await page.setContent('<div class="k-page" style="position:absolute;top:96px;left:0;right:0;bottom:90px"></div><div class="k-page-number">1 / 3</div>');
    await page.addStyleTag({path:path.join(__dirname,'../lang.css')});
    await page.evaluate(function () { window.KitPrefs = {get:function () { return false; }}; });
    await page.addScriptTag({path:path.join(__dirname,'../menu.js')});
    await page.evaluate(function () {
      window.backs = 0;
      window.barOptions = {title:'A long title that must stay centred', onBack:function () { backs++; }, action:{label:'Edit'}};
      KitBar.set({title:'Root'});
      document.addEventListener('keydown', function (e) { KitMenu.keys(e, function () { KitMenu.open(); }); }, false);
    });
    check(await page.locator('.k-back').isHidden(), 'Back absent on root');
    await page.keyboard.press('Escape');
    check(await page.evaluate(function () { return backs === 0; }), 'root Esc does nothing');
    await page.evaluate(function () { KitBar.set(barOptions); });
    check(await page.locator('.k-back').isVisible(), 'Back shown with callback');
    await page.locator('.k-back').click();
    check(await page.evaluate(function () { return backs === 1; }), 'Back callback');
    check(await page.evaluate(function () {
      var b=document.querySelector('.k-back').getBoundingClientRect(), m=document.querySelector('.k-mbtn').getBoundingClientRect(), a=document.querySelector('.k-act').getBoundingClientRect(), t=document.querySelector('.k-title').getBoundingClientRect();
      return b.left===0 && b.width===140 && m.right===innerWidth && m.width===140 && a.right<=m.left && a.left>=t.right && (t.left+t.right)/2===innerWidth/2;
    }), 'separate left Back, right Menu, preceding action and centred title');
    var glyph = await page.locator('.k-burger').boundingBox();
    await page.locator('.k-mbtn').click();
    check(await page.locator('.k-back').isHidden(), 'menu hides Back');
    check(JSON.stringify(await page.locator('.k-mbtn .k-xmark').boundingBox())===JSON.stringify(glyph), 'cross occupies hamburger box');
    await page.keyboard.press('Escape');
    check(await page.evaluate(function () { return backs===1 && !KitMenu.isOpen(); }), 'Esc dismisses menu before Back');
    await page.keyboard.press('Escape');
    check(await page.evaluate(function () { return backs===2; }), 'closed Esc goes Back');
    await page.evaluate(function () { KitBar.set({title:'Root',onBack:null}); });
    check(await page.locator('.k-back').isHidden(), 'null removes Back after screen change');
    await page.setViewportSize({width:1448,height:972});
    await page.locator('.k-mbtn').click();
    check(await page.locator('.k-menu').evaluate(function (e) { var r=e.getBoundingClientRect(),s=getComputedStyle(e);return r.right===innerWidth && r.width===690 && r.top===96 && r.bottom===innerHeight && s.borderLeftWidth==='2px'; }), 'right drawer and left rule');
    check(await page.locator('.k-page').evaluate(function (e) {var r=e.getBoundingClientRect();return r.left===0 && r.right===innerWidth-690;}), 'page reflows left');
    check(await page.locator('.k-page-number').evaluate(function (e) {var r=e.getBoundingClientRect();return (r.left+r.right)/2===(innerWidth-690)/2;}), 'page number centres in left half');
    console.log('kit bar: '+count+' checks passed');
  } finally { await browser.close(); }
})().catch(function (e) { console.error(e); process.exit(1); });
