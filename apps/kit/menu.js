/* Shared chrome. No app markup or helper API lives here. */
var KitBar = (function () {
  var bar, back, toggle, title, action, options = {};
  function mark(open) {
    var atAction = open && KitMenu.atAction();
    if (!toggle) { return; }
    back.style.visibility = !open && options.onBack ? 'visible' : 'hidden';
    toggle.style.visibility = options.onMenu === false ? 'hidden' : 'visible';
    action.style.visibility = open && !atAction ? 'hidden' : 'visible';
    toggle.setAttribute('aria-expanded', open && !atAction ? 'true' : 'false');
    toggle.innerHTML = '<span class="' + (open && !atAction ? 'k-xmark' : 'k-burger') + '"><i class="k-a"></i><i class="k-b"></i></span>';
    if (options.action && options.action.icon === 'text-size') {
      action.innerHTML = atAction ? '<span class="k-xmark"><i class="k-a"></i><i class="k-b"></i></span>' : '<span class="k-aa"><span class="k-s">A</span><span class="k-l">A</span></span>';
    }
  }
  function set(o) {
    options = o || {};
    if (!bar) {
      bar = document.createElement('div'); bar.className = 'k-bar';
      back = document.createElement('div'); back.className = 'k-back'; back.setAttribute('role', 'button'); back.setAttribute('aria-label', 'Back');
      back.innerHTML = '<span class="k-chevron"><i class="k-a"></i><i class="k-b"></i></span>';
      back.onclick = goBack;
      toggle = document.createElement('div'); toggle.className = 'k-mbtn'; toggle.setAttribute('role', 'button'); toggle.setAttribute('aria-label', 'Menu');
      title = document.createElement('div'); title.className = 'k-title';
      action = document.createElement('div'); action.className = 'k-act k-ui';
      bar.appendChild(back); bar.appendChild(toggle); bar.appendChild(title); bar.appendChild(action); document.body.appendChild(bar);
      toggle.onclick = function () { if (KitMenu.isOpen() && !KitMenu.atAction()) { KitMenu.close(); } else if (options.onMenu) { options.onMenu(); } else { KitMenu.open(); } };
      title.onclick = function () { if (options.onTitle) { options.onTitle(); } };
      action.onclick = function () { if (KitMenu.isOpen() && KitMenu.atAction()) { KitMenu.close(); return; } if (options.action && options.action.onTap) { options.action.onTap(); } };
    }
    bar.className = 'k-bar' + (options.action ? ' k-has-action' : '');
    title.textContent = options.title || '';
    action.innerHTML = options.action && options.action.icon === 'text-size' ? '<span class="k-aa"><span class="k-s">A</span><span class="k-l">A</span></span>' : '';
    if (options.action && options.action.label) { action.textContent = options.action.label; }
    if (options.action && options.action.icon && options.action.icon !== 'text-size') {
      var src = KitIcons.src(options.action.icon);
      if (src) { action.innerHTML = '<img class="k-ico" src="' + src + '" alt="">'; }
    }
    mark(KitMenu.isOpen());
  }
  function goBack() {
    if (!KitMenu.isOpen() && options.onBack) { options.onBack(); return true; }
    return false;
  }
  return { set: set, mark: mark, back: goBack };
})();

