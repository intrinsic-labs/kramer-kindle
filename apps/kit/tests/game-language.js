/* Shipped game pages, synthetic HTTP only. Each wrapper runs one browser at a time. */
var assert = require('assert'), driver = require('./reading-browser.js');
module.exports = async function (app, title) {
  var chromium = require('./browser.js').find(title + ' language');
  if (!chromium) { return; }
  var browser = await chromium.launch(), count = 0, errors = [];
  function check(v, why) { assert.ok(v, why); count++; }
  try {
    var page = await browser.newPage({viewport:{width:1072,height:1348}});
    page.setDefaultTimeout(5000); page.on('pageerror', function(e) { errors.push(String(e)); });
    await driver.install(page, app, function () { return {}; }, []);
    await page.goto('http://' + app + '.test/');
    check(await page.locator('.k-bar .k-title').textContent() === title, 'shared titled bar');
    check(await page.locator('#close, #head, #more').count() === 0, 'old chrome removed');
    var fresh = (await page.locator('[data-tap=fresh].k-outline').textContent()).toUpperCase();
    check(fresh === (app === 'sokoban' ? 'RESTART' : 'NEW'), 'NEW (Sokoban: RESTART) is an outline button');
    count += await require('./card-case')(page,app,'#board');
    await require('./shots')(page, app, 'portrait-closed');
    await page.locator('.k-mbtn').click();
    await require('./shots')(page, app, 'portrait-open');
    var labels = await page.locator('.k-menu .k-label').allTextContents();
    check(labels[labels.length-1] === 'Close ' + title, 'automatic Close ends menu');
    check(labels.length > 1, 'game options in menu');
    {
      check(await page.evaluate(function () {
        var bottom = document.querySelector('.k-menu').getBoundingClientRect().bottom, rows = document.querySelectorAll('#board tr'), i, r;
        for (i = 0; i < rows.length; i++) { r = rows[i].getBoundingClientRect(); if (r.top < bottom - 1 && r.bottom > bottom + 1) { return false; } }
        return true;
      }), 'menu rule falls between board rows');
    }
    if (app === 'chess') {
      check((await page.locator('.k-menu .k-ch.on').allTextContents()).join() === 'Two,On', 'current player and turn settings');
      await page.locator('.k-ch').filter({hasText:/^Kindle$/}).click();
      check(await page.evaluate(function () { return Prefs.get(4).solo; }), 'player choice saved');
      await page.locator('.k-ch').filter({hasText:/^Hard$/}).click();
      check(await page.evaluate(function () { return Prefs.get(4).level === 2; }), 'difficulty choice saved');
      await page.locator('.k-ch').filter({hasText:/^Two$/}).click();
    }
    if (app === 'mines') {
      check((await page.locator('.k-menu .k-ch.on').allTextContents()).join() === 'Dig,9×9', 'current blocks');
      await page.locator('.k-menu .k-ch').filter({hasText:'Flag'}).click();
      check(await page.locator('#flag').getAttribute('class').then(function(s){return /on/.test(s);}), 'menu mode changes board controls');
      await page.locator('.k-menu .k-ch').filter({hasText:'12×12'}).click();
      check(await page.locator('#board td').count() === 144, 'size changes board');
      await page.locator('.k-menu .k-ch').filter({hasText:'9×9'}).click();
    }
    await page.locator('.k-mbtn').click();
    if (app === 'chess') {
      await page.locator('#s52').click(); await page.locator('#s36').click();
      check(await page.evaluate(function () { return Save.get().moves.length === 1; }), 'pawn move saved');
      await page.locator('[data-tap=undo]').click(); check(await page.evaluate(function(){return !Save.get();}), 'undo still works');
    } else if (app === 'game2048') {
      await page.evaluate(function () { Kit.fire('left'); Kit.fire('down'); Kit.fire('right'); });
      check(await page.evaluate(function () { return !!Save.game().back; }), 'one move playable and undo saved');
      var before = await page.evaluate(function(){return JSON.stringify(Save.game());});
      await page.locator('.k-mbtn').click(); await driver.swipe(page,500,300,-200,0);
      check(await page.evaluate(function(){return JSON.stringify(Save.game());}) === before, 'menu swipe does not play board');
      await page.locator('.k-mbtn').click();
    } else if (app === 'mines') {
      await page.locator('#c0').click(); check(await page.locator('#c0 .flag').count() === 1, 'flag playable');
      await page.locator('#dig').click(); await page.locator('#c1').click();
      check(await page.locator('#board td.open').count() > 0, 'dig playable');
    } else {
      await page.locator('[data-tap=dir][data-d="2"]').click();
      check(await page.locator('#sub').textContent().then(function(s){return /1 move/.test(s);}), 'one move playable');
      await page.locator('.k-mbtn').click(); await page.locator('.k-row').filter({has:page.locator('.k-label', {hasText:'Levels'})}).click();
      check(await page.locator('#pick').isVisible(), 'levels opens picker');
      await page.setViewportSize({width:1448,height:972}); await page.waitForTimeout(100);
      await page.locator('.k-back').click();
      check(await page.locator('#board').evaluate(function(e){return e.getBoundingClientRect().right<900;}), 'picker return refits the rotated board');
    }
    await page.setViewportSize({width:1448,height:972});
    if (app === 'mines') { await page.waitForFunction(function(){return document.getElementById('board').style.width==='810px';}); }
    check(await page.locator('#board').evaluate(function(e){var r=e.getBoundingClientRect(); return r.bottom<=972 && r.right<=1448;}), 'landscape board fits');
    check(await page.locator('#pad [data-tap], #acts [data-tap], #foot [data-tap], #stats [data-tap]').evaluateAll(function(els){return els.every(function(e){var r=e.getBoundingClientRect();return !r.width || (r.left>=0 && r.right<=1448 && r.bottom<=972);});}), 'landscape controls fit');
    if (app === 'mines') {
      check(await page.locator('#board td').first().evaluate(function(e){return Math.abs(e.getBoundingClientRect().width-90)<1;}), 'landscape 90px cells');
      check(await page.locator('#foot').evaluate(function(e){return e.getBoundingClientRect().left===928;}), 'landscape right rail');
      await page.locator('[data-size="2"]').click();
      check(await page.locator('#board').evaluate(function(e){return e.getBoundingClientRect().bottom<=972;}), 'largest landscape board fits');
    }
    await page.keyboard.press('m'); check(await page.locator('.k-menu:not(.k-hidden)').count()===1,'menu key');
    await page.keyboard.press('Escape'); check(await page.locator('.k-menu.k-hidden').count()===1,'escape closes menu');
    await page.evaluate(function(){Kit.quit=function(){window.didQuit=true;};});
    await page.locator('.k-mbtn').click(); await page.locator('.k-row').filter({hasText:'Close '+title}).click();
    check(await page.evaluate(function(){return window.didQuit;}), 'Close invokes quit');
    check(errors.length===0, errors.join('\n'));
    console.log(title+' language: '+count+' checks passed');
  } finally { await browser.close(); }
};
