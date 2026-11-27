/* Writing one note, full screen. Two ways in, one text:
     keys   a Bluetooth keyboard: the words are on Paper (paper.js) and the
            Kindle's own keyboard stays down;
     touch  a text box with the focus, which brings the Kindle's keyboard up
            over the lower half.
   The note saves itself a few seconds after the last change (never more than
   20 s after the first unsaved one, however steadily he types), when the page
   loses the screen, and on the way out, one save at a time; a note with no
   words is never made. A save that fails never traps him or costs the words:
   they are kept in Rescue and offered back. */
var Editor = (function () {
  var $ = Kit.$, id = null, folder = '', dirty = false, saving = false, timer = null, soft = true, waiting = [], closed = null, saved = '', up = false;
  var AFTER = 4000, MAXWAIT = 20000, RETRY = 15000, since = 0, epoch = 0, token = '', lost = false, why = '';

  function text() { return soft ? $('soft').value : Paper.text(); }
  /* a dot while it is not saved, SAVED once it is (said quietly, in the strip) */
  function say() {
    var t = '';
    if (dirty || saving) { t = lost ? 'not saved' : '\u2022'; }
    else if (id || saved || text().replace(/\s/g, '')) { t = 'saved'; }
    $('editSay').textContent = t;
  }
  /* Which way the words are taken; the text and the caret carry over. */
  function mode(toSoft) {
    var t = up ? text() : saved, at = !up ? t.length : (soft ? ($('soft').selectionStart || 0) : Paper.at());
    soft = toSoft; up = true;
    if (soft) {
      $('paper').className = 'hidden'; $('soft').className = ''; $('soft').value = t;
      try { $('soft').focus(); $('soft').setSelectionRange(at, at); } catch (e) { }
      Paper.fitBox($('soft'));
    } else {
      try { $('soft').blur(); } catch (e2) { }
      $('soft').className = 'hidden'; $('paper').className = ''; Paper.set(t, at);
    }
    say();
  }
  /* A note is shown: what an older note's save still on its way says no longer counts (epoch). */
  function show(t) {
    epoch++; clearTimeout(timer); saving = false; waiting = []; lost = false; since = 0;
    saved = t; dirty = false; up = false;
    Read.hide();
    $('edit').className = 'sheet';
    bar();
    mode(!Keys.hard());
  }
  function ago(at) {
    var m = Math.max(1, Math.round((+new Date() - at) / 60000));
    return m < 90 ? m + ' min ago' : m < 2160 ? Math.round(m / 60) + ' h ago' : Math.round(m / 1440) + ' days ago';
  }
  /* Words kept from a save that failed: offered back (Cancel leaves them for later). */
  function offer() {
    var r = Rescue.take(id), mine = epoch;
    if (!r) { return; }
    if (r.text === saved) { Rescue.drop(id); return; }
    Sheets.ask('Words typed in this note ' + ago(r.at) + ' were never saved. Put them back? Cancel leaves them for later.', 'Put back', function () {
      if (mine !== epoch) { return; }
      if (soft) { $('soft').value = r.text; } else { Paper.set(r.text, r.text.length); }
      changed();
    });
  }
  function open(noteId, then) {
    closed = then;
    Kit.call('GET', '/api/note?id=' + encodeURIComponent(noteId), null, function (d) { id = d.id; folder = ''; token = ''; show(d.text); Prefs.set('last', d.id); offer(); });
  }
  function fresh(inFolder, then) {
    closed = then; id = null; folder = inFolder || '';
    token = 'n' + (+new Date()) + Math.random().toString(36).slice(2, 8);      /* the helper makes one note per token, however many times this is sent */
    show(''); offer();
  }

  /* This WebKit types a held Shift, Ctrl or Alt from a real keyboard as a character (its X key number); take those out. */
  function strays() {
    var box = $('soft'), v = box.value, at, clean;
    if (!/[\uFFE1-\uFFEE]/.test(v)) { return; }
    at = box.selectionStart || 0;
    clean = v.slice(0, at).replace(/[\uFFE1-\uFFEE]/g, '');
    box.value = clean + v.slice(at).replace(/[\uFFE1-\uFFEE]/g, '');
    try { box.setSelectionRange(clean.length, clean.length); } catch (e) { }
  }
  function changed() {
    var now = +new Date();
    if (!since) { since = now; }
    if (!dirty) { dirty = true; say(); }
    clearTimeout(timer); timer = setTimeout(function () { save(); }, Math.max(0, Math.min(AFTER, MAXWAIT - (now - since))));
  }
  function flush(ok) {
    var list = waiting, i, fn;
    waiting = [];
    for (i = 0; i < list.length; i++) { fn = ok ? list[i].go : list[i].no; if (fn) { fn(); } }
  }
  /* save([then[, failed]]): then runs once everything typed so far is on the Kindle's storage; failed runs if it could not be written. */
  function save(then, failed) {
    var t = text(), sent = id, mine = epoch, path = id ? '/api/save' : '/api/new';
    if (then || failed) { waiting.push({ go: then, no: failed }); }
    if (saving) { return; }
    if (!dirty || (!id && !t.replace(/\s/g, ''))) { dirty = false; since = 0; say(); return flush(true); }
    clearTimeout(timer); saving = true; dirty = false; since = 0;
    Quiet.send('POST', path, id ? { id: id, text: t } : { folder: folder, text: t, token: token }, function (d) {
      if (mine !== epoch) { Rescue.drop(sent); return; }
      saving = false; lost = false; id = d.id; saved = t; if (!dirty) { Rescue.drop(sent); } say();
      if (dirty) { save(); } else { flush(true); }
    }, function (status, data) {
      if (mine !== epoch) { return; }
      saving = false; dirty = true; why = data && data.error ? data.error : ''; Rescue.keep(sent, t);
      if (!lost && why) { Kit.note(why); }
      lost = true; say();
      clearTimeout(timer); timer = setTimeout(function () { save(); }, RETRY);      /* the helper may only be restarting */
      flush(false);
    });
  }
  /* leave([toReading]): the writing screen goes; the note is read (DONE) or the list is back (‹) */
  function leave(toReading) {
    var now = id;
    function away() { up = false; $('edit').className = 'sheet hidden'; }
    clearTimeout(timer); dirty = false; saving = false; since = 0;
    try { $('soft').blur(); } catch (e) { }
    if (toReading === true && now) { Read.open(now, closed, away); return; }      /* the words stay up until the reading page is drawn over them */
    away();
    if (closed) { closed(); }
  }
  /* save, then go: if it cannot be saved, ask before leaving without */
  function finish(toReading) {
    save(function () { leave(toReading); }, function () {
      Sheets.ask((why ? why + ' ' : 'This note could not be saved. ') + 'Leave without saving? What you typed is kept on this Kindle and offered back when you open the note again.', 'Leave', function () {
        Rescue.keep(id, text()); leave(toReading);
      });
    });
  }
  function close() { finish(false); }
  function done() { finish(true); }
  /* The page lost the screen (another app, the sleep button, the keyboard's own window): what is typed goes to the
     helper now, and a copy is kept in case the page is closed before the helper answers. */
  function going() {
    if (!up || (!dirty && !saving)) { return; }
    Rescue.keep(id, text());
    if (dirty) { save(); }
  }

  /* -- what the keyboard does on Paper (keys.js calls these) -- */
  function type(s) { Paper.insert(s); changed(); }
  function erase(word) {
    var before = Paper.before(), m = word ? before.match(/\S+\s*$/) : null;
    if (Paper.erase(m ? m[0].length : 1)) { changed(); }
  }
  function eat() { if (Paper.eat(1)) { changed(); } }
  function word(by) {
    var t = Paper.text(), i = Paper.at();
    if (by < 0) { while (i > 0 && /\s/.test(t.charAt(i - 1))) { i--; } while (i > 0 && !/\s/.test(t.charAt(i - 1))) { i--; } }
    else { while (i < t.length && /\s/.test(t.charAt(i))) { i++; } while (i < t.length && !/\s/.test(t.charAt(i))) { i++; } }
    Paper.to(i);
  }
  function edge(end) {
    var t = Paper.text(), i = Paper.at(), n;
    if (end) { n = t.indexOf('\n', i); Paper.to(n < 0 ? t.length : n); } else { Paper.to(t.lastIndexOf('\n', i - 1) + 1); }
  }

  function menu() {
    NoteMenu.open({
      id: function () { return id; }, flush: function (then) { save(then); },
      before: function () { clearTimeout(timer); dirty = false; Rescue.drop(id); },
      moved: function (n) { id = n; }, gone: function () { id = null; close(); },
      extra: function () { return [{ t: soft ? 'Use a Bluetooth keyboard' : 'Use the on-screen keyboard', fn: function () { mode(!soft); } }]; }
    });
  }

  function bar() { KitBar.set({title:'Notes', onBack:close, onMenu:menu, action:{label:'Done', onTap:done}}); }
  function start() {
    Kit.on('editBack', close);
    Kit.on('editMenu', menu);
    Kit.on('editDone', done);
    $('soft').oninput = function () { strays(); changed(); Paper.snapBox($('soft')); };
    $('soft').onkeyup = function () { if ($('soft').value !== saved && !dirty) { changed(); } };
    $('paper').onclick = function (e) { Paper.tap(e); };
    window.addEventListener('blur', going, false);
    window.addEventListener('pagehide', going, false);
    document.addEventListener('webkitvisibilitychange', function () { if (document.webkitHidden || document.hidden) { going(); } }, false);
    document.addEventListener('visibilitychange', function () { if (document.hidden) { going(); } }, false);
  }
  return { bar:bar, start: start, open: open, fresh: fresh, close: close, save: save, say: say, type: type, erase: erase, eat: eat, word: word, edge: edge, menu: menu, done: done,
           up: function () { return !/hidden/.test($('edit').className); }, soft: function () { return soft; }, toKeys: function () { if (soft) { mode(false); } } };
})();
