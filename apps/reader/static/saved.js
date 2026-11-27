/* The saved pages, newest first. */
var Saved = (function () {
  var mem = 0;
  function refresh() { var now = Shell.showing(); if (now.bar === 'tabs' && now.tab === 'saved') { mem = Shell.page(); open(true); } }

  function show(d, restore) {
    Shell.paint({ title: 'Saved',
                  html: Screens.saved(d.items), bar: 'tabs', tab: 'saved', go: restore ? mem : undefined });
  }
  function open(restore) {
    var t = Shell.go();
    Kit.call('GET', '/api/saved', null, function (d) { if (Shell.here(t)) { show(d, restore === true); } });
  }
  function back() { open(true); }

  function start() {
    Kit.on('open', function (t) { mem = Shell.page(); Reading.saved(t.getAttribute('data-id'), back); });
    Kit.on('fetch', function () {
      var t = Shell.mark();      /* he may have gone elsewhere while the Mac answered: then nothing is drawn or announced */
      Kit.call('POST', '/api/pull', {}, function (r) { if (Shell.here(t)) { Kit.note(r.message); open(false); } });
    });
  }
  return { refresh: refresh, open: function () { mem = 0; open(false); }, start: start };
})();
