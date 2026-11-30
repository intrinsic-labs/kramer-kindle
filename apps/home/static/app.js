/* The launcher: the categories of apps (apps.js), as shelves (shelves.js),
   drawn by the chosen look (looks.js); touch apps open through the loopback
   control helper, other entries through the scriptlet runner, and a tap on a
   folder opens its popup (folder.js). */
(function () {
  var RUNNER = 'app://tech.hackerdude.shell_integration.launcher', LIBRARY = '/mnt/us/documents/';
  var opening = null, ended = null, dark = false, shown = [];
  /* Back on the launcher after an app opened (apps now open in one to three seconds): it takes taps again
     at once, not when the 8 s guard runs out. The guard stays for an open that never left the launcher. */
  var away = false;
  function left() { if (opening) { away = true; } }
  function back() { if (away && ended) { ended(); } away = false; }

  function draw() {
    var look = Looks.current(), t = Today.now(), wide = Turn.wide();
    Looks.wear();
    Kit.$('top').innerHTML = look.head(t);
    shown = Shelves.view(SHELVES);
    Kit.$('shelf').innerHTML = look.shelf(shown, wide);
    if (look.drawn) { look.drawn(t, dark); }
    Folder.draw(); Controls.backdrop();
  }
  function say(text) { Kit.$('foot').innerHTML = Kit.esc(text); }

  function run(name, script, done) {
    var path = script.charAt(0) === '/' ? script : LIBRARY + script;
    if (opening) { return; }                  /* one at a time: a second tap while it starts does nothing */
    say('Opening ' + name + '…');
    ended = function () { clearTimeout(opening); opening = null; ended = null; say(''); Controls.refresh(); if (done) { done(); } };
    var app = APP_ENTRIES[path.indexOf(LIBRARY) === 0 ? path.substring(LIBRARY.length) : ''];
    function runner() {
      try { window.kindle.appmgr.start(RUNNER + path); } catch (e) { say('Opening works on the Kindle only.'); }
    }
    var touch = typeof app === 'string';
    function openStandalone() {
      opening = setTimeout(function () { if (ended) { ended(); } }, touch ? 8000 : 20000);
      var x, over = false, watch;
      function end(ok, message) {
        if (over) { return; }
        over = true; clearTimeout(watch);
        if (touch) { if (!ok) { runner(); } }
        else if (ok) { runner(); }
        else { if (ended) { ended(); } say(message || 'Cannot switch apps. Try again'); }
      }
      try {
        x = new XMLHttpRequest();
        x.open('GET', 'http://127.0.0.1:8382' + (touch ? '/open?app=' + app : '/switch'), true);
        x.onreadystatechange = function () { if (x.readyState === 4) { end(x.status === 200, x.status === 409 ? x.responseText : ''); } };
        watch = setTimeout(function () {
          end(false);
          try { x.abort(); } catch (e) { /* already ended */ }
        }, touch ? 2500 : 15000);
        x.send(null);
      } catch (e) { end(false); }
    }
    if (touch && app !== 'loom' && window.ShellHost) {
      opening = setTimeout(function () { if (ended) { ended(); } }, 5000);
      ShellHost.open(app, function () {
        clearTimeout(opening); opening = null;
        openStandalone();
      }, function () {
        clearTimeout(opening); opening = null; ended = null; say('');
        if (done) { done(); }
      }, function () {
        Controls.refresh();
      });
      return;
    }
    openStandalone();
  }
  Kit.on('open', function (el) {
    var at = el.getAttribute('data-at').split(':'), t = shown[Number(at[0])].tiles[Number(at[1])], was = el.className;
    if (opening) { return; }
    if (t.folder) {      /* a folder: its popup, and its tile lit while the app picked there opens */
      Folder.show(t.name, t.folder, function (app) {
        if (opening) { return; }
        el.className = was + ' on';
        run(app.name, app.run, function () { el.className = was; });
      });
      return;
    }
    el.className = was + ' on';
    run(t.name, t.run, function () { el.className = was; });
  });
  Kit.on('turn', function () { if (!opening) { Controls.ask(Turn.flip()); } });
  Kit.start(0);
  window.addEventListener('blur', left, false);
  window.addEventListener('focus', back, false);
  document.addEventListener('webkitvisibilitychange', function () {
    if (document.webkitHidden) {
      left();
      if (window.ShellHost && ShellHost.active()) { ShellHost.onHostHide(); }
    } else {
      back();
      if (window.ShellHost && ShellHost.active()) { ShellHost.onHostShow(); }
    }
  }, false);
  Folder.start();
  Fresh.start(Controls.refresh, function () { return opening !== null || (window.ShellHost && ShellHost.active() !== null); });
  Looks.start();
  Turn.start(function () { draw(); Controls.draw(); Folder.draw(); Settings.draw(); }, function (path) { Controls.ask(path); });
  Today.start(function () { if (!Turn.holding()) { draw(); } });      /* kept on its side: drawn once turned (turn.js) */
  Controls.start(run, function (state) {      /* a look that draws differently in Dark is drawn again when it changes */
    var now = !!(state && state.dark);
    if (now !== dark) { dark = now; if (!Turn.holding() && Looks.current().drawn) { Looks.current().drawn(Today.now(), dark); } }
    if (state && state.launchError) { say(state.launchError); }
    else if (!opening) { say(''); }
    Turn.heard(state);
    Fresh.heard(state);
    Repaint.heard(state);
  });
})();
