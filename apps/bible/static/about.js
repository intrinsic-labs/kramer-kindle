/* About: the ESV's copyright notice and the type credits (the text is in
   index.html). Opens from the menu; the back chevron returns to the page. */
var About = (function () {
  var $ = Kit.$;
  function open() { $('about').className = 'screen'; Reader.chrome({title:'About', onBack:shut, onMenu:Menu.toggle}, 'about'); }
  function shut() { $('about').className = 'screen hidden'; Reader.chrome(); }
  function start() { Kit.on('aboutBack', shut); }
  return { start: start, open: open, shut: shut };
})();
