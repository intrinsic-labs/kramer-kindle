/* The page a Bluetooth keyboard writes on. The Kindle's own keyboard comes up
   whenever a text box has the focus, so with a real keyboard the words are
   drawn here instead: plain text with a caret this file moves itself. The
   text is two text nodes with the caret between them, so typing touches one
   node. Nothing scrolls by hand: the view jumps to keep the caret's line on
   the page. */
var Paper = (function () {
  var el = Kit.$('paper'), a = document.createTextNode(''), b = document.createTextNode(''), caret = document.createElement('span'), wantX = null;
  caret.id = 'caret';
  el.appendChild(a); el.appendChild(caret); el.appendChild(b);

  function line() { var cs = window.getComputedStyle(el, null); return parseFloat(cs.lineHeight) || 50; }
  /* Keeps the caret on the page; when it leaves, the view moves most of a page at once (one e-ink redraw, not one per line). */
  function follow() {
    var top = caret.offsetTop, h = el.clientHeight, lh = line();
    if (top < el.scrollTop + 10) { el.scrollTop = snap(top - Math.floor(h * 0.6), lh); }
    else if (top + lh * 2 > el.scrollTop + h) { el.scrollTop = snap(top - Math.floor(h * 0.3), lh); }
  }
  /* A view that stops between two lines shows half of one under the strip: it stops on whole lines. */
  function snap(y, lh) { return Math.max(0, Math.floor(y / lh) * lh); }
  /* The text box the Kindle's keyboard writes in scrolls itself. fitBox makes it whole lines high (at
     open and when the screen turns), so its last page ends on a line too; snapBox stops it on one. */
  function fitBox(box) {
    var cs, lh, pad;
    box.style.height = '';      /* the height style.css gives it, for this way up */
    if (!box.offsetHeight) { return; }      /* put away: fitted when it is shown */
    cs = window.getComputedStyle(box, null); lh = parseFloat(cs.lineHeight) || 50; pad = parseFloat(cs.paddingTop) + parseFloat(cs.paddingBottom);
    box.style.height = (Math.floor((box.offsetHeight - pad) / lh) * lh + pad) + 'px';
    snapBox(box);
  }
  function snapBox(box) {
    var lh = parseFloat(window.getComputedStyle(box, null).lineHeight) || 50, y = Math.ceil(box.scrollTop / lh) * lh;      /* up: the caret, usually at the foot, stays in view */
    if (y !== box.scrollTop) { box.scrollTop = y; }
  }
  function set(text, at) {
    at = Math.max(0, Math.min(text.length, at));
    a.nodeValue = text.slice(0, at); b.nodeValue = text.slice(at);
    follow();
  }
  function text() { return a.nodeValue + b.nodeValue; }
  function at() { return a.nodeValue.length; }
  function insert(s) { a.nodeValue += s; wantX = null; follow(); }
  function erase(n) { n = Math.min(n, a.nodeValue.length); a.nodeValue = a.nodeValue.slice(0, a.nodeValue.length - n); wantX = null; follow(); return n; }
  function eat(n) { n = Math.min(n, b.nodeValue.length); b.nodeValue = b.nodeValue.slice(n); return n; }
  function to(i) { wantX = null; set(text(), i); }

  /* The place in the text under a point on the screen, or -1. */
  function under(x, y) {
    var r = document.caretRangeFromPoint ? document.caretRangeFromPoint(x, y) : null;
    if (!r) { return -1; }
    if (r.startContainer === a) { return r.startOffset; }
    if (r.startContainer === b) { return a.nodeValue.length + r.startOffset; }
    if (r.startContainer === el) { return r.startOffset <= 1 ? a.nodeValue.length : text().length; }
    return -1;
  }
  /* Up or down by lines, keeping the column it started from. */
  function lines(by) {
    var box = caret.getBoundingClientRect(), frame = el.getBoundingClientRect(), lh = line(), y, found;
    if (wantX === null) { wantX = box.left; }
    y = box.top + lh / 2 + by * lh;
    if (y < frame.top + 10) { el.scrollTop = Math.max(0, el.scrollTop - Math.floor(el.clientHeight * 0.6)); }
    else if (y > frame.bottom - 10) { el.scrollTop += Math.floor(el.clientHeight * 0.6); }
    box = caret.getBoundingClientRect();
    y = box.top + lh / 2 + by * lh;
    found = (y < frame.top || y > frame.bottom) ? -1 : under(Math.max(frame.left + 60, wantX), y);
    if (found < 0) { found = by < 0 ? 0 : text().length; }
    var keep = wantX; set(text(), found); wantX = keep;
  }
  function tap(e) {
    var found = under(e.clientX, e.clientY);
    if (found >= 0) { to(found); }
    return found >= 0;
  }
  return { fitBox: fitBox, snapBox: snapBox, set: set, text: text, at: at, insert: insert, erase: erase, eat: eat, to: to, lines: lines, tap: tap, follow: follow,
           before: function () { return a.nodeValue; }, after: function () { return b.nodeValue; } };
})();
