/* Registry names are the design-language contract. Lucide's licence is in icons/. */
var KitIcons = (function () {
  var names = { 'text-size':'text-size', 'close-app':'log-out', face:'type', search:'search', bookmarks:'bookmark',
    underlines:'highlighter', notes:'sticky-note', about:'info', settings:'settings', back:'arrow-left',
    'new':'plus', 'new-folder':'folder-plus', 'delete':'trash', save:'save', share:'send', sync:'cloud-upload',
    tag:'tag', 'verse-numbers':'hash', 'cross-references':'link', 'front-light':'sun', brightness:'sun-dim',
    sun:'sun', 'calendar-days':'calendar-days', 'book-open':'book-open', package:'package', 'list-checks':'list-checks',
    'sun-fill':'sun-fill', 'calendar-days-fill':'calendar-days-fill', 'book-open-fill':'book-open-fill',
    'package-fill':'package-fill', 'list-checks-fill':'list-checks-fill',
    wifi:'wifi', bluetooth:'bluetooth', airplane:'plane', dark:'moon', 'stay-awake':'coffee', rotate:'rotate-cw' };
  return { src: function (name) { return names[name] ? 'icons/' + names[name] + '.svg' : ''; } };
})();
