/* Game navigation uses the existing play handlers. */
(function () {
  function openMenu() {
    KitMenu.set([{label:'Undo', onTap:function () { Kit.fire('undo'); }}, {label:'New game', onTap:function () { Kit.fire('fresh'); }}], {app:'2048', close:Kit.quit, snap:'#board tr'}); KitMenu.open();
  }
  KitPrefs.watch(function () { if (KitMenu.isOpen()) { KitMenu.refresh(); } });
  KitBar.set({title:'2048', onMenu:openMenu});

document.addEventListener('keydown', function (e) { KitMenu.keys(e, openMenu); }, false);

})();
