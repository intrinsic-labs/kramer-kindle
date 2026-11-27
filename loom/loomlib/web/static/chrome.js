/* Shared chrome, with Loom's state and destinations supplied by the controller. */
var LoomChrome = (function () {
  var actions, state = {}, deletion = '', current = 'reader', manifest = { face:'Bookerly', mono:true, immersive:true };
  function row(label, name, value, icon) {
    return {label:label, icon:icon, value:value, chevron:value === undefined, onTap:function () { actions.open(name); }};
  }
  function rows() {
    KitMenu.set([
      row('New tree', 'new', undefined, 'new'), row('New tree from a note', 'notes', undefined, 'notes'),
      row('Open another tree', 'trees', undefined, 'notes'), {gap:true},
      row('Tree map', 'map', undefined, 'notes'), row('Immersive reading', 'immersive', 'Text only', 'face'),
      {gap:true}, row('Model', 'models', state.engine || '', 'settings'),
      row('Settings', 'settings', state.branches === undefined ? '' : state.branches + ' × ' + state.tokens + ' tokens', 'settings'),
      row('System prompt', 'system', state.system ? 'On' : 'Off', 'notes'),
      row('Edit title', 'title', undefined, 'notes'), {gap:true},
      {label:'Delete', value:deletion || 'Part and all below', icon:'delete', keepOpen:true, onTap:actions.remove}
    ], {app:'Loom', close:actions.quit, onLayout:actions.layout});
  }
  function open() { actions.resetDelete(); deletion = ''; rows(); KitMenu.open(); }
  function tap(id) { return function () { actions.command(id); }; }
  function bar(name) {
    var o = {title:state.title || 'Loom', onMenu:open, onTitle:name === 'reader' ? actions.title : null};
    if (name === 'title') { o.title = 'Name this loom'; o.onTitle = null; o.onBack = tap('titleCancel'); o.action = {label:'Save', onTap:tap('titleSave')}; o.onMenu = function () { LoomTitle.close(); open(); }; }
    if (name === 'list') { o.title = document.getElementById('listTitle').textContent; o.onBack = tap('listClose'); }
    if (name === 'card') { o.title = document.getElementById('cardName').textContent; o.onBack = tap('cardBack'); }
    if (name === 'settings') { o.title = 'Settings'; o.onBack = function () { actions.open('more'); }; }
    if (name === 'compose') { o.title = document.getElementById('composeTitle').textContent; o.onBack = tap('composeCancel'); o.action = {label:'Save', onTap:tap('composeSave')}; }
    if (name === 'system') { o.title = 'System prompt'; o.onBack = tap('sysCancel'); o.action = {label:'Save', onTap:tap('sysSave')}; }
    KitBar.set(o);
  }
  function screen(name) {
    current = name; bar(name);
    var b = document.body;
    b.className = b.className.replace(/\s*(loom-away|k-immersive)\b/g, '');
    if (name !== 'reader') { b.className += name === 'immersive' ? ' k-immersive' : ' loom-away'; }
  }
  function init(o) {
    actions = o;
    KitBar.set({title:'Loom', onMenu:open, onTitle:o.title});
    document.querySelector('.k-title').id = 'title';
    KitPrefs.watch(function () { KitMenu.refresh(); });
    KitPages.attach(document.getElementById('story'), {
      onTurn:function (by) { if (by < 0) { LoomReading.prev(); } else { LoomReading.next(); } },
      immersive:manifest.immersive, number:document.getElementById('strip'),
      enabled:function () { return !KitMenu.isOpen() && !LoomTitle.isOpen(); },
      onImmersive:function () { actions.open('immersive'); }
    });
    KitPages.attach(document.getElementById('iStory'), {
      onTurn:function (by) { LoomImmersive.turn(by); },
      immersive:manifest.immersive, number:document.getElementById('iPage'),
      onImmersive:function () { actions.open('reader'); }
    });
    document.addEventListener('keydown', function (e) {
      if (/^(INPUT|TEXTAREA)$/.test(e.target.tagName) && e.keyCode !== 27) { return; }
      KitMenu.keys(e, function () { actions.open('more'); });
    }, false);
    window.addEventListener('resize', function () {
      actions.layout();
      if (/k-immersive/.test(document.body.className)) { LoomImmersive.layout(); }
    }, false);
  }
  return {init:init, open:open, screen:screen, state:function (s) {
    var title = document.getElementById('title');
    if (current === 'reader' && title.textContent !== s.title) { title.textContent = s.title; }
    var menuChanged = state.engine !== s.engine || state.branches !== s.branches || state.tokens !== s.tokens || state.system !== s.system;
    var busy = !!(s.busy || s.status), wasBusy = /\bloom-busy\b/.test(document.body.className);
    state = s;
    if (busy !== wasBusy) {
      document.body.className = document.body.className.replace(/\s*loom-busy\b/g, '') + (busy ? ' loom-busy' : '');
      actions.layout();
    }
    if (KitMenu.isOpen() && menuChanged) { rows(); }
  }, deletion:function (text) { deletion = text; rows(); }};
})();
