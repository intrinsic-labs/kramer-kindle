/* A JSON note in localStorage under a key. Anything unreadable counts as nothing kept, and a write that
   cannot be made is dropped: the game goes on. */
var Save = (function () {
  function get(key) {
    try { return JSON.parse(window.localStorage.getItem(key)); } catch (e) { return null; }
  }
  function put(key, data) { try { window.localStorage.setItem(key, JSON.stringify(data)); } catch (e) { /* full or unavailable: play on */ } }
  return { get: get, put: put };
})();
if (typeof module !== 'undefined') { module.exports = Save; }
