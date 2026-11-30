/* The frame every Reader screen is drawn in: shared bar, the paged box, and
   immersive reading. Which screen is up, and the page he is on, are here; gestures are touch.js. */
var Shell = (function () {
  var $ = Kit.$, pager = Kit.pager($('box'), $('pageLabel'), $('pages'), { split:true, columns:function () { return reads ? KitPages.columns($('box')) : 1; } });
  var PORT = 8380, turned = null, asking = null, reads = false, full = false, bar = 'tabs', tab = '';

  /* Which screen he is on: every navigation takes a new number (go), and an answer that
     arrives for an older one (here) is not drawn. Kit.load keeps its own count (Kit.moved);
     the screens read with Kit.call (Saved, a saved page, Fetch) use these. */
  var nav = 0;
  function go() { nav++; Kit.moved(); return nav; }
  function mark() { return nav; }
  function here(t) { return t === nav; }

  try { full = window.localStorage.getItem('reader.full') === '1'; } catch (e) { full = false; }

  /* What the page was drawn at: a position kept with it is exact only if this is the same when it is opened again. */
  function sig() {
    var b = $('box');
    return b.clientWidth + 'x' + b.clientHeight + ' language-1 ' + Look.face() + ' ' + Look.size();
  }
  function where() { return { page: pager.at(), block: pager.first(), sig: sig() }; }
  /* the page he was on: by its number if it was drawn just as it is now, else by the block it began in (a page that
     began inside a long block is found a page early, never late) */
  function reopen(at) {
    if (!at) { return; }
    if (at.sig && at.sig === sig() && typeof at.page === 'number') { pager.go(at.page); }
    else if (typeof at.block === 'number') { pager.seek(at.block); }
    else if (typeof at.page === 'number') { pager.go(at.page); }
  }

  /* The page number is the one thing left in immersive reading, so a one-page article still has one. */
  function label() {
    var l = $('pageLabel'), prev = $('pagePrev'), next = $('pageNext'), m;
    if (reads && l.textContent === '') { l.textContent = '1 / 1'; }
    if (prev && next) {
      m = (l.textContent || '').match(/(\d+)\s*\/\s*(\d+)/);
      var at = m ? parseInt(m[1], 10) : 1, tot = m ? parseInt(m[2], 10) : 1;
      prev.className = 'pg-btn' + (at <= 1 || tot <= 1 ? ' off' : '');
      next.className = 'pg-btn' + (at >= tot || tot <= 1 ? ' off' : '');
    }
  }
  function classes() { return (bar === 'readBar' ? 'read ' : '') + (reads ? 'reads ' : '') + (reads && full ? 'full k-immersive' : '') + (KitMenu.isOpen() ? ' k-menu-open' : ''); }
  function report() { if (turned) { turned(pager.at(), pager.first()); } }
  function turn(by) {
    if (by > 0) { pager.next(); } else { pager.prev(); }
    label();
    report();
  }

  /* The pages cut again (a new size, face or box), table headers found, and the page he was on kept. */
  var laid = '';      /* the box size the pages were last cut for */
  function relayout(keep) {
    var place = pager.first();
    laid = size();
    Tables.clear($('box'));
    pager.layout(keep === undefined ? true : keep);
    Tables.settle(pager, $('box'));
    pager.seek(place);
    label();
  }

  function refit() { relayout(); report(); }
  /* A menu opening or closing: the pages are cut again only when the box really changed (the landscape drawer
     reflows it; a portrait drop-down covers it). Recutting an unchanged box would seek to the start of the
     paragraph the page begins inside, a page back. */
  function size() { return $('box').clientWidth + 'x' + $('box').clientHeight; }
  function fitBox() { if (size() !== laid) { refit(); } }

  /* Immersive keeps the reader's place: the page sizes differ, so it finds the page the same block is now on. */
  function setFull(on) {
    full = on;
    try { window.localStorage.setItem('reader.full', on ? '1' : '0'); } catch (e) { }
    document.body.className = classes();
    refit();
  }

  /* paint({title, sub, html, bar, tab, keep, go, at, reads}): keep stays on
     the page the reader is on (a refresh landing); go opens that page (coming back to a
     list); at opens where he was ({page, block, sig}, see reopen); reads makes it a reading
     screen (touch.js); bar 'readBar' is an article: its toolbar instead of a heading. */
  function paint(o) {
    Kit.screen();
    bar = o.bar || 'tabs'; tab = o.tab || '';
    $('box').innerHTML = (o.title ? '<div class="ahead whole"><h1>' + Kit.esc(o.title) + '</h1>' + (o.sub ? '<div class="site">' + Kit.esc(o.sub) + '</div>' : '') + '</div>' : '') + o.html;
    turned = null;
    reads = o.reads === true;
    document.body.className = classes();
    Chrome.bar();
    laid = size(); pager.layout(o.keep === true);
    Tables.settle(pager, $('box'));
    if (o.at) { reopen(o.at); } else if (typeof o.go === 'number') { pager.go(o.go); }
    label();
  }

  /* A write the page doesn't wait for or announce (the reading position). */
  function quiet(path, body) {
    Kit.raw('POST', PORT, path, body);
  }

  /* ask('Remove this page?', 'Remove', fn): fn runs only on the named button. */
  function ask(text, label, fn) {
    asking = fn;
    $('note').innerHTML = Kit.esc(text) + '<div class="noteBtns"><span class="noteClose" data-tap="askNo">Cancel</span>' +
      '<span class="noteClose on" data-tap="askYes">' + Kit.esc(label) + '</span></div>';
    $('note').className = '';
  }

  function start() {
    Kit.holdWhen(function () { return $('note').className === ''; });
    Kit.on('pagePrev', function () { turn(-1); });
    Kit.on('pageNext', function () { turn(1); });
    /* Legacy command names remain available to keyboard clients. */
    Kit.on('pageToggle', function () { if (reads) { setFull(!full); } });
    Kit.on('askNo', function () { asking = null; Kit.note(''); });
    Kit.on('askYes', function () { var fn = asking; asking = null; Kit.note(''); if (fn) { fn(); } });
    /* the faces load when first drawn: the pages are cut again once they are in */
    window.onload = refit;
    window.onresize = refit;
  }

  return { paint: paint, quiet: quiet, ask: ask, start: start, turn: turn, setFull: setFull, relayout: refit, fitBox: fitBox, sig: sig,
           page: function () { return pager.at(); }, first: function () { return pager.first(); }, where: where,
           reads: function () { return reads; }, full: function () { return full; },
           showing: function () { return { bar: bar, tab: tab }; },
           go: go, mark: mark, here: here, onTurn: function (fn) { turned = fn; } };
})();
