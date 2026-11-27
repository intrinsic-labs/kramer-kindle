/* Synchronous cache for first paint, asynchronous loopback refresh. No helper means off. */
var KitPrefs = (function () {
  var key = 'kit-language-prefs', kept = { icons: false }, serial = 0;
  try { kept.icons = JSON.parse(window.localStorage.getItem(key) || '{}').icons === true; } catch (e) { }
  function cache(d) {
    kept = { icons: d.icons === true || d.icons === 1 };
    try { window.localStorage.setItem(key, JSON.stringify(kept)); } catch (e) { }
  }
  function request(query, done) {
    var x = new XMLHttpRequest(), over = false, mine = ++serial, watch;
    function finish(d) {
      if (over) { return; } over = true; clearTimeout(watch);
      if (mine === serial && d) { cache(d); }
      if (done) { done(kept); }
    }
    watch = setTimeout(function () { finish(null); try { x.abort(); } catch (e) { } }, 5000);
    try {
      x.open('GET', 'http://127.0.0.1:8382/prefs' + query, true);
      x.onreadystatechange = function () {
        if (x.readyState !== 4) { return; }
        var d = null;
        if (x.status === 200) { try { d = JSON.parse(x.responseText); } catch (e) { } }
        finish(d);
      };
      x.send(null);
    } catch (e) { finish(null); }
  }
  return {
    get: function (name) { return kept[name]; },
    set: function (name, value) {
      if (name !== 'icons') { return; }
      cache({ icons: value === true || value === 1 });
      request('?icons=' + (kept.icons ? '1' : '0'));
    },
    load: function (done) { request('', done); },
    /* load now, and again each time the page comes back to the front: Settings lives in Home, and a
       retained app page only resumes, so a setting changed there reaches it here (27 Nov 2026). */
    watch: function (done) {
      var last = 0;
      function again() {
        var now = new Date().getTime();
        if (now - last < 1000) { return; }      /* appmgr and window focus can both report one return */
        last = now; request('', done);
      }
      again();
      if (typeof Kit !== 'undefined' && Kit.onShow) { Kit.onShow(again); }
      if (window.addEventListener) { window.addEventListener('focus', again, false); }
    }
  };
})();
