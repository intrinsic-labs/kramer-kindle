/* Optional Mac render evidence from the same synthetic routes as the browser tests. */
var fs = require('fs'), path = require('path');
module.exports = async function (page, app, state) {
  if (!process.env.SHOTS) { return; }
  var dir = path.join(process.env.SHOTS, app);
  fs.mkdirSync(dir, {recursive:true});
  await page.screenshot({path:path.join(dir, state + '.png')});
};
