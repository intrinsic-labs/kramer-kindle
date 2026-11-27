/* Words that could not be saved, kept in this page's own storage so a failed
   save never costs them: Editor.keep() puts them here, and when that note is
   next opened (or a new one started) they are offered back. One copy per note.
   (If the Kindle clears the app's storage when it is opened, they last until then.) */
var Rescue = (function () {
  var PRE = 'notes.unsaved:';
  function name(id) { return PRE + (id || '\n new'); }
  function keep(id, text) {
    try { window.localStorage.setItem(name(id), JSON.stringify({ at: +new Date(), text: text })); } catch (e) { /* full or unavailable */ }
  }
  /* take(id): {at, text} or null */
  function take(id) {
    var d;
    try { d = JSON.parse(window.localStorage.getItem(name(id))); } catch (e) { return null; }
    return d && typeof d.text === 'string' && d.text ? d : null;
  }
  function drop(id) { try { window.localStorage.removeItem(name(id)); } catch (e) { } }
  return { keep: keep, take: take, drop: drop };
})();
