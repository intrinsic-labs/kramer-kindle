/* Reader on the Kindle: Hacker News and saved pages. */
(function () {
  Kit.start(8380);
  Kit.onShow(function () { Kit.refresh(); Reading.refresh(); Saved.refresh(); });
  Kit.seed('/api/news');      /* the front page as it last was is up the moment the app opens, before the helper has started */
  Shell.start(); Chrome.start(); Touch.start(); Sheet.start(); News.start(); Reading.start(); Comments.start(); Saved.start();
  Kit.on('tab', function (t) { if (t.getAttribute('data-tab') === 'saved') { Saved.open(); } else { News.open(); } });
  Kit.on('quit', Kit.quit);
  /* RELAY_START (or #saved in a desktop browser) opens that tab first */
  var first = location.hash ? location.hash.slice(1) : (typeof RELAY_START === 'undefined' ? '' : RELAY_START);
  if (first === 'saved') { Saved.open(); } else { News.open(); }
})();
