/* Quiet requests to the helper: no notice, no busy mark, nothing repainted.
   For what happens behind the page he is reading (saving the place, reading
   the next chapter ahead). Waits for the helper's key like Kit does, and asks
   again while the helper is still starting. Kit.call is for what he asked for. */
var Net = (function () {
  var PORT = 8383;
  function send(method, path, body, done, tries) {
    function answer(d, status, error) {
      if (status === 0 && (tries || 0) < 240) {      /* not listening yet */
        return setTimeout(function () { send(method, path, body, done, (tries || 0) + 1); }, 1000);
      }
      if (done) { done(d, status, error); }
    }
    return Kit.raw(method, PORT, path, body, function (d, status) { answer(d, status, d); },
      function (status, d) { answer(null, status, d); });
  }
  return {
    get: function (path, done) { send('GET', path, null, done, 0); },
    post: function (path, body, done) { send('POST', path, body, done, 0); }
  };
})();
