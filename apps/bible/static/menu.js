/* Bible menu rows come from the current reading preferences and place. */
var Menu = (function () {
  var shutAt = 0;
  var CHOICES = {
    size: [['s', 'S'], ['m', 'M'], ['l', 'L'], ['xl', 'XL']],
    face: [['cardo', 'Cardo'], ['bookerly', 'Bookerly']],
    vn: [[true, 'Shown'], [false, 'Hidden']],
    xr: [[false, 'Off'], [true, 'On']]
  };
  function setting(icon, label, name, now) {
    var list = CHOICES[name], labels = [], value, i;
    for (i = 0; i < list.length; i++) { labels.push(list[i][1]); if (list[i][0] === now) { value = list[i][1]; } }
    return { icon:icon, label:label, choices:labels, value:value, onChoose:function (v) {
      for (var n = 0; n < list.length; n++) { if (list[n][1] === v) { Look.set(name, list[n][0]); } }
    } };
  }
  function bookmark(n) {
    var row = { icon:'bookmarks', label:'Bookmark ' + n + ' here', value:Bookmarks.name(Bookmarks.here()), keepOpen:true, onTap:function () {
      Bookmarks.set(n); row.label = 'Bookmark ' + n + ' set'; KitMenu.refresh();
    } };
    return row;
  }
  function open() {
    var p = Store.prefs();
    KitMenu.set([
      { icon:'underlines', label:'Underlines & notes', chevron:true, onTap:MarkList.open },
      { icon:'about', label:'About', chevron:true, onTap:About.open }, { gap:true },
      setting('text-size', 'Text size', 'size', p.size), setting('face', 'Face', 'face', p.face),
      setting('verse-numbers', 'Verse numbers', 'vn', p.vn !== false),
      setting('cross-references', 'Cross-references', 'xr', !!p.xr), { gap:true }, bookmark(1), bookmark(2)
    ], { app:'Bible', close:Kit.quit, onLayout:Reader.relayout, onClose:function () { shutAt = new Date().getTime(); } });
    KitMenu.open();
  }
  function shut() { KitMenu.close(); }
  function justShut() { return new Date().getTime() - shutAt < 600; }
  function toggle() { if (KitMenu.isOpen()) { shut(); } else if (!justShut()) { open(); } }
  function key(e) {
    if (/^(INPUT|TEXTAREA)$/.test(e.target.tagName) && e.keyCode !== 27) { return; }
    var k = e.keyCode;
    if (KitMenu.isOpen() && k === 32) { KitMenu.turn(1); }
    else if (KitMenu.keys(e, toggle)) { return; }
    else if (KitMenu.isOpen()) { return; }
    else if (Sheet.up()) { if (k === 27) { Sheet.close(); } else { return; } }
    else if (Jump.up() || Kit.$('about').className === 'screen' || Kit.$('list').className === 'screen' || Kit.$('edit').className === 'screen') { return; }
    else if (k === 37) { Reader.prev(); }
    else if (k === 39 || k === 32) { Reader.next(); }
    else { return; }
    e.preventDefault();
  }
  function start() { Kit.on('menu', toggle); Kit.on('menuShut', shut); document.addEventListener('keydown', key, false); }
  return { start:start, open:open, shut:shut, toggle:toggle, justShut:justShut };
})();
