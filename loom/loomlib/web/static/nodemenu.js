/* The node menu: a small panel, sized to its words, opened where the text was held. EDIT, STAR (filled once
   starred) and a close. Anything outside the panel closes it. While it is open the node's own words (#text, one
   span the pager already lays out, wrapped lines and pages included) are underlined, so it is plain which node it acts on. */
var LoomNodeMenu = (function () {
  var at = 0, GRACE = 600, MARGIN = 20;
  function el(id) { return document.getElementById(id); }
  /* only the class of that one span changes: no re-render, no re-paging (an inline border takes no room in a line) */
  function mark(on) { var t = el('text'); if (t) { t.className = on ? 'held' : ''; } }
  function clamp(n, low, high) { return Math.max(low, Math.min(n, Math.max(low, high))); }
  return {
    open: function (x, y, starred) {
      var shade = el('nodeMenu'), panel = el('nodePanel'), room;
      el('nmStar').textContent = (starred ? '★' : '☆') + ' STAR';
      mark(true);
      shade.className = '';          /* shown first: a hidden box measures as nothing */
      room = shade.offsetHeight;
      at = new Date().getTime();
      panel.style.left = clamp(x - 80, MARGIN, shade.offsetWidth - panel.offsetWidth - MARGIN) + 'px';
      panel.style.top = clamp(y - 30, 110, room - panel.offsetHeight - 120) + 'px';
    },
    close: function () { mark(false); el('nodeMenu').className = 'hidden'; },
    isOpen: function () { return el('nodeMenu').className === ''; },
    /* the lift of the finger that opened it must not close it */
    justOpened: function () { return new Date().getTime() - at < GRACE; }
  };
})();
if (typeof module !== 'undefined') { module.exports = LoomNodeMenu; }
