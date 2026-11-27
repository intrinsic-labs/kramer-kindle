/* The shared mouse-only thirds/swipe handler owns reading gestures. */
var Touch = (function () {
  function start() {
    KitPages.attach(Kit.$('box'), {
      onTurn:Shell.turn, immersive:true, number:Kit.$('pageLabel'),
      enabled:function () { return !KitMenu.isOpen() && Kit.$('note').className !== ''; },
      onImmersive:function () { if (Shell.reads()) { Shell.setFull(!Shell.full()); } }
    });
  }
  return { start:start };
})();
