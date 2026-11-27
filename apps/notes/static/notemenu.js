/* A note's ⋯ panel, the same from reading and from writing: move it to a folder, delete it,
   and the text settings. Whoever opens it says how it saves first, takes a new id, and
   leaves: open({id, flush(then), before, moved(id), gone, extra}).
     id()          the note's id now (null for a note not yet saved)
     flush(then)   put any unsaved words on storage, then run then
     before()      about to delete: drop what is waiting to be saved
     moved(id)     the note's file was renamed by the move
     gone()        the note was deleted: leave
     extra()       more rows, [{t, fn}] */
var NoteMenu = (function () {
  var h = null;
  function main() {
    var rows = [];
    if (h.id()) {
      rows.push({ icon:'new-folder', t: 'Move to a folder', fn: function () { h.flush(folders); } });
      rows.push({ icon:'delete', t: 'Delete this note', fn: remove });
    }
    rows.push({ t:'Keyboard shortcuts', fn:Keys.help });
    if (h.extra) { rows = rows.concat(h.extra()); }
    Sheets.menu('', rows, Choices.menuRows(['font', 'size', 'turn']));
  }
  function remove() {
    Sheets.ask('Delete this note? It goes to the trash folder and stays in the Mac’s backup.', 'Delete', function () {
      var mine = h;
      if (mine.before) { mine.before(); }
      Kit.call('POST', '/api/delete', { id: mine.id() }, function () { mine.gone(); });
    });
  }
  function folders() {
    Kit.call('GET', '/api/shelves', null, function (d) {
      var rows = [{ icon:'new-folder', t: 'No folder', fn: function () { moveTo(''); } }], i;
      for (i = 0; i < d.folders.length; i++) { rows.push({ icon:'new-folder', t: d.folders[i].name, n: String(d.folders[i].count), fn: (function (n) { return function () { moveTo(n); }; })(d.folders[i].name) }); }
      Sheets.menu('Move to', rows);
    });
  }
  function moveTo(name) {
    var mine = h;
    Kit.call('POST', '/api/move', { id: mine.id(), folder: name }, function (d) { mine.moved(d.id); Kit.note('Moved to ' + (name || 'no folder') + '.'); });
  }
  return {
    open: function (handlers) { h = handlers; main(); },
    redraw: function () { if (h && Sheets.up('menu')) { main(); } }
  };
})();
