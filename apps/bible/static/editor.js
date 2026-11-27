/* A note on a verse: the verse's words above, a box for the Kindle's own
   keyboard below them (it covers the lower half). An empty note is no note. */
var Editor = (function () {
  var $ = Kit.$, at = null;

  function words(f, v) {
    var spans = f.el.querySelectorAll('span.v' + v), out = [], i, c;
    for (i = 0; i < spans.length; i++) {
      c = spans[i].cloneNode(true);
      var drop = c.querySelectorAll('b, sup'), j;
      for (j = 0; j < drop.length; j++) { drop[j].parentNode.removeChild(drop[j]); }
      out.push(c.textContent);
    }
    return out.join(' ').replace(/\s+/g, ' ');
  }
  function open(f, v) {
    var ref = Books.ref(f.b, f.c, v), m = Store.marks()[ref] || {};
    at = ref;
    $('editTitle').textContent = Books.title(f.b, f.c) + ':' + v;
    $('editVerse').textContent = words(f, v);
    $('editBox').value = m.n || '';
    $('edit').className = 'screen';
    Reader.chrome({title:$('editTitle').textContent, onBack:close, onMenu:Menu.toggle, action:{label:'Save', onTap:save}}, 'edit');
    try { $('editBox').focus(); } catch (e) { }
  }
  function close() {
    try { $('editBox').blur(); } catch (e) { }
    $('edit').className = 'screen hidden';
    at = null; Reader.chrome();
  }
  function save() {
    var ref = at, text = $('editBox').value.replace(/^\s+|\s+$/g, '');
    close();
    if (ref) { Store.mark(ref, { n: text }, Reader.repaint); }
  }
  function start() {
    Kit.on('editCancel', close);
    Kit.on('editSave', save);
  }
  return { start: start, open: open, close: close, up: function () { return !!at; } };
})();
