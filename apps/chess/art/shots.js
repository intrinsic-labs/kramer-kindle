/* Synthetic browser evidence; no helper, server, device or external HTTP. */
const fs = require('fs'), path = require('path'), assert = require('assert');
const driver = require('../../kit/tests/reading-browser');
const chromium = require('../../kit/tests/browser').find('Chess art evidence');
const output = process.argv[2];
if (!output || !chromium) { throw new Error('Usage: node apps/chess/art/shots.js <output-directory> (requires Chrome/Playwright)'); }
fs.mkdirSync(output, { recursive: true });

(async function () {
  const browser = await chromium.launch();
  try {
    const page = await browser.newPage({ viewport: { width: 1072, height: 1448 } });
    page.setDefaultTimeout(5000);
    const errors = [];
    page.on('pageerror', e => errors.push(String(e)));
    await driver.install(page, 'chess', () => ({}), []);
    await page.route('**/pieces/*.png', route => route.fulfill({
      contentType: 'image/png', body: fs.readFileSync(path.join(__dirname, '../static/pieces', path.basename(route.request().url())))
    }));
    await page.goto('http://chess.test/');
    await page.locator('#board img').first().waitFor();
    await page.evaluate(() => Promise.all(Array.from(document.images, img => img.decode())));

    // Quantize the saved evidence itself, including text and square backgrounds.
    async function save(name, buffer, scale = 1) {
      const png = await page.evaluate(async ({ data, scale }) => {
        const img = new Image(); img.src = 'data:image/png;base64,' + data; await img.decode();
        const canvas = document.createElement('canvas');
        canvas.width = img.width * scale; canvas.height = img.height * scale;
        const ctx = canvas.getContext('2d'); ctx.imageSmoothingEnabled = false;
        ctx.drawImage(img, 0, 0, canvas.width, canvas.height);
        const pixels = ctx.getImageData(0, 0, canvas.width, canvas.height);
        for (let i = 0; i < pixels.data.length; i += 4) {
          const grey = Math.round(pixels.data[i] / 17) * 17;
          pixels.data[i] = pixels.data[i + 1] = pixels.data[i + 2] = grey;
        }
        ctx.putImageData(pixels, 0, 0);
        return canvas.toDataURL('image/png').split(',')[1];
      }, { data: buffer.toString('base64'), scale });
      fs.writeFileSync(path.join(output, name + '.png'), Buffer.from(png, 'base64'));
    }
    await save('opening', await page.screenshot());
    const row = await page.locator('#board tr').first().screenshot();
    await save('opening-row-3x', row, 3);
    // Legal Ruy Lopez sequence, no captures: every type remains on both sides.
    await page.evaluate(() => {
      const g = Game.make();
      const sq = name => (Number(name[1]) - 1) * 8 + 'abcdefgh'.indexOf(name[0]);
      const moves = 'e2e4 e7e5 g1f3 b8c6 f1b5 a7a6 b5a4 g8f6 e1g1 f8e7 d2d3 b7b5 a4b3 d7d6 b1d2 e8g8 c2c3'.split(' ');
      moves.forEach(m => { if (!Game.move(g, sq(m.slice(0, 2)), sq(m.slice(2)))) { throw new Error('Illegal fixture move ' + m); } });
      View.board(g, false, -1, []); View.say('Black to move');
    });
    await page.evaluate(() => Promise.all(Array.from(document.images, img => img.decode())));
    await save('midgame', await page.screenshot());
    // Measure rendered alpha at the board's actual CSS size, including its cell border.
    const portrait = await page.evaluate(() => Array.from(document.querySelectorAll('#board img'), img => {
      const square = img.parentNode.getBoundingClientRect(), box = img.getBoundingClientRect();
      const canvas = document.createElement('canvas');
      canvas.width = Math.round(box.width); canvas.height = Math.round(box.height);
      const ctx = canvas.getContext('2d'); ctx.drawImage(img, 0, 0, canvas.width, canvas.height);
      const data = ctx.getImageData(0, 0, canvas.width, canvas.height).data;
      let x0 = canvas.width, y0 = canvas.height, x1 = -1, y1 = -1;
      for (let y = 0; y < canvas.height; y++) {
        for (let x = 0; x < canvas.width; x++) {
          if (data[(y * canvas.width + x) * 4 + 3]) {
            x0 = Math.min(x0, x); x1 = Math.max(x1, x);
            y0 = Math.min(y0, y); y1 = Math.max(y1, y);
          }
        }
      }
      return { piece: img.src.split('/').pop(), squareHeight: square.height,
        imageHeight: box.height, pieceHeight: y1 - y0 + 1,
        heightFill: (y1 - y0 + 1) / square.height,
        widthFill: (x1 - x0 + 1) / square.width,
        bottom: box.top - square.top + y1,
        horizontalOffset: box.left - square.left + (x0 + x1 + 1) / 2 - square.width / 2 };
    }));
    const unique = Array.from(new Map(portrait.map(p => [p.piece, p])).values());
    for (const colour of ['white', 'black']) {
      const king = unique.find(p => p.piece === colour + '_king.png');
      const pawn = unique.find(p => p.piece === colour + '_pawn.png');
      assert(king.heightFill >= 0.87 && king.heightFill <= 0.90);
      assert(pawn.pieceHeight / king.pieceHeight >= 0.65 && pawn.pieceHeight / king.pieceHeight <= 0.70);
    }
    console.log('Portrait board fill:', JSON.stringify(unique));
    unique.forEach(p => {
      assert(p.widthFill <= 0.89);
      assert(Math.abs(p.horizontalOffset) <= 1);
      assert.equal(p.bottom, unique[0].bottom);
    });
    fs.writeFileSync(path.join(output, 'portrait-fill.json'), JSON.stringify(unique, null, 2) + '\n');
    await page.setViewportSize({ width: 1448, height: 972 });
    await save('midgame-landscape', await page.screenshot());

    // Inspect PNG pixels independent of the board's CSS scaling.
    const stats = await page.evaluate(async () => {
      const result = [];
      for (const colour of ['white', 'black']) {
        for (const kind of ['king', 'queen', 'bishop', 'knight', 'rook', 'pawn']) {
          const img = new Image(); img.src = 'pieces/' + colour + '_' + kind + '.png'; await img.decode();
          const canvas = document.createElement('canvas'); canvas.width = canvas.height = 112;
          const ctx = canvas.getContext('2d'); ctx.drawImage(img, 0, 0);
          const p = ctx.getImageData(0, 0, 112, 112).data;
          let fringe = 0, solid = 0, x0 = 112, x1 = 0, y0 = 112, y1 = 0;
          for (let i = 0; i < p.length; i += 4) {
            if (p[i] !== p[i+1] || p[i] !== p[i+2]) { throw new Error('Non-grey art'); }
            if (p[i+3]) {
              const x = (i / 4) % 112, y = Math.floor(i / 448);
              x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y);
              if (p[i+3] < 255 || (p[i] > 0 && p[i] < 255)) { fringe++; } else { solid++; }
            }
          }
          result.push({ colour, kind, width: img.width, height: img.height, bounds: [x0,y0,x1,y1], fringe, solid });
        }
      }
      return result;
    });
    stats.forEach(s => { assert.equal(s.width, 112); assert.equal(s.height, 112); assert.equal(s.bounds[3], 108); });
    console.log(JSON.stringify(stats, null, 2));

    await page.setViewportSize({ width: 2016, height: 730 });
    await page.setContent('<body style="margin:0;background:white"><div id="sheet"></div></body>');
    const pieces = ['king','queen','bishop','knight','rook','pawn'];
    let html = '';
    for (const colour of ['white','black']) {
      html += '<div style="height:365px;white-space:nowrap">';
      for (const kind of pieces) {
        const data = fs.readFileSync(path.join(__dirname, '../static/pieces', colour + '_' + kind + '.png')).toString('base64');
        html += '<div style="display:inline-block;width:336px;text-align:center;font:20px Georgia;background:' + (colour === 'white' ? '#bbb' : '#fff') + '"><img style="display:block;width:336px;height:336px;image-rendering:pixelated" src="data:image/png;base64,' + data + '">' + colour + ' ' + kind + '</div>';
      }
      html += '</div>';
    }
    await page.locator('#sheet').evaluate((el, html) => { el.innerHTML = html; }, html);
    await page.evaluate(() => Promise.all(Array.from(document.images, img => img.decode())));
    await save('contact-sheet-3x', await page.screenshot());
    // Missing-image behavior must still reach the export branch's letter fallback.
    await page.route('**/pieces/*.png', route => route.fulfill({ status: 404, body: '' }));
    await page.goto('http://chess.test/');
    await page.waitForFunction(() => Array.from(document.querySelectorAll('#board .piece')).filter(el => el.style.display === 'inline-block').length === 32);
    assert.equal(await page.locator('#board .piece.white').count(), 16);
    assert.equal(await page.locator('#board .piece.black').count(), 16);
    assert.deepEqual(errors, []);
  } finally { await browser.close(); }
})().catch(e => { console.error(e); process.exitCode = 1; });
