/* Where a tap on a reading screen lands, as the Bible and Loom draw it: the left third turns back, the right third
   on, the middle does nothing. In immersive reading a strip along the top brings the bars back, whatever its width.
   zone(x, y, w, h, full) says 'back', 'on', 'bars' or '' (the point is a fraction of the page, w by h). */
var Zone = (function () {
  var TOP = 0.12;

  function zone(x, y, w, h, full) {
    if (!(w > 0) || !(h > 0)) { return ''; }
    if (full && y / h < TOP) { return 'bars'; }
    if (x < w / 3) { return 'back'; }
    return x > w * 2 / 3 ? 'on' : '';
  }
  return { zone: zone };
})();
if (typeof module !== 'undefined') { module.exports = Zone; }
