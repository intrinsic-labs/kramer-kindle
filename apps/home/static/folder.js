/* A category's two-column card, paged after fourteen names. A tap outside
   closes it; selecting an app closes it before launch. Moon scenery may be
   covered; date, names and the front cloud step aside while it is open. */
var Folder = (function () {
  var W = 310, H = 80, GAP = 14, PITCH = 96, TOP = 116, PAD = 40;
  var open = false, title = '', list = [], page = 0, picked = null;

  function fit() {      /* how the popup is laid out for the way the page is turned */
    return { cols: 2, rows: 7 };
  }
  function pages() { var f = fit(); return Math.max(1, Math.ceil(list.length / (f.cols * f.rows))); }
  function button(tap, words, x, y, w, extra) {
    return '<div class="' + (extra || 'ctl') + '" data-tap="' + tap + '" style="left:' + x + 'px;top:' + y + 'px;width:' + w + 'px">' + words + '</div>';
  }
  function draw() {
    var f = fit(), per = f.cols * f.rows, n = pages(), first, shown, rows, width, height, html, i, k;
    Kit.$('folderscrim').className = open ? '' : 'hidden';
    Kit.$('folder').className = open ? '' : 'hidden';
    Kit.$('shelf').style.visibility = Kit.$('foot').style.visibility = open ? 'hidden' : '';      /* the apps under it step aside */
    var cloud = Kit.$('frontcloud'), top = Kit.$('top');
    if (cloud) { cloud.style.visibility = open ? 'hidden' : ''; }
    if (top) { top.className = open ? 'folder-open' : ''; }
    if (!open) { return; }
    page = Math.min(page, n - 1);
    first = page * per;
    shown = Math.min(per, list.length - first);
    rows = n > 1 ? f.rows : Math.max(1, Math.ceil(shown / f.cols));      /* paged: every page the same size */
    width = PAD * 2 + f.cols * W + (f.cols - 1) * GAP;
    height = TOP + rows * PITCH - (PITCH - H) + PAD;
    html = '<div id="foldertitle">' + Kit.esc(title) + '</div>' + button('folderShut', '<span class="x"></span>', width - PAD - 80, 24, 80, 'ctl shut');
    if (n > 1) { html += button('folderMore', 'MORE &middot; ' + (page + 1) + '/' + n, width - PAD - 190 - GAP - 210, 24, 210, 'ctl shut'); }
    for (i = 0; i < shown; i++) {
      k = first + i;
      html += '<div class="app" data-tap="folderApp" data-i="' + k + '" style="left:' + (PAD + (i % f.cols) * (W + GAP)) + 'px;top:' +
        (TOP + Math.floor(i / f.cols) * PITCH) + 'px;width:' + W + 'px"><div class="name">' + Kit.esc(list[k].name) + '</div></div>';
    }
    place(html, width, height);
  }
  function place(html, width, height) {      /* centred upright, over the launcher half in landscape */
    var el = Kit.$('folder'), st = window.getComputedStyle(el, null), bw, bh, left, top, b, w, h;
    function px(side) { return parseInt(st.getPropertyValue('border-' + side + '-width'), 10) || 0; }      /* the border is outside the width */
    bw = px('left') + px('right'); bh = px('top') + px('bottom');
    left = Turn.wide() ? 690 : Math.round((window.innerWidth - width - bw) / 2); top = Math.max(0, Math.round((window.innerHeight - height - bh) / 2));
    b = Cover.centred({ l: left, t: top, r: left + width + bw, b: top + height + bh }, [],
      { l: 0, t: 0, r: window.innerWidth, b: window.innerHeight });
    w = Math.round(b.r - b.l) - bw; h = Math.round(b.b - b.t) - bh;
    el.innerHTML = '<div id="folderin" style="left:' + Math.round((w - width) / 2) + 'px;top:' + Math.round((h - height) / 2) +
      'px;width:' + width + 'px;height:' + height + 'px">' + html + '</div>';
    el.style.cssText = 'width:' + w + 'px;height:' + h + 'px;left:' + Math.round(b.l) + 'px;top:' + Math.round(b.t) + 'px';
  }
  /* show(name, apps, pick): open the popup on a folder's apps; pick(app) is called with the one tapped, after it closes. */
  function show(name, apps, pick) { title = name; list = apps || []; picked = pick; page = 0; open = true; draw(); }
  function shut() { if (open) { open = false; draw(); } }
  function start() {
    Kit.on('folderShut', shut);
    Kit.on('folderMore', function () { page = (page + 1) % pages(); draw(); });
    Kit.on('folderApp', function (el) {
      var app = list[Number(el.getAttribute('data-i'))];
      shut();
      if (app && picked) { picked(app); }
    });
  }
  return { start: start, show: show, shut: shut, draw: draw };
})();
