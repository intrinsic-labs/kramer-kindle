/* How it looks: the face (the three shared faces), the size of the words, which way
   up. Classes on <html> that fonts.css reads; kept on this Kindle (prefs). */
var Look = (function () {
  var FONTS = [['classic', 'Classic', 'Departure Mono'], ['serif', 'Serif', 'Cardo'], ['sans', 'Sans', 'Amazon Ember']];
  var SIZES = [['s', 'Small'], ['m', 'Medium'], ['l', 'Large']], WAYS = [['U', 'Portrait'], ['R', 'Landscape']];
  var LISTS = { font: FONTS, size: SIZES, turn: WAYS }, FIRST = { font: 'serif', size: 'm', turn: 'U' };
  function pick(list, v, otherwise) { for (var i = 0; i < list.length; i++) { if (list[i][0] === v) { return list[i]; } } return pick(list, otherwise); }
  /* now('font' | 'size' | 'turn'): [value, label] */
  function now(name) { return pick(LISTS[name], Prefs.get(name, FIRST[name]), FIRST[name]); }
  function font() { return now('font'); }
  function size() { return now('size'); }
  function way() { return now('turn'); }
  function apply() {
    var c = [];
    if (font()[0] !== 'classic') { c.push('f-' + font()[0]); }
    if (size()[0] !== 'm') { c.push('z-' + size()[0]); }
    document.documentElement.className = c.join(' ');
  }
  function turn(say) {
    Kit.call('POST', '/api/turn', { to: way()[0] }, function (d) { if (!d.turned && say) { Kit.note('This only turns on the Kindle.'); } }, function () { return true; });
  }
  function set(what, v) { Prefs.set(what, v); if (what === 'turn') { turn(true); } apply(); }
  function start() {
    apply(); if (way()[0] !== 'U') { turn(); }
    Prefs.after(function () { apply(); if (way()[0] !== 'U') { turn(); } });      /* read late: the helper was still starting */
  }
  return { apply: apply, start: start, set: set, LISTS: LISTS, now: now, font: font, size: size, way: way };
})();
Look.apply();
