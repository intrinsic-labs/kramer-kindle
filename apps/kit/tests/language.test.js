/* Exercise real DOM geometry and pointer propagation; no helper or device is contacted. */
var assert = require('assert'), path = require('path'), cp = require('child_process');
var root = path.resolve(__dirname, '../../..');
var chromium = require('./browser.js').find('kit language');
if (!chromium) { process.exit(0); }
var count = 0;
function check(value, message) { assert.ok(value, message); count++; }
(async function () {
  var browser = await chromium.launch();
  try {
    var page = await browser.newPage({ viewport:{ width:1072, height:1348 } });
    await page.setContent('<style>body{margin:0}#page{position:absolute;top:96px;width:900px;height:1000px}</style><div id="page"><a href="#">Link</a><button>Button</button><span>Text</span><div id="taprow" data-tap="noteOpen" style="position:absolute;left:0;right:0;top:600px;height:100px">Note row</div></div><div class="k-page-number">1 / 3</div>');
    await page.addStyleTag({ path:path.join(root,'apps/kit/lang.css') });
    await page.evaluate(function () { window.KitPrefs = { get:function () { return false; } }; });
    for (var f of ['kit.js', 'icons.js', 'menu.js', 'pages.js']) { await page.addScriptTag({ path:path.join(root,'apps/kit',f) }); }
    await page.evaluate(function () {
      window.chosen = ''; window.closeCount = 0; window.turns = [];
      KitBar.set({ title:'Notes' });
      KitMenu.set([{ icon:'notes', label:'All notes', value:0, onTap:function () { chosen = 'all'; } },
        { section:'Folders' }, { icon:'face', label:'Face', choices:['S','M','L'], value:'M', onChoose:function (v) { chosen = v; } },
        { label:'Search', chevron:true, onTap:function () { chosen = 'search'; } }], { app:'Notes', close:function () { closeCount++; } });
      KitMenu.open();
    });
    check(await page.locator('.k-bar').evaluate(function (e) { return e.offsetHeight === 96; }), 'bar size');
    check(await page.locator('.k-xmark').count() === 1, 'toggle in place');
    check(await page.locator('.k-row').count() === 4, 'all row types and automatic close');
    check(await page.locator('.k-section').textContent() === 'Folders', 'section');
    check(await page.locator('.k-ch.on').textContent() === 'M', 'selected choice block');
    check(await page.locator('.k-row').last().textContent() === 'Close Notes', 'close last on first page');
    check(await page.locator('.k-ico').count() === 0, 'icons default off');
    check(await page.locator('.k-row').first().evaluate(function (e) { return e.querySelector('.k-value').getBoundingClientRect().left - e.querySelector('.k-label').getBoundingClientRect().right >= 72; }), 'visible leader gap holds six dots');
    check(await page.locator('.k-dots').first().textContent().then(function (s) { return s.length >= 6; }), 'minimum dots');
    await page.locator('.k-ch').last().click();
    check(await page.evaluate(function () { return chosen === 'L' && KitMenu.isOpen(); }), 'choose without closing');
    await page.evaluate(function () { KitPrefs.get = function () { return true; }; KitMenu.refresh(); });
    check(await page.locator('.k-ico').count() === 3, 'icons on, including close');
    await page.locator('.k-row').last().click();
    check(await page.evaluate(function () { return closeCount === 1 && !KitMenu.isOpen(); }), 'close handler');
    await page.evaluate(function () {
      var rows = [], i;
      for (i = 0; i < 30; i++) { rows.push({ label:'Row ' + i, value:i }); }
      window.longRows = rows; window.menuLayouts = 0;
      KitMenu.set(rows, { app:'Notes', onLayout:function () { menuLayouts++; } }); KitMenu.open();
    });
    check(await page.locator('.k-menu-number').textContent().then(function (s) { return /^1 \/ [2-9]/.test(s); }), 'portrait overflow split');
    check(await page.locator('.k-row').last().textContent() === 'Close Notes', 'overflow close stays page one');
    check(await page.locator('.k-menu').evaluate(function (e) { return e.getBoundingClientRect().bottom <= innerHeight; }), 'portrait within screen');
    await page.locator('.k-menu-number').click();
    check(await page.locator('.k-menu-number').textContent().then(function (s) { return /^2 /.test(s); }), 'number turns page');
    check(!await page.locator('.k-rows').textContent().then(function (s) { return /Close Notes/.test(s); }), 'close only first page');
    await page.mouse.move(500,200); await page.mouse.down(); await page.mouse.move(300,210); await page.mouse.up();
    check(await page.locator('.k-menu-number').textContent().then(function (s) { return /^3 /.test(s); }), 'menu swipe');
    var layoutsBeforeResize = await page.evaluate(function () { return menuLayouts; });
    await page.setViewportSize({ width:1448, height:972 });
    await page.waitForFunction(function (before) { return menuLayouts > before; }, layoutsBeforeResize, {timeout:5000});
    check(await page.locator('.k-menu').evaluate(function (e) { var r=e.getBoundingClientRect(); return r.width === 690 && r.bottom === innerHeight; }), 'landscape drawer');
    await page.evaluate(function () {
      var p = KitMenu.split(longRows, 690, true, {label:'Close Notes'}), all = [], i;
      for (i=0;i<p.length;i++) { all=all.concat(p[i]); }
      window.partitionOK = all.filter(function (r) { return /^Row /.test(r.label); }).length === 30 && p[0][p[0].length-1].label === 'Close Notes';
      KitMenu.close();
      KitPages.attach(document.getElementById('page'), { onTurn:function (v) { turns.push(v); }, immersive:true });
    });
    check(await page.evaluate(function () { return partitionOK; }), 'partition loses no rows');
    await page.mouse.click(80,500); await page.mouse.click(450,500); await page.mouse.click(850,500);
    check(await page.evaluate(function () { return JSON.stringify(turns) === '[-1,1]'; }), 'thirds and no duplicate synthesized click');
    await page.mouse.move(600,500); await page.mouse.down(); await page.mouse.move(400,505); await page.mouse.up();
    check(await page.evaluate(function () { return turns.join() === '-1,1,1'; }), 'horizontal swipe');
    await page.mouse.move(400,500); await page.mouse.down(); await page.mouse.move(430,505); await page.mouse.up();
    await page.mouse.move(800,500); await page.mouse.down(); await page.waitForTimeout(650); await page.mouse.up();
    await page.locator('button').click(); await page.locator('a').click();
    check(await page.evaluate(function () { return turns.length === 3; }), 'drag, hold, links and buttons preserve taps');
    await page.evaluate(function () { window.rowTaps = 0; document.getElementById('taprow').onclick = function () { rowTaps++; }; });
    await page.mouse.click(700,750);
    check(await page.evaluate(function () { return rowTaps === 1 && turns.length === 3; }), 'interactive row keeps tap');
    await page.mouse.move(700,750); await page.mouse.down(); await page.mouse.move(400,750); await page.mouse.up();
    check(await page.evaluate(function () { return rowTaps === 1 && turns.length === 4 && turns[3] === 1; }), 'swipe over row turns without opening it');
    await page.locator('.k-page-number').click();
    check(await page.locator('body').evaluate(function (e) { return /k-immersive/.test(e.className); }), 'page number hides bar');
    await page.locator('.k-page-number').click();
    check(await page.locator('body').evaluate(function (e) { return !/k-immersive/.test(e.className); }), 'page number restores bar');
    await page.evaluate(function () { document.querySelector('.k-page-number').remove(); var n=document.createElement('div'); n.id='noimmersive'; n.textContent='number'; document.body.appendChild(n); KitPages.attach(document.createElement('div'), { immersive:false, number:n }); n.click(); });
    check(await page.locator('body').evaluate(function (e) { return !/k-immersive/.test(e.className); }), 'manifest disables immersive');
    await page.evaluate(function () {
      KitBar.set({title:'Reader',action:{icon:'text-size',onTap:function(){}}});
      KitMenu.set([{label:'Face',choices:['Cardo','Bookerly'],value:'Cardo'}],{app:'Reader',close:false,anchor:'action'});
      KitMenu.open();
    });
    check(await page.locator('.k-bar .k-act .k-xmark').count() === 1, 'action anchored menu toggles Aa');
    check(await page.locator('.k-burger').count() === 1, 'action menu leaves hamburger alone');
    check(await page.locator('.k-row').count() === 1, 'type-only sheet can omit app close');
    await page.locator('.k-act').click();
    check(await page.locator('.k-aa').count() === 1, 'action close restores Aa');
    await page.evaluate(function () {
      KitMenu.close();
      var box=document.createElement('div'), html='', i;
      box.id='columns'; box.style.cssText='position:absolute;top:96px;left:0;width:1448px;height:700px;overflow:hidden';
      for(i=0;i<14;i++){html+='<div style="height:100px">Block '+i+'</div>';}
      box.innerHTML=html;document.body.appendChild(box);
      window.colPager=Kit.pager(box,null,null,{columns:function(){return KitPages.columns(box);}});
      colPager.layout(false);
    });
    check(await page.evaluate(function(){return colPager.firsts().join() === '0,6';}), 'spread starts at both columns');
    check(await page.locator('#columns').evaluate(function(e){return e.children[6].style.left==='724px' && e.children[6].style.top==='0px';}), 'second column fills from its top');
    await page.evaluate(function(){colPager.next();});
    check(await page.evaluate(function(){return colPager.first()===12;}), 'turn advances a whole spread');
    await page.evaluate(function(){var b=document.getElementById('columns');b.style.width='758px';colPager.layout(false);});
    check(await page.evaluate(function(){return colPager.firsts().join()==='0';}), 'drawer measure returns to a single column');
    var inside = function(){var b=document.getElementById('columns'),r=b.getBoundingClientRect(),k=b.children[0].getBoundingClientRect();return k.left>=r.left+100 && k.right<=r.right-39;};
    await page.evaluate(function(){var b=document.getElementById('columns'),k=b.children[0];k.style.marginLeft='108px';k.style.marginRight='40px';colPager.layout(false);});
    check(await page.evaluate(inside), 'an indented block (Reader reply) stays inside the page');
    await page.evaluate(function(){var b=document.getElementById('columns');b.style.width='1448px';colPager.layout(false);});
    check(await page.evaluate(function(){var b=document.getElementById('columns'),k=b.children[0].getBoundingClientRect();return k.right<=b.getBoundingClientRect().left+724;}), 'an indented block stays inside its column');
    await page.evaluate(function(){var b=document.getElementById('columns'),k=b.children[0];k.style.marginLeft='';k.style.marginRight='';b.style.width='758px';colPager.layout(false);});
    /* Reader's comment: padding, a 34px who-line over 44px text. Cut with and without columns (which make it
       border-box), each piece ends between two lines and the pieces add up to the block, nothing clipped. */
    var cutWell = function (cols) {
      var b=document.createElement('div');b.style.cssText='position:absolute;top:96px;left:0;width:1072px;height:3000px;overflow:hidden';
      b.innerHTML='<div style="padding:14px 0;font-size:34px;line-height:44px"><div style="line-height:34px">who · when</div>'+new Array(40).join('A reply long enough to be cut into pieces. ')+'</div>';
      document.body.appendChild(b);var whole=b.children[0].offsetHeight;
      Kit.pager(b,null,null,cols?{split:true,columns:function(){return 1;}}:{split:true}).layout(false);
      var pieces=b.children,ok=pieces.length>2,sum=0,i;
      for(i=0;i<pieces.length;i++){sum+=pieces[i].offsetHeight;if(i<pieces.length-1){ok=ok&&(pieces[i].offsetHeight-(i?0:48))%44===0;}}
      document.body.removeChild(b);return ok&&sum===whole;
    };
    check(await page.evaluate(cutWell,false), 'a cut comment ends each piece between lines, nothing clipped');
    check(await page.evaluate(cutWell,true), 'the same in the column pager (border-box pieces)');
    await page.evaluate(function(){
      KitMenu.set([{label:'Bookmark',keepOpen:true,onTap:function(){chosen='bookmark';}}],{app:'Bible'});KitMenu.open();
    });
    await page.locator('.k-row').first().click();
    check(await page.evaluate(function(){return chosen==='bookmark' && KitMenu.isOpen();}), 'bookmark-style action stays open');
    await page.evaluate(function(){KitMenu.close();});
    await page.setViewportSize({width:1072,height:1348});
    await page.evaluate(function(){
      var b=document.getElementById('columns');b.className='k-page';b.style.width='1072px';b.style.height='1100px';
      b.innerHTML='<div style="font-size:40px;line-height:60px">'+new Array(80).join('Long paragraph words for the menu edge. ')+'</div>';
      KitMenu.set([{label:'Text size'},{label:'Face'}],{app:'Reader',close:false,anchor:'action'});KitMenu.open();
    });
    check(await page.locator('.k-menu').evaluate(function(e){return e.getBoundingClientRect().bottom<400;}), 'portrait edge clears one line, not an entire long paragraph');
    await page.evaluate(function () {
      KitMenu.close(); window.menuPicks = 0;
      document.addEventListener('keydown', function (e) {
        KitMenu.keys(e, function () {
          var rows = [{label:'Pick me',onTap:function () { menuPicks++; }}], i;
          for (i=0;i<24;i++) { rows.push({label:'Other '+i}); }
          KitMenu.set(rows,{app:'Keys'}); KitMenu.open();
        });
      }, false);
    });
    await page.keyboard.press('m');
    check(await page.evaluate(function(){return KitMenu.isOpen();}), 'MENU opens through shared handler');
    await page.keyboard.press('ArrowDown');
    await page.evaluate(function () {
      /* A queued viewport resize can arrive after open() already used its size. */
      var e = document.createEvent('Event'); e.initEvent('resize', false, false); window.dispatchEvent(e);
    });
    check(await page.evaluate(function () {
      var row = document.querySelector('.k-selected'); return row && row.textContent === 'Pick me';
    }), 'redundant resize retains keyboard selection');
    await page.keyboard.press('Enter');
    check(await page.evaluate(function(){return menuPicks===1&&!KitMenu.isOpen();}), 'shared down and enter pick');
    await page.keyboard.press('ContextMenu'); await page.keyboard.press('ArrowRight');
    check(await page.locator('.k-menu-number').textContent().then(function(t){return /^2 /.test(t);}), '93 opens and right turns menu');
    await page.keyboard.press('ArrowLeft'); await page.keyboard.press('ArrowUp');
    check(await page.locator('.k-selected').count()===1, 'shared up selects a row');
    await page.keyboard.press('Escape');
    check(await page.evaluate(function(){return !KitMenu.isOpen();}), 'shared escape closes');
    await page.keyboard.press('m'); await page.keyboard.press('m');
    check(await page.evaluate(function(){return !KitMenu.isOpen();}), 'MENU toggles closed');
    console.log('kit language: ' + count + ' checks passed');
  } finally { await browser.close(); }
})().catch(function (e) { console.error(e); process.exit(1); });
