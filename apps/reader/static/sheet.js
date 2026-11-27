/* The Aa menu has only the two reading choices, as in the approved specimen. */
var Sheet = (function () {
  function choice(icon, label, name, list, value) {
    var labels = [], selected, i;
    for (i = 0; i < list.length; i++) { labels.push(list[i][1]); if (list[i][0] === value) { selected = list[i][1]; } }
    return { icon:icon, label:label, choices:labels, value:selected, onChoose:function (v) {
      for (var n = 0; n < list.length; n++) { if (list[n][1] === v) { Look.set(name, list[n][0]); } }
      Shell.relayout();
    } };
  }
  function shut() { KitMenu.close(); }
  function open() {
    KitMenu.set([
      choice('text-size', 'Text size', 'size', Look.sizes, Look.size()),
      choice('face', 'Face', 'face', Look.faces, Look.face())
    ], { app:'Reader', close:false, anchor:'action', onLayout:Shell.fitBox });
    KitMenu.open();
  }
  function start() { Kit.on('aa', open); Kit.on('aaShut', shut); }
  return { open:open, shut:shut, isOpen:function () { return KitMenu.isOpen(); }, start:start };
})();
