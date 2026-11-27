/* "Start from a note": the rows of the notes list (the Notes app's titles, newest first, as the helper
   sends them). A row is the title and, lighter, the first words after it. Old-WebKit JavaScript. */
var LoomNotes = (function () {
  function esc(text) { return String(text).replace(/&/g, '&amp;').replace(/</g, '&lt;'); }
  return {
    EMPTY: 'No notes yet',
    rows: function (m) {
      var rows = [], i, n;
      for (i = 0; i < m.rows.length; i++) {
        n = m.rows[i];
        rows.push({ html: '<b>' + esc(n.title) + '</b>' + (n.line ? ' <span class="open">' + esc(n.line) + '</span>' : '') });
      }
      return rows;
    }
  };
})();
