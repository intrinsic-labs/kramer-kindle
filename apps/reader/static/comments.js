/* A Hacker News thread, paged. */
var Comments = (function () {
  var back = null, article = null;

  function open(s, backFn, articleFn) {
    back = backFn; article = articleFn;
    Shell.go();
    Kit.load('/api/comments?hn=' + s.id, function (d, again) {
      if (again === true && Shell.page() > 0) { return; }      /* a newer thread is not drawn under him once he is reading */
      var more = d.shown < d.count ? ' · first ' + d.shown + ' shown' : '';
      Shell.paint({ title: d.title || s.title, sub: Screens.plural(d.count, 'comment') + ' · ' + Screens.plural(d.points, 'point') + more,
                    html: Screens.thread(d.blocks), bar: 'talkBar', tab: 'news', small: true, keep: again === true, reads: true });
    });
  }

  function start() {
    Kit.on('talkBack', function () { back(); });
    Kit.on('talkArticle', function () { article(); });
  }
  return { open: open, start: start };
})();
