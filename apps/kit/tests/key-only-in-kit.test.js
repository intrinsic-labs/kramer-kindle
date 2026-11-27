var assert = require('assert'), fs = require('fs'), path = require('path');
var root = path.resolve(__dirname, '../../..');
var dirs = fs.readdirSync(path.join(root, 'apps')).map(function (app) { return path.join(root, 'apps', app, 'static'); });
dirs.push(path.join(root, 'loom/loomlib/web/static'));
var bad = [];
dirs.forEach(function (dir) {
  if (!fs.existsSync(dir)) { return; }
  fs.readdirSync(dir).forEach(function (name) {
    if (!/\.js$/.test(name) || name === 'kit.js') { return; }
    var file = path.join(dir, name), text = fs.readFileSync(file, 'utf8');
    if (/RELAY_KEY|[?&]k=|['"][?&]['"]\s*\)\s*\+\s*['"]k=/.test(text)) { bad.push(path.relative(root, file)); }
  });
});
assert.deepStrictEqual(bad, [], 'Key access and keyed URL construction belong only in Kit');
console.log('all static app JS keeps relay keys inside Kit');
