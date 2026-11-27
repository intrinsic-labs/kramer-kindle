/* Synthetic data for emulator comparisons; never sent to a Notes helper. */
(function () {
  var texts = [
    ['A long week, written slowly (sample)', 'The week began the way most of them do, with a list that was too long…', ['sample']],
    ['Notes on a slow reading (sample)', '## Why read slowly', ['sample', 'study']],
    ['Packing and errands (sample)', '## Before the trip', ['sample', 'lists']],
    ['this', 'ks ather tez', []], ['this is a test', ' ', []]
  ], notes = [], i, original = Kit.call;
  for (i = 0; i < texts.length; i++) {
    notes.push({ id:'sample-' + i + '.md', title:texts[i][0], line:texts[i][1], tags:texts[i][2], folder:'', at:1795017600 });
  }
  Kit.call = function (method, path, body, done) {
    if (method === 'GET' && path.indexOf('/api/notes') === 0) { done({ notes:notes }); }
    else if (method === 'GET' && path === '/api/shelves') { done({ all:5, folders:[], loose:5, tags:[{tag:'lists',count:1},{tag:'sample',count:3},{tag:'study',count:1}], backup:null }); }
    else { original.apply(Kit, arguments); }
  };
  List.open();
})();
