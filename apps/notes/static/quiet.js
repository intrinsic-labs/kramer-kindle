/* A request that shows no "…" mark and no error notice: for the autosave and the
   list's catch-up, which must not flash the writing screen (each change is a
   visible e-ink refresh). The caller hears of a failure and decides.
   Quiet.send(method, path, body, done, failed): failed(status, data). A request that
   gets no answer in a minute counts as failed; its answer, if it comes, is ignored. */
var Quiet = (function () {
  var WAIT = 60000;
  function send(method, path, body, done, failed) {
    return Kit.raw(method, 8381, path, body, function (data, status) {
      if (data !== null) { if (done) { done(data); } } else if (failed) { failed(status, data); }
    }, failed, { timeout: WAIT });
  }
  return { send: send };
})();
