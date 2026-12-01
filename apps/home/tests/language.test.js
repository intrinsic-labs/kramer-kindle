/* Real launcher and kit, synthetic loopback state. No Kindle or live services. */
var assert = require('assert'), fs = require('fs'), path = require('path'), http = require('http'), cp = require('child_process');
var root = path.resolve(__dirname, '../../..'), count = 0;
var chromium = require('../../kit/tests/browser.js').find('Home language');
if (!chromium) { process.exit(0); }
function check(v, message) { assert.ok(v, message); count++; }
(async function () {
  var server = http.createServer(function (req, res) {
    var file = req.url.split('?')[0], kit = { '/lang.css':'lang.css', '/kit-menu.js':'menu.js', '/kit-prefs.js':'prefs.js', '/kit-card.js':'card.js', '/kit-card.css':'card.css' };
    var target = kit[file] ? path.join(root, 'apps/kit', kit[file]) : path.join(root, 'apps/home/static', file === '/' ? 'index.html' : file);
    fs.readFile(target, function (err, data) {
      res.statusCode = err ? 404 : 200;
      res.setHeader('Content-Type', /css$/.test(file) ? 'text/css' : /js$/.test(file) ? 'text/javascript' : /svg$/.test(file) ? 'image/svg+xml' : 'text/html');
      res.end(err ? '' : data);
    });
  });
  await new Promise(function (done) { server.listen(0, '127.0.0.1', done); });
  var browser;
  try {
    browser = await chromium.launch();
    var page = await browser.newPage({ viewport:{ width:1072, height:1348 } }), requests = [], errors = [], drop = false;
    var state = { light:12, lastLight:12, max:24, wifi:1, bt:0, plane:0, dark:0, awake:1, side:0 }, icons = 0;
    page.on('pageerror', function (e) { errors.push(e.message); });
    await page.route('http://127.0.0.1:8382/**', async function (route) {
      var u = new URL(route.request().url()); requests.push(u.pathname + u.search);
      if (drop && u.pathname === '/state') { return; }
      if (u.pathname === '/prefs') {
        if (u.searchParams.has('icons')) { icons = Number(u.searchParams.get('icons')); }
        return route.fulfill({ json:{ icons:icons }, headers:{ 'Access-Control-Allow-Origin':'*' } });
      }
      var to = Number(u.searchParams.get('to')), key = u.pathname.slice(1);
      if (key === 'light') { state.light = to; if (to) { state.lastLight = to; } }
      else if (key === 'frontlight') { state.light = to ? state.lastLight : 0; }
      else if (key === 'turn') { state.side = to; }
      else if (u.searchParams.has('to')) { state[key] = to; }
      return route.fulfill({ json:state, headers:{ 'Access-Control-Allow-Origin':'*' } });
    });
    await page.addInitScript(function () { localStorage.setItem('home.look', 'poster'); });
    await page.goto('http://127.0.0.1:' + server.address().port);
    await page.waitForFunction(function () { return Controls.state(); });
    check(await page.locator('body').getAttribute('class') === 'look-moon', 'old saved look falls back to moon');
    for (var oldLook of ['blinds', 'contents', 'unknown']) {
      check(await page.evaluate(function (look) { localStorage.setItem('home.look', look); Looks.start(); return Looks.current().id === 'moon'; }, oldLook), 'legacy fallback ' + oldLook);
    }
    check(await page.evaluate(function () { return !Looks.next; }), 'no look picker API');
    check(fs.readdirSync(path.join(root, 'apps/home/static')).filter(function (s) { return /^look-.*\.js$/.test(s); }).join() === 'look-moon.js', 'only moon source remains');
    check(await page.locator('.cloud').count() === 2, 'two clouds');
    var approvedClouds = {
      'cloud-1.svg':'c0a38a97a437a0d6250c34e75eaa7fcb4b1660faf6f0307c965e5955f896fc08',
      'cloud-2.svg':'b8325250052976d33c387a6eebe24ebecfa7cd3b8959d0faed052c1c2416897d'
    };
    for (var art of Object.keys(approvedClouds)) {
      check(require('crypto').createHash('sha256').update(fs.readFileSync(path.join(root,'apps/home/static',art))).digest('hex') === approvedClouds[art], 'approved unmodified cloud ' + art);
    }
    await page.locator('.tile').filter({ hasText:'Games' }).click();
    check(await page.locator('#folder').isVisible(), 'Games opens');
    check(!await page.locator('#folder').textContent().then(function (s) { return /CLOSE/.test(s); }), 'cross only');
    check(await page.locator('#frontcloud').evaluate(function (e) { return getComputedStyle(e).visibility === 'hidden'; }), 'front cloud hidden');
    check(await page.locator('#top .when').evaluate(function (e) { return getComputedStyle(e).visibility === 'hidden'; }), 'date hidden');
    check(await page.locator('#shelf').evaluate(function (e) { return getComputedStyle(e).visibility === 'hidden'; }), 'names hidden');
    await page.locator('#folder [data-tap=folderShut]').click();
    check(await page.locator('#frontcloud').isVisible(), 'cloud restored');
    check(await page.locator('#gear, #gearicon, [data-tap=panel]').count() === 0, 'no bottom controls sign or tap target');
    await require('../../kit/tests/shots')(page,'home','portrait-closed');
    count += await require('../../kit/tests/card-case')(page,'home','#shelf');
    await page.keyboard.press('F9');
    await require('../../kit/tests/shots')(page,'home','portrait-controls-open');
    check(!await page.locator('#frontcloud').isVisible(), 'portrait card hides front cloud');
    check(await page.locator('#shelf .line').evaluateAll(function (lines) { var b=document.getElementById('controls').getBoundingClientRect();return lines.every(function (e) { var r=e.getBoundingClientRect();return getComputedStyle(e).visibility==='hidden' || !(r.top<b.bottom && r.bottom>b.bottom); }); }), 'card edge clips no Home line');
    check(await page.locator('#frontlight').textContent() === 'FRONT LIGHT', 'card label');
    check(await page.locator('#frontlight').getAttribute('class').then(function (s) { return /lit/.test(s); }), 'card front light lit');
    await page.locator('#frontlight').click();
    await page.waitForFunction(function () { return Controls.state().light === 0; });
    await page.locator('#frontlight').click();
    await page.waitForFunction(function () { return Controls.state().light === 12; });
    check(requests.filter(function (s) { return /^\/frontlight\?to=[01]&/.test(s); }).length === 2, 'card off/on paths');
    await page.locator('#turn').click();
    await page.waitForFunction(function () { return Controls.state().side === 1; });
    check(requests.filter(function (p) { return /^\/turn\?to=1&/.test(p); }).length === 1, 'card Rotate reaches guarded launcher handler once');
    await page.locator('#more').click();
    await page.waitForFunction(function () { return document.querySelector('#settings .k-row'); });
    check(await page.locator('#settings').isVisible(), 'SETTINGS opens full screen');
    check(!await page.locator('#controls').isVisible(), 'card closed');
    check(await page.locator('#settings .k-title').textContent() === 'Settings', 'KitBar title');
    check(await page.locator('#settings .k-back').isVisible() && await page.locator('#settings .k-mbtn').isHidden(), 'Settings Back without menu');
    await require('../../kit/tests/shots')(page,'home','settings');
    check(await page.locator('#settings .k-row').count() === 10, 'all ten rows');
    check(await page.locator('#settings .k-ch.on').allTextContents().then(function (s) { return s.join('|') === 'On · 12|On|Off|Off|Off|On|Off'; }), 'blocks reflect state');
    check(await page.locator('#settings .k-dots').count() === 10, 'leaders on all rows');
    await page.locator('[data-key=icons][data-to="1"]').click();
    await page.waitForFunction(function () { return KitPrefs.get('icons'); });
    check(await page.evaluate(function () { return JSON.parse(localStorage.getItem('kit-language-prefs')).icons; }), 'icons cache persists');
    check(await page.locator('#settings .k-ico').count() === 0, 'Settings stays iconless');
    check(requests.indexOf('/prefs?icons=1') >= 0, 'icons calls prefs endpoint');
    for (var key of ['wifi','bt','plane','dark','awake']) {
      var wanted = state[key] ? 0 : 1;
      await page.locator('[data-key=' + key + '][data-to="' + wanted + '"]').click();
      await page.waitForFunction(function (v) { return Controls.state()[v.key] === v.to; }, { key:key, to:wanted });
      check(requests.some(function (s) { return s.indexOf('/' + key + '?to=') === 0; }), key + ' uses card path');
    }
    await page.locator('[data-key=brightness][data-to="-1"]').click();
    await page.waitForFunction(function () { return Controls.state().light === 10; });
    check(await page.locator('.setting-level').textContent() === '10', 'brightness updates in place');
    await page.locator('[data-tap=settingRotate]').click();
    await page.waitForFunction(function () { return Controls.state().side === 1; });
    check(await page.locator('[data-tap=settingRotate] .k-value').textContent() === 'Landscape', 'orientation reflects helper');
    await page.evaluate(function () { window.kindle = { appmgr:{ start:function (s) { window.amazonRun = s; } } }; });
    await page.locator('[data-tap=settingAmazon]').click();
    await page.waitForFunction(function () { return window.amazonRun; });
    check(await page.evaluate(function () { return amazonRun === 'app://tech.hackerdude.shell_integration.launcher/mnt/us/klinux/device/home/settings.sh'; }), 'Kindle settings uses old Amazon path');
    await page.locator('#settings .k-back').click();
    check(!await page.locator('#settings').isVisible(), 'Back returns Home');
    await page.keyboard.press('F9'); await page.locator('#more').click();
    await page.keyboard.press('Escape');
    check(!await page.locator('#settings').isVisible(), 'Settings Esc returns Home');
    await page.setViewportSize({ width:1448, height:972 });
    await page.waitForFunction(function () { return document.body.className.indexOf('wide') >= 0; });
    await require('../../kit/tests/shots')(page,'home','landscape-closed');
    await page.keyboard.press('F9');
    await require('../../kit/tests/shots')(page,'home','landscape-controls-open');
    check(await page.locator('#top .when').evaluate(function (e) { return getComputedStyle(e).visibility === 'hidden'; }), 'landscape card hides intersecting date as a whole');
    await page.locator('#more').click();
    check(await page.locator('.settings-col').evaluateAll(function (cols) { return cols[0].getBoundingClientRect().top === cols[1].getBoundingClientRect().top && cols[1].getBoundingClientRect().left === 724; }), 'landscape two columns');
    check(await page.locator('#settings .k-row').evaluateAll(function (rows) { return rows.every(function (e) { var b=e.getBoundingClientRect(); return b.bottom <= innerHeight && b.right <= innerWidth; }); }), 'all landscape rows fit');
    // Unanswered helper must not prevent Settings paint or leave transport deaf.
    await page.waitForFunction(function () { return Controls.state().side === 1; });
    drop = true;
    await page.evaluate(function () { Controls.refresh(); });
    await page.locator('#settings .k-back').click();
    await page.keyboard.press('F9'); await page.locator('#more').click();
    check(await page.locator('#settings').isVisible(), 'paint while helper is stalled');
    await page.waitForTimeout(5200); drop = false;
    await page.locator('[data-key=frontlight][data-to="0"]').click();
    await page.waitForFunction(function () { return Controls.state().light === 0; });
    check(await page.locator('[data-key=frontlight][data-to="0"]').getAttribute('class').then(function (s) { return / on/.test(s); }), 'five-second watch releases stalled request and paints Off');
    await page.locator('[data-key=frontlight][data-to="1"]').click();
    await page.waitForFunction(function () { return Controls.state().light === 10; });
    check(await page.locator('[data-key=frontlight][data-to="1"]').textContent() === 'On · 10', 'Settings restores and displays last brightness');
    check(errors.length === 0, 'no page errors: ' + errors.join(';'));
    console.log('Home language: ' + count + ' checks passed');
  } finally { if (browser) { await browser.close(); } await new Promise(function (done) { server.close(done); }); }
})().catch(function (e) { console.error(e); process.exitCode = 1; });
