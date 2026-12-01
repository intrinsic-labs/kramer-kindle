/* Finds Playwright and its headless shell on macOS or Linux. Missing browser
   prerequisites may skip locally, but must fail in CI. $CHROME overrides discovery. */
var fs = require('fs'), path = require('path'), cp = require('child_process'), os = require('os');

function find(suite) {
  var pw = null, exe = process.env.CHROME || null;
  try { pw = require('playwright'); } catch (e) {
    try { pw = require(path.join(cp.execSync('npm root -g', { stdio: ['ignore', 'pipe', 'ignore'] }).toString().trim(), 'playwright')); } catch (e2) { pw = null; }
  }
  if (pw && !exe) {
    try {
      var cache = process.env.PLAYWRIGHT_BROWSERS_PATH || (process.platform === 'darwin' ?
        path.join(os.homedir(), 'Library/Caches/ms-playwright') :
        path.join(process.env.XDG_CACHE_HOME || path.join(os.homedir(), '.cache'), 'ms-playwright'));
      var dirs = fs.readdirSync(cache).filter(function (s) { return /^chromium_headless_shell-/.test(s); }).sort(function (a, b) { return Number(b.split('-')[1]) - Number(a.split('-')[1]); });
      var platform = process.platform === 'darwin' ? 'mac-' + (process.arch === 'arm64' ? 'arm64' : 'x64') : 'linux64';
      var shell = ['chrome-headless-shell-' + platform, 'chrome-headless-shell'];
      if (process.platform === 'linux' && process.arch === 'arm64') { shell = ['chrome-linux', 'headless_shell']; }
      exe = path.join(cache, dirs[0], shell[0], shell[1]);
    } catch (e) { exe = null; }
  }
  if (!pw || !exe || !fs.existsSync(exe)) {
    if (process.env.CI) { throw new Error(suite + ': Playwright or Chromium missing in CI; install browser prerequisites and set CHROME'); }
    console.log(suite + ': skipped (no Playwright or Chromium)'); return null;
  }
  return { launch: function () { return pw.chromium.launch({ headless: true, executablePath: exe }); } };
}

module.exports = { find: find };
