/* Browser discovery must never turn missing CI prerequisites into a green skip. */
var assert = require('assert'), fs = require('fs'), vm = require('vm'), path = require('path');
var source = fs.readFileSync(__dirname + '/browser.js', 'utf8');
function discover(env, platform, installed, files, arch) {
  var logs = [], launched, context = {
    module: {exports:{}}, process: {env:env, platform:platform, arch:arch || (platform === 'darwin' ? 'arm64' : 'x64')},
    console: {log:function (s) { logs.push(s); }},
    require: function (name) {
      if (name === 'playwright') {
        if (!installed) { throw new Error('missing'); }
        return {chromium:{launch:function (options) { launched = options.executablePath; }}};
      }
      if (name === 'path') { return path; }
      if (name === 'os') { return {homedir:function () { return '/home/test'; }}; }
      if (name === 'fs') { return {
        readdirSync:function (cache) { assert.equal(cache, env.PLAYWRIGHT_BROWSERS_PATH || (platform === 'darwin' ? '/home/test/Library/Caches/ms-playwright' : (env.XDG_CACHE_HOME || '/home/test/.cache') + '/ms-playwright')); return ['chromium_headless_shell-9','chromium_headless_shell-10']; },
        existsSync:function (file) { return files.indexOf(file) >= 0; }
      }; }
      if (name === 'child_process') { return {execSync:function () { throw new Error('no global install'); }}; }
      throw new Error('unexpected require: ' + name);
    }
  };
  vm.runInNewContext(source, context);
  var browser = context.module.exports.find('fixture');
  if (browser) { browser.launch(); }
  return {browser:browser, logs:logs, launched:launched};
}
for (var installed of [false, true]) {
  assert.throws(function () { discover({CI:'true', CHROME:'/missing'}, 'linux', installed, []); }, /missing in CI/);
  var skipped = discover({CHROME:'/missing'}, 'linux', installed, []);
  assert.equal(skipped.browser, null);
  assert.match(skipped.logs[0], /skipped/);
}
assert.throws(function () { discover({CI:'1',CHROME:'/explicit'}, 'linux', false, ['/explicit']); }, /missing in CI/);
var arm = '/home/test/.cache/ms-playwright/chromium_headless_shell-10/chrome-linux/headless_shell';
assert.equal(discover({CI:'1'}, 'linux', true, [arm], 'arm64').launched, arm);
var linux = '/home/test/.cache/ms-playwright/chromium_headless_shell-10/chrome-headless-shell-linux64/chrome-headless-shell';
assert.equal(discover({CI:'1'}, 'linux', true, [linux]).launched, linux);
var mac = '/home/test/Library/Caches/ms-playwright/chromium_headless_shell-10/chrome-headless-shell-mac-arm64/chrome-headless-shell';
assert.equal(discover({}, 'darwin', true, [mac]).launched, mac);
assert.equal(discover({CI:'1',CHROME:'/explicit'}, 'linux', true, ['/explicit']).launched, '/explicit');
var override = '/custom/chromium_headless_shell-10/chrome-headless-shell-linux64/chrome-headless-shell';
assert.equal(discover({PLAYWRIGHT_BROWSERS_PATH:'/custom'}, 'linux', true, [override]).launched, override);
assert.equal(discover({XDG_CACHE_HOME:'/xdg'}, 'linux', true, [linux.replace('/home/test/.cache','/xdg')]).launched, linux.replace('/home/test/.cache','/xdg'));
console.log('Browser discovery: CI failures, local skips, explicit binary and macOS/Linux caches passed');
