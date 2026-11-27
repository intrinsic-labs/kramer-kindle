/* Finds Playwright and a headless Chromium for the browser suites: $CHROME, else the newest
   chrome-headless-shell in ~/Library/Caches/ms-playwright. Returns null, after saying the suite
   was skipped, when either is missing (CI has neither), so a browser suite skips, passing. */
var fs = require('fs'), path = require('path'), cp = require('child_process'), os = require('os');

function find(suite) {
  var pw = null, exe = process.env.CHROME || null;
  try { pw = require('playwright'); } catch (e) {
    try { pw = require(path.join(cp.execSync('npm root -g', { stdio: ['ignore', 'pipe', 'ignore'] }).toString().trim(), 'playwright')); } catch (e2) { pw = null; }
  }
  if (pw && !exe) {
    try {
      var cache = path.join(os.homedir(), 'Library/Caches/ms-playwright');
      var dirs = fs.readdirSync(cache).filter(function (s) { return /^chromium_headless_shell-/.test(s); }).sort().reverse();
      exe = path.join(cache, dirs[0], 'chrome-headless-shell-mac-arm64/chrome-headless-shell');
    } catch (e) { exe = null; }
  }
  if (!pw || !exe || !fs.existsSync(exe)) { console.log(suite + ': skipped (no Playwright or Chromium)'); return null; }
  return { launch: function () { return pw.chromium.launch({ headless: true, executablePath: exe }); } };
}

module.exports = { find: find };
