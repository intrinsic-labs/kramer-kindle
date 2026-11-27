/* Mockup helper: the page behind an open menu must never show a partial line. Grows the menu's
   bottom padding until its rule falls between two lines of the text inside `sel`. */
function snapMenu(sel) {
  var menu = document.querySelector('.menu'), rows = menu.querySelector('.rows'), root = document.querySelector(sel);
  var pad = parseInt(rows.style.paddingBottom || '16', 10), n, mb, walker, node, rs, i, r, grow, range;
  for (n = 0; n < 12; n++) {
    mb = menu.getBoundingClientRect().bottom; grow = 0;
    walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, null, false);
    while ((node = walker.nextNode())) {
      if (!/\S/.test(node.nodeValue)) { continue; }
      range = document.createRange(); range.selectNodeContents(node);
      rs = range.getClientRects();
      for (i = 0; i < rs.length; i++) {
        r = rs[i];
        if (r.width > 0 && r.top < mb && r.bottom > mb - 4 && r.bottom + 6 - mb > grow) { grow = r.bottom + 6 - mb; }
      }
    }
    if (grow <= 0) { break; }
    pad += Math.ceil(grow); rows.style.paddingBottom = pad + 'px';
  }
}
