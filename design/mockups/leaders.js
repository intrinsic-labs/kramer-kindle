/* Mockup helper: dot leaders. Every menu row that has a value, options or a chevron gets a row of periods
   behind it; the label and the value sit on white boxes that hide the dots under them. */
(function () {
  var rows = document.querySelectorAll('.mrow'), i, d, t = '', n;
  for (n = 0; n < 220; n++) { t += '.'; }
  for (i = 0; i < rows.length; i++) {
    if (rows[i].querySelector('.v')) {
      d = document.createElement('span'); d.className = 'dots'; d.appendChild(document.createTextNode(t));
      rows[i].insertBefore(d, rows[i].firstChild);
    }
  }
})();
