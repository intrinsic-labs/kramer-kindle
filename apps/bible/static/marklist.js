/* Every underline and note, in Bible order, paged: the reference, his note
   or else the verse's first words. A tap opens the text there. */
var MarkList = (function () {
  var $ = Kit.$, esc = Kit.esc, pager = null, rows = [];

  function draw(d) {
    var html = '', i, m;
    rows = d.marks;
    for (i = 0; i < rows.length; i++) {
      m = rows[i];
      html += '<div class="row" data-tap="markOpen" data-i="' + i + '"><div class="t">' + esc(m.ref) +
        (m.h ? '<span class="tag">underline</span>' : '') + (m.n ? '<span class="tag">note</span>' : '') + '</div>' +
        (m.n ? '<div class="n">' + esc(m.n) + '</div>' : '') + '<div class="w">' + esc(m.words) + '</div></div>';
    }
    $('listBox').innerHTML = html || '<div class="empty">Nothing marked yet.<br>Tap a verse to underline it or write a note on it.</div>';
    $('listSub').textContent = rows.length + (rows.length === 1 ? ' verse' : ' verses');
    pager.layout(false);
  }
  function open() {
    $('list').className = 'screen';
    Reader.chrome({title:'Underlines & notes', onBack:shut, onMenu:Menu.toggle}, 'list');
    $('listBox').innerHTML = '';
    $('listSub').textContent = '';
    Kit.call('GET', '/api/marks', null, draw);
  }
  function shut() { $('list').className = 'screen hidden'; Reader.chrome(); }
  function start() {
    pager = Kit.pager($('listBox'), $('listLabel'), $('listPages'));
    Kit.on('listBack', shut);
    Kit.on('listPrev', function () { pager.prev(); });
    Kit.on('listNext', function () { pager.next(); });
    Kit.on('markOpen', function (t) { var m = rows[parseInt(t.getAttribute('data-i'), 10)]; shut(); if (m) { Reader.go(m.r, true); } });
  }
  return { start: start, open: open, shut: shut };
})();
