/* How long a game took: it starts when a cell really opens and stops for good
   when the game ends, so the time does not creep on while the board is looked at. */
var Clock = (function () {
  function make() { return { from: 0, to: 0 }; }
  function start(c, now) { if (!c.from) { c.from = now; } }
  function stop(c, now) { if (c.from && !c.to) { c.to = now; } }
  function text(c, now) {
    var s = Math.round(((c.to || now) - c.from) / 1000), sec = s % 60;
    return Math.floor(s / 60) + ':' + (sec < 10 ? '0' : '') + sec;
  }
  return { make: make, start: start, stop: stop, text: text };
})();
if (typeof module !== 'undefined') { module.exports = Clock; }
