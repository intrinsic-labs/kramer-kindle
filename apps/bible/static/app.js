/* The Bible on the Kindle. Draws the page he left from what was kept
   (store.js) before the helper is up, then catches up with it. */
(function () {
  Kit.start(8383);
  KitPrefs.watch(function () { KitMenu.refresh(); });
  Store.boot();
  Look.apply();
  Reader.start(); Sheet.start(); Jump.start(); Menu.start(); About.start(); MarkList.start(); Editor.start();
  Kit.on('size', function () { if (!Menu.justShut()) { Look.bigger(); } });
  var p = Books.parse(Store.at());
  Reader.open(p.b, p.c, p.v);
  Store.sync(function (changed) { if (changed) { Look.apply(); Reader.relayout(); Reader.repaint(); } });
  /* the face is a file that may load after the first layout: laid out again once it has */
  window.onload = function () { Reader.relayout(); };
})();
