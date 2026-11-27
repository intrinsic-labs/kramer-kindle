/* The reader's pages: the story (earlier words, then this node's) paged on whole lines, with the strip
   "‹ PAGE  1/3  PAGE ›" under it. A node's words open on the page they begin on; words still being written
   keep the newest page in view. A box that is hidden measures as nothing, so what changed while it was
   hidden is placed when it is shown again (paint). Old-WebKit JavaScript. */
var LoomReading = (function () {
  var pager = null, place = 'start', dirty = true, paged = false, again = null, shownAt = -1, shownOf = -1;
  function el(id) { return document.getElementById(id); }
  function put(id, text) { if (el(id).textContent !== text) { el(id).textContent = text; } }
  function strip(at, total) {
    if (at === shownAt && total === shownOf) { return; }
    shownAt = at; shownOf = total;
    put('pageNo', (at + 1) + ' / ' + total);
  }
  function measure() {
    pager.layout();
    if (!paged) { if (place === 'end') { pager.last(); } else { pager.seek(el('text').offsetTop); } }
  }
  return {
    init: function () { pager = LoomPages.pager(el('story'), el('flow'), strip); },
    /* the words changed: 'start' (a node was opened) or 'end' (words are arriving) says where to look */
    changed: function (where) { place = where; dirty = true; paged = false; },
    /* the reader is on screen: place what changed. The fonts may still be arriving, so it is measured once more shortly after. */
    paint: function () {
      if (!dirty) { return; }
      dirty = false;
      shownAt = -1;
      measure();
      if (again) { clearTimeout(again); }
      again = setTimeout(function () { again = null; if (el('reader').className.indexOf('hidden') < 0) { shownAt = -1; measure(); } }, 700);
    },
    relayout: function () { if (pager && el('reader').className.indexOf('hidden') < 0) { shownAt = -1; pager.layout(); } },
    next: function () { paged = true; pager.next(); },
    prev: function () { paged = true; pager.prev(); }
  };
})();
