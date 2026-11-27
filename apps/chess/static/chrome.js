/* Chess preferences stay in Prefs and use the guarded game handlers. */
(function () {
  function openMenu() {
    var p = Prefs.get(4) || { solo:false, black:false, turning:true, level:0 };
    var levels = ['Easy', 'Medium', 'Hard', 'Expert'];
    function toggle(label, choices, value, tap) {
      return { label:label, choices:choices, value:value, onChoose:function (v) {
        if (v !== value) { Kit.fire(tap); } openMenuRows();
      } };
    }
    function openMenuRows() { KitMenu.close(); openMenu(); }
    var rows = [toggle('Players', ['Two', 'Kindle'], p.solo ? 'Kindle' : 'Two', p.solo ? 'two' : 'solo')];
    if (p.solo) {
      rows.push(toggle('Your side', ['White', 'Black'], p.black ? 'Black' : 'White', 'side'));
      rows.push({label:'Difficulty', choices:levels, value:levels[p.level], onChoose:function (v) {
        var n = (levels.indexOf(v) - p.level + 4) % 4;
        while (n--) { Kit.fire('level'); } openMenuRows();
      }});
    } else { rows.push(toggle('Turn board', ['Off', 'On'], p.turning ? 'On' : 'Off', 'side')); }
    KitMenu.set(rows, {app:'Chess', close:Kit.quit, snap:'#board tr'}); KitMenu.open();
  }
  KitPrefs.watch(function () { if (KitMenu.isOpen()) { KitMenu.refresh(); } });
  KitBar.set({title:'Chess', onMenu:openMenu});

document.addEventListener('keydown', function (e) { KitMenu.keys(e, openMenu); }, false);

})();
