/* Connected DOM invalidation model, not a browser timing substitute. Geometry/style
   reads flush only after a connected write; detached clones cannot force layout. */
var vm = require('vm'), fs = require('fs');
module.exports = function (source, specs) {
  var dirty = true, layouts = 0, reads = 0, measured = 0, queue = [], root;
  function attached(n) { while (n) { if (n === root) { return true; } n = n.parentNode; } return false; }
  function write(n) { n.writes = (n.writes || 0) + 1; if (attached(n)) { dirty = true; } }
  function read() { reads++; if (dirty) { layouts++; dirty = false; measured += root.children.filter(function (n) { return n.style.display !== 'none'; }).length; } }
  function node(spec) {
    spec = spec || {}; var n = { children: [], childNodes: [], parentNode: null, textContent: spec.text || 'words', nodeType: 1, attrs: spec.attrs || {}, height: spec.height || 100, nestedRow: spec.nestedRow };
    var cls = spec.cls || 'para';
    Object.defineProperty(n, 'className', { get: function () { return cls; }, set: function (v) { cls = v; write(n); } });
    n.style = new Proxy({}, { set: function (o, k, v) { o[k] = v; write(n); return true; } });
    Object.defineProperty(n, 'offsetHeight', { get: function () { read(); return parseFloat(n.style.height) || n.height; } });
    Object.defineProperty(n, 'clientHeight', { get: function () { read(); return 1214; } });
    Object.defineProperty(n, 'firstChild', { get: function () { return n.children[0]; } });
    Object.defineProperty(n, 'innerHTML', { set: function (html) { JSON.parse(html).forEach(function (s) { n.appendChild(node(s)); }); } });
    n.appendChild = function (c) { if (c.parentNode) { c.parentNode.removeChild(c); } n.children.push(c); n.childNodes.push(c); c.parentNode = n; write(n); return c; };
    n.removeChild = function (c) { write(n); n.children.splice(n.children.indexOf(c), 1); n.childNodes.splice(n.childNodes.indexOf(c), 1); c.parentNode = null; };
    n.cloneNode = function (deep) { var c = node({ height: n.height, cls: cls, attrs: n.attrs, text: n.textContent }); if (deep) { n.children.forEach(function (x) { c.appendChild(x.cloneNode(true)); }); } return c; };
    n.getAttribute = function (k) { return n.attrs[k] || ''; };
    n.getElementsByTagName = function () { return []; }; n.querySelector = function (sel) { return n.nestedRow && /\.row/.test(sel) ? {} : null; };
    n.getBoundingClientRect = function () { read(); return { top: 0 }; };
    return n;
  }
  root = node(); (specs || []).forEach(function (s) { root.appendChild(node(s)); });
  var ctx = { document: { createElement: function () { return node(); } }, window: { getComputedStyle: function () { read(); return { marginTop: '0', marginBottom: '0', paddingTop: '0', paddingBottom: '0', paddingLeft: '0px', paddingRight: '0px', borderTopWidth: '0', borderBottomWidth: '0', lineHeight: '20px', fontSize: '20px' }; } }, setTimeout: function (fn) { queue.push(fn); } };
  vm.createContext(ctx); vm.runInContext(source || fs.readFileSync(__dirname + '/../kit.js', 'utf8'), ctx);
  var label = {}, pager = ctx.Kit.pager(root, label, null, { split: true });
  return { pager: pager, box: root, label: label, tick: function () { if (queue.length) { queue.shift()(); } }, drain: function () { while (queue.length) { queue.shift()(); } },
    stats: function () { return { forced: layouts, geometryReads: reads, measuredVisibleBlocks: measured, inserted: root.children.length }; },
    visible: function () { return root.children.filter(function (n) { return n.style.display !== 'none'; }); } };
};
