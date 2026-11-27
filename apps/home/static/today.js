/* Today's date in the words the looks use. Looked at just after midnight and
   whenever the page comes back in front; `changed` is called only when the day
   changes, so the page is touched once a day. A timer may not count the hours
   the Kindle sleeps, so it is never set for more than ten minutes: a page woken
   the next morning shows the new day within that, even with no focus event. */
var Today = (function () {
  var DAYS = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'];
  var MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
  var MOST = 600000, shown = '', timer = null;
  function now() {
    var d = new Date();
    return { date: d, day: DAYS[d.getDay()], short: DAYS[d.getDay()].slice(0, 3), month: MONTHS[d.getMonth()], n: d.getDate(), year: d.getFullYear() };
  }
  function untilMidnight() {
    var d = new Date(), next = new Date(d.getFullYear(), d.getMonth(), d.getDate() + 1);
    return Math.min(next.getTime() - d.getTime() + 1000, MOST);
  }
  function start(changed) {
    function look() {
      var t = now(), key = t.year + ' ' + t.month + ' ' + t.n;
      clearTimeout(timer);
      timer = setTimeout(look, untilMidnight());
      if (key !== shown) { shown = key; changed(t); }
    }
    look();
    window.addEventListener('focus', look, false);
    document.addEventListener('webkitvisibilitychange', look, false);
  }
  return { start: start, now: now };
})();
