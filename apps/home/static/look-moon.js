/* Moon: tonight's moon, the date under it, and the apps as quiet centred
   lines: under the date, a shelf to a line (a long one in two), or on its side in a column of
   their own to the right. */
Looks.add({ id: 'moon', name: 'Moon',
  head: function (t) {
    var size = Turn.wide() ? 366 : 440;
    return '<img class="cloud bk" src="cloud-1.svg" alt=""><img class="cloud fr" id="frontcloud" src="cloud-2.svg" alt=""><canvas id="moon" width="' + size + '" height="' + size + '"></canvas><div class="when">' + t.day + ' ' + t.n + '</div>' +
      '<div class="over">' + t.month + ' · ' + Moon.name(Moon.phase(t.date)) + '</div>';
  },
  drawn: function (t, dark) { var c = document.getElementById('moon'); if (c && c.getContext) { Moon.draw(c, Moon.phase(t.date), dark); } },
  shelf: function (shelves, wide) {
    var MOST = 5, ROW = 104, y = wide ? 290 : 800, html = '', lines = 0, tight = '', s, i, tiles, PER;
    function per(n) { return Math.ceil(n / Math.ceil(n / MOST)); }      /* a long shelf in even lines: seven upright are four and three */
    for (s = 0; s < shelves.length; s++) { lines += Math.ceil(shelves[s].tiles.length / per(shelves[s].tiles.length)); }
    if (!wide && lines > 4) {      /* upright, more than four lines: closer together and higher, clear of the foot */
      ROW = Math.max(64, Math.floor(480 / lines)); y = 1162 - lines * ROW;
      tight = ' tight" style="height:' + ROW + 'px;line-height:' + ROW + 'px;top:';
    }
    for (s = 0; s < shelves.length; s++) {      /* on its side: the right-hand column, three apps to a line, a gap between shelves */
      tiles = shelves[s].tiles;
      PER = per(tiles.length);
      for (i = 0; i < tiles.length; i++) {
        if (i % PER === 0) { html += (i ? '</div>' : '') + '<div class="line' + (tight || '" style="top:') + y + 'px">'; y += ROW; }
        html += Looks.tile(s, i, tiles[i].name);
      }
      html += '</div>';

    }
    return html;
  } });
