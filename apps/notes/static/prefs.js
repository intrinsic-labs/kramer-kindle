/* What this Kindle remembers about how Notes looks. The helper keeps it
   (prefs.py): the Kindle clears a web app's own storage each time the app is
   opened. Read once, before anything is drawn; when the helper is still starting
   (no key yet: the launcher shows the page first) they are read again as soon as
   the key is there, and Prefs.after(fn) runs fn then. */
var Prefs = (function () {
  var kept = {}, touched = {}, later = [], waits = 0;
  function load() {
    if (!Kit.hasKey()) { return seek(); }
    Kit.raw('GET', 8381, '/api/prefs', null, merge, seek, { sync: true });
  }
  /* Keep what he has set while the helper was starting. */
  function merge(d) {
    var k, i;
    if (!d) { return; }
    for (k in d) { if (d.hasOwnProperty(k) && !touched[k]) { kept[k] = d[k]; } }
    for (i = 0; i < later.length; i++) { later[i](); }
  }
  function seek() {
    Kit.raw('GET', 8381, '/api/prefs', null, merge, function () { if (++waits < 240) { setTimeout(seek, 500); } });
  }
  function get(name, otherwise) { return kept[name] === undefined ? otherwise : kept[name]; }
  function set(name, value) {
    var body = {};
    kept[name] = value; touched[name] = true; body[name] = value;
    Kit.raw('POST', 8381, '/api/prefs', body);
  }
  function after(fn) { later.push(fn); }
  load();
  return { get: get, set: set, after: after };
})();