var KitMenu = (function () {
  var rows = [], options = {}, pages = [], page = 0, menu, shade, content, number, opened = false, selected = -1, gesture;
  var builtWidth = 0, builtHeight = 0;
  function esc(v) { return String(v).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/"/g, '&quot;'); }
  function height(r, land) { return r.gap ? (land ? 24 : 40) : (r.section !== undefined ? 72 : 88); }
  /* Reserve Close on page one. Keep section headings with their first row. */
  function split(list, space, land, closeRow) {
    var out = [[]], used = 0, i, r, h, tail = closeRow ? (land ? 24 : 40) + 88 : 0;
    for (i = 0; i < list.length; i++) {
      r = list[i]; h = height(r, land);
      var need = h + (r.section !== undefined && list[i + 1] ? height(list[i + 1], land) : 0);
      if (used + need > space - (out.length === 1 ? tail : 0) && out[out.length - 1].length) {
        out.push([]); used = 0;
      }
      out[out.length - 1].push(r); used += h;
    }
    for (i = 0; i < out.length; i++) {
      while (out[i].length && out[i][0].gap) { out[i].shift(); }
      while (out[i].length && out[i][out[i].length - 1].gap) { out[i].pop(); }
    }
    if (closeRow) { out[0].push({ gap:true }); out[0].push(closeRow); }
    return out;
  }
  function dots() { return new Array(221).join('.'); }
  function icon(name) {
    if (!KitPrefs.get('icons')) { return ''; }
    if (name === 'text-size') { return '<span class="k-ico-aa"><span class="k-s">A</span><span class="k-l">A</span></span>'; }
    var src = KitIcons.src(name);
    return src ? '<img class="k-ico" src="' + src + '" alt="">' : '';
  }
  function rowHTML(r, i) {
    if (r.gap) { return '<div class="k-gap"></div>'; }
    if (r.section !== undefined) { return '<div class="k-section k-ui">' + esc(r.section) + '</div>'; }
    var value = '', j, v;
    if (r.choices) {
      for (j = 0; j < r.choices.length; j++) {
        v = r.choices[j];
        value += '<span class="k-ch k-ui' + (j === 0 ? ' k-first' : '') + (v === r.value ? ' on' : '') + '" data-choice="' + j + '">' + esc(v) + '</span>';
      }
    } else if (r.chevron) { value = '›'; } else if (r.value !== undefined) { value = esc(r.value); }
    return '<div class="k-row" data-row="' + i + '">' + (value ? '<span class="k-dots">' + dots() + '</span>' : '') +
      '<span class="k-label' + (r.choices ? ' k-choices-label' : '') + '">' + icon(r.icon) + esc(r.label) + '</span>' +
      (value ? '<span class="k-value ' + (r.chevron ? 'k-chev' : 'k-ui') + '">' + value + '</span>' : '') + '</div>';
  }
  function build() {
    builtWidth = window.innerWidth; builtHeight = window.innerHeight;
    var land = window.innerWidth > window.innerHeight, space = window.innerHeight - 96 - 20 - (land ? 36 : 2);
    var closeRow = options.close === false ? null : { icon:'close-app', label:'Close ' + (options.app || ''), onTap:options.close };
    pages = split(rows, space, land, closeRow);
    if (pages.length > 1) { pages = split(rows, space - 72, land, closeRow); }
    page = Math.min(page, pages.length - 1);
  }
  function paint() {
    if (!opened) { return; }
    var html = '', i;
    selected = -1;
    for (i = 0; i < pages[page].length; i++) { html += rowHTML(pages[page][i], i); }
    content.innerHTML = html;
    // Leave a leader gap; choice rows keep their full label when the blocks fill a drawer.
    var drawn = content.querySelectorAll('.k-row'), label, value;
    for (i = 0; i < drawn.length; i++) {
      label = drawn[i].querySelector('.k-label'); value = drawn[i].querySelector('.k-value');
      if (value) { label.style.maxWidth = Math.max(0, drawn[i].clientWidth - (window.innerWidth > window.innerHeight ? 48 : 64) - value.offsetWidth - (value.querySelector('.k-ch') ? 14 : 90)) + 'px'; }
    }
    number.textContent = pages.length > 1 ? (page + 1) + ' / ' + pages.length : '';
    number.className = 'k-menu-number k-ui' + (pages.length > 1 ? '' : ' k-hidden');
    edge();
  }
  function clipped(rect, node, pageEl) {
    var p = node.parentNode, bounds;
    while (p && p !== pageEl) {
      if (p.style && p.style.overflow === 'hidden') {
        bounds = p.getBoundingClientRect();
        if (rect.top < bounds.top - 1 || rect.bottom > bounds.bottom + 1) { return true; }
      }
      p = p.parentNode;
    }
    return false;
  }
  /* Put a portrait rule between complete lines of the underlying page. */
  function edge() {
    menu.style.paddingBottom = '0px';
    if (window.innerWidth > window.innerHeight) { return; }
    var pageEl = document.querySelector('.k-page'), bottom = menu.getBoundingClientRect().bottom, pad = 0, boxes, b, r;
    /* A board has no text lines: options.snap names its rows (e.g. '#board tr'), and the rule falls between two. */
    if (options.snap) {
      boxes = document.querySelectorAll(options.snap);
      for (b = 0; b < boxes.length; b++) {
        r = boxes[b].getBoundingClientRect();
        if (r.height && r.top < bottom && r.bottom > bottom) { pad = Math.max(pad, r.bottom - bottom); }
      }
      if (bottom + pad <= window.innerHeight) { menu.style.paddingBottom = pad + 'px'; }
      return;
    }
    if (!pageEl) { return; }
    /* Range rects describe individual text lines, including a long paragraph cut
       into pager pieces. Its element's bottom would pad to the whole paragraph. */
    var walker = document.createTreeWalker(pageEl, 4, null, false), node, range = document.createRange(), rects, i, rect, parent;
    while ((node = walker.nextNode())) {
      parent = node.parentNode;
      if (!/\S/.test(node.nodeValue) || !parent.offsetHeight || window.getComputedStyle(parent, null).visibility === 'hidden') { continue; }
      range.selectNodeContents(node);
      if (!range.getClientRects) { continue; }
      rects = range.getClientRects();
      for (i = 0; i < rects.length; i++) {
        rect = rects[i];
        if (rect.right > 0 && rect.left < window.innerWidth && rect.top < bottom && rect.bottom > bottom && !clipped(rect, node, pageEl)) { pad = Math.max(pad, rect.bottom - bottom + 4); }
      }
    }
    if (range.detach) { range.detach(); }
    if (bottom + pad <= window.innerHeight) { menu.style.paddingBottom = pad + 'px'; }
  }
  function turn(by) { if (pages.length > 1) { page = (page + by + pages.length) % pages.length; paint(); } }
  function close() {
    var wasOpen = opened;
    opened = false;
    if (menu) { menu.className = 'k-menu k-hidden'; shade.className = 'k-shade k-hidden'; }
    document.body.className = document.body.className.replace(/\s*k-menu-open\b/g, '');
    KitBar.mark(false);
    if (options.onLayout) { options.onLayout(); }
    if (wasOpen && options.onClose) { options.onClose(); }
  }
  function activate(i, choice) {
    var r = pages[page] && pages[page][i];
    if (!r) { return; }
    if (r.choices && choice !== null) {
      r.value = r.choices[choice]; if (r.onChoose) { r.onChoose(r.value); } paint();
    } else if (r.onTap) { if (!r.keepOpen) { close(); } r.onTap(); }
  }
  function ensure() {
    if (menu) { return; }
    shade = document.createElement('div'); shade.className = 'k-shade k-hidden'; shade.onclick = close;
    menu = document.createElement('div'); menu.className = 'k-menu k-hidden';
    content = document.createElement('div'); content.className = 'k-rows';
    number = document.createElement('div'); number.onclick = function () { if (swiped) { swiped = false; return; } turn(1); };
    menu.appendChild(content); menu.appendChild(number); document.body.appendChild(shade); document.body.appendChild(menu);
    var swiped = false;
    content.onclick = function (e) {
      if (swiped) { swiped = false; return; }
      var t = e.target, choice = null;
      while (t && t !== content) {
        if (t.getAttribute('data-choice') !== null) { choice = parseInt(t.getAttribute('data-choice'), 10); }
        if (t.getAttribute('data-row') !== null) { activate(parseInt(t.getAttribute('data-row'), 10), choice); return; }
        t = t.parentNode;
      }
    };
    menu.addEventListener('mousedown', function (e) { swiped = false; gesture = { x:e.clientX, y:e.clientY, at:new Date().getTime() }; }, false);
    menu.addEventListener('mouseup', function (e) {
      if (!gesture) { return; }
      var dx = e.clientX - gesture.x, dy = e.clientY - gesture.y;
      if (new Date().getTime() - gesture.at < 600 && Math.abs(dx) > 80 && Math.abs(dx) > Math.abs(dy) * 2) { swiped = true; turn(dx < 0 ? 1 : -1); }
      gesture = null;
    }, false);
    window.addEventListener('resize', function () {
      /* open/set may already have built for this viewport before resize arrives.
         Repainting it again would discard a row selected by the keyboard. */
      if (opened && (builtWidth !== window.innerWidth || builtHeight !== window.innerHeight)) {
        build(); paint(); if (options.onLayout) { options.onLayout(); }
      }
    }, false);
  }
  function open() {
    ensure(); if (opened) { close(); } opened = true; page = 0; build(); menu.className = 'k-menu'; shade.className = 'k-shade';
    document.body.className += ' k-menu-open'; KitBar.mark(true); paint();
    if (options.onLayout) { options.onLayout(); }
  }
  function move(by) {
    var list = content.querySelectorAll('.k-row'), i, at = -1;
    for (i = 0; i < list.length; i++) { list[i].className = 'k-row'; if (parseInt(list[i].getAttribute('data-row'), 10) === selected) { at = i; } }
    at += by;
    if (at < 0 || at >= list.length) { turn(by); list = content.querySelectorAll('.k-row'); at = by > 0 ? 0 : list.length - 1; }
    if (list[at]) { selected = parseInt(list[at].getAttribute('data-row'), 10); list[at].className += ' k-selected'; }
  }
  /* Return whether the menu took this key; app-specific shortcuts stay with the app. */
  function keys(e, openMenu) {
    var k = e.keyCode;
    if (k === 77 || k === 93) { if (opened) { close(); } else { openMenu(); } }
    else if (opened) {
      if (k === 27) { close(); }
      else if (k === 38 || k === 40) { move(k === 40 ? 1 : -1); }
      else if (k === 13) { KitMenu.pick(); }
      else if (k === 37 || k === 39) { turn(k === 37 ? -1 : 1); }
      else { return false; }
    } else if (k === 27 && KitBar.back()) { /* screen navigation after menu dismissal */ }
    else { return false; }
    if (e.preventDefault) { e.preventDefault(); }
    return true;
  }
  return { set: function (list, o) { rows = list; options = o || {}; if (opened) { build(); paint(); } },
    keys:keys,
    atAction:function () { return options.anchor === 'action'; },
    open:open, close:close, refresh:paint, isOpen:function () { return opened; }, turn:turn, move:move,
    pick:function () { var r = pages[page][selected]; activate(selected, r && r.choices ? (r.choices.indexOf(r.value) + 1) % r.choices.length : null); },
    split:split, rowHTML:rowHTML, dots:dots };
})();
