/* The touch loom's page. Old-WebKit JavaScript on purpose (no fetch, no
   arrow functions): the Kindle's app browser is years behind. It redraws only
   when something changed, because every redraw is a visible e-ink flash. */
(function () {
  /* The page is opened from a file by the Kindle's app runner, so the server's
     address is spelled out. In a browser pointed at the server it is the same. */
  Kit.start(8377);
  var hidden = false;
  Kit.onHide(function () { hidden = true; if (timer) { clearTimeout(timer); timer = null; } if (waiting) { var x = waiting; waiting = null; x.abort(); } });
  Kit.onShow(function () { hidden = false; refresh(); });
  var API = 'http://127.0.0.1:8377';
  var timer = null, composing = '', waiting = null, seen = 0, answered = false, saving = false;
  var shown = {}, starred = false, words = '';   /* what the reader shows now, and the words of the part shown (Edit starts from them) */
  var doomed = null;   /* the part a first tap on Delete asked about */
  var list = { rows: [], top: 0, title: '', pick: null, back: 'reader' }, LIST_ROWS = 14;
  var cardFrom = null;      /* the picker list the model page goes back to */

  function $(id) { return document.getElementById(id); }
  /* A helper still starting (it is started beside the page) is asked again each second, one that stopped answering every five. */
  function retry() { if (hidden) { return; } if (timer) { clearTimeout(timer); } timer = setTimeout(refresh, answered ? 5000 : 1000); }
  function call(method, url, body, done, failed) {
    var x = new XMLHttpRequest();
    x.open(method, API + url, true);
    x.onreadystatechange = function () {
      if (x.readyState !== 4) { return; }
      if (x.status === 200) { answered = true; $('down').className = 'hidden'; if (done) { done(JSON.parse(x.responseText)); } }
      else { $('down').className = ''; retry(); if (failed) { failed(); } }
    };
    x.send(body ? JSON.stringify(body) : null);
  }
  function act(action, body) { call('POST', '/api/do/' + action, body || {}, draw); }
  function show(name) {
    if (name === 'more') { show('reader'); LoomChrome.open(); return; }
    KitMenu.close();
    LoomChrome.screen(name);
    var all = ['reader', 'compose', 'list', 'settings', 'card', 'system', 'immersive'];
    doomed = null;
    for (var i = 0; i < all.length; i++) { $(all[i]).className = 'screen' + (all[i] === name ? '' : ' hidden'); }
    if (name === 'reader') { LoomReading.paint(); LoomReading.relayout(); }      /* what changed while it was hidden is placed now */
  }

  /* Only what changed is written: each write is an e-ink redraw of that part of the screen. */
  function put(id, text) {
    if (shown[id] === text) { return false; }
    shown[id] = text;
    $(id).textContent = text;
    return true;
  }
  function look(id, name) {
    if (shown['.' + id] === name) { return; }
    shown['.' + id] = name;
    $(id).className = name;
  }
  function draw(s) {
    var b = s.busy;
    /* Words still being written are shown where they will go, while the reader is still there. */
    var here = b && b.text && b.at === s.id;
    seen = s.v;
    words = s.text;
    starred = s.starred;
    LoomChrome.state(s);
    put('node', 'Node ' + s.position + '/' + s.siblings);
    var grew = put('before', (s.clipped ? '…' : '') + s.before);
    grew = put('text', s.text) || grew;
    grew = put('ghost', here ? b.text : '') || grew;
    /* one quiet line: what is happening, else where this node leads */
    put('note', b ? 'Writing ' + Math.min(b.done + 1, b.total) + ' of ' + b.total + '…' +
                    (b.text && !here ? '  ' + b.text.slice(-40) : '') :
                s.status || (s.children ? s.children + ' below · ↓ to read on' : 'end of this branch · Generate or Write to continue'));
    put('gen', b ? 'Stop' : 'Generate');
    look('gen', b ? 'k-btn k-mono on' : 'k-btn k-mono');
    if (grew) {        /* a node opened shows where its words begin; words still arriving show the newest page */
      LoomReading.changed(here ? 'end' : 'start');
      if ($('reader').className.indexOf('hidden') < 0) { LoomReading.paint(); }
    }
    if (grew && $('immersive').className.indexOf('hidden') < 0) { LoomImmersive.open(s.text); }
    LoomNotice.held(s.notice);
    if (timer) { clearTimeout(timer); timer = null; }
    if (b) { watch(); }
  }
  function refresh() { if (hidden) { return; } call('GET', '/api/state', null, draw); }
  /* While branches are being written one request waits at the helper, which answers it the moment something changes. */
  function watch() {
    if (hidden || waiting) { return; }
    var x = waiting = new XMLHttpRequest();
    x.open('GET', API + '/api/state?wait=1&have=' + seen, true);
    x.onreadystatechange = function () {
      if (x.readyState !== 4) { return; }
      waiting = null;
      if (hidden) { return; }
      if (x.status === 200) { draw(JSON.parse(x.responseText)); }
      else { retry(); }
    };
    x.send(null);
  }

  /* Settings: every knob with a step down and up; a knob the chosen model ignores is struck through. */
  function openSettings() {
    call('GET', '/api/settings', null, function (m) {
      var html = '', i, k, styles = ['auto', 'raw', 'chat'];
      for (i = 0; i < m.knobs.length; i++) {
        k = m.knobs[i];
        html += '<div' + (k.used ? '' : ' class="unused"') + '>' + esc(k.label) + ' <b>' + esc(k.shown) + '</b>' +
                '<small>' + esc(k.used ? k.hint : 'not taken by this model') + '</small>' +
                '<span class="step" data-set="' + k.key + '" data-up="1">+</span>' +
                '<span class="step" data-set="' + k.key + '" data-up="">&minus;</span></div>';
      }
      if (m.style) {
        html += '<div>Ask it as';
        for (i = styles.length - 1; i >= 0; i--) {
          html += '<span class="pick' + (styles[i] === m.style ? ' on' : '') + '" data-style="' + styles[i] + '">' +
                  styles[i] + (styles[i] === 'auto' ? ' (' + m.way + ')' : '') + '</span>';
        }
        html += '</div>';
      }
      if (m.efforts && m.efforts.length > 1) {      /* stepped like a knob: up to seven efforts do not fit as buttons */
        k = Math.max(0, m.efforts.indexOf(m.effort));
        html += '<div>Thinking <b>' + esc(m.efforts[k]) + '</b><small>more is slower and costs more</small>' +
                '<span class="step" data-effort="' + m.efforts[Math.min(m.efforts.length - 1, k + 1)] + '">+</span>' +
                '<span class="step" data-effort="' + m.efforts[Math.max(0, k - 1)] + '">&minus;</span></div>';
      }
      $('setRows').innerHTML = html;
      $('setModel').textContent = m.model;
      show('settings');
    });
  }

  var COMPOSE = { write: 'Write what comes next', edit: 'Edit this part', 'new': 'Opening of the new tree' };
  function openCompose(kind) {
    composing = kind;
    $('composeTitle').textContent = COMPOSE[kind];
    $('box').value = kind === 'edit' ? words : '';
    show('compose');
    $('box').focus();
  }

  /* Immersive reading: the node's words alone; the screen's thirds and its page number turn pages and leave. */
  function openImmersive() { show('immersive'); LoomImmersive.open(words); }
  /* Holding the text opens the node menu where the finger is; Edit and Star are done from it. */
  function openNodeMenu(x, y) { if ($('reader').className.indexOf('hidden') < 0 && !LoomTitle.isOpen()) { LoomNodeMenu.open(x, y, starred); } }
  function openTitle() { if (!busyNow()) { LoomTitle.open($('title').textContent); } }
  function busyNow() { return / on$/.test($('gen').className); }
  function saveTitle() {
    $('titleBox').blur();
    send('title', { text: LoomTitle.text() }, 'Your title is kept here.', 'titleNote', function () { LoomTitle.close(); });
  }

  /* The paged list. rows: [{html, current}]; pick(index) is called on a tap. */
  function esc(text) { return String(text).replace(/&/g, '&amp;').replace(/</g, '&lt;'); }
  function drawList() {
    var html = '', pages = Math.max(1, Math.ceil(list.rows.length / LIST_ROWS));
    for (var i = list.top; i < Math.min(list.rows.length, list.top + LIST_ROWS); i++) {
      html += '<div data-row="' + i + '"' + (list.rows[i].current ? ' class="cur"' : '') + '>' +
              (list.rows[i].current ? '▶ ' : '') + list.rows[i].html + '</div>';
    }
    $('listRows').innerHTML = html || '<div>' + esc(list.empty || 'Nothing here.') + '</div>';
    $('listTitle').textContent = list.title;
    $('listPage').textContent = (Math.floor(list.top / LIST_ROWS) + 1) + ' / ' + pages;
  }
  function openList(title, rows, pick, back, empty) {
    list = { rows: rows, top: 0, title: title, pick: pick, back: back || 'more', empty: empty };
    for (var i = 0; i < rows.length; i++) { if (rows[i].current) { list.top = Math.floor(i / LIST_ROWS) * LIST_ROWS; } }
    drawList(); show('list');
  }

  function openMap() {
    call('GET', '/api/map', null, function (nodes) {
      var rows = [];
      for (var i = 0; i < nodes.length; i++) {
        var n = nodes[i], lead = '';
        for (var d = 0; d < n.depth; d++) { lead += '· '; }
        rows.push({ html: lead + (n.starred ? '★ ' : '') + esc(n.text) + (n.children ? ' ↓' + n.children : ''), current: n.current });
      }
      openList('Tree map · ' + nodes.length + ' nodes · tap to jump', rows,
               function (i) { act('jump', { id: nodes[i].id }); show('reader'); }, 'reader');
    });
  }
  function openTrees() {
    call('GET', '/api/trees', null, function (trees) {
      var rows = [];
      for (var i = 0; i < trees.length; i++) { rows.push({ html: esc(trees[i].label), current: trees[i].current }); }
      openList('Trees · newest first', rows, function (i) { act('open', { name: trees[i].value }); show('reader'); });
    });
  }
  /* Start a new tree from a note: the helper copies the note's words in; the note itself is not touched. */
  function openNotes() {
    call('GET', '/api/notes', null, function (m) {
      openList('Start from a note · newest first', LoomNotes.rows(m),
               function (i) { act('from_note', { id: m.rows[i].id }); show('reader'); }, 'more', LoomNotes.EMPTY);
    });
  }
  function openModels(group, title) {
    call('GET', '/api/models' + (group ? '?group=' + encodeURIComponent(group) : ''), null, function (m) {
      var rows = [];
      for (var i = 0; i < m.rows.length; i++) {
        rows.push({ html: (m.rows[i].side ? '<span class="side">' + esc(m.rows[i].side) + '</span>' : '') +
                          esc(m.rows[i].label) + (m.rows[i].group ? ' ›' : ''), current: m.rows[i].current });
      }
      if (m.note) { rows.push({ html: esc(m.note) }); }
      if (m.notice) { LoomNotice.here(m.notice); }
      openList(group ? title + ' · tap a model' : 'Model', rows, function (i) {
        var row = m.rows[i];
        if (!row) { return; }
        if (row.group) { openModels(row.group, row.label.replace(/\s+\(\d+\)$/, '')); }
        else { openCard(row.value); }
      });
      if (group) { list.back = 'models'; }
    });
  }
  /* A tap on a model opens its page; the list it came from is kept, so Back returns to the same place. */
  function openCard(id) {
    call('GET', '/api/model?id=' + encodeURIComponent(id), null, function (m) {
      if (m.notice) { LoomNotice.here(m.notice); return; }
      cardFrom = list;
      LoomModel.draw(m);
      show('card');
    });
  }
  /* What was typed leaves the box only once the helper has taken it: refused (still writing) or not
     answered, it stays on the screen with the reason, to be saved again. A second tap while it is on its way does nothing. */
  function send(action, body, kept, note, done) {
    if (saving) { return; }
    saving = true;
    call('POST', '/api/do/' + action, body, function (s) {
      saving = false;
      draw(s);
      if (s.refused) { $(note).textContent = s.status + ' ' + kept; return; }
      done();
    }, function () { saving = false; $(note).textContent = 'The loom did not answer. ' + kept; });
  }
  function saveCompose() {
    $('box').blur();
    send(composing, { text: $('box').value }, 'What you wrote is kept here.', 'composeTitle', function () {
      $('box').value = '';
      show('reader');
    });
  }
  /* Delete asks first, with how much goes with it; the second tap deletes that part only. */
  function askDelete() {
    if (doomed) { act('delete', { id: doomed }); show('reader'); return; }
    call('GET', '/api/below', null, function (m) {
      if (m.is_root) { LoomChrome.deletion('First part: edit instead'); return; }
      LoomChrome.deletion('Part' + (m.below ? ' + ' + m.below + ' below' : '') + '? Tap again');
      doomed = m.id;
    });
  }
  /* Closing puts the model down (its memory is wanted elsewhere), then shows the launcher whether or not the
     helper answered: a helper that is starting, gone or stuck must never keep him in Loom. Going home leaves
     generation running; switching apps is guarded by the launcher. */
  function quit() {
    var gone = false;
    function home() { if (gone) { return; } gone = true; Kit.quit(); }
    call('POST', '/api/do/rest', {}, home, home);
    setTimeout(home, 1500);
  }

  /* Bar callbacks share the controller commands with legacy button ids. */
  function chromeCommand(id) {
    if (id === 'cardBack') { if (cardFrom) { list = cardFrom; drawList(); show('list'); } else { show('more'); } }
    else if (id === 'sysCancel') { $('sysBox').blur(); show('more'); }
    else if (id === 'sysSave') { send('system', LoomSystem.said(), 'Your words are kept here.', 'sysNote', function () { show('more'); }); }
    else if (id === 'composeCancel') { $('box').blur(); show(composing === 'new' ? 'more' : 'reader'); }
    else if (id === 'composeSave') { saveCompose(); }
    else if (id === 'titleCancel') { LoomTitle.close(); }
    else if (id === 'titleSave') { saveTitle(); }
    else if (id === 'listClose') { if (list.back === 'models') { openModels(''); } else { show(list.back); } }
    else { return false; }
    return true;
  }

  /* The node menu sits over the reader: while it is open every tap is for it (a tap outside closes it). */
  function nodeMenuClick(t) {
    if (!LoomNodeMenu.isOpen()) { return false; }
    if (LoomNodeMenu.justOpened()) { return true; }      /* the lift of the finger that held the text */
    if (t.id === 'nmEdit') { LoomNodeMenu.close(); openCompose('edit'); }
    else if (t.id === 'nmStar') { LoomNodeMenu.close(); act('star'); }
    else if (t.id !== 'nodePanel') { LoomNodeMenu.close(); }
    return true;
  }

  function open(name) {
    if (name === 'title') { openTitle(); }
    else if (name === 'immersive') { openImmersive(); }
    else if (name === 'write' || name === 'edit' || name === 'new') { openCompose(name); }
    else if (name === 'trees') { openTrees(); }
    else if (name === 'notes') { openNotes(); }
    else if (name === 'models') { openModels(''); }
    else if (name === 'map') { openMap(); }
    else if (name === 'settings') { openSettings(); }
    else if (name === 'system') { call('GET', '/api/system', null, function (m) { LoomSystem.open(m); show('system'); }); }
    else { show(name); }
  }

  document.body.onclick = function (e) {
    if (Hold.swallowed()) { return; }      /* the click that follows a hold or a drag is not a tap */
    var t = e.target, ancestor;
    for (ancestor = t; ancestor && ancestor !== document.body; ancestor = ancestor.parentNode) {
      if (/(^| )k-(menu|bar|shade)( |$)/.test(ancestor.className)) { return; }
    }
    if ($('immersive').className.indexOf('hidden') < 0) { return; }
    while (t && t !== document.body && !t.getAttribute('data-do') && !t.getAttribute('data-open') &&
           !t.getAttribute('data-set') && !t.getAttribute('data-row') && !t.getAttribute('data-style') && !t.getAttribute('data-effort') && !t.id) { t = t.parentNode; }
    if (!t || t === document.body) { return; }
    if (nodeMenuClick(t)) { return; }
    var doing = t.getAttribute('data-do'), opening = t.getAttribute('data-open');
    if (doing) { act(doing === 'generate' && busyNow() ? 'cancel' : doing); }
    else if (opening) { open(opening); }
    else if (t.getAttribute('data-set')) {
      call('POST', '/api/do/set', { key: t.getAttribute('data-set'), up: !!t.getAttribute('data-up') }, function (s) { draw(s); openSettings(); });
    }
    else if (t.getAttribute('data-effort')) { call('POST', '/api/do/effort', { to: t.getAttribute('data-effort') }, function (s) { draw(s); openSettings(); }); }
    else if (t.getAttribute('data-style')) { call('POST', '/api/do/style', { to: t.getAttribute('data-style') }, function (s) { draw(s); openSettings(); }); }
    else if (t.id === 'setReset') { call('POST', '/api/do/reset', {}, function (s) { draw(s); openSettings(); }); }
    else if (t.getAttribute('data-row')) { if (list.pick) { list.pick(parseInt(t.getAttribute('data-row'), 10)); } }
    else if (t.id === 'noticeOk') { if (LoomNotice.dismiss()) { act('dismiss'); } }
    else if (t.id === 'cardUse') { if (t.className === 'on') { act('model', { id: LoomModel.id() }); show('reader'); } }
    else if (chromeCommand(t.id)) { /* navigation and save through the shared bar */ }
    else if (t.id === 'sysOn') { LoomSystem.flip(); }
    else if (t.id === 'sysStarter') { LoomSystem.starter(); }
    else if (t.id === 'listUp') { list.top = Math.max(0, list.top - LIST_ROWS); drawList(); }
    else if (t.id === 'listDown') { if (list.top + LIST_ROWS < list.rows.length) { list.top += LIST_ROWS; drawList(); } }
  };

  LoomChrome.init({ command:chromeCommand, open:open, title:openTitle, quit:quit, remove:askDelete, resetDelete:function () { doomed = null; }, layout:function () { LoomReading.relayout(); } });
  LoomReading.init();
  Hold.start(function (el, x, y) {
    for (var n = el; n; n = n.parentNode) { if (n === $('story')) { return openNodeMenu(x, y); } }
  }, { base: 'http://127.0.0.1:8377' });
  refresh();
})();
