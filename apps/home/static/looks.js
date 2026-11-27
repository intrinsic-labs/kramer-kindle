/* Moon is the only launcher. Ignore legacy home.look values in localStorage.
   Keep the drawing interface separate from launch and folder behavior. */
var Looks = (function () {
  var moon;
  function add(look) { moon = look; }
  function current() { return moon; }
  function tile(s, i, name, style, extra) {
    return '<div class="tile' + (extra ? ' ' + extra : '') + '" data-tap="open" data-at="' + s + ':' + i + '"' +
      (style ? ' style="' + style + '"' : '') + '><div class="name">' + Kit.esc(name) + '</div></div>';
  }
  function wear() { document.body.className = 'look-moon' + (Turn.wide() ? ' wide' : ''); }
  return { add: add, current: current, tile: tile, start: wear, wear: wear };
})();
