/* The system prompt screen: a writing box, On/Off, Starter (puts the loom's
   starter prompt in the box) and Save. Nothing is kept until Save. */
var LoomSystem = (function () {
  var on = false, held = null;
  function el(id) { return document.getElementById(id); }
  function mark() {
    el('sysOn').textContent = on ? 'On' : 'Off';
    el('sysOn').className = on ? 'on' : '';
  }
  return {
    open: function (m) {
      held = m; on = m.on;
      el('sysBox').value = m.text || m.starter;
      el('sysBox').setAttribute('maxlength', m.limit);
      el('sysNote').textContent = m.reaches + ' Up to ' + m.limit + ' characters.' + (m.text ? '' : ' This is the starter; nothing is saved yet.');
      mark();
    },
    flip: function () { on = !on; mark(); },
    starter: function () { if (held) { el('sysBox').value = held.starter; } },
    /* What Save sends. */
    said: function () { el('sysBox').blur(); return { on: on, text: el('sysBox').value }; }
  };
})();
