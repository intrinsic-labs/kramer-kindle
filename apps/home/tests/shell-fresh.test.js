/* A hosted page changes only when its own static files change at the next open. */
var assert = require('assert'), fs = require('fs'), path = require('path');
var chromium = require('../../kit/tests/browser').find('ShellHost deploy freshness');
if (!chromium) { process.exit(0); }
(async function () {
  var browser = await chromium.launch(), sum = 'first', loads = 0, limit = 4;
  try {
    var page = await browser.newPage(), errors = [];
    page.on('pageerror', function (e) { errors.push(e.message); });
    await page.route('**/*', function (route) {
      var url = new URL(route.request().url());
      if (url.pathname === '/shell-open') {
        return route.fulfill({ json: { ok: true, warmLimit: limit, sum: sum }, headers: { 'Access-Control-Allow-Origin': '*' } });
      }
      if (url.pathname === '/shell-close') { return route.fulfill({ json: { ok: true }, headers: { 'Access-Control-Allow-Origin': '*' } }); }
      if (/shell\.js$/.test(url.pathname)) {
        return route.fulfill({ contentType: 'text/javascript', body: fs.readFileSync(path.join(__dirname, '../static/shell.js'), 'utf8') });
      }
      if (url.pathname === '/apps/home/static/index.html') {
        return route.fulfill({ contentType: 'text/html', body: '<div id="shell" class="hidden"></div><script src="shell.js"></script>' });
      }
      loads++;
      return route.fulfill({ contentType: 'text/html', body: '<script>window.version=' + JSON.stringify(sum) + '</script>' });
    });
    await page.goto('http://shell.test/apps/home/static/index.html');
    async function open(app) {
      app = app || 'reader';
      await page.evaluate(function (a) { return new Promise(function (done) { ShellHost.open(a, null, done); }); }, app);
      await page.waitForFunction(function (a) {
        var f = document.querySelectorAll('iframe'), i;
        for (i = 0; i < f.length; i++) { if (f[i].style.display === 'block') { return ShellHost.active() === a && f[i].contentWindow.version; } }
        return false;
      }, app);
    }
    async function close() { await page.evaluate(function () { ShellHost.close(); }); }
    await open();
    assert.equal(loads, 1);
    await close();
    await open();
    assert.equal(loads, 1, 'unchanged app stays warm');
    sum = 'second';
    await open();
    assert.equal(loads, 1, 'current page is not replaced mid-use');
    await close();
    await open();
    await page.waitForFunction(function () { return document.querySelector('iframe').contentWindow.version === 'second'; });
    assert.equal(loads, 2, 'changed app gets a fresh iframe');
    assert.equal(await page.locator('iframe').count(), 1, 'old iframe removed');
    await close();
    await open();
    assert.equal(loads, 2, 'new page stays warm on another open');
    sum = '';
    await close();
    await open();
    assert.equal(loads, 2, 'no sum keeps the warm page');
    await close();
    limit = 2; sum = 'second';
    await open('notes');
    assert.equal(loads, 3);
    await close();
    sum = 'third';
    await open('notes');
    assert.equal(loads, 4, 'notes replaced');
    assert.equal(await page.locator('iframe').count(), 2, 'replacing notes keeps reader warm within the limit of two');
    assert.deepEqual(errors, []);
    console.log('ShellHost deploy freshness passed');
  } finally { await browser.close(); }
})().catch(function (e) { console.error(e); process.exitCode = 1; });
