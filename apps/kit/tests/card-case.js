/* Shared assertion used inside each shipped-page browser suite. */
var assert = require('assert');
module.exports = async function (page, app, selector, shot) {
  var routeState = function (route) {
    return route.fulfill({json:{light:12,max:24,wifi:1,bt:0,plane:0,dark:0,awake:0},headers:{'Access-Control-Allow-Origin':'*'}});
  };
  await page.route('http://127.0.0.1:8382/**', routeState);
  var snapshot = function (e) {
    var copy = e.cloneNode(true), styled = copy.querySelectorAll('[style]');
    for (var i = 0; i < styled.length; i++) { styled[i].setAttribute('style', styled[i].style.cssText); }
    return {html:copy.innerHTML,x:e.scrollLeft,y:e.scrollTop};
  };
  var before = await page.locator(selector).evaluate(snapshot);
  await page.keyboard.press('F9');
  assert.ok(await page.locator('#controls').isVisible(), app + ': F9 opens controls');
  await page.waitForFunction(function () { return KitCard.state() && KitCard.state().light === 12; });
  assert.equal(await page.locator('#paneltitle').textContent(), 'Controls');
  if (app !== 'home') { assert.equal(await page.locator('#controls #turn, #controls #more').count(), 0, 'launcher-only actions omitted'); }
  var sizes = await page.locator('#dim, #lift').evaluateAll(function (els) { return els.map(function (e) { var s = getComputedStyle(e); return [e.id, e.offsetWidth, e.offsetHeight, s.paddingLeft, e.className]; }); });
  assert.ok(sizes.every(function (s) { return s[1] === 130 && s[2] === 100 && s[3] === '0px'; }), app + ': host CSS cannot change light controls: ' + JSON.stringify(sizes));
  await page.keyboard.press('ArrowRight');
  if (shot !== false) { await require('./shots')(page,app,shot || 'portrait-controls-card'); }
  await page.locator('#shut').click();
  assert.ok(await page.locator('#controls').isHidden(), app + ': cross closes');
  assert.deepStrictEqual(await page.locator(selector).evaluate(snapshot), before, app + ': exact page retained beneath card');
  await page.unroute('http://127.0.0.1:8382/**', routeState);
  return app === 'home' ? 5 : 6;
};
