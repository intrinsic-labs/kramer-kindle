/* Shared controls; ES5 and loopback only. The app remains mounted beneath it. */
var KitCard = (function () {
  var API = 'http://127.0.0.1:8382', STEP = 2, FINE = 8, WAIT = 5000, state = null, waiting = false, asked = 0, changed = null, open = false, LATE = 2500, late = null;

  var options = {}, started = false, focus = null, f9Down = false;
  var hosted = false;
  try { hosted = !!(window.parent && window.parent !== window && window.parent.ShellHost && window.parent.KitCard); } catch (e) { hosted = false; }

  function ask(path) {
    var x = new XMLHttpRequest(), over = false, watch = null;
    if (waiting) { return; }
    waiting = true;
    asked += 1;
    function end(answered) {      /* once per request: its answer, or the watch giving it up */
      if (over) { return; }
      over = true; clearTimeout(watch); waiting = false;
      if (answered) { try { state = JSON.parse(x.responseText); } catch (e) { state = null; } }
      draw(); if (options.settingsDraw) { options.settingsDraw(); }
      if (answered && changed) { changed(state); }
      if (late && state && state[late.key] !== late.to) { setTimeout(refresh, LATE); }      /* Bluetooth can take longer to switch than the helper waits: asked once more */
      late = null;
    }
    x.open('GET', API + path + (path.indexOf('?') < 0 ? '?' : '&') + 'n=' + new Date().getTime() + '.' + asked, true);
    x.onreadystatechange = function () { if (x.readyState === 4) { end(x.status === 200); } };
    watch = setTimeout(function () { try { x.abort(); } catch (e) { /* already done */ } end(false); }, WAIT);
    try { x.send(null); } catch (e) { end(false); }
  }
  function button(id, words, on, x, y, w) {
    return '<div id="' + id + '" class="kc-button' + (on ? ' lit' : '') + '" data-tap="' + id + '" style="left:' + x + 'px;top:' + y + 'px;width:' + w + 'px">' + words + '</div>';
  }
  function draw() {
    var s = state || { light: 0, max: 24, dark: 0, wifi: 1, bt: 0, plane: 0 };
    Kit.$('scrim').className = open ? '' : 'hidden';
    Kit.$('controls').className = open ? '' : 'hidden';
    backdrop();
    if (!open) { return; }
    Kit.$('controls').innerHTML = '<div id="paneltitle">Controls</div>' + button('shut', '&times;', false, 594, 24, 80) +
      '<div id="lightword">Light</div><div id="dim" class="kc-step" data-tap="dim">&minus;</div><div id="level">' + (state ? s.light : '') + '</div>' +
      '<div id="lift" class="kc-step" data-tap="lift">+</div>' +
      button('wifi', 'WI-FI', s.wifi, 40, 244, 202) + button('bt', 'BLUETOOTH', s.bt, 256, 244, 202) + button('plane', 'AIRPLANE', s.plane, 472, 244, 202) +
      button('dark', 'DARK', s.dark, 40, 344, 310) + button('awake', 'STAY AWAKE', s.awake, 364, 344, 310) +
      button('frontlight', 'FRONT LIGHT', s.light > 0, 40, 444, options.home ? 310 : 634) +
      (options.home ? button('turn', 'ROTATE', false, 364, 444, 310) + button('more', 'SETTINGS', false, 40, 544, 634) : '');
  }
  function backdrop() { if (options.backdrop) { options.backdrop(open); } }
  function show(on) {
    if (on === open) { return; }
    if (on) { focus = document.activeElement; }
    open = on; draw();
    if (on) { refresh(); }
    else if (focus && focus.focus) { focus.focus(); }
  }
  /* One level at a time up to FINE, where the eye tells them apart; above it by
     STEP, landing on even levels whatever level it was left at elsewhere. */
  function next(level, up, max) {
    var to;
    if (up) { to = level < FINE ? level + 1 : level + STEP - (level % STEP); }
    else { to = level <= FINE ? level - 1 : level - (level % STEP || STEP); }
    return Math.max(0, Math.min(max, to));
  }

  function light(by) {
    if (!state) { return ask('/state'); }
    ask('/light?to=' + next(state.light, by > 0, state.max));
  }
  var actions = {};
  function start(opts) {
    if (started) { return; }
    started = true; options = opts || {}; changed = options.changed;
    if (!Kit.$('controls')) {
      var scrim = document.createElement('div'), card = document.createElement('div');
      scrim.id = 'scrim'; scrim.className = 'hidden'; scrim.setAttribute('data-tap', 'shut');
      card.id = 'controls'; card.className = 'hidden';
      document.body.appendChild(scrim); document.body.appendChild(card);
    }
    Kit.$('controls').setAttribute('role', 'dialog');
    Kit.$('controls').setAttribute('aria-label', 'Controls');
    actions = {
      shut: function () { show(false); },
      dim: function () { light(-STEP); }, lift: function () { light(STEP); },
      dark: function () { set('dark', state && state.dark ? 0 : 1); },
      wifi: function () { set('wifi', state && state.wifi ? 0 : 1); },
      bt: function () { set('bt', state && state.bt ? 0 : 1); },
      frontlight: function () { set('frontlight', state && state.light ? 0 : 1); },
      plane: function () { set('plane', state && state.plane ? 0 : 1); },
      awake: function () { set('awake', state && state.awake ? 0 : 1); },
      more: function () { if (options.settings) { show(false); options.settings(); } },
      turn: function () { if (options.rotate) { options.rotate(); } }
    };
    if (options.home) {
      for (var name in actions) { if (actions.hasOwnProperty(name) && name !== 'turn') { Kit.on(name, actions[name]); } }
    }
    draw();
    if (options.home) { refresh(); }
  }
  function toggle() {
    show(!open);
  }
  function stop(e) { e.preventDefault(); e.stopPropagation(); }
  function key(e) {
    /* keypress carries characters in old WebKit: lowercase x is also 120. */
    if (e.type === 'keypress') { if (open) { stop(e); } return; }
    var n = e.keyCode || e.which;
    if (n !== 120 && !open) { return; }      /* F9 belongs only to the kit. */
    stop(e);
    if (e.type === 'keyup' && n === 120) { f9Down = false; }
    if (e.type !== 'keydown') { return; }
    if (n === 120) {
      if (f9Down) { return; }
      f9Down = true;
      if (hosted) {
        try { window.parent.KitCard.toggle(); } catch (err) { /* ignore */ }
        return;
      }
      toggle();
    }
    else if (n === 27) { show(false); }
  }
  function mouse(e) {
    if (!open) { return; }
    var t = e.target, name;
    stop(e);      /* never pass a card gesture to page turns, holds or editor handlers */
    if (e.type !== 'click') { return; }
    while (t && t !== document.body) {
      name = t.getAttribute && t.getAttribute('data-tap');
      if (name && actions[name]) { actions[name](); return; }
      if (t.id === 'controls') { return; }
      t = t.parentNode;
    }
  }
  if (window.addEventListener) {
    var events = ['keydown', 'keypress', 'keyup'], i;
    for (i = 0; i < events.length; i++) { window.addEventListener(events[i], key, true); }
    window.addEventListener('blur', function () { f9Down = false; }, false);
    events = ['mousedown', 'mouseup', 'mousemove', 'click', 'dblclick', 'mousewheel'];
    for (i = 0; i < events.length; i++) { window.addEventListener(events[i], mouse, true); }
  }
  function set(key, to) {
    if (!state) { return refresh(); }
    var n = asked;
    ask('/' + key + '?to=' + to);
    if (key === 'bt' && asked !== n && waiting) { late = { key: 'bt', to: to }; }
  }
  function refresh() { ask('/state'); }
  return { start: start, refresh: refresh, ask: ask, draw: draw, state: function () { return state; }, light: light, set: set, backdrop: backdrop, show: show, toggle: toggle, isOpen: function () { return open; } };
})();

/* Home declares manual startup on body and supplies its launcher hooks later. */
if (document.body.getAttribute('data-kit-card') !== 'manual') { KitCard.start(); }
