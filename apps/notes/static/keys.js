/* A Bluetooth keyboard. Once one is known (the helper saw it, or a key was
   pressed while no text box had the focus, which only a real keyboard can
   do), notes open on Paper and the Kindle's own keyboard stays down.

   Writing    type · Return · Backspace · Alt/Ctrl+Backspace (a word) · Delete
              ← → ↑ ↓ · Ctrl/Alt+← → (a word) · Home End · PgUp PgDn · Ctrl+Home/End
              Ctrl+S save · Ctrl+R done (read it) · Ctrl+M menu · Esc save and close
   Reading    ← → Space turn the page · Return edit · M menu · Esc back
   Lists      ↑ ↓ choose · Return open · ← → Space turn the page · N new note · / search · M menu · Esc back */
var Keys = (function () {
  var $ = Kit.$, hard = false, ate = false;
  var LIST = [['WRITING', [['Return', 'New line'], ['Alt Backspace', 'Delete a word'], ['Ctrl ← →', 'By words'], ['Home  End', 'The line’s ends'],
                           ['PgUp  PgDn', 'By pages'], ['Ctrl S', 'Save now'], ['Ctrl R', 'Done: read it'], ['Ctrl M', 'This note’s menu'], ['Esc', 'Save and close']]],
              ['READING', [['← →  Space', 'Turn the page'], ['Return', 'Edit it'], ['M', 'This note’s menu'], ['Esc', 'Back']]],
              ['LISTS', [['↑ ↓', 'Choose a note'], ['Return', 'Open it'], ['← →  Space', 'Turn the page'], ['N', 'New note'], ['/', 'Search'], ['M', 'Menu'], ['Esc', 'Back']]]];

  function know() { hard = true; }
  function help() {
    Shell.go(function () {
      var html = '', i, j;
      for (i = 0; i < LIST.length; i++) {
        html += Shell.eyebrow(LIST[i][0]);
        for (j = 0; j < LIST[i][1].length; j++) { html += Shell.row({ t: LIST[i][1][j][1], n: LIST[i][1][j][0] }); }
      }
      Shell.paint({ title: 'Keyboard', sub: 'shortcuts', html: html });
    });
  }
  function boxed() { var e = document.activeElement; return !!e && (e.tagName === 'TEXTAREA' || e.tagName === 'INPUT'); }

  function over(k, e) {      /* whatever is open over the screen takes the key; null when nothing is */
    if (Sheets.up('note')) {
      if (k === 27) { if ($('note').querySelector('[data-tap="askNo"]')) { Kit.fire('askNo'); } else { Kit.fire('kitNoteClose'); } }
      else if (k === 13) { if ($('note').querySelector('[data-tap="askYes"]')) { Kit.fire('askYes'); } else { Kit.fire('kitNoteClose'); } }
      return true;
    }
    if (Sheets.up('ask')) {
      if (k === 27) { Sheets.closeType(); return true; }
      if (k === 13) { Sheets.ok(); return true; }
      return false;
    }
    if (Sheets.up('menu')) {
      if (k === 32) { KitMenu.turn(1); } else { KitMenu.keys(e, function () {}); }
      return true;
    }
    if ((Read.up() || (!Editor.up() && !e.ctrlKey && !e.metaKey && !e.altKey)) && KitMenu.keys(e, function () { if (Read.up()) { Read.menu(); } else { Kit.fire('navL'); } })) { return true; }
    if (Read.up()) {
      if (k === 27) { Read.close(); } else if (k === 13) { Read.edit(); } else if (k === 37 || k === 33 || k === 38) { Read.turn(-1); } else if (k === 39 || k === 34 || k === 40 || k === 32) { Read.turn(1); }
      return true;
    }
    return null;
  }
  function writing(k, e) {
    var ctrl = e.ctrlKey || e.metaKey, jump = ctrl || e.altKey;
    if (k === 27) { Editor.close(); return true; }
    if (ctrl && k === 83) { Editor.save(); return true; }
    if (ctrl && k === 82) { Editor.done(); return true; }
    if (ctrl && k === 77) { Editor.menu(); return true; }
    if (Editor.soft()) {
      if (boxed()) { return false; }      /* the text box has the keys itself */
      Editor.toKeys();                    /* a real key with the box unfocused: carry on, on Paper */
    }
    if (k === 13) { Editor.type('\n'); return true; }
    if (k === 8) { Editor.erase(jump); return true; }
    if (k === 46) { Editor.eat(); return true; }
    if (k === 9) { Editor.type('  '); return true; }
    if (k === 37) { if (jump) { Editor.word(-1); } else { Paper.to(Paper.at() - 1); } return true; }
    if (k === 39) { if (jump) { Editor.word(1); } else { Paper.to(Paper.at() + 1); } return true; }
    if (k === 38) { Paper.lines(-1); return true; }
    if (k === 40) { Paper.lines(1); return true; }
    if (k === 33 || k === 34) { Paper.lines((k === 33 ? -1 : 1) * 12); return true; }
    if (k === 36) { if (ctrl) { Paper.to(0); } else { Editor.edge(false); } return true; }
    if (k === 35) { if (ctrl) { Paper.to(Paper.text().length); } else { Editor.edge(true); } return true; }
    return ctrl || e.altKey;              /* no stray shortcuts into the text; letters go on to keypress */
  }
  function listing(k, e) {
    var row;
    if (e.ctrlKey || e.metaKey || e.altKey) { return false; }
    if (k === 27) { Shell.back(); return true; }
    if (k === 38 || k === 40) { Shell.move(k === 40 ? 1 : -1); return true; }
    if (k === 37 || k === 33) { Kit.fire('pagePrev'); return true; }
    if (k === 39 || k === 34 || k === 32) { Kit.fire('pageNext'); return true; }
    if (k === 13) { row = Shell.chosen(); if (row) { Kit.press(row); } return true; }
    if (k === 78) { List.fresh(); return true; }
    if (k === 191) { Shelves.search(); return true; }
    return false;
  }
  function down(e) {
    var k = e.keyCode, took;
    if (k === 16 || k === 17 || k === 18 || k === 91) { if (k !== 16) { know(); } return; }
    if (!boxed()) { know(); }
    ate = true;
    took = over(k, e);
    if (took === null) { took = Editor.up() ? writing(k, e) : listing(k, e); }
    if (!took) { ate = false; }
    if (took && e.preventDefault) { e.preventDefault(); }
  }
  /* The character a press made, onto Paper. */
  function press(e) {
    var code = e.charCode || e.which || 0;
    if (ate || code < 32 || (code >= 0xFF00 && code <= 0xFFFF) || e.ctrlKey || e.metaKey || e.altKey || boxed()) { return; }
    if (!Editor.up() || Editor.soft() || Sheets.up('menu') || Sheets.up('note') || Read.up()) { return; }
    Editor.type(String.fromCharCode(code));
    if (e.preventDefault) { e.preventDefault(); }
  }
  function start() {
    document.onkeydown = down;
    document.onkeypress = press;
    Kit.call('GET', '/api/keyboard', null, function (d) { if (d.connected) { know(); } }, function () { return true; });
  }
  return { start: start, hard: function () { return hard; }, help: help };
})();
