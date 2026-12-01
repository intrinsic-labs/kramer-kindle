/* Synthetic routes for the shipped reading apps. No external HTTP or device access. */
var fs = require('fs'), path = require('path');
var root = path.resolve(__dirname, '../../..');
async function install(page, app, answer, writes) {
  await page.route('**/*', async function (route) {
    var req = route.request(), u = new URL(req.url()), name = u.pathname.slice(1), data;
    if (name.indexOf('api/') === 0 || name === 'prefs') {
      if (req.method() === 'POST') { writes.push([u.pathname, req.postDataJSON()]); }
      data = answer(u.pathname, u.searchParams, req);
      if (name === 'api/hold') { await new Promise(function (r) { setTimeout(r, 200); }); }
      return route.fulfill({status:200, contentType:'application/json', body:JSON.stringify(data || {}), headers:{'Access-Control-Allow-Origin':'*'}});
    }
    if (!name) { name = 'index.html'; }
    if (name === 'key.js') { return route.fulfill({body:'var RELAY_KEY="fixture";'}); }
    if (/^kept-/.test(name)) { return route.fulfill({body:''}); }
    var file = path.join(root, 'apps', app, 'static', name), match = /^kit-(menu|icons|prefs|pages|card)\.js$/.exec(name);
    if (match) { file = path.join(root, 'apps/kit', match[1] + '.js'); }
    if (name === 'kit-card.css') { file = path.join(root, 'apps/kit/card.css'); }
    if (name === 'lang.css' || name.indexOf('icons/') === 0) { file = path.join(root, 'apps/kit', name); }
    if (!fs.existsSync(file)) { return route.fulfill({status:404, body:''}); }
    return route.fulfill({body:fs.readFileSync(file), contentType:name.endsWith('.js')?'application/javascript':name.endsWith('.css')?'text/css':name.endsWith('.svg')?'image/svg+xml':'text/html'});
  });
}
async function swipe(page, x, y, dx, dy) {
  await page.mouse.move(x,y); await page.mouse.down(); await page.mouse.move(x+dx,y+(dy || 0),{steps:4}); await page.mouse.up();
}
module.exports = { install:install, swipe:swipe };
