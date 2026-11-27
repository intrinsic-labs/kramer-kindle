/* The page for one model: its name, the facts OpenRouter gives as rows, its
   description, and whether it is the one in use. LoomModel.draw fills the
   page and remembers the model; LoomModel.id() is what "Use this model" sends. */
var LoomModel = (function () {
  var shown = '';
  function el(id) { return document.getElementById(id); }
  function esc(text) { return String(text).replace(/&/g, '&amp;').replace(/</g, '&lt;'); }
  return {
    draw: function (m) {
      var html = '', i;
      shown = m.id;
      el('cardName').textContent = m.name;
      el('cardId').textContent = m.id === m.name || m.id.charAt(0) === '/' ? '' : m.id;
      for (i = 0; i < m.facts.length; i++) {
        html += '<tr><td class="k">' + esc(m.facts[i][0]) + '</td><td>' + esc(m.facts[i][1]) + '</td></tr>';
      }
      el('cardFacts').innerHTML = html;
      el('cardSays').textContent = m.says;
      el('cardUse').textContent = m.current ? 'In use now' : 'Use this model';
      el('cardUse').className = m.current ? 'plain' : 'on';
    },
    id: function () { return shown; }
  };
})();
