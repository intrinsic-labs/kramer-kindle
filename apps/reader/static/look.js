/* How the text looks: its size and its face, kept in the page's localStorage so they outlast a launch.
   Classes on <html> that fonts.css reads (z-s .. z-xl, f-bookerly). */
var Look = (function () {
  var KEY = 'reader.look', SIZES = [['s', 'S'], ['m', 'M'], ['l', 'L'], ['xl', 'XL']], FACES = [['cardo', 'Cardo'], ['bookerly', 'Bookerly']];
  var now = { size: 'm', face: 'bookerly' };

  function listed(list, v) { for (var i = 0; i < list.length; i++) { if (list[i][0] === v) { return true; } } return false; }
  function load() {
    var kept = null;
    try { kept = JSON.parse(window.localStorage.getItem(KEY)); } catch (e) { kept = null; }
    if (kept && listed(SIZES, kept.size)) { now.size = kept.size; }
    if (kept && listed(FACES, kept.face)) { now.face = kept.face; }
  }
  function apply() { document.documentElement.className = 'z-' + now.size + (now.face === 'bookerly' ? ' f-bookerly' : ''); }
  function set(name, value) {
    now[name] = value;
    try { window.localStorage.setItem(KEY, JSON.stringify(now)); } catch (e) { }
    apply();
  }
  load(); apply();
  return { set: set, sizes: SIZES, faces: FACES, size: function () { return now.size; }, face: function () { return now.face; } };
})();
