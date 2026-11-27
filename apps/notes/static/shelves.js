/* The main menu: live folders, tags, search and backup. KitMenu owns its chrome. */
var Shelves = (function () {
  var MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  function stamp(at) {
    if (!at) { return 'NEVER'; }
    var d = new Date(at * 1000);
    return MONTHS[d.getMonth()] + ' ' + d.getDate() + ' ' + (d.getHours() < 10 ? '0' : '') + d.getHours() + ':' + (d.getMinutes() < 10 ? '0' : '') + d.getMinutes();
  }
  function draw() {
    Kit.call('GET', '/api/shelves', null, function (d) {
      var rows = [
        { icon:'notes', label:'All notes', value:d.all, onTap:function () { List.open(); } },
        { icon:'search', label:'Search', chevron:true, onTap:search }, { section:'Folders' }
      ], i;
      function folder(name, count) { rows.push({ icon:'new-folder', label:name || 'No folder', value:count,
        onTap:function () { List.open({ folder:name }); } }); }
      for (i = 0; i < d.folders.length; i++) { folder(d.folders[i].name, d.folders[i].count); }
      if (d.folders.length && d.loose) { folder('', d.loose); }
      rows.push({ icon:'new-folder', label:'New folder', chevron:true, onTap:function () { Kit.fire('shelfNewFolder'); } });
      rows.push({ section:'Tags' });
      for (i = 0; i < d.tags.length; i++) {
        (function (tag) { rows.push({ icon:'tag', label:'#' + tag.tag, value:tag.count,
          onTap:function () { List.open({ tag:tag.tag }); } }); })(d.tags[i]);
      }
      rows.push({ section:'This Kindle' });
      rows.push({ icon:'sync', label:'Back up to the Mac', value:'Last: ' + stamp(d.backup).toLowerCase(),
        onTap:function () { Kit.fire('shelfBackup'); } });
      KitMenu.set(rows, { app:'Notes', close:Kit.quit, onLayout:Shell.layout });
      KitMenu.open();
    });
  }
  function search() { Sheets.type('Search the notes', 'Search', function (q) { List.open({ q: q }); }); }
  function start() {
    Kit.on('shelfAll', function () { List.open(); });
    Kit.on('shelfSearch', search);
    Kit.on('shelfFolder', function (t) { List.open({ folder: t.getAttribute('data-v') }); });
    Kit.on('shelfTag', function (t) { List.open({ tag: t.getAttribute('data-v') }); });
    Kit.on('shelfNewFolder', function () {
      Sheets.type('New folder', 'Create', function (name) { Kit.call('POST', '/api/folder', { name: name }, function () { Shell.redraw(); }); });
    });
    Kit.on('shelfBackup', function () {
      Kit.note('Sending the notes to the Mac…');
      Kit.call('POST', '/api/backup', {}, function (d) { Kit.note(d.said); Shell.redraw(); });
    });
    Kit.on('shelfKeys', Keys.help);
    Kit.on('quit', Kit.quit);
  }
  return { start: start, open: draw, search: search };
})();
