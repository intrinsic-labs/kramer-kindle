/* Notes on the Kindle. */
(function () {
  Kit.start(8381);
  Look.start();
  Shell.start(Shelves.open); Sheets.start(); Editor.start(); Read.start(); List.start(); Shelves.start(); Keys.start();
  Choices.start(function () {
    if (Editor.up()) { Paper.follow(); Paper.fitBox(Kit.$('soft')); }
    if (Read.up()) { Read.relayout(); }
    if (Sheets.up('menu')) { NoteMenu.redraw(); } else { Shell.redraw(); }
  });
  KitPrefs.watch(function () { KitMenu.refresh(); });
  List.open();
})();
