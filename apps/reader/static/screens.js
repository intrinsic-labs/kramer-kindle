/* What each Reader screen looks like: data in, HTML out. No requests here. */
var Screens = (function () {
  var esc = Kit.esc;

  function ago(at) {
    var s = Math.floor(new Date().getTime() / 1000) - at;
    if (!at || s < 0) { return ''; }
    if (s < 90) { return 'now'; }
    if (s < 5400) { return Math.round(s / 60) + 'm ago'; }
    if (s < 129600) { return Math.round(s / 3600) + 'h ago'; }
    return Math.round(s / 86400) + 'd ago';
  }
  function plural(n, word) { return n + ' ' + word + (n === 1 ? '' : 's'); }

  /* The front page: tap the row to read it, tap the count to read the thread. */
  function stories(list) {
    var html = '';
    for (var i = 0; i < list.length; i++) {
      var s = list[i], meta = [s.site || 'text post', plural(s.points, 'point'), ago(s.at)];
      html += '<div class="row has-side" data-tap="story" data-i="' + i + '"><div class="t">' + esc(s.title) + '</div>' +
        '<div class="s">' + esc(meta.join(' · ')) + '</div>' +
        '<div class="side" data-tap="talk" data-i="' + i + '"><div class="cnt"><b>' + s.comments + '</b><i>comments</i></div></div></div>';
    }
    return html || '<div class="empty">No stories came back.</div>';
  }

  /* A table is one child of the page for each of its rows (the pager never cuts a row, and puts a page break
     only between two), every row a table of its own with the same column widths, and the header in each,
     shown on the first and, where Tables.settle finds a page that starts with a row, on that one. */
  function widths(head, rows) {
    var n = (head.length || rows[0].length), w = [], sum = 0, c, r, out = [], used = 0;
    for (c = 0; c < n; c++) {
      var most = head.length ? String(head[c] || '').length : 0;
      for (r = 0; r < rows.length; r++) { most = Math.max(most, String(rows[r][c] || '').length); }
      w.push(Math.min(40, Math.max(16, most))); sum += w[c];
    }
    for (c = 0; c < n; c++) { out.push(c === n - 1 ? 100 - used : Math.floor(100 * w[c] / sum)); used += out[c]; }
    return out;
  }
  /* align: a markdown table's columns ('left', 'center', 'right'); a saved block without it is left */
  function cells(tag, list, bold, align) {
    var html = '', a;
    for (var c = 0; c < list.length; c++) {
      a = align && (align[c] === 'center' || align[c] === 'right') ? ' style="text-align:' + align[c] + '"' : '';
      html += '<' + tag + (bold && c === 0 ? ' class="k"' : '') + a + '>' + esc(list[c]) + '</' + tag + '>';
    }
    return html;
  }
  function table(b, n) {
    var head = b.head || [], rows = b.rows || [], align = b.align || [], out = [], r, cols = '', w, c, bold = true;
    if (!rows.length) { return out; }
    w = widths(head, rows);
    for (c = 0; c < w.length; c++) { cols += '<col style="width:' + w[c] + '%">'; }
    for (r = 0; r < rows.length; r++) { bold = bold && String(rows[r][0] || '').length <= 30; }
    for (r = 0; r < rows.length; r++) {
      out.push('<div class="trow whole' + (r === 0 ? ' first' : '') + (r === rows.length - 1 ? ' last' : '') + (head.length ? '' : ' nohead') + '" data-n="' + (n + r) + '"><table class="tbl"><colgroup>' + cols + '</colgroup>' +
        (head.length ? '<thead class="rep"><tr>' + cells('th', head, false, align) + '</tr></thead>' : '') +
        '<tbody><tr>' + cells('td', rows[r], bold, align) + '</tr></tbody></table></div>');
    }
    return out;
  }

  /* The blocks of an article: h, p, li, code, table. A page's own title and site, if given, are the first child (page one only). */
  function blocks(list, title, site) {
    var out = [], i, b, t;
    if (title) { out.push('<div class="ahead whole"><h1>' + esc(title) + '</h1>' + (site ? '<div class="site">' + esc(site) + '</div>' : '') + '</div>'); }
    for (i = 0; i < list.length; i++) {
      b = list[i]; t = esc(b.t);
      if (b.k === 'table') { out = out.concat(table(b, out.length)); }
      else if (b.k === 'h') { out.push('<div class="hd">' + t + '</div>'); }
      else if (b.k === 'li') { out.push('<div class="li"><span class="m">&bull;</span>' + t + '</div>'); }
      else if (b.k === 'code') { out.push('<div class="code">' + (t || '&nbsp;') + '</div>'); }
      else { out.push('<div class="para' + (b.more ? ' more' : '') + '">' + t + '</div>'); }
    }
    return out.join('') || '<div class="empty">This page has no text.</div>';
  }

  /* The words of each child of the page blocks() draws (a table is a child a row), in order: how a place in an article
     read again is found in the new drawing. match(old, n, fresh): the child of `fresh` that begins like old[n]
     (as far as 40 characters tell), else the one as far on as n was. */
  function texts(list, titled) {
    var out = titled ? [''] : [], i, b, r;
    for (i = 0; i < list.length; i++) {
      b = list[i];
      if (b.k === 'table') { for (r = 0; r < (b.rows || []).length; r++) { out.push(b.rows[r].join(' ')); } }
      else { out.push(b.t || ''); }
    }
    return out;
  }
  function match(old, n, fresh) {
    var want = String(old[n] || '').slice(0, 40), i, w, c;
    if (want.length >= 8) {
      for (i = 0; i < fresh.length; i++) {
        c = String(fresh[i]).slice(0, 40);
        w = Math.min(want.length, c.length);
        if (w >= 8 && c.slice(0, w) === want.slice(0, w)) { return i; }
      }
    }
    return Math.min(fresh.length - 1, Math.round(n * fresh.length / Math.max(1, old.length)));
  }

  function failure(d) {
    return '<div class="para head">This page can\'t be read here.</div><div class="para">' + esc(d.failed) + '</div>' +
      (d.url ? '<div class="para url">' + esc(d.url) + '</div>' : '');
  }

  /* A thread: each comment's blocks, indented by depth. The first block of a comment carries who and when. */
  function thread(list) {
    var html = '';
    for (var i = 0; i < list.length; i++) {
      var b = list[i];
      html += '<div class="cm' + (b.d ? ' nest' : '') + (b.head ? ' first' : '') + (b.k === 'code' ? ' code' : '') +
        '" style="margin-left:' + (40 + b.d * 34) + 'px">' +
        (b.head ? '<div class="by">' + esc(b.by) + ' · ' + ago(b.at) + '</div>' : '') + esc(b.t) + '</div>';
    }
    return html || '<div class="empty">No comments yet.</div>';
  }

  function saved(items) {
    var html = '';
    for (var i = 0; i < items.length; i++) {
      var it = items[i], bits = [it.site, it.day];
      if (it.page > 0 && !it.unread) { bits.push('page ' + (it.page + 1)); }
      html += '<div class="row" data-tap="open" data-id="' + esc(it.id) + '"><div class="t">' + esc(it.title) + '</div>' +
        '<div class="s">' + (it.unread ? '<span class="chip">NEW</span>' : '') + esc(bits.join(' · ')) + '</div></div>';
    }
    return html || '<div class="empty">Nothing saved yet. Tap Save while reading a story, or send pages from the Mac with kindle-save.</div>';
  }

  return { ago: ago, plural: plural, stories: stories, blocks: blocks, texts: texts, match: match, failure: failure, thread: thread, saved: saved };
})();
