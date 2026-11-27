/* Game navigation uses the existing play handlers. */
var Chrome = (function () {
  function openMenu() {
    KitMenu.set([{label:'Levels', chevron:true, onTap:function () { Kit.fire('levels'); }}, {label:'Previous level', onTap:function () { Kit.fire('prev'); }}, {label:'Next level', onTap:function () { Kit.fire('next'); }}], {app:'Sokoban', close:Kit.quit, snap:'#board tr'}); KitMenu.open();
  }
  KitPrefs.watch(function () { if (KitMenu.isOpen()) { KitMenu.refresh(); } });
  function bar(picking) { KitBar.set({title:picking ? 'Levels' : 'Sokoban', onMenu:openMenu, onBack:picking ? function () { Kit.fire('back'); } : null}); }
  bar(false);

document.addEventListener('keydown', function (e) { KitMenu.keys(e, openMenu); }, false);

  return {bar:bar};
})();
