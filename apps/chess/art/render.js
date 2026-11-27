/* Host-only art rasterizer. Uses the same installed Playwright/Chrome as the suites. */
const fs = require('fs');
const path = require('path');
const chromium = require('../../kit/tests/browser').find('Chess artwork');
if (!chromium) { throw new Error('Install Playwright/Chrome or set CHROME; no artwork written.'); }

(async function () {
  const browser = await chromium.launch();
  try {
    const page = await browser.newPage();
    const files = fs.readdirSync(__dirname).filter(name => name.endsWith('.svg')).sort();
    if (files.length !== 12) { throw new Error('Expected twelve piece sources'); }
    for (const name of files) {
      const svg = fs.readFileSync(path.join(__dirname, name), 'utf8');
      const result = await page.evaluate(async function (source) {
        const img = new Image();
        img.src = 'data:image/svg+xml;base64,' + btoa(source);
        await img.decode();
        const canvas = document.createElement('canvas');
        canvas.width = canvas.height = 112;
        const ctx = canvas.getContext('2d');
        ctx.drawImage(img, 0, 0);
        const pixels = ctx.getImageData(0, 0, 112, 112);
        // Direct native-size raster: no blur, supersampling, shadow or dithering.
        // Snap faint coverage and near-solid edges, then limit all channels to 16 steps.
        function snap(v) { return v < 32 ? 0 : v > 223 ? 255 : Math.round(v / 17) * 17; }
        for (let i = 0; i < pixels.data.length; i += 4) {
          const grey = snap(pixels.data[i]);
          pixels.data[i] = pixels.data[i + 1] = pixels.data[i + 2] = grey;
          pixels.data[i + 3] = snap(pixels.data[i + 3]);
        }
        ctx.putImageData(pixels, 0, 0);
        return canvas.toDataURL('image/png').split(',')[1];
      }, svg);
      const dest = path.join(__dirname, '../static/pieces', name.replace('.svg', '.png'));
      fs.writeFileSync(dest, Buffer.from(result, 'base64'));
      console.log(path.basename(dest));
    }
  } finally { await browser.close(); }
})().catch(function (error) { console.error(error); process.exitCode = 1; });
