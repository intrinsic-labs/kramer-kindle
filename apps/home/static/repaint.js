/* The page drawn again over a native game's leavings. A game draws on the
   screen behind the window system's back and, on QUIT, puts back the picture
   it found, which may be the empty window the Kindle showed while it opened;
   the window system thinks the launcher still shows and does not draw it.
   device/games/run.sh leaves a mark when a game ends, the controls helper
   passes it on once as `repaint` (device/home/control.sh), and the page is
   hidden for a moment and shown, which makes WebKit paint all of it. */
var Repaint = (function () {
  function heard(state) {
    if (!state || !state.repaint) { return; }
    document.body.style.visibility = 'hidden';
    setTimeout(function () { document.body.style.visibility = ''; }, 60);
  }
  return { heard: heard };
})();
