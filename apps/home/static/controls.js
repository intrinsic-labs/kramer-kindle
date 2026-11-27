/* Launcher-only hooks for the shared controls card. */
var Controls = (function () {
  /* A card edge must not slice a Home name after the moon layout moves.
     Leave the card geometry alone; background words step aside as whole lines. */
  function backdrop(open) {
    var lines = document.querySelectorAll('#shelf .line, #top .when, #top .over'), box = Kit.$('controls').getBoundingClientRect(), cloud = Kit.$('frontcloud'), i, r;
    if (cloud) { cloud.className = 'cloud fr' + (open && !Turn.wide() ? ' card-hidden' : ''); }
    for (i = 0; i < lines.length; i++) {
      r = lines[i].getBoundingClientRect();
      lines[i].style.visibility = open && r.left < box.right && r.right > box.left && r.top < box.bottom && r.bottom > box.top ? 'hidden' : '';
    }
  }
  function start(run, heard) {
    Settings.start(run);
    KitCard.start({ home: true, changed: heard, backdrop: backdrop,
      settingsDraw: Settings.draw, settings: Settings.show,
      rotate: function () { Kit.fire('turn'); } });
  }
  return { start: start, refresh: KitCard.refresh, ask: KitCard.ask, draw: KitCard.draw,
    state: KitCard.state, light: KitCard.light, set: KitCard.set, backdrop: KitCard.backdrop };
})();
