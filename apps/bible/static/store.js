/* What the page knows: where he is, his marks, the settings, the places he
   jumped between, his two bookmarks, and the chapters it has read. It opens from what the helper
   kept in the page's folder (kept-text.js, kept-place.js) and from this page's
   localStorage, so the first page is drawn before the helper answers; sync()
   then catches up with the helper. */
var Store = (function () {
  var state = { at: 'GEN.1.1', recent: [], prefs: { size: 'm', face: 'cardo', xr: false, vn: true }, marks: {}, bookmarks: [null, null] };
  var chapters = {}, order = [], MOST = 12, asking = {}, LOCAL = 'bible.at';

  function take(s) {
    if (!s) { return; }
    if (Books.parse(s.at)) { state.at = s.at; }
    if (s.recent) { state.recent = s.recent; }
    if (s.prefs) { state.prefs = s.prefs; }
    if (s.marks) { state.marks = s.marks; }
    if (s.bookmarks) { state.bookmarks = s.bookmarks; }
  }
  function local() { try { return window.localStorage.getItem(LOCAL); } catch (e) { return null; } }
  function boot() {
    var kept = typeof BIBLE_KEPT !== 'undefined' ? BIBLE_KEPT : null, k, mine = local();
    if (kept) {
      take(kept.state);
      for (k in kept.chapters) { if (kept.chapters.hasOwnProperty(k)) { keep(k, kept.chapters[k]); } }
    }
    if (typeof BIBLE_AT !== 'undefined' && Books.parse(BIBLE_AT.at)) { state.at = BIBLE_AT.at; }
    if (Books.parse(mine)) { state.at = mine; }       /* written on every turn, before the helper hears of it */
  }
  /* sync(done): the helper's state; done(changed) once it answers */
  function sync(done) {
    Net.get('/api/state', function (d) {
      if (!d) { return; }
      var before = JSON.stringify([state.prefs, state.marks]);
      take({ recent: d.recent, prefs: d.prefs, marks: d.marks, bookmarks: d.bookmarks });
      if (done) { done(before !== JSON.stringify([state.prefs, state.marks]), d); }
    });
  }

  function keep(key, data) {
    if (!chapters.hasOwnProperty(key)) { order.push(key); if (order.length > MOST) { delete chapters[order.shift()]; } }
    chapters[key] = data;
  }
  function cached(b, c) { return chapters[b + '.' + c] || null; }
  /* chapter(b, c, done[, quiet]): done(data) at once if it was read before, else once the helper answers */
  function chapter(b, c, done, quiet) {
    var key = b + '.' + c, path = '/api/chapter?b=' + encodeURIComponent(b) + '&c=' + c;
    if (chapters[key]) { return done(chapters[key]); }
    if (asking[key]) { asking[key].push(done); return; }
    asking[key] = [done];
    function got(d) {
      var waits = asking[key] || [], i;
      delete asking[key];
      if (!d) { return; }
      keep(key, d);
      for (i = 0; i < waits.length; i++) { waits[i](d); }
    }
    if (quiet) { Net.get(path, got); } else { Kit.call('GET', path, null, got, function () { delete asking[key]; }); }
  }

  /* go(ref[, jump]): he is here now. Kept on the page at once and told to the helper quietly. */
  function go(at, jump) {
    if (at === state.at && !jump) { return; }
    state.at = at;
    try { window.localStorage.setItem(LOCAL, at); } catch (e) { }
    Net.post('/api/place', { at: at, jump: !!jump }, function (d) { if (d && d.recent) { state.recent = d.recent; } });
  }
  /* mark(ref, {h, n}, done): drawn at once; the helper's answer is what stays */
  function mark(ref, change, done) {
    var m = {}, k, was = state.marks[ref] || {};
    for (k in was) { if (was.hasOwnProperty(k)) { m[k] = was[k]; } }
    if (change.h !== undefined) { m.h = change.h; }
    if (change.n !== undefined) { m.n = change.n; }
    if (m.h || m.n) { state.marks[ref] = m; } else { delete state.marks[ref]; }
    if (done) { done(); }
    change.r = ref;
    Kit.call('POST', '/api/mark', change, function (d) { state.marks = d.marks; });
  }
  /* bookmark(n, ref): bookmark n (1 or 2) is at ref now; drawn at once, the helper keeps it */
  function bookmark(n, ref) {
    state.bookmarks[n - 1] = ref;
    Net.post('/api/bookmark', { n: n, at: ref }, function (d) { if (d && d.bookmarks) { state.bookmarks = d.bookmarks; } });
  }
  function prefer(name, value) {
    var body = {};
    state.prefs[name] = value; body[name] = value;
    Net.post('/api/prefs', body, null);
  }
  return { boot: boot, sync: sync, chapter: chapter, cached: cached, go: go, mark: mark, prefer: prefer, bookmark: bookmark,
           at: function () { return state.at; }, prefs: function () { return state.prefs; },
           marks: function () { return state.marks; }, bookmarks: function () { return state.bookmarks; }, recent: function () { return state.recent; } };
})();
