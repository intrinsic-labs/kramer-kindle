/* What opens over a screen: a light panel of rows, a one-line box to type a name
   into, and a question with a named button. */
var Sheets = (function () {
  var $ = Kit.$, esc = Kit.esc, asking = null, confirming = null;

  /* Adapt the note action panels to the same shared menu. */
  function menu(title, rows, choices) {
    var list = [], i;
    for (i = 0; i < rows.length; i++) {
      list.push({ icon:rows[i].icon || 'settings', label:rows[i].t, value:rows[i].n, onTap:rows[i].fn });
    }
    KitMenu.set(list.concat(choices || []), { app:'Notes', close:Kit.quit, onLayout:function () { Shell.layout(); if (Read.up()) { Read.relayout(); } } });
    KitMenu.open();
  }
  function closeMenu() { KitMenu.close(); }
  function moveMenu(by) { KitMenu.move(by); }
  function pickMenu() { KitMenu.pick(); }

  /* type('New folder', 'Create', fn[, text]): fn(words) on the button or Return */
  function type(title, label, fn, text) {
    asking = fn;
    KitBar.set({title:title, onBack:closeType, onMenu:false, action:{label:label, onTap:ok}}); $('askBox').value = text || ''; $('ask').className = 'sheet';
    try { $('askBox').focus(); } catch (e) { }
  }
  function closeType() { asking = null; try { $('askBox').blur(); } catch (e) { } $('ask').className = 'sheet hidden'; Shell.bar(); }
  function ok() { var fn = asking, words = $('askBox').value.replace(/^\s+|\s+$/g, ''); closeType(); if (fn && words) { fn(words); } }

  /* ask('Delete this note?', 'Delete', fn): fn runs only on the named button */
  function ask(text, label, fn) {
    confirming = fn;
    $('note').innerHTML = esc(text) + '<div class="noteBtns"><span class="noteClose" data-tap="askNo">Cancel</span>' +
      '<span class="noteClose on" data-tap="askYes">' + esc(label) + '</span></div>';
    $('note').className = '';
  }
  function up(id) { return id === 'menu' ? KitMenu.isOpen() : !/hidden/.test($(id).className); }

  function start() {
    Kit.on('askCancel', closeType);
    Kit.on('askOk', ok);
    Kit.on('askNo', function () { confirming = null; Kit.note(''); });
    Kit.on('askYes', function () { var fn = confirming; confirming = null; Kit.note(''); if (fn) { fn(); } });
  }
  return { start: start, menu: menu, closeMenu: closeMenu, moveMenu: moveMenu, pickMenu: pickMenu, type: type, closeType: closeType, ok: ok, ask: ask, up: up };
})();
