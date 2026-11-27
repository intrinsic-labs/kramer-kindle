/* Reader navigation and article actions, leaving the Aa sheet for type only. */
var Chrome = (function () {
  function row(icon, label, fn) { return { icon:icon, label:label, chevron:true, onTap:fn }; }
  function open() {
    var now = Shell.showing(), rows = [], article;
    if (now.bar === 'readBar') {
      article = Reading.sheetFor();
      if (article.comments) { rows.push(row('notes', 'Comments', function () { Kit.fire('readTalk'); })); }
      if (!article.saved) { rows.push(row('save', 'Save', function () { Kit.fire('readSave'); })); }
      else {
        rows.push(row('sync', 'Refresh', article.refresh));
        if (article.remove) { rows.push(row('delete', 'Remove', article.remove)); }
      }
    } else if (now.bar === 'talkBar') {
      rows.push(row('notes', 'Article', function () { Kit.fire('talkArticle'); }));
    } else {
      rows.push(row('sync', now.tab === 'saved' ? 'Fetch' : 'Refresh', function () { Kit.fire(now.tab === 'saved' ? 'fetch' : 'newsRefresh'); }));
    }
    rows.push({ gap:true });
    rows.push(row('notes', 'News', News.open)); rows.push(row('save', 'Saved', Saved.open));
    KitMenu.set(rows, { app:'Reader', close:Kit.quit, onLayout:Shell.fitBox }); KitMenu.open();
  }
  function bar() {
    var screen = Shell.showing().bar;
    KitBar.set({ title:'Reader', onMenu:open, onBack:screen === 'readBar' || screen === 'talkBar' ? function () { Kit.fire(screen === 'readBar' ? 'readBack' : 'talkBack'); } : null, action:{ icon:'text-size', onTap:function () { Sheet.open(); } } });
  }
  function key(e) {
    if (/^(INPUT|TEXTAREA)$/.test(e.target.tagName)) { return; }
    var k = e.keyCode;
    if (KitMenu.isOpen() && k === 32) { KitMenu.turn(1); }
    else if (KitMenu.keys(e, open)) { return; }
    else if (KitMenu.isOpen()) { return; }
    else if (k === 37 || k === 39 || k === 32) { Shell.turn(k === 37 ? -1 : 1); }
    else if (k === 27 && Shell.showing().bar === 'readBar') { Kit.fire('readBack'); }
    else { return; }
    e.preventDefault();
  }
  function start() { bar(); KitPrefs.watch(function () { KitMenu.refresh(); }); document.addEventListener('keydown', key, false); }
  return { bar:bar, open:open, start:start };
})();
