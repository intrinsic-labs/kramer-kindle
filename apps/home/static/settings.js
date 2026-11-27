/* Full-screen Settings uses the card's state and guarded transport. No icons,
   even when shared menu icons are enabled. Paint first, then read the helper. */
var Settings = (function () {
  var screen, rows, opened = false, run;
  function choice(key, words, on, to, first) {
    return '<span class="k-ch k-ui' + (on ? ' on' : '') + (first ? ' k-first' : '') +
      '" data-tap="setting" data-key="' + key + '" data-to="' + to + '">' + words + '</span>';
  }
  function row(label, value, extra) {
    return '<div class="k-row"' + (extra || '') + '><span class="k-dots">' + KitMenu.dots() +
      '</span><span class="k-label">' + label + '</span><span class="k-value k-ui">' + value + '</span></div>';
  }
  function pair(key, label, on, words) {
    return row(label, choice(key, words || 'On', on === true, 1, true) + choice(key, 'Off', on === false, 0));
  }
  function draw() {
    if (!opened) { return; }
    var s = Controls.state(), known = !!s, a, b;
    s = s || {};
    function flag(key) { return known ? !!s[key] : null; }
    a = pair('frontlight', 'Front light', known ? s.light > 0 : null, 'On &middot; ' + (known ? (s.light || s.lastLight || 12) : '…')) +
      row('Brightness', choice('brightness', '&minus;', false, -1, true) + '<span class="setting-level">' + (known ? s.light : '…') + '</span>' + choice('brightness', '+', false, 1)) +
      '<div class="k-gap"></div>' + pair('wifi', 'Wi-Fi', flag('wifi')) + pair('bt', 'Bluetooth', flag('bt')) + pair('plane', 'Airplane mode', flag('plane'));
    b = pair('dark', 'Dark mode', flag('dark')) + pair('awake', 'Stay awake', flag('awake')) + '<div class="k-gap"></div>' +
      row('Rotate', known && s.side !== undefined ? (s.side ? 'Landscape' : 'Portrait') : (Turn.wide() ? 'Landscape' : 'Portrait'), ' data-tap="settingRotate"') +
      pair('icons', 'Icons', !!KitPrefs.get('icons')) + row('Kindle settings', '<span class="k-chev">&rsaquo;</span>', ' data-tap="settingAmazon"');
    rows.innerHTML = '<div class="settings-col">' + a + '</div><div class="settings-col">' + b + '</div>';
  }
  function close() { opened = false; screen.className = 'k-language k-hidden'; }
  function show() {
    opened = true; screen.className = 'k-language';
    KitBar.set({ title: 'Settings', onBack: close, onMenu: false });
    screen.appendChild(document.querySelector('.k-bar'));
    draw(); Controls.refresh(); KitPrefs.load(draw);
  }
  function start(runner) {
    run = runner;
    document.addEventListener('keydown', function (e) { if (opened && e.keyCode === 27 && KitBar.back()) { e.preventDefault(); } }, false);
    screen = document.createElement('div'); screen.id = 'settings'; screen.className = 'k-language k-hidden';
    rows = document.createElement('div'); rows.className = 'settings-rows'; screen.appendChild(rows); document.body.appendChild(screen);
    Kit.on('setting', function (el) {
      var key = el.getAttribute('data-key'), to = Number(el.getAttribute('data-to'));
      if (key === 'icons') { KitPrefs.set('icons', to === 1); draw(); }
      else if (key === 'brightness') { Controls.light(to); }
      else { Controls.set(key, to); }
    });
    Kit.on('settingRotate', function () { Controls.ask(Turn.flip()); });
    Kit.on('settingAmazon', function () { run('Kindle settings', '/mnt/us/klinux/device/home/settings.sh'); });
  }
  return { start: start, show: show, draw: draw };
})();
