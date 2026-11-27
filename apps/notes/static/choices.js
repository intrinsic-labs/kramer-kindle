/* Note-menu choices apply immediately through the existing Notes preferences. */
var Choices = (function () {
  var done = null;
  var ROWS = [['font', 'Font'], ['size', 'Size'], ['turn', 'Turn']];
  function menuRows(only) {
    var out = [], i;
    function add(name, label) {
      var values = [], list = Look.LISTS[name], j;
      for (j = 0; j < list.length; j++) { values.push(list[j][1]); }
      out.push({ icon:name === 'font' ? 'face' : (name === 'size' ? 'text-size' : 'rotate'), label:label,
        choices:values, value:Look.now(name)[1], onChoose:function (value) {
          for (var k = 0; k < list.length; k++) { if (list[k][1] === value) { Look.set(name, list[k][0]); } }
          if (done) { done(name); }
        } });
    }
    for (i = 0; i < ROWS.length; i++) { if (only.indexOf(ROWS[i][0]) >= 0) { add(ROWS[i][0], ROWS[i][1]); } }
    return out;
  }
  function start(then) {
    done = then;
    Kit.on('lookPick', function (t) { var name = t.getAttribute('data-n'); Look.set(name, t.getAttribute('data-v')); if (done) { done(name); } });
  }
  return { menuRows:menuRows, start: start };
})();
