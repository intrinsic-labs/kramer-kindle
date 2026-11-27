/* Paging a long text on whole lines. A view (a box that clips) holds a flow (the text, any height); a page is
   as many whole lines as fit the view, and turning the page slides the flow up by whole lines. The view is
   cut down to a whole number of lines, so no line is ever half shown. A line is on one page only. The sums are plain functions (tested on the
   Mac, loom/tests/pages.test.js); pager() is the part that touches the page. Old-WebKit JavaScript. */
var LoomPages = (function () {
  /* whole lines in a height; whole lines that fit a room; pages for that many lines */
  function lines(height, lineH) { return Math.max(0, Math.round(height / lineH)); }
  function perPage(room, lineH) { return Math.max(1, Math.floor(room / lineH)); }
  function count(total, per) { return Math.max(1, Math.ceil(total / per)); }
  /* the line each page starts on: a page after another, none repeated (the last may be short) */
  function starts(total, per) {
    var pages = count(total, per), out = [], k;
    for (k = 0; k < pages; k++) { out.push(k * per); }
    return out;
  }
  /* the page a line is on */
  function pageFor(line, from, per) { return Math.min(from.length - 1, Math.floor(Math.max(0, line) / per)); }
  function clamp(n, total) { return Math.max(0, Math.min(n, total - 1)); }

  function lineHeight(el) {
    var cs = window.getComputedStyle ? window.getComputedStyle(el, null) : null;
    return (cs && parseFloat(cs.lineHeight)) || 54;
  }

  /* pager(view, flow[, changed]): `changed` is called after every page shown. layout() measures again (call it when the
     text changed, the box was hidden, or the fonts arrived) and keeps the page if it still exists. */
  function pager(view, flow, changed) {
    var at = 0, total = 1, line = 54, per = 1, from = [0], rows = 0;
    function show() {
      flow.style.marginTop = (-from[at] * line) + 'px';
      if (changed) { changed(at, total); }
    }
    function layout() {
      view.style.height = '';                          /* the box as its stylesheet sizes it, then cut to whole lines */
      line = lineHeight(flow);
      per = perPage(view.offsetHeight, line);
      view.style.height = (per * line) + 'px';
      flow.style.marginTop = '0px';
      rows = lines(flow.offsetHeight, line);
      from = starts(rows, per);
      total = from.length;
      at = clamp(at, total);
      show();
    }
    function go(n) { var was = at; at = clamp(n, total); if (at !== was) { show(); } }
    return {
      layout: layout, go: go,
      next: function () { go(at + 1); },
      prev: function () { go(at - 1); },
      last: function () { go(total - 1); },
      seek: function (offset) { go(pageFor(Math.round(offset / line), from, per)); },     /* the page the text `offset` px down is on */
      at: function () { return at; },
      total: function () { return total; }
    };
  }

  return { lines: lines, perPage: perPage, count: count, starts: starts, pageFor: pageFor, clamp: clamp, pager: pager };
})();
if (typeof module !== 'undefined') { module.exports = LoomPages; }
