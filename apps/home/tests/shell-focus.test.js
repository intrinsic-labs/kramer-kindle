/* Keyboard delivery uses real browser focus, never synthetic dispatchEvent.
   All URLs are intercepted; no Kindle or running helper is used. */
var assert = require('assert'), fs = require('fs'), path = require('path');
var root = path.resolve(__dirname, '../../..');
var chromium = require('../../kit/tests/browser').find('ShellHost keyboard focus');
if (!chromium) { process.exit(0); }
(async function () {
  var browser = await chromium.launch();
  try {
    var page = await browser.newPage(), errors = [];
    page.on('pageerror', function (e) { errors.push(e.message); });
    await page.route('**/*', function (route) {
      var url = new URL(route.request().url()), body;
      if (url.pathname.indexOf('/shell-') === 0) {
        return route.fulfill({ json: { ok: true, warmLimit: 4 }, headers: { 'Access-Control-Allow-Origin': '*' } });
      }
      if (/shell\.js$/.test(url.pathname)) {
        return route.fulfill({ contentType: 'text/javascript', body: fs.readFileSync(path.join(root, 'apps/home/static/shell.js'), 'utf8') });
      }
      if (/kit\.js$/.test(url.pathname)) {
        return route.fulfill({ contentType: 'text/javascript', body: fs.readFileSync(path.join(root, 'apps/kit/kit-source.js'), 'utf8') });
      }
      if (url.pathname === '/apps/home/static/index.html') {
        body = '<style>.hidden{display:none}</style><button id="home">Home</button><div id="shell" class="hidden"></div>' +
          '<script>var toggles=0, cardOpen=false; var KitCard={isOpen:function(){return cardOpen;},toggle:function(){toggles++;},show:function(on){cardOpen=on;}};</script>' +
          '<script src="shell.js"></script>';
      } else {
        body = '<input id="editor"><script src="/kit.js"></script><script>' +
          'var digits="", submitted=0, shows=0; Kit._shellShow=function(){shows++;}; document.onkeydown=function(e){' +
          'if(e.keyCode>=48&&e.keyCode<=57){digits+=String.fromCharCode(e.keyCode);e.preventDefault();}' +
          'if(e.keyCode===13){submitted++;e.preventDefault();}};</script>';
      }
      return route.fulfill({ contentType: 'text/html', body: body });
    });
    await page.goto('http://shell.test/apps/home/static/index.html');
    await page.locator('#home').focus();
    async function open(app) {
      await page.evaluate(function (name) { ShellHost.open(name); }, app);
      await page.waitForFunction(function (name) { return ShellHost.active() === name; }, app);
      var frame;
      await page.waitForFunction(function (name) {
        var all = document.querySelectorAll('iframe'), i;
        for (i = 0; i < all.length; i++) {
          if (all[i].src.indexOf('/' + name + '/') >= 0 && all[i].contentWindow.submitted === 0) { return true; }
        }
        return false;
      }, app);
      frame = page.frames().filter(function (f) { return f.url().indexOf('/' + app + '/') >= 0; })[0];
      return frame;
    }
    async function type(frame, digits, label) {
      var before = await frame.evaluate(function () { return window.digits; });
      await page.keyboard.type(digits);
      assert.equal(await frame.evaluate(function () { return window.digits; }), before + digits, label);
      assert.equal(await frame.evaluate(function () { return document.activeElement.tagName; }), 'BODY', 'no input focus / soft keyboard');
    }
    var first = await open('first');
    await type(first, '1234', 'cold open receives keyboard without a tap');
    await page.keyboard.press('Enter');
    assert.equal(await first.evaluate(function () { return submitted; }), 1, 'Return reaches hosted document');
    await page.keyboard.press('F9');
    assert.equal(await page.evaluate(function () { return toggles; }), 1, 'hosted F9 forwarded exactly once');
    var second = await open('second');
    await type(second, '56', 'switch receives keyboard');
    await page.evaluate(function () { ShellHost.open('first'); });
    await page.waitForFunction(function () { return ShellHost.active() === 'first'; });
    await type(first, '78', 'warm app receives keyboard');
    await page.evaluate(function () { document.querySelectorAll('iframe')[1].onload(); });
    await type(first, '12', 'late hidden-frame load cannot steal focus');
    assert.equal(await second.evaluate(function () { return digits; }), '56', 'hidden app gets no digits');
    await page.evaluate(function () { ShellHost.onHostHide(); });
    await page.locator('#home').focus();
    await page.evaluate(function () { ShellHost.onHostShow(); });
    await page.waitForFunction(function () { return document.activeElement.tagName === 'IFRAME'; });
    await type(first, '90', 'host return restores keyboard');
    // A late iframe load / host-return callback must not take focus from controls.
    await page.evaluate(function () { cardOpen = true; });
    await page.locator('#home').focus();
    var shows = await first.evaluate(function () { return window.shows; });
    await page.evaluate(function () {
      document.querySelector('iframe').onload();
      document.querySelectorAll('iframe')[1].onload();
      ShellHost.onHostShow();
    });
    await first.waitForFunction(function (before) { return shows > before; }, shows);
    assert.equal(await page.evaluate(function () { return document.activeElement.id; }), 'home', 'controls retain focus');
    await page.evaluate(function () { cardOpen = false; ShellHost.close(); });
    assert.equal(await page.evaluate(function () { return ShellHost.active(); }), null);
    assert.equal(await page.evaluate(function () { return document.hasFocus(); }), true, 'Home owns focus after close');
    await open('second');
    await type(second, '34', 'reopen after close receives keyboard');
    assert.deepEqual(errors, [], 'no page errors');
    console.log('ShellHost keyboard focus: cold, warm, switch, Return, F9, host return and controls passed');
  } finally { await browser.close(); }
})().catch(function (e) { console.error(e); process.exitCode = 1; });
