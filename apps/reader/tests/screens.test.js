/* Reader's screens: a table is a child of the page for each row, every row with the same columns and its header. */
var assert = require('assert'), fs = require('fs'), vm = require('vm');
var ctx = { Kit: { esc: function (t) { return String(t).replace(/&/g, '&amp;').replace(/</g, '&lt;'); } } };
vm.createContext(ctx); vm.runInContext(fs.readFileSync('apps/reader/static/screens.js', 'utf8'), ctx);
var S = vm.runInContext('Screens', ctx);

function kids(html) { return html.match(/<div class="(?:ahead|para|hd|li|code|trow)[^]*?(?=<div class="(?:ahead|para|hd|li|code|trow)|$)/g) || []; }

var list = [{ k: 'p', t: 'Before' },
  { k: 'table', t: 'x', head: ['Risk', 'Examples', 'Approvals'], rows: [['Low', 'Docs & copy, internal features, flags', 'None'], ['Medium', 'Product changes', 'One person'], ['High', 'The riskiest code', 'Two']] },
  { k: 'p', t: 'After', more: true }];
var html = S.blocks(list, 'My <title>', 'site.test'), parts = kids(html);
assert.strictEqual(parts.length, 6, 'title, paragraph, three rows, paragraph');
assert.ok(/class="ahead whole"/.test(parts[0]) && /My &lt;title>/.test(parts[0]) && /site\.test/.test(parts[0]), 'the title and site lead page one');
assert.ok(/data-n="2"/.test(parts[2]) && /data-n="3"/.test(parts[3]) && /data-n="4"/.test(parts[4]), 'a row says which child of the page it is');
assert.ok(/trow whole first/.test(parts[2]) && /trow whole last/.test(parts[4]) && !/first|last/.test(parts[3].match(/class="[^"]*"/)[0]));
parts.slice(2, 5).forEach(function (row) {
  assert.ok(/<thead class="rep">.*Risk.*Examples.*Approvals/.test(row), 'every row carries the header, shown only where it is needed');
  assert.strictEqual((row.match(/<col /g) || []).length, 3);
  assert.strictEqual((row.match(/<td/g) || []).length, 3);
});
var widths = function (row) { return row.match(/<col style="width:(\d+)%">/g).join(''); };
assert.strictEqual(widths(parts[2]), widths(parts[4]), 'the columns line up from row to row');
assert.ok(/Docs &amp; copy/.test(parts[2]) && /<td class="k">Low/.test(parts[2]), 'the labels are bold, the text is escaped');
assert.ok(/class="para more"/.test(parts[5]), 'a paragraph that goes on is marked');
assert.ok(!/ahead/.test(S.blocks([{ k: 'p', t: 'Only' }])), 'no title on a page that is given none');
assert.ok(/nohead/.test(S.blocks([{ k: 'table', head: [], rows: [['a', 'b'], ['c', 'd']] }])), 'a table without a header has none to show');
var aligned = kids(S.blocks([{ k: 'table', head: ['A', 'B', 'C'], rows: [['1', '2', '3']], align: ['left', 'center', 'right'] }]))[0];
assert.ok(/<th>A/.test(aligned) && /<th style="text-align:center">B/.test(aligned) && /<td style="text-align:right">3/.test(aligned), 'a markdown table keeps its column alignment');
console.log('Reader screens: tables are rows of one table, headers and widths kept');

/* an article read again keeps his place: the new drawing's child that begins like the old one */
var old = [{ k: 'p', t: 'Intro paragraph that is long enough.' }, { k: 'p', t: 'Risk' }, { k: 'p', t: 'Low' }, { k: 'p', t: 'Docs and copy, internal features and flags.' }, { k: 'p', t: 'The change sets the tier, not the author.' }];
var fresh = [old[0], { k: 'table', head: ['Risk', 'Ex'], rows: [['Low', 'Docs and copy, internal features and flags.']] }, old[4]];
var oldT = S.texts(old, true), newT = S.texts(fresh, true);
assert.strictEqual(JSON.stringify(newT), JSON.stringify(['', 'Intro paragraph that is long enough.', 'Low Docs and copy, internal features and flags.', 'The change sets the tier, not the author.']));
assert.strictEqual(S.match(oldT, 5, newT), 3, 'a paragraph found by its words');
assert.strictEqual(S.match(oldT, 1, newT), 1);
assert.strictEqual(S.match(oldT, 3, newT), 2, 'a short cell falls to how far on it was');
console.log('Reader screens: a place is found again after the article is read again');
