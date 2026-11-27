/* The moon tonight: how far through its month it is, its name, and a drawing
   of it on a canvas: a thin ring with one part filled in ink. On a light page
   the ink is the moon's shadow; in Dark the display is inverted, so the ink
   is the lit part and shows white. Mean
   lunar month from a known new moon; good to a few hours, which is plenty. */
var Moon = (function () {
  var MONTH = 29.530588853, NEW = Date.UTC(2000, 0, 6, 18, 14) / 86400000;
  var NAMES = ['New moon', 'Waxing crescent', 'First quarter', 'Waxing gibbous', 'Full moon', 'Waning gibbous', 'Last quarter', 'Waning crescent'];
  function phase(date) {      /* 0 new, 0.5 full, towards 1 new again */
    var p = ((date.getTime() / 86400000 - NEW) % MONTH) / MONTH;
    return p < 0 ? p + 1 : p;
  }
  function name(p) {            /* the four named moments last about two days; between them it is a crescent or gibbous */
    var q = p * 4, near = Math.round(q);
    return Math.abs(q - near) < 0.14 ? NAMES[(near % 4) * 2] : NAMES[Math.floor(q) * 2 + 1];
  }
  function draw(canvas, p, inkLit) {
    var c = canvas.getContext('2d'), R = canvas.width / 2 - 4, lit = (1 - Math.cos(2 * Math.PI * p)) / 2;
    var bulge = Math.abs(1 - 2 * lit);                     /* the terminator: an ellipse this wide */
    c.clearRect(0, 0, canvas.width, canvas.height);
    c.save();
    c.translate(canvas.width / 2, canvas.height / 2);
    c.lineWidth = 3; c.strokeStyle = '#000'; c.fillStyle = '#000';
    c.beginPath(); c.arc(0, 0, R, 0, 2 * Math.PI, false);
    c.fillStyle = '#fff'; c.fill(); c.stroke(); c.fillStyle = '#000';
    if (!inkLit) { p = (p + 0.5) % 1; lit = 1 - lit; }      /* the shadow is the lit part of the opposite phase */
    if (lit > 0.005) {
      if (p > 0.5) { c.scale(-1, 1); }                     /* waning: lit on the left */
      c.beginPath();
      c.arc(0, 0, R, -Math.PI / 2, Math.PI / 2, false);   /* the lit limb, top to bottom on the right */
      c.save(); c.scale(bulge < 0.001 ? 0.001 : bulge, 1);
      c.arc(0, 0, R, Math.PI / 2, -Math.PI / 2, lit < 0.5); /* back up: through the lit side for a crescent, the far side when gibbous */
      c.restore();
      c.fill();
    }
    c.restore();
  }
  return { phase: phase, name: name, draw: draw };
})();
