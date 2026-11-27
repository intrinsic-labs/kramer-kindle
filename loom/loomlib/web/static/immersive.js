/* Immersive reading keeps the node-only whole-line pager. KitPages owns its
   thirds, swipes and the page number that restores the bars. */
var LoomImmersive = (function () {
  var pager = null;
  function el(id) { return document.getElementById(id); }
  /* which way a tap at x turns the page across a screen `width` wide: -1, 1 or 0 */
  function zone(x, width) { return x < width / 3 ? -1 : x > width * 2 / 3 ? 1 : 0; }
  function label(at, total) { el('iPage').textContent = (at + 1) + ' / ' + total; }
  return {
    zone: zone,
    /* call once the screen is showing: the words are measured where they will be read */
    open: function (text) {
      if (!pager) { pager = LoomPages.pager(el('iStory'), el('iFlow'), label); }
      el('iFlow').textContent = text;
      pager.go(0);
      pager.layout();
    },
    turn: function (by) { if (by < 0) { pager.prev(); } else if (by > 0) { pager.next(); } },
    layout: function () { if (pager) { pager.layout(); } },
    tap: function (x, width) {
      var way = zone(x, width);
      if (way < 0) { pager.prev(); } else if (way > 0) { pager.next(); }
    }
  };
})();
if (typeof module !== 'undefined') { module.exports = LoomImmersive; }
