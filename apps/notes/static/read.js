/* A note read as plain pages: its first line larger (by position only), then the rest as it
   was written. The helper cuts the words into blocks (reading.py). A tap on the left third
   turns back, anywhere else turns on. ‹ goes back to the list, EDIT writes, ⋯ is the note's menu. */
var Read = (function () {
  var $ = Kit.$, pager = Kit.pager($('readBox'), $('readLabel'), null, { split: true }), id = null, closed = null;
  function draw(d, shown) {
    var html = '', i, b;
    for (i = 0; i < d.blocks.length; i++) {
      b = d.blocks[i];
      html += '<div class="rd ' + (b.k === 'title' ? 'ttl' : 'para') + '">' + Kit.esc(b.x) + '</div>';
    }
    $('readBox').innerHTML = html || '<div class="empty">Nothing written yet.</div>';
    $('read').className = 'sheet';
    bar();
    pager.layout(false);
    if (shown) { shown(); }
  }
  /* open(id[, then[, shown]]): then is what runs when reading is left for the list; shown, when the page is drawn */
  function open(noteId, then, shown) {
    if (then) { closed = then; }
    id = noteId;
    Kit.call('GET', '/api/read?id=' + encodeURIComponent(noteId), null, function (d) { draw(d, shown); });
  }
  function hide() { $('read').className = 'sheet hidden'; }
  function close() { hide(); if (closed) { closed(); } }
  function edit() { if (id) { Editor.open(id, closed); } }
  function menu() {
    NoteMenu.open({ id: function () { return id; }, flush: function (then) { then(); }, moved: function (n) { id = n; }, gone: close });
  }
  function turn(by) { if (by > 0) { pager.next(); } else { pager.prev(); } }
  function bar() { KitBar.set({title:'Notes', onBack:close, onMenu:menu, action:{label:'Edit', onTap:edit}}); }
  function start() {
    Kit.on('readBack', close);
    Kit.on('readEdit', edit);
    Kit.on('readMenu', menu);
    $('readBox').onclick = function (e) { turn(e.clientX < (window.innerWidth || 1072) / 3 ? -1 : 1); };
  }
  return { bar:bar, start: start, open: open, hide: hide, close: close, edit: edit, menu: menu, turn: turn, relayout: function () { pager.layout(true); },
           up: function () { return !/hidden/.test($('read').className); } };
})();
