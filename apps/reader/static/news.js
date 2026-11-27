/* The Hacker News front page. */
var News = (function () {
  var data = null, mem = 0;

  /* The same stories in the same order: a refresh that only moved the points and counts is not worth a repaint. */
  function same(a, b) {
    if (!a || a.length !== b.length) { return false; }
    for (var i = 0; i < a.length; i++) { if (a[i].id !== b[i].id) { return false; } }
    return true;
  }

  function show(d, again, restore) {
    if (again === true && data && same(data.stories, d.stories)) { data = d; return; }
    data = d;
    Shell.paint({ title: 'Hacker News', html: Screens.stories(d.stories), bar: 'tabs', tab: 'news',
                  keep: again === true, go: (!again && restore) ? mem : undefined });
  }
  function open(fresh, restore) { Shell.go(); Kit.load('/api/news', function (d, again) { show(d, again, restore); }, fresh === true); }
  function back() { open(false, true); }

  function start() {
    Kit.on('newsRefresh', function () { mem = 0; open(true); });
    Kit.on('story', function (t) {
      mem = Shell.page();
      Reading.story(data.stories[parseInt(t.getAttribute('data-i'), 10)], back);
    });
    Kit.on('talk', function (t) {
      mem = Shell.page();
      var s = data.stories[parseInt(t.getAttribute('data-i'), 10)];
      Comments.open(s, back, function () { Reading.story(s, back); });
    });
  }
  return { open: function () { mem = 0; open(false, false); }, back: back, start: start };
})();
