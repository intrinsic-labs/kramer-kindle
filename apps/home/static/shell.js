/* Single-mesquite shell host: runs touch web apps inside Home's own WebKit
   process via full-screen iframes so opening or switching apps skips spawning
   a new mesquite process (~1.8s saved per cold open, <50ms warm switches).
   Written in strict ES5 for Kindle WebKit 534. */
var ShellHost = (function () {
  var maxWarm = 4;     /* dynamically adjusted from MemAvailable via /shell-open warmLimit (1..6) */
  var slots = {};      /* app -> { frame: HTMLIFrameElement, sum: string } */
  var order = [];      /* LRU order, oldest first */
  var current = null;  /* active app name or null when Home is shown */
  var onClosed = null; /* callback from Home when shell closes */
  var opening = false;

  function container() { return document.getElementById('shell'); }

  function without(app) {
    var i, next = [];
    for (i = 0; i < order.length; i++) { if (order[i] !== app) { next.push(order[i]); } }
    return next;
  }

  function touchLru(app) {
    order = without(app);
    order.push(app);
  }

  function evictIfNeeded(keepApp, cap) {
    var old, slot, c = container(), limit = typeof cap === 'number' ? cap : maxWarm;
    while (order.length > limit) {
      old = order.shift();
      if (old === keepApp || old === current) { order.push(old); break; }
      slot = slots[old];
      delete slots[old];
      if (slot && slot.frame) {
        try { slot.frame.src = 'about:blank'; } catch (e) { /* ignore */ }
        if (slot.frame.parentNode === c) { c.removeChild(slot.frame); }
      }
    }
  }

  function notify(app, fnName) {
    var slot = slots[app], win;
    if (!slot || !slot.frame) { return; }
    try {
      win = slot.frame.contentWindow;
      if (win && win.Kit && typeof win.Kit[fnName] === 'function') { win.Kit[fnName](); }
    } catch (e) { /* ignore */ }
  }

  function ping(path, cb, timeoutMs) {
    var x = new XMLHttpRequest(), done = false, timer;
    function finish(ok, text) {
      if (done) { return; }
      done = true;
      clearTimeout(timer);
      if (cb) { cb(ok, text || ''); }
    }
    try {
      x.open('GET', 'http://127.0.0.1:8382' + path, true);
      x.onreadystatechange = function () { if (x.readyState === 4) { finish(x.status === 200, x.responseText); } };
      timer = setTimeout(function () { finish(false, ''); try { x.abort(); } catch (e) {} }, timeoutMs || 2500);
      x.send(null);
    } catch (e) { finish(false, ''); }
  }

  function resizeFrame(f) {
    if (!f) { return; }
    f.style.width = window.innerWidth + 'px';
    f.style.height = window.innerHeight + 'px';
  }

  function resizeAll() {
    var k;
    for (k in slots) {
      if (slots.hasOwnProperty(k) && slots[k].frame) { resizeFrame(slots[k].frame); }
    }
  }

  if (window.addEventListener) {
    window.addEventListener('resize', resizeAll, false);
  }

  /* Keyboard events stay in the focused browsing context; they do not bubble
     from Home into an iframe. Focus the window, never an input (no soft keyboard). */
  function focusApp(app) {
    var slot = slots[app];
    if (current !== app || !slot || !slot.frame) { return; }
    if (window.KitCard && KitCard.isOpen && KitCard.isOpen()) { return; }
    try { slot.frame.contentWindow.focus(); } catch (e) { /* ignore */ }
  }

  function mount(app, sum) {
    var c = container(), slot = slots[app], f, k;
    for (k in slots) {
      if (slots.hasOwnProperty(k) && slots[k].frame) {
        slots[k].frame.style.display = 'none';
      }
    }
    /* A deploy may replace this app without replacing Home: a page whose files' sum changed is
       loaded again; an unchanged one, or one the helper gave no sum for, stays warm. Never the app on screen. */
    if (slot && sum && slot.sum !== sum && current !== app) {
      try { slot.frame.src = 'about:blank'; } catch (e) { /* ignore */ }
      if (slot.frame.parentNode === c) { c.removeChild(slot.frame); }
      delete slots[app];
      order = without(app);
      slot = null;
    }
    if (slot && sum && !slot.sum) { slot.sum = sum; }      /* a page mounted without a sum takes the first it hears */
    if (slot && slot.frame) {
      resizeFrame(slot.frame);
      slot.frame.style.display = 'block';
      c.className = '';
      current = app;
      touchLru(app);
      evictIfNeeded(app, maxWarm);
      notify(app, '_shellShow');
      focusApp(app);
      return;
    }
    evictIfNeeded(app, maxWarm - 1);
    f = document.createElement('iframe');
    f.className = 'shell-frame';
    f.setAttribute('frameborder', '0');
    f.style.display = 'block';
    resizeFrame(f);
    f.onload = function () {
      if (slots[app] && slots[app].frame === f) { focusApp(app); }
    };
    f.src = '../../' + app + '/static/index.html';
    c.appendChild(f);
    slots[app] = { frame: f, sum: sum };
    c.className = '';
    current = app;
    touchLru(app);
    focusApp(app);
  }

  function open(app, onFallback, onMount, onClose) {
    if (opening) { return; }
    opening = true;
    ping('/shell-open?app=' + encodeURIComponent(app), function (ok, text) {
      opening = false;
      if (!ok) {
        if (onFallback) { onFallback(); }
        return;
      }
      var sum = null;
      try {
        var data = JSON.parse(text);
        if (data && typeof data.warmLimit === 'number' && data.warmLimit >= 1 && data.warmLimit <= 6) {
          maxWarm = data.warmLimit;
        }
        if (data && typeof data.sum === 'string' && data.sum) { sum = data.sum; }
      } catch (e) { /* keep current maxWarm */ }
      onClosed = onClose || null;
      mount(app, sum);
      if (onMount) { onMount(); }
    }, 3000);
  }

  function close() {
    var app = current, c = container(), cb = onClosed;
    if (window.KitCard && KitCard.isOpen && KitCard.isOpen()) { KitCard.show(false); }
    if (!app) { return; }
    current = null;
    onClosed = null;
    notify(app, '_shellHide');
    if (slots[app] && slots[app].frame) { slots[app].frame.style.display = 'none'; }
    if (c) { c.className = 'hidden'; }
    window.focus();
    ping('/shell-close?app=' + encodeURIComponent(app), null, 2000);
    if (cb) { cb(); }
  }

  function onHostHide() {
    if (!current) { return; }
    notify(current, '_shellHide');
    ping('/shell-close?app=' + encodeURIComponent(current), null, 1500);
  }

  function onHostShow() {
    var app = current;
    if (!app) { return; }
    ping('/shell-open?app=' + encodeURIComponent(app), function (ok) {
      if (ok && current === app) { notify(app, '_shellShow'); focusApp(app); }
    }, 2500);
  }

  return {
    open: open,
    close: close,
    active: function () { return current; },
    onHostHide: onHostHide,
    onHostShow: onHostShow
  };
})();
