/* The categories (apps.js) as the moon draws them: a shelf is a name and its
   tiles. An open category is a shelf of its own apps; categories that are
   folders, side by side in the list, share one shelf with no name, a tile for
   each folder (its name on it, its apps in `folder`), so a folder is never a
   lone tile under a heading that repeats it. The moon draws a shelf with an
   empty name without its heading. */
var Shelves = (function () {
  function view(categories) {
    var out = [], last = null, i, c;
    for (i = 0; i < categories.length; i++) {
      c = categories[i];
      if (!c.folder) { out.push({ name: c.name, tiles: c.tiles }); last = null; continue; }
      if (!last) { last = { name: '', tiles: [] }; out.push(last); }
      last.tiles.push({ name: c.name, folder: c.tiles });
    }
    return out;
  }
  return { view: view };
})();
