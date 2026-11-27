/* The error box: a heading and the words, over whatever screen is showing,
   until Dismiss is tapped. An error the helper holds (a failed Generate) is
   numbered, so the same one is not put up twice; one the page meets itself
   (a model list that would not load) has no number and is only shown. */
var LoomNotice = (function () {
  var showing = 0, held = false;
  function el(id) { return document.getElementById(id); }
  function put(title, text) {
    el('noticeTitle').textContent = title;
    el('noticeText').textContent = String(text).slice(0, 900);
    el('notice').className = '';
  }
  return {
    /* From the helper's state: n is what it holds now (null when nothing is). */
    held: function (n) {
      if (!n) { if (held) { held = false; showing = 0; el('notice').className = 'hidden'; } return; }
      if (n.n === showing) { return; }
      showing = n.n; held = true;
      put(n.title, n.text);
    },
    here: function (n) { held = false; showing = 0; put(n.title, n.text); },
    /* Dismiss was tapped: true when the helper holds it and must be told. */
    dismiss: function () {
      var tell = held;
      held = false; el('notice').className = 'hidden';
      return tell;
    }
  };
})();
