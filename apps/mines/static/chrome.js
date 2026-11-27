/* Menu choices and play-screen blocks share the same game handlers. */
(function () {
  function openMenu() {
    var sizes = ['9×9', '12×12', '16×16'];
    KitMenu.set([
      {label:'Mode', choices:['Dig', 'Flag'], value:/on/.test(Kit.$('flag').className) ? 'Flag' : 'Dig', onChoose:function (v) { Kit.fire(v === 'Flag' ? 'flag' : 'dig'); }},
      {label:'Size', choices:sizes, value:Kit.$('size').querySelector('.on').textContent, onChoose:function (v) { Kit.press(Kit.$('size').children[sizes.indexOf(v)]); }}
    ], {app:'Minesweeper', close:Kit.quit, snap:'#board tr'}); KitMenu.open();
  }
  KitPrefs.watch(function () { if (KitMenu.isOpen()) { KitMenu.refresh(); } });
  KitBar.set({title:'Minesweeper', onMenu:openMenu});

document.addEventListener('keydown', function (e) { KitMenu.keys(e, openMenu); }, false);

})();
