/* Shared by the Kindle touch apps. Written for the Kindle's 2011 WebKit: no
   fetch, promises, flexbox, arrow functions or Function.bind. */
var Kit = (function () {
  var hosted = false, hostF9Down = false;
  try {
    hosted = !!(window.parent && window.parent !== window && window.parent.ShellHost);
    if (hosted && !window.kindle && window.parent.kindle) { window.kindle = window.parent.kindle; }
    if (hosted && window.addEventListener) {
      /* Forward the status-bar 3-dot key (F9) to Home's shared KitCard for every hosted app. */
      window.addEventListener('keydown', function (e) {
        if ((e.keyCode || e.which) === 120 && !window.KitCard && window.parent && window.parent.KitCard && window.parent.KitCard.toggle) {
          e.preventDefault(); e.stopPropagation();
          if (hostF9Down) { return; }
          hostF9Down = true;
          window.parent.KitCard.toggle();
        }
      }, true);
      window.addEventListener('keyup', function (e) {
        if ((e.keyCode || e.which) === 120) { hostF9Down = false; }
      }, true);
      window.addEventListener('blur', function () { hostF9Down = false; }, false);
    }
  } catch (e) { hosted = false; }
  var api = '', busy = 0, handlers = {};
  function $(id) { return document.getElementById(id); }
  function esc(text) {
    return String(text === null || text === undefined ? '' : text)
      .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
  }
  function note(text) {
    var n = $('note');
    n.innerHTML = text ? esc(text) + '<div class="noteClose" data-tap="kitNoteClose">OK</div>' : '';
    n.className = text ? '' : 'hidden';
  }
  var LONGEST = { GET: 60000, POST: 200000 };      /* how long the note may stand for one request: a read, and a write (the helper gives the Mac 140 s) */
  /* The busy mark (#busy, "syncing…"): up while a read he waits on is out, or while the screen up says it is still
     waiting on the Mac (sync('on')); sync('failed') leaves it saying it could not reach it, quietly, until the screen
     goes or catches up (sync('')). Set only when it changes: each change is a repaint on e-ink. */
  var syncing = '', SAYS = '', FAILED = 'can\'t reach the Mac';
  function mark() {
    var b = $('busy'), up = busy > 0 || syncing === 'on', cls, text;
    if (!b) { return; }
    SAYS = SAYS || b.textContent;
    cls = up || syncing === 'failed' ? '' : 'hidden'; text = up || syncing !== 'failed' ? SAYS : FAILED;
    if (b.textContent !== text) { b.textContent = text; }
    if (b.className !== cls) { b.className = cls; }
  }
  function sync(state) { syncing = state || ''; mark(); }

  /* The helper's key (key.js). The launcher shows the page while the helper is still starting, so the
     key may not be there when the page loads: it is asked for again until it is, and every request waits
     for it. Polling backs off to five seconds while pending writes settle, and to once a minute while
     the page is off the screen (retained behind the launcher). The waiting
     requests go the moment a key.js has loaded, not at the next look. */
  var keyWaits = [], keyAsks = 0, stale = null;
  function keyed() { return (typeof RELAY_KEY !== 'undefined' && RELAY_KEY !== stale); }
  function flush() {
    var waits, i;
    if (!keyed()) { return false; }
    waits = keyWaits; keyWaits = [];
    for (i = 0; i < waits.length; i++) { waits[i](); }
    return true;
  }
  function seekKey() {
    var s;
    if (flush()) { return; }
    s = document.createElement('script');
    s.onload = flush;
    s.onerror = function () { if (s.parentNode) { s.parentNode.removeChild(s); } };     /* not there yet: no element left behind per look */
    s.src = 'key.js?n=' + (+new Date());
    document.getElementsByTagName('head')[0].appendChild(s);
    keyAsks++; keyTimer = setTimeout(seekKey, visible ? Math.min(5000, 500 + keyAsks * 100) : 60000);     /* off the screen: once a minute */
  }
  var keyTimer = null;
  function whenKeyed(fn) { keyWaits.push(fn); if (keyWaits.length === 1) { seekKey(); } }
  /* back on the screen with requests still waiting for a key: look now, then at the visible pace */
  function seekNow() { if (keyWaits.length) { clearTimeout(keyTimer); keyAsks = 0; seekKey(); } }
  /* rekey(key, fn): a request of the page's own (not through ask) was refused for `key`: the new key is fetched, then fn() */
  function rekey(key, fn) { if (typeof RELAY_KEY !== 'undefined' && RELAY_KEY === key) { stale = key; keyAsks = 0; } whenKeyed(fn); }

  /* Raw JSON requests: no notice or busy mark. failed(status, data); done(data, status).
     One refused key is refreshed and retried; never retry an unanswered write.
     opts: sync for the initial local prefs read/last lock, timeout for quiet autosave.
     abort() also cancels a request still waiting for key.js. */
  function keyedUrl(port, path) {
    return 'http://127.0.0.1:' + port + path + (path.indexOf('?') < 0 ? '?' : '&') + 'k=' +
      encodeURIComponent(keyed() ? RELAY_KEY : '');
  }
  function raw(method, port, path, body, done, failed, opts) {
    var over = false, current = null, watch = null;
    opts = opts || {};
    function end(ok, data, status) {
      if (over) { return; }
      over = true; clearTimeout(watch);
      if (ok) { if (done) { done(data, status); } } else if (failed) { failed(status, data); }
    }
    function abort() { over = true; clearTimeout(watch); if (current) { try { current.abort(); } catch (e) { /* over */ } } }
    function go(again) {
      if (over) { return; }
      if (!keyed()) { return whenKeyed(function () { go(again); }); }
      var x = new XMLHttpRequest(), key = RELAY_KEY, answered = false;
      current = x;
      function answer() {
        if (x.readyState !== 4 || over || answered) { return; }
        answered = true;
        if (x.status === 403 && key && !again) { return rekey(key, function () { go(true); }); }
        var data = null;
        try { data = JSON.parse(x.responseText); } catch (e) { /* not JSON */ }
        end(x.status === 200, data, x.status);
      }
      try {
        x.open(method, keyedUrl(port, path), !opts.sync);
        x.onreadystatechange = answer;
        x.send(body ? JSON.stringify(body) : null);
      } catch (e) { end(false, null, 0); return; }
      if (opts.sync) { answer(); }
    }
    if (opts.timeout) { watch = setTimeout(function () { end(false, null, 0); if (current) { try { current.abort(); } catch (e) {} } }, opts.timeout); }
    go(false);
    return { abort: abort };
  }

  /* call('GET', '/api/x?a=1', null, done[, failed, quiet]). Quiet background reads show no busy mark or notice. */
  function call(method, path, body, done, failed, quiet) { ask(method, path, body, done, failed, 0, quiet === true); }
  /* quiet: no "asking" note and no error notice, for a read made behind a screen that is already drawn.
     h: a handle ({ off, x }) that stop(h) uses to give the request up, with no answer and no retry. */
  function ask(method, path, body, done, failed, tries, quiet, h) {
    if (h && h.off) { return; }
    if (!keyed()) {      /* the helper is still starting: the mark shows meanwhile, and the request follows the key */
      if (!quiet) { busy++; mark(); }
      return whenKeyed(function () { if (!quiet) { busy--; } ask(method, path, body, done, failed, tries, quiet, h); });
    }
    var x = new XMLHttpRequest(), key = typeof RELAY_KEY === 'undefined' ? '' : RELAY_KEY;
    if (h) { h.x = x; }
    x.open(method, api + path + (path.indexOf('?') < 0 ? '?' : '&') + 'k=' + encodeURIComponent(key), true);
    var counted = !quiet, watch = null, over = false;
    /* Unanswered reads fail once and release their caller's state. Writes may still land,
       so their watch only clears the busy mark. A late read answer is ignored. */
    function settle() { if (counted) { counted = false; busy--; mark(); } clearTimeout(watch); }
    if (counted) { busy++; mark(); }
    watch = setTimeout(function () {
      settle();
      if (method !== 'GET' || over) { return; }
      over = true;
      try { x.abort(); } catch (e) { /* already gone */ }
      var said = 'No answer from the app\'s helper. Wait a moment and try again.';
      if (!(failed && failed(said, null, 0)) && !quiet) { note(said); }
    }, LONGEST[method] || LONGEST.POST);
    x.onreadystatechange = function () {
      if (x.readyState !== 4 || over) { return; }
      over = true;
      if (h && h.off) { return settle(); }
      if (x.status === 0 && method === 'GET' && (tries || 0) < 5) {   /* the helper is still starting: ask again shortly. Never a write: it may have landed */
        settle();
        return setTimeout(function () { ask(method, path, body, done, failed, (tries || 0) + 1, quiet, h); }, 1500);
      }
      settle();
      var data = null;
      try { data = JSON.parse(x.responseText); } catch (e) { data = null; }
      if (x.status === 200) { if (done) { done(data); } return; }
      /* Refused for its key: the helper was shut while the app was off the screen, and has a new key
         since it came back (power/helpers.sh). The new key is fetched and the request sent once more;
         a refused request did nothing, so a write is safe to send again. */
      if (x.status === 403 && key && (tries || 0) < 100) {
        stale = key; keyAsks = 0;
        return ask(method, path, body, done, failed, (tries || 0) + 100, quiet, h);
      }
      var said = data && data.error ? data.error
        : (x.status === 0 ? (method === 'GET' ? 'The app\'s helper is not running yet. Wait a moment and try again.'
          : 'No answer from the app\'s helper. It may or may not have been sent: look before sending it again.') : 'Error ' + x.status);
      if (failed && failed(said, data, x.status)) { return; }
      if (!quiet) { note(said); }
    };
    x.send(body ? JSON.stringify(body) : null);
  }

  /* load('/api/today', show[, fresh, failed]): show(data, again).
     A screen that has been read before is drawn at once from the page's own
     copy (memory: no round trip, so going back is instant), and the helper is
     then asked quietly; show(data, true) follows only if what comes back
     differs, and only while that screen is still up, no overlay is over it
     (holdWhen) and no write was made meanwhile (edited). `again` tells show
     to keep the page the user is on. A first read draws the helper's last
     copy and catches up the same way. keep(path, data) stores what a write
     answered with; forget(path) drops a copy that a write made wrong. */
  var reload = null;
  var loading = '', shown = '', held = function () { return false; }, edits = 0, mem = {}, order = [], MOST = 60, asked = 0, latest = {};      /* latest: per screen, the newest ask that has answered */
  /* moved(): he went somewhere else. A first read still on its way for a screen he has left is kept but not drawn,
     so what an answer or a save acts on is always the screen he is looking at. The catch-up wait of the
     screen he left is given up: it could hold one of the page's few connections for 25 s. */
  var waiting = null;
  function stop(h) { if (h) { h.off = true; if (h.x) { try { h.x.abort(); } catch (e) { /* already over */ } } } }
  function unwait() { stop(waiting); waiting = null; }
  function moved() { asked++; unwait(); }
  function holdWhen(fn) { held = fn; }
  function edited() { edits++; }
  function forget(path) { delete mem[path]; }
  function kept(path) { return mem.hasOwnProperty(path) ? mem[path] : null; }      /* the page's own copy of a screen, if any */
  /* seed(path): a screen whose last copy is kept on the Kindle (the page's localStorage) for half a day,
     so the app's first screen is drawn the moment it opens and catches up when the helper answers.
     first(path, show): the same for a plain read that has no stamp: show(old) at once, then show(new). */
  /* Each copy carries the build that kept it (build.js, written by a helper that marks its build:
     relay/httpd.py mark_build). One kept by another build is a view of another shape and is never
     drawn; a page with no build.js (an app that marks none) keeps and uses copies as before. */
  var seeded = {}, SEED = 'kit.seed:', SEED_AGE = 7 * 24 * 3600 * 1000, SEED_MOST = 300000;
  function seedKey(path) {
    var m = (typeof location !== 'undefined' && location.pathname || '').match(/\/([^\/]+)\/static\//);
    var ns = m ? m[1] : (api ? api.replace(/^.*:/, '') : '');
    return SEED + (ns ? ns + ':' : '') + path;
  }
  function build() { return typeof RELAY_BUILD === 'undefined' ? '' : String(RELAY_BUILD); }
  function stored(path) {
    var kept = null, k = seedKey(path);
    try { kept = JSON.parse(window.localStorage.getItem(k)); } catch (e) { kept = null; }
    if (!kept && k !== SEED + path) {
      try { kept = JSON.parse(window.localStorage.getItem(SEED + path)); } catch (e2) { kept = null; }
    }
    if (kept && (kept.b || '') !== build()) {
      try { window.localStorage.removeItem(k); window.localStorage.removeItem(SEED + path); } catch (e3) { /* unavailable */ }
      return null;
    }
    return kept && kept.d && +new Date() - kept.at < SEED_AGE ? kept.d : null;
  }
  function store(path, data) {
    var text;
    try { text = JSON.stringify({ at: +new Date(), b: build(), d: data }); if (text.length < SEED_MOST) { window.localStorage.setItem(seedKey(path), text); } } catch (e) { /* full or unavailable: nothing kept */ }
  }
  function seed(path) { var d = stored(path); seeded[path] = true; if (d && !mem.hasOwnProperty(path)) { keep(path, d); } }
  function first(path, show) {
    var d = stored(path);
    if (d) { show(d); }
    ask('GET', path, null, function (n) { store(path, n); show(n); }, null, 0, !!d);
  }
  function keep(path, data) {
    if (!mem.hasOwnProperty(path)) { order.push(path); if (order.length > MOST) { delete mem[order.shift()]; } }
    mem[path] = data;
    if (seeded[path]) { store(path, data); }
  }
  /* warm(path[, then, follow]): reads a screen he is likely to open next, behind the one that is up,
     so its first visit draws at once too. With `then` it always asks and hands over the answer. With
     `follow`, an answer from the helper's shelf that it is reading again (stale) is followed once by
     the newer copy (wait=1), kept and handed over too, so that first visit draws what is new, once.
     A stale answer does not replace a copy already here: that may be the newer one (Home opened again). */
  /* One speculative request leaves WebKit's few local connections for taps and activity. */
  var warms = [], warming = false;
  function warmNext() {
    if (warming || !warms.length) { return; }
    warming = true;
    var job = warms.shift();
    warmRead(job[0], job[1], job[2], function () { warming = false; warmNext(); });
  }
  function warm(path, then, follow) {
    warms.push([path, then, follow]); warmNext();
  }
  function warmRead(path, then, follow, finished) {
    var sep = path.indexOf('?') < 0 ? '?' : '&', born = edits;
    if (mem.hasOwnProperty(path) && !then) { finished(); return; }
    ask('GET', path + sep + 'ahead=1', null, function (d) {
      var stale = d && d.stale, had = follow && stale && mem[path];
      if (had) { d = had; } else { keep(path, d); }
      if (then) { then(d); }
      if (!follow || !stale) { finished(); return; }
      ask('GET', path + sep + 'wait=1&have=' + d.stamp, null, function (n) {
        finished();
        if (n.same || edits !== born || mem[path] !== d) { return; }      /* nothing new, a write since, or a newer copy already here */
        keep(path, n); if (then) { then(n); }
      }, function () { finished(); return true; }, 0, true);
    }, function () { finished(); return true; }, 5, true);
  }
  function screen() { shown = loading; }   /* a paint calls this: the screen now up came from the load being drawn, if any */
  function draw(path, show, d, again, cached) { reload = function () { load(path, show, true, null, true); }; loading = path; show(d, again, !!cached); loading = ''; }
  /* synced(ok): told when the screen's read has its answer from the Mac (ok), and when it failed (not ok: a fresh read
     still owed is asked again, and synced(true) follows once it lands). Not told for a screen no longer asked for.
     With it, a failed fresh read says so through it (sync('failed') in the page), not with a notice; so does a failed
     first read of a screen with no copy here, which is asked again too (failed draws what stands meanwhile). */
  /* request: read a visit-specific URL while painting the ordinary cache first.
     The third show argument identifies that provisional cached paint. Such a read is owed one show of a real answer
     (not `provisional`, the helper's own kept copy) even when it is the same copy: it carries what the cached paint
     could not, the visit's catch-up. Once that is drawn, the same copy again draws nothing, as for any load. */
  function load(path, show, fresh, failed, resume, request, synced) {
    request = request || path;
    var sep = request.indexOf('?') < 0 ? '?' : '&', born = edits, had = fresh ? null : mem[path], mine = ++asked, owed = request !== path;
    function settled(ok) { if (synced && mine === asked) { synced(ok); } }
    function first(d) {      /* drawn only if this is still the screen asked for last, and once nothing is open over the old one */
      if (mine !== asked) { return; }
      if (held()) { return setTimeout(function () { first(mem[path] || d); }, 300); }
      owed = owed && !!d.provisional;
      draw(path, show, d, resume === true);
    }
    function newer(n) {
      var on = mem[path];
      if (mine < (latest[path] || 0) || edits !== born) { return; }      /* a later ask of this screen, or a write, has answered since */
      latest[path] = mine;
      if (on && on.stamp === n.stamp && !owed) { return; }      /* the same copy: nothing to draw, and nothing to store again */
      owed = owed && !!n.provisional;
      keep(path, n);
      later(n);
    }
    /* drawn once nothing is open over the screen (the passcode pad, the menu, a note): an answer that lands under one
       is drawn when it goes, as first() does, while that screen is still up and nothing newer or a write came since */
    function later(n) {
      if (shown !== path || edits !== born || mem[path] !== n || latest[path] !== mine) { return; }
      if (held()) { return setTimeout(function () { later(n); }, 300); }
      draw(path, show, n, true);
    }
    function catchUp(d) {
      if (!d.stale || mine !== asked) { return; }      /* only for the screen asked for last */
      unwait();
      waiting = { off: false, x: null };
      var handle = waiting;
      function standing() { return !handle.off && mine === asked && edits === born; }
      function resolve(ok) {
        if (!d.provisional || !standing() || !owed) { settled(ok); return true; }
        /* One fresh opening bypasses the helper's provisional shelf response. Same/expired waits
           cannot leave the visit owing its real copy forever. Nothing paints until it answers. */
        reread(0);
        return true;
      }
      /* A fresh read that fails (an error, no answer) is asked again while the screen stands, 1.5 s then backing off
         to 30 s, with the usual notice once: the visit still owes its real copy. Leaving it (moved, another load) ends this. */
      function reread(tries) {
        ask('GET', request + sep + 'fresh=1', null, function (n) { newer(n); settled(true); }, function (said) {
          if (!standing()) { return true; }
          if (!tries) { if (synced) { settled(false); } else { note(said); } }
          setTimeout(function () { if (standing()) { reread(tries + 1); } }, Math.min(30000, 1500 * Math.pow(2, tries)));
          return true;
        }, 0, true, handle);
      }
      ask('GET', request + sep + 'wait=1&have=' + d.stamp, null, function (n) {
        if (n.same) { resolve(true); } else { newer(n); settled(true); }
      }, function () { return resolve(false); }, 0, true, handle);
    }
    unwait();
    if (had) { draw(path, show, had, false, true); }
    /* With synced and no copy here, a failed read is said through synced alone (failed(…) draws what the screen shows
       meanwhile) and asked again while the screen stands, 1.5 s then backing off to 30 s, as a fresh read is. */
    function read(tries) {
      ask('GET', request + (fresh ? sep + 'fresh=1' : ''), null, function (d) {
        if (had) { newer(d); } else if (mine >= (latest[path] || 0)) { latest[path] = mine; keep(path, d); first(d); }
        if (!d.stale && !d.provisional) { settled(true); }      /* read from the Mac for this answer, or new enough */
        catchUp(d);
      }, function (said, data, status) {
        settled(false);
        if (had) { return true; }
        if (!synced) { return failed ? failed(said, data, status) : false; }
        if (!tries && failed && mine === asked) { failed(said, data, status); }
        setTimeout(function () { if (mine === asked && edits === born) { read(tries + 1); } }, Math.min(30000, 1500 * Math.pow(2, tries)));
        return true;
      }, 0, !!had || tries > 0);      /* asked again quietly: the chip keeps saying it can't reach the Mac meanwhile */
    }
    read(0);
  }

  /* Paging without scrolling (a scroll is a smear on e-ink): measures the
     children of `box`, groups them into pages that fit, shows one page. A
     child with class "eyebrow" (a section label) is never left last.
     layout(true) stays on the current page, layout('last') opens the last. */
  /* pager(box, label, bar[, o]): o.split lets a block too tall to sit whole without leaving a page
     a third empty (a long paragraph, a code block, a long message) run on across pages: it is cut at
     line boundaries into pieces (slice()), each a twelfth of a page at most (two lines of a paragraph), and the pieces
     are paged like any child; a block over an eighth of a page is cut, so a page ends at most a few lines short.
     A row (a control itself), a message's start, a block with a picture or one drawn as a picture (class whole: home's
     Rolodex and paper, whose absolute parts a cut piece would clip) is never cut. The numbers the pager is given and
     gives (from, first(), seek()) count the box's children as drawn, before any cut. */
  function pager(box, label, bar, o) {
    var pages = [], at = 0, wholes = [], made = [], whole = [];      /* whole[n]: the drawn child the box's nth child is (a piece of) */
    var split = !!(o && o.split), ticket = 0, pending = false, wanted = 0, showing = [], columns = 1, positions = [];
    function cancel() { ticket++; pending = false; }
    function px(v) { return parseFloat(v) || 0; }
    function style(el) { return window.getComputedStyle ? window.getComputedStyle(el, null) : null; }
    function cuttable(kid) {
      return !kid.getAttribute('data-tap') && !kid.getAttribute('data-m') && !/(^| )(eyebrow|whole|row)( |$)/.test(kid.className) &&
        !kid.getElementsByTagName('img').length && !kid.querySelector('[data-tap]:not(.copy), .row, .whole');
      /* a row, or a block with a control in it, stays whole: each control is drawn once. A code block's COPY is in
         the piece it shows in; the others clip it */
    }
    /* the element whose lines are cut: the block's text, inside any one-child wrappers */
    function text(kid) {
      var el = kid;
      while (el.children.length === 1 && !/\S/.test(Array.prototype.map.call(el.childNodes, function (n) { return n.nodeType === 3 ? n.nodeValue : ''; }).join(''))) { el = el.children[0]; }
      return el;
    }
    /* lead(el): the height of the blocks over el's text (Reader's "who · when" line over a comment), whose line
       height is not the text's, so the cuts count lines from where the text starts and never land mid-line */
    function lead(el) {
      var h = 0, ch = el.firstChild, cs;
      for (; ch && (ch.nodeType !== 3 || !/\S/.test(ch.nodeValue)); ch = ch.nextSibling) {
        if (ch.nodeType !== 1) { continue; }
        cs = style(ch);
        if (!cs || cs.display !== 'block') { break; }
        h += ch.offsetHeight + px(cs.marginTop) + px(cs.marginBottom);
      }
      return ch ? h : 0;                       /* no text after them: the block is all blocks, cut as before */
    }
    /* kid cut into pieces of `most` px at most, each ending on a line */
    function slice(kid, most) {
      var cs = style(kid), el = text(kid), es = style(el), lh = px(es && es.lineHeight) || px(es && es.fontSize) * 1.2;
      var padT = px(cs.paddingTop) + px(cs.borderTopWidth), padB = px(cs.paddingBottom) + px(cs.borderBottomWidth);
      var inner = kid.offsetHeight - padT - padB, start = el.getBoundingClientRect().top - kid.getBoundingClientRect().top - padT + px(es.paddingTop) + px(es.borderTopWidth);
      start += lead(el);
      /* a border-box piece (the column pager sets it) counts the padding and border it keeps in its height */
      var bb = (cs.boxSizing || cs.webkitBoxSizing) === 'border-box';
      var lines = Math.max(2, Math.floor(most / lh)), cuts = [0], c = start + lines * lh, out = [], i, piece, wrap, n;
      if (!lh || inner <= 0) { return [kid]; }
      while (c < inner - lh * 1.5) { cuts.push(Math.round(c)); c += lines * lh; }
      if (cuts.length < 2) { return [kid]; }
      cuts.push(inner);
      for (i = 0; i < cuts.length - 1; i++) {
        piece = kid.cloneNode(false);
        if (i > 0) { piece.className = piece.className.replace(/(^| )top( |$)/, ' '); piece.style.paddingTop = '0'; piece.style.borderTopWidth = '0'; piece.style.marginTop = '0'; }
        if (i < cuts.length - 2) { piece.className = piece.className.replace(/(^| )end( |$)/, ' ').replace(/(^| )keepnext( |$)/, ' '); piece.style.paddingBottom = '0'; piece.style.borderBottomWidth = '0'; piece.style.marginBottom = '0'; }
        piece.style.height = (cuts[i + 1] - cuts[i] + (bb ? (i === 0 ? padT : 0) + (i === cuts.length - 2 ? padB : 0) : 0)) + 'px';
        piece.style.overflow = 'hidden';
        wrap = document.createElement('div'); wrap.style.position = 'relative';      /* over the block's padding box: what is placed in it (COPY, a list mark) stays where it was */
        wrap.style.marginTop = (-cuts[i] - px(cs.paddingTop)) + 'px'; wrap.style.paddingTop = cs.paddingTop;
        wrap.style.marginLeft = '-' + cs.paddingLeft; wrap.style.paddingLeft = cs.paddingLeft; wrap.style.marginRight = '-' + cs.paddingRight; wrap.style.paddingRight = cs.paddingRight;
        for (n = 0; n < kid.childNodes.length; n++) { wrap.appendChild(kid.childNodes[n].cloneNode(true)); }
        piece.appendChild(wrap); out.push(piece);
      }
      return out;
    }
    /* fit(kid, column): the width that keeps a block inside its column. A block's own side margins (Reader
       indents a reply by its margin) stay inside, since a set width would otherwise push it past the edge. */
    function fit(kid, column) {
      var s = window.getComputedStyle(kid);
      return Math.max(0, column - (parseFloat(s.marginLeft) || 0) - (parseFloat(s.marginRight) || 0));
    }
    /* the box as drawn (a new paint) or as last cut (a layout again: put back whole first), then cut again */
    function cut() {
      var kids = box.children, i, j, room = height(), parts;
      if (made.length !== wholes.length && kids.length === made.length && kids[0] === made[0]) {      /* still the pieces of the last cut */
        while (box.firstChild) { box.removeChild(box.firstChild); }
        for (i = 0; i < wholes.length; i++) { box.appendChild(wholes[i]); }
      }
      wholes = []; whole = []; made = [];
      for (i = 0; i < kids.length; i++) { wholes.push(kids[i]); kids[i].style.display = ''; }
      if (o && o.columns) {                    /* all reads, then all writes: one style pass, not one per block */
        for (i = 0, parts = []; i < kids.length; i++) { parts.push(fit(kids[i], box.clientWidth / columns)); }
        for (i = 0; i < kids.length; i++) { kids[i].style.position = ''; kids[i].style.width = parts[i] + 'px'; kids[i].style.boxSizing = 'border-box'; }
      }
      for (i = 0; i < wholes.length; i++) {
        parts = split && wholes[i].offsetHeight > room / 8 && cuttable(wholes[i]) ? slice(wholes[i], room / 12) : [wholes[i]];
        for (j = 0; j < parts.length; j++) { made.push(parts[j]); whole.push(i); }
      }
      if (made.length !== wholes.length) {
        while (box.firstChild) { box.removeChild(box.firstChild); }
        for (i = 0; i < made.length; i++) { box.appendChild(made[i]); }
      }
    }
    function piece(n) { for (var i = 0; i < whole.length; i++) { if (whole[i] >= n) { return i; } } return whole.length; }
    /* the page's first and last child are marked (pgTop, pgEnd), so a block a turn cuts can show its cut edge (bubble.css) */
    function edges(kid, top, end) { kid.className = kid.className.replace(/(^| )pg(Top|End)(?= |$)/g, '') + (top ? ' pgTop' : '') + (end ? ' pgEnd' : ''); }
    function spreads(h) {
      if (!(o && o.columns)) { return; }
      var out = [], i, j, y, n, spread;
      positions = [];
      for (i = 0; i < pages.length; i++) {
        if (i % columns === 0) { spread = []; out.push(spread); }
        y = 0;
        for (j = 0; j < pages[i].length; j++) {
          n = pages[i][j]; positions[n] = { x:(i % columns) * box.clientWidth / columns, y:y };
          spread.push(n); y += h[n];
        }
      }
      pages = out; at = Math.min(at, Math.max(0, pages.length - 1));
    }
    function position(kid, n) {
      var pos = positions[n];
      if (pos) { kid.style.position = 'absolute'; kid.style.left = pos.x + 'px'; kid.style.top = pos.y + 'px'; }
    }
    function show() {
      var kids = box.children, i, n = pages[at] ? pages[at].length : 0, same = showing.length === n;
      for (i = 0; same && i < n; i++) { same = showing[i] === kids[pages[at][i]]; }
      if (!same) {
        if (pending) {
          for (i = 0; i < showing.length; i++) { showing[i].style.display = 'none'; edges(showing[i], false, false); }
        } else {
          for (i = 0; i < kids.length; i++) { kids[i].style.display = 'none'; if (/ pg(Top|End)/.test(' ' + kids[i].className)) { edges(kids[i], false, false); } }
        }
        showing = [];
        for (i = 0; i < n; i++) { showing.push(kids[pages[at][i]]); }
        for (i = 0; i < n; i++) { kids[pages[at][i]].style.display = ''; position(kids[pages[at][i]], pages[at][i]); }
        if (n) { edges(kids[pages[at][0]], true, n === 1); if (n > 1) { edges(kids[pages[at][n - 1]], false, true); } }
      }
      if (label) { label.textContent = pending ? (at + 1) + ' / …' : pages.length > 1 ? (at + 1) + ' / ' + pages.length : ''; }
      if (bar) { bar.className = pages.length > 1 ? bar.className.replace(/ ?quiet/, '') : bar.className.replace(/ ?quiet/, '') + ' quiet'; }
    }
    /* a name or its empty speaker spacer over what follows, or anything else marked
       keepnext (what a message leads with: the app's REPLY TO, his pictures over his words), never ends a page */
    function isLabel(kid) { return /(^| )(eyebrow|keepnext|said)( |$)/.test(kid.className); }
    function fromStart(kids, h, room) {
      var out = [], page = [], used = 0, i, c;
      for (i = 0; i < kids.length; i++) {
        if (page.length && used + h[i] > room) {
          var carry = [];
          while (page.length > 1 && isLabel(kids[page[page.length - 1]])) { carry.unshift(page.pop()); }
          out.push(page); page = carry; used = 0;
          for (c = 0; c < carry.length; c++) { used += h[carry[c]]; }
        }
        page.push(i); used += h[i];
      }
      if (page.length) { out.push(page); }
      return out;
    }
    /* For a conversation: filled from the end, so the last page is a full one. */
    function fromEnd(kids, h, room) {
      var out = [], page = [], used = 0, i, top;
      for (i = kids.length - 1; i >= 0; i--) {
        if (page.length && used + h[i] > room) {
          if (isLabel(kids[i]) && page.length > 1) {      /* the label goes over what follows it, and so does a label after it */
            top = [page.shift()]; used = h[top[0]];
            while (page.length > 1 && isLabel(kids[top[top.length - 1]])) { top.push(page.shift()); used += h[top[top.length - 1]]; }
            out.unshift(page); page = top;
          }
          else { out.unshift(page); page = []; used = 0; }
        }
        page.unshift(i); used += h[i];
      }
      if (page.length) { out.unshift(page); }
      return out;
    }
    /* A child's height with its margins: offsetHeight leaves them out, and a
       page measured without them runs under the bar. */
    /* the page's room: the box less a strip at its foot, so the last line's descenders (drawn below its line box
       in a tight line-height; WebKit 534 with Departure Mono) are not clipped by the box's edge */
    function height() { return Math.max(0, box.clientHeight - 14); }
    function tall(kid) {
      var cs = window.getComputedStyle ? window.getComputedStyle(kid, null) : null;
      return kid.offsetHeight + (cs ? (parseFloat(cs.marginTop) || 0) + (parseFloat(cs.marginBottom) || 0) : 0);
    }
    /* layout(keep[, from, stable]): with `from` (a child), a page starts on that child and
       opens there: each side is filled from its start.
       Drawn again with keep (true: the page he is on, 'last'), the pages are cut the
       same way, so the page he is on is the one he was reading. With `stable` (the same
       screen drawn again while he reads it), see steady(). */
    function layout(keep, from, stable) {
      cancel(); showing = [];
      var kids = box.children, h = [], i, list = [], was = starts, end = endKey, done;
      columns = o && o.columns ? o.columns() : 1;
      cut();
      indexKeys();
      if (typeof from === 'number') { from = piece(from); }
      for (i = 0; i < kids.length; i++) { h.push(tall(kids[i])); list.push(kids[i]); }
      done = stable && was.length && steady(list, h, was, end, keep);
      if (!done && typeof from === 'number' && from > 0 && from < list.length) {
        pages = split2(list, h, from);
        at = keep === 'last' ? pages.length - 1 : (keep ? Math.min(at, pages.length - 1) : pageOf(from));
      } else if (!done) {
        pages = (keep === 'last' ? fromEnd : fromStart)(kids, h, height());
        at = keep === 'last' ? Math.max(0, pages.length - 1) : (keep ? Math.min(at, Math.max(0, pages.length - 1)) : 0);
      }
      spreads(h);
      mark();
      show();
    }
    /* Earlier only: parse and measure a bounded batch, publish complete pages, then yield.
       The last candidate page is withheld until its break is known. Never measure hidden
       old pages again. A new paint/resize cancels the outstanding continuation. */
    function progressive(chunks, changed) {
      cancel();
      while (box.firstChild) { box.removeChild(box.firstChild); }
      var mine = ticket, cursor = 0, h = [], list = [], room = height();
      pages = []; at = 0; wanted = 0; wholes = []; made = []; whole = []; showing = [];
      pending = true;
      function step() {
        if (mine !== ticket) { return; }
        var holder = document.createElement('div'), batch = [], parts = [], origins = [], i, j, k, out;
        holder.innerHTML = chunks[cursor++];
        while (holder.firstChild) { batch.push(holder.firstChild); box.appendChild(holder.firstChild); }
        /* All originals enter before the first geometry read. Detached piece creation
           does not invalidate the document; install every piece before measuring them. */
        for (i = 0; i < batch.length; i++) {
          k = wholes.length; wholes.push(batch[i]);
          out = split && batch[i].offsetHeight > room / 8 && cuttable(batch[i]) ? slice(batch[i], room / 12) : [batch[i]];
          for (j = 0; j < out.length; j++) { parts.push(out[j]); origins.push(k); }
        }
        for (i = 0; i < batch.length; i++) { box.removeChild(batch[i]); }
        for (i = 0; i < parts.length; i++) { box.appendChild(parts[i]); }
        for (i = 0; i < parts.length; i++) { h.push(tall(parts[i])); list.push(parts[i]); made.push(parts[i]); whole.push(origins[i]); }
        for (i = 0; i < parts.length; i++) { parts[i].style.display = 'none'; }
        pages = fromStart(list, h, room);
        pending = cursor < chunks.length;
        if (pending) { pages.pop(); }
        if (pages.length) {
          if (!pending || wanted < pages.length) { at = Math.min(wanted, pages.length - 1); }
          indexKeys(); mark(); show();
          if (changed) { changed(); }
        }
        if (pending) {
          /* Fill the first page before returning; subsequent work always yields to taps. */
          if (!pages.length) { step(); } else { setTimeout(step, 20); }
        }
      }
      if (chunks.length) { step(); } else { pending = false; show(); }
    }
    /* Fill both sides forward: NEW starts a page without leaving the head row alone. */
    function split2(list, h, from) {
      var out = fromStart(list.slice(0, from), h.slice(0, from), height()), tail = fromStart(list.slice(from), h.slice(from), height()), i, j;
      for (i = 0; i < tail.length; i++) { for (j = 0; j < tail[i].length; j++) { tail[i][j] += from; } out.push(tail[i]); }
      return out;
    }
    function pageOf(n) { for (var p = 0; p < pages.length; p++) { if (pages[p][pages[p].length - 1] >= n) { return p; } } return Math.max(0, pages.length - 1); }

    /* Pages that stay put while he reads (the 2026-11-17 audit's M6). Each page's start is remembered by its text: the
       nearest child before it with an id of its own (a message's data-m, a live note's data-at, a row's data-id or
       data-key), how many children on from that one it is, and which piece of it. Drawn again (a message landed, the
       window of the last 20 slid on, his own SENDING), each start found again starts a page again, so a page he has
       read is cut where it was; what is new before the first one found is filled from the end, and what is new after
       the last from it on: new messages only add pages at the end. He stays on the page that starts where his did;
       on the last page, he goes on to the page with the first thing that is new (the same page, when it fits). */
    var starts = [], endKey = '';
    function keyed(el) { return el.getAttribute('data-m') || el.getAttribute('data-at') || el.getAttribute('data-id') || el.getAttribute('data-key') || ''; }
    var keys = [];
    /* Build identities once: repeated backward scans and piece() made layout quadratic. */
    function indexKeys() {
      var i, w, k = -1, id = '', first = 0, prior = -1, found;
      keys = [];
      for (i = 0; i < whole.length; i++) {
        w = whole[i];
        if (w !== prior) {
          first = i; prior = w; found = keyed(wholes[w]);
          if (found) { id = found; k = w; }
        }
        keys.push((id || '^') + '|' + (w - k) + '|' + (i - first));
      }
    }
    function keyOf(n) { return keys[n]; }
    function mark() {
      var p;
      starts = []; endKey = '';
      for (p = 0; p < pages.length; p++) { starts.push(keyOf(pages[p][0])); }
      if (pages.length) { endKey = keyOf(pages[pages.length - 1][pages[pages.length - 1].length - 1]); }
    }
    function steady(list, h, was, end, keep) {
      var where = {}, i, found = [], last = -1, n, out, seg, j, room = height(), mine = -1, ends;
      for (i = 0; i < list.length; i++) { n = keyOf(i); if (!where.hasOwnProperty(n)) { where[n] = i; } }
      for (i = 0; i < was.length; i++) {
        n = where.hasOwnProperty(was[i]) ? where[was[i]] : -1;
        while (n > 0 && isLabel(list[n - 1])) { n--; }      /* a preserved cut cannot strand NEW or its speaker */
        if (n > last) { found.push({ at: n, page: i }); last = n; }
      }
      if (!found.length) { return false; }
      out = found[0].at > 0 ? fromEnd(list.slice(0, found[0].at), h.slice(0, found[0].at), room) : [];
      for (i = 0; i < found.length; i++) {
        if (found[i].page <= at) { mine = out.length; }      /* the page that starts where his did, or the nearest before it */
        ends = i + 1 < found.length ? found[i + 1].at : list.length;
        seg = fromStart(list.slice(found[i].at, ends), h.slice(found[i].at, ends), room);
        for (j = 0; j < seg.length; j++) { out.push(seg[j].map(function (x) { return x + found[i].at; })); }
      }
      pages = out;
      if (keep === 'last') {
        n = where.hasOwnProperty(end) ? where[end] + 1 : list.length - 1;
        while (n < list.length - 1 && !/\S/.test(list[n].textContent)) { n++; }      /* a message's first words, not the space over them */
        at = pageOf(Math.min(n, list.length - 1));
      } else {
        at = Math.max(0, mine);
      }
      return true;
    }
    return {
      layout: layout, progressive: progressive, cancel: cancel,
      next: function () { wanted = at + 1; if (at < pages.length - 1) { at++; show(); } },
      prev: function () { wanted = Math.max(0, at - 1); if (at > 0) { at--; show(); } },
      at: function () { return at; },
      firsts: function () {
        var list = pages[at] || [], out = [], i;
        for (i = 0; i < list.length; i++) { if (!i || (positions[list[i]] && positions[list[i]].y === 0)) { out.push(whole[list[i]] || 0); } }
        return out;
      },
      first: function () { return pages[at] ? whole[pages[at][0]] || 0 : 0; },      /* the child the page starts on */
      seek: function (child) {                                          /* the page that child is on */
        child = piece(child);
        for (var p = 0; p < pages.length; p++) { if (pages[p][pages[p].length - 1] >= child) { at = p; break; } }
        show();
      },
      go: function (n) { wanted = Math.max(0, n); at = Math.max(0, Math.min(n, pages.length - 1)); show(); }
    };
  }

  function on(name, fn) { handlers[name] = fn; }
  /* press(el): what a tap on el does (a key does the same); fire(name): a handler that needs no element. */
  function press(t) {
    while (t && t !== document.body && !(t.getAttribute && t.getAttribute('data-tap'))) { t = t.parentNode; }
    if (!t || t === document.body) { return; }
    if (noteBlocks(t.getAttribute('data-tap'))) { return; }
    var fn = handlers[t.getAttribute('data-tap')], i, a;
    pressed = t.getAttribute('data-tap');
    for (i = 0; t.attributes && i < t.attributes.length; i++) { a = t.attributes[i]; if (/^data-/.test(a.name) && a.name !== 'data-tap') { pressed += ' ' + a.name + '=' + a.value; } }
    if (fn) { fn(t); }
  }
  function noteBlocks(name) { var n = $('note'); return /^page(Prev|Next|End)$/.test(name || '') && n && typeof n.className === 'string' && n.className.indexOf('hidden') < 0; }      /* a notice up: the page under it does not turn; a sheet over the page (the writing box) still answers */
  function fire(name) { if (noteBlocks(name)) { return; } pressed = 'fire:' + name; if (handlers[name]) { handlers[name](document.body); } }
  /* what was pressed last, as its name and data (a row's id): Shell.go tells a second tap on the same thing from a tap on another */
  var pressed = '';
  /* One transition even when appmgr and window both report it. Focus is the
     old-WebKit fallback; visibility events are optional, never assumed. */
  var visible = true, shows = [], hides = [], lifeStarted = false, lifeApp = '', lifeSerial = 0;
  function onShow(fn) { shows.push(fn); }
  function onHide(fn) { hides.push(fn); }
  function visibility(up, force) {
    if (visible === up && !force) { return; }
    visible = up;
    if (up) { seekNow(); }
    var mine = ++lifeSerial, list = up ? shows : hides, i;
    function ready() {
      if (mine !== lifeSerial || visible !== up) { return; }
      for (i = 0; i < list.length; i++) { list[i](); }
    }
    if (!up) { unwait(); ready(); return; }
    /* Resume recovers a missing or shut helper. An open helper keeps its key;
       requests recover a changed key through the usual 403 path.
       When hosted in ShellHost, ShellHost already ran /shell-open before showing us. */
    if (lifeApp && window.kindle && !hosted) {
      var x = new XMLHttpRequest();
      x.open('GET', 'http://127.0.0.1:8382/resume?app=' + lifeApp, true);
      x.onreadystatechange = function () {
        if (x.readyState !== 4 || mine !== lifeSerial || !visible) { return; }
        ready();
      };
      x.send(null);
    } else { ready(); }
  }
  function lifecycle(port) {
    if (lifeStarted) { return; }
    lifeStarted = true;
    lifeApp = KIT_APP_PORTS[port] || '';
    if (!hosted) {
      try {
        window.kindle.appmgr.ongo = function () { visibility(true, true); };
      } catch (e) { /* desktop */ }
      if (window.addEventListener) {
        window.addEventListener('focus', function () { visibility(true); }, false);
        window.addEventListener('blur', function () { visibility(false); }, false);
      }
      if (document.addEventListener) {
        document.addEventListener('visibilitychange', function () { if (typeof document.hidden === 'boolean') { visibility(!document.hidden); } }, false);
        document.addEventListener('webkitvisibilitychange', function () { if (typeof document.webkitHidden === 'boolean') { visibility(!document.webkitHidden); } }, false);
      }
    }
  }
  function start(port) {
    lifecycle(port);
    api = 'http://127.0.0.1:' + port;
    /* a closed note shows what was under it: an app with a tap shield (an app shield) takes no tap for a moment,
       so the closing tap's double never lands on a control there */
    on('kitNoteClose', function () { note(''); if (window.Shield) { Shield.painted(); } });
    document.body.onclick = function (e) { press(e.target); };
  }
  /* Closing an app goes to the launcher (apps/home). Not appmgr.back(): that asks for Amazon's home screen,
     which is not running in lean mode, and then does nothing at all. */
  function quit() {
    try {
      if (hosted && window.parent && window.parent.ShellHost) {
        visibility(false);
        window.parent.ShellHost.close();
        return;
      }
      window.kindle.appmgr.start('app://net.klinux.home');
      visibility(false);
    } catch (e) { note('Close works on the Kindle only.'); }
  }

  return { refresh: function () { if (shown && reload) { reload(); return true; } return false; }, onShow: onShow, onHide: onHide, _shellShow: function () { if (api && api !== 'http://127.0.0.1:0') { rekey(typeof RELAY_KEY === 'undefined' ? '' : RELAY_KEY, function () {}); } visibility(true, true); }, _shellHide: function () { visibility(false); }, visible: function () { return visible; }, $: $, esc: esc, call: call, raw: raw, keyedUrl: keyedUrl, hasKey: keyed, refreshKey: function () { rekey(typeof RELAY_KEY === 'undefined' ? '' : RELAY_KEY, function () {}); }, rekey: rekey, pressed: function () { return pressed; }, load: load, keep: keep, kept: kept, forget: forget, sync: sync, warm: warm, seed: seed, first: first, holdWhen: holdWhen, moved: moved, edited: edited, screen: screen, pager: pager, on: on, press: press, fire: fire, start: start, note: note, quit: quit };
})();
