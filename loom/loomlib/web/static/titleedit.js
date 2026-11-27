/* Tapping the title opens a field below KitBar; Back cancels and Save applies it. The title is the loom's file name:
   the helper tidies it, refuses one already used, and says why in the line under the field. */
var LoomTitle = (function () {
  function el(id) { return document.getElementById(id); }
  return {
    open: function (title) {
      document.body.className += ' title-edit';
      el('titleEdit').className = '';
      el('titleBox').value = title;
      el('titleNote').textContent = 'Name this loom';
      LoomChrome.screen('title');
      el('titleBox').focus();
    },
    close: function () {
      el('titleBox').blur();
      el('titleEdit').className = 'hidden';
      document.body.className = document.body.className.replace(/\s*title-edit\b/g, '');
      LoomChrome.screen('reader');
    },
    isOpen: function () { return el('titleEdit').className === ''; },
    text: function () { return el('titleBox').value; }
  };
})();
