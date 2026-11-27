/* One bottom destination row. Selection follows the screen; selecting does not navigate. */
var KitTabs = (function () {
  var bar, options = {}, tabs = [], chosen = '', icons = null;
  function mark() {
    var i, el, active, img, src;
    for (i = 0; i < tabs.length; i++) {
      el = bar.children[i]; active = tabs[i].id === chosen;
      if (el.className !== 'k-tab k-ui' + (active ? ' k-tab-on' : '')) {
        el.className = 'k-tab k-ui' + (active ? ' k-tab-on' : '');
      }
      el.setAttribute('aria-selected', active ? 'true' : 'false');
      if (icons) {
        img = el.getElementsByTagName('img')[0];
        src = (active && KitIcons.src(tabs[i].icon + '-fill')) || KitIcons.src(tabs[i].icon);
        if (img && img.getAttribute('src') !== src) { img.setAttribute('src', src); }
      }
    }
  }
  function select(id) {
    for (var i = 0; i < tabs.length; i++) {
      if (tabs[i].id === id) { chosen = id; mark(); return; }
    }
  }
  function draw() {
    if (!bar) { return; }
    icons = KitPrefs.get('icons') === true;
    bar.className = 'k-tabs' + (icons ? ' k-tabs-icons' : '');
    document.body.className = document.body.className.replace(/\s*\bk-tabs-with-icons\b/g, '') + (icons ? ' k-tabs-with-icons' : '');
    while (bar.firstChild) { bar.removeChild(bar.firstChild); }
    var i, el, img, label, src;
    for (i = 0; i < tabs.length; i++) {
      el = document.createElement('div'); el.id = 'tab-' + tabs[i].id;
      el.setAttribute('role', 'tab'); el.setAttribute('data-tap', 'kitTab'); el.setAttribute('data-tab', tabs[i].id);
      el.style.left = (100 * i / tabs.length) + '%'; el.style.width = (100 / tabs.length) + '%';
      if (icons) {
        src = KitIcons.src(tabs[i].icon);
        if (src) { img = document.createElement('img'); img.src = src; img.alt = ''; el.appendChild(img); }
      }
      label = document.createElement('span'); label.textContent = tabs[i].label; el.appendChild(label); bar.appendChild(el);
    }
    mark();
    if (options.onLayout) { options.onLayout(); }
  }
  function set(o) {
    options = o || {}; tabs = options.tabs || []; chosen = options.on || '';
    if (!bar) {
      bar = document.createElement('div'); bar.id = 'tabs'; bar.setAttribute('role', 'tablist');
      document.body.appendChild(bar);
    }
    draw();
  }
  Kit.on('kitTab', function (el) {
    var id = el.getAttribute('data-tab'), i;
    for (i = 0; i < tabs.length; i++) { if (tabs[i].id === id && tabs[i].onTap) { tabs[i].onTap(); return; } }
  });
  return { set:set, select:select, refresh:function () { if (bar && icons !== (KitPrefs.get('icons') === true)) { draw(); } } };
})();
