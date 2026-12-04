/* A page as new as its files. A copy of the launcher keeps running behind every
   app, so files changed by a deploy would otherwise not show until the Kindle
   restarts. The controls helper's answer carries a sum of the launcher's files
   (device/home/control.sh); the first one heard is the page's own, and an
   answer with another sum reloads the page, unless an app is opening. The
   helper is asked each time the launcher is brought to the front (the app
   manager's go: an app closing, show.sh, bin/deploy), as well as when the page
   starts and the panel opens. Hosted apps have their own open-time sum in
   shell.js; this page sum only tracks Home. */
var Fresh = (function () {
  var mine = null, busy = null;
  function heard(state) {
    if (!state || !state.page) { return; }
    if (mine === null) { mine = state.page; return; }
    if (state.page !== mine && !(busy && busy())) { window.location.reload(); }
  }
  /* start(ask, isBusy): ask() asks the helper; isBusy() is true while an app opens. */
  function start(ask, isBusy) {
    busy = isBusy;
    try { window.kindle.appmgr.ongo = function () { ask(); }; } catch (e) { /* not on a Kindle */ }
  }
  return { heard: heard, start: start };
})();
