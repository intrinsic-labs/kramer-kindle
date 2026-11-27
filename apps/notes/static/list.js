/* The notes, newest first: all of them, one folder's, one tag's, or a search. */
var List = (function () {
  var HOME = '/api/notes?v=1', filter = {}, notes = [], MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];

  function two(n) { return (n < 10 ? '0' : '') + n; }
  function when(at) {
    var d = new Date(at * 1000), now = new Date();
    if (d.toDateString() === now.toDateString()) { return two(d.getHours()) + ':' + two(d.getMinutes()); }
    return MONTHS[d.getMonth()] + ' ' + d.getDate() + (d.getFullYear() === now.getFullYear() ? '' : ' ' + d.getFullYear());
  }
  function path() {
    var p = '/api/notes?v=1';
    if (filter.folder !== undefined) { p += '&folder=' + encodeURIComponent(filter.folder); }
    if (filter.tag) { p += '&tag=' + encodeURIComponent(filter.tag); }
    if (filter.q) { p += '&q=' + encodeURIComponent(filter.q); }
    return p;
  }
  function name() {
    if (filter.q) { return '“' + filter.q + '”'; }
    if (filter.tag) { return '#' + filter.tag; }
    if (filter.folder !== undefined) { return filter.folder || 'No folder'; }
    return 'Notes';
  }
  var opened = false;      /* the home list as it was last time is drawn at once when the app opens (Kit.first) */
  /* A catch-up (the list redrawn behind a closed note) asks quietly: no "…", no notice if it fails. */
  function read(show, quiet) {
    if (!opened && path() === HOME) { opened = true; return Kit.first(HOME, show); }
    opened = true;
    if (quiet) { return Quiet.send('GET', path(), null, show, null); }
    Kit.call('GET', path(), null, show);
  }
  var drawn = '', madeAt = -1;      /* what is on screen: the answer it was made from, and which paint */
  function draw(keep) {
    read(function (d) {
      var html = '', i, n, bits, sig = name() + JSON.stringify(d);
      notes = d.notes;
      if (sig === drawn && Shell.made() === madeAt) { return; }      /* the same list is already up (the cached copy, or nothing changed): no second paint, no second e-ink refresh */
      for (i = 0; i < notes.length; i++) {
        n = notes[i]; bits = [when(n.at)];
        if (n.folder && filter.folder === undefined) { bits.push(n.folder); }
        if (n.tags.length) { bits.push('#' + n.tags.slice(0, 4).join(' #')); }
        html += Shell.row({ t: n.title, l: n.line || ' ', s: bits.join('  ·  '), tap: 'noteOpen', data: { i: i }, cls: 'note' });
      }
      if (!notes.length) {
        html = '<div class="empty">' + (filter.q ? 'No note has those words.' : 'Nothing here yet.<br>NEW starts a note.') + '</div>';
        if (filter.folder) { html += Shell.row({ t: 'Remove this folder', tap: 'folderRemove' }); }
      }
      Shell.paint({ title: name(), sub: notes.length + (notes.length === 1 ? ' note' : ' notes'), html: html, right: 'NEW', keep: keep });
      drawn = sig; madeAt = Shell.made();
    }, keep === true);
  }
  function fresh() { Editor.fresh(filter.folder || '', Shell.redraw); }
  function start() {
    Kit.on('noteOpen', function (t) { Read.open(notes[parseInt(t.getAttribute('data-i'), 10)].id, Shell.redraw); });
    Kit.on('navR', fresh);
    Kit.on('folderRemove', function () {
      Kit.call('POST', '/api/folder', { name: filter.folder, remove: true }, function () { filter = {}; Shell.root(draw); });
    });
  }
  /* open({folder|tag|q}): from the menu, over it; open() is the home list */
  function open(f) {
    var chosen = f || {};
    function show(keep) { filter = chosen; draw(keep); }
    if (f) { Shell.go(show); } else { Shell.root(show); }
  }
  return { start: start, open: open, fresh: fresh };
})();
