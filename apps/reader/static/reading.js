/* One article, paged: a story's linked page (from Hacker News) or a saved page. */
var Reading = (function () {
  var $ = Kit.$, cur = null, from = null, back = null, mode = '', isSaved = false;

  function bookmarked() { return mode === 'saved' && (cur.from === 'safari' || cur.from === 'brave'); }
  function keptHere() { return mode === 'saved' || isSaved; }
  function title() { return cur.title || (from && from.title) || 'Untitled'; }
  /* where he was: a block and page of his own in a saved page, or what a screen before the comments handed back */
  function show(again, at) {
    Shell.paint({ html: cur.failed ? Screens.failure(cur) : Screens.blocks(cur.blocks, title(), cur.site),
                  bar: 'readBar', tab: mode === 'saved' ? 'saved' : 'news', keep: again === true, at: at, reads: !cur.failed });
    if (mode === 'saved') { Shell.onTurn(function (n, block) { Shell.quiet('/api/position', { id: cur.id, page: n, block: block, sig: Shell.sig() }); }); }
  }

  /* A Hacker News story: its link, or its own text when it has none. */
  function story(s, backFn, at) {
    Shell.go();
    mode = 'hn'; from = s; back = backFn; isSaved = false;
    Kit.load('/api/article?hn=' + s.id + (s.url ? '&url=' + encodeURIComponent(s.url) : ''), function (d, again) {
      cur = d;
      show(again, again ? undefined : at);      /* at: the page he was on before the comments */
      if (!again) { Kit.call('GET', '/api/has?id=' + d.id, null, function (h) { isSaved = h.saved; }); }
    });
  }

  function saved(id, backFn) {
    var t = Shell.go();
    mode = 'saved'; from = null; back = backFn;
    Kit.call('GET', '/api/read?id=' + encodeURIComponent(id), null, function (d) {
      if (Shell.here(t)) { cur = d; show(false, { page: d.page, block: d.block, sig: d.sig }); }
    });
  }

  function remove() {
    Shell.ask('Remove this page from Saved?', 'Remove', function () {
      Kit.call('POST', '/api/remove', { id: cur.id }, function () {
        if (mode === 'saved') { back(); } else { isSaved = false; }
      });
    });
  }
  /* Read the page again from its address: a page saved before tables were kept gets them. The place he is at is
     found again by the words of the block, then the page is drawn there. */
  function again() {
    var n = Shell.first(), old = Screens.texts(cur.blocks, true), id = cur.id;
    Kit.note('Reading the page again...');
    Kit.call('POST', '/api/refresh', { id: id }, function (d) {
      Kit.note('');
      if (!cur || cur.id !== id) { return; }
      cur = { id: cur.id, url: cur.url, title: cur.title, site: cur.site, from: cur.from, blocks: d.blocks };
      show(false, { block: Screens.match(old, n, Screens.texts(d.blocks, true)) });
    });
  }

  /* what the Aa sheet is told: that it is saved, and how to remove it (a bookmark is removed in the browser) */
  function sheetFor() { return { comments:mode !== 'saved', saved: keptHere(), remove: bookmarked() ? null : remove, refresh: again }; }

  function start() {
    Kit.on('readBack', function () { back(); });
    Kit.on('readTalk', function () {
      var s = from, place = Shell.where();      /* coming back from the comments lands on this page, not on page one */
      Comments.open(s, function () { story(s, back, place); }, function () { story(s, back, place); });
    });
    Kit.on('readSave', function () {
      if (mode === 'saved' || isSaved) { return; }
      Kit.call('POST', '/api/save', { url: from.url, hn: from.id }, function () { isSaved = true; });
    });
  }
  function refresh() {
    if (mode !== 'saved' || !cur || Shell.showing().bar !== 'readBar') { return; }
    var id = cur.id, t = Shell.mark();
    Kit.call('GET', '/api/read?id=' + encodeURIComponent(id), null, function (d) {
      if (Shell.here(t) && cur && cur.id === id) { cur = d; show(true); }
    });
  }
  return { refresh: refresh, story: story, saved: saved, sheetFor: sheetFor, start: start };
})();
