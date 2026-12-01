# Shared Kindle kit

`kit.js` and `kit.css` remain the compatible base for every app. The opt-in language
layer implements the shared design language; Home, Notes, Bible, Reader, the four web games use it.
It uses ES5, mouse events and absolute/float layout for WebKit 534. Bookerly and Amazon
Ember are system fonts, named with fallbacks, never bundled.

Link `lang.css`, then load the generated `kit-prefs.js`, `kit-icons.js`, `kit-menu.js`
`kit-pages.js`, `kit-tabs.js` and `kit-card.js` after `kit.js`; link `kit-card.css` too. `bin/deploy` copies their sources from this directory;
the destination prefixes avoid existing apps' private script names. Generated copies
and `icons/` are ignored. Refresh these files locally before running an app without deploy.
Existing committed `kit.js`/`kit.css` copies keep their existing workflow.

```js
KitBar.set({ title: 'Notes', onMenu: openMenu, onBack: backToList });
KitMenu.set([
  { icon: 'notes', label: 'All notes', value: 5, onTap: openAll },
  { section: 'Reading' },
  { icon: 'text-size', label: 'Size', choices: ['S', 'M', 'L'], value: 'M', onChoose: size },
  { label: 'Search', chevron: true, onTap: search }
], { app: 'Notes', close: Kit.quit, onLayout: layout });
KitMenu.open();
KitPages.attach(page, { onTurn: turn, immersive: false });
KitPrefs.watch(function () { KitMenu.refresh(); });
```

`KitMenu.close()`, `isOpen()`, `turn(by)`, `move(by)` and `pick()` let the app keep
its keyboard routing. Rows also accept `{gap:true}`. Close is appended after a gap
on page one even when the menu overflows; tap its number or swipe for later pages.
Landscape uses the same sizes in a 690px right drawer, with its rule on the left
and the page reflowed into the left half. Give content `.k-page` and its number
`.k-page-number`; `onLayout` recuts content after the drawer changes the measure.
Portrait rules are padded past an underlying text line when needed.
Resize notifications for dimensions already laid out leave keyboard selection intact.

`KitIcons.src(name)` follows the registry in the approved design. Menu icons follow
`KitPrefs.get('icons')` (off by default). `KitPrefs.set('icons', true)` updates the cache
immediately and sends the setting to the [loopback store](../../docs/device.md#flag-files).
Loads never delay paint; failed or timed-out requests retain the last cache. Apps use
`KitPrefs.watch(fn)`, which loads now and again each time the page returns to the front, so a
setting changed in Home's Settings reaches a retained app when it resumes.

`KitPages` calls `onTurn(-1|1)` for the outer thirds or a fast horizontal swipe. Links,
buttons and `data-tap` controls keep their taps; holds and short text drags do nothing.
`immersive:true` lets the page number toggle `.k-immersive` on the body; the app can
supply `number` and `onLayout`, and owns its content layout in that mode. `attach`
returns `detach()` for disposable screens.

Reading apps can pass `columns: function () { return KitPages.columns(box); }` to
`Kit.pager` alongside `split:true`. It fills one column in portrait or a drawer,
two in landscape, and turns a whole spread. `firsts()` returns the original block
at the start of each visible column, for repeated table headers. `first()` and
`seek()` still use original block indexes, so saved reading positions survive reflow.

`KitBar` shows left Back only with `onBack`; call `set` on each screen change and
omit or null it on root screens. Back never quits. The right-hand ☰ toggles to ×
in place; an app action sits immediately to its left, with a separate tap area.
Pass `onMenu:false` for a screen such as Home Settings that has no menu.
`KitBar` accepts `onTitle` for title navigation. An Aa sheet uses
`KitMenu.set(rows, {anchor:'action', close:false, onLayout:layout})`: Aa becomes ×
in place, ☰ stays available for navigation, and this type-only sheet omits the app
Close row. The navigation menu retains the automatic Close row. `onClose` runs
when the menu closes; Bible uses it to suppress a second click after dismissal.
`KitPages.attach` also accepts `enabled()` to guard overlays and `onImmersive()`
when the app owns persistent immersive state. Omit immersive for Bible.
A row with `keepOpen:true` runs its action without dismissing the menu (Bible's
bookmark feedback); call `refresh()` after changing its label.

Standard buttons use `.k-btn` for plain, `.k-btn.k-outline` for an outline, or
`.k-btn.k-filled` for the screen's one main action. They share Ember caps and the
minimum hit height; plain and outline invert only while pressed. A table-cell
control keeps `display:table-cell` and may clear the default minimum width to fit
its column. Use `.k-ch` / `.k-ch.on` for persistent choices, with `.k-first` on the
first block. An action's pressed state is separate from a choice's saved state.
`tests/buttons.test.js` checks button metrics and press/release behavior;
`tests/fixtures/buttons.html` is the kit version of specimen 11.

`KitMenu.keys(event, openMenu)` returns true and prevents the default when it takes
MENU (77/93) or, while open, Esc, ↑/↓, Enter or ←/→. It returns false for
other keys; while closed, Esc calls the current bar’s `onBack` when present.
Call it after the app's input and
modal guards; keep extra shortcuts such as Space paging in the app.

`KitTabs` draws one bottom row of destinations, following the shared Icons setting:
words with an underline when off (A), icons over words with a filled icon and bold selected label
when on (B). Each column is a full-height tap target. `select(id)` only moves the
mark (using `<icon>-fill` when registered, otherwise the outline); the app chooses when navigation succeeds. IDs remain available as `tab-<id>`
for `Kit.press`, including navigation from menu rows.

```js
KitTabs.set({
  tabs: [
    {id:'today', label:'Today', icon:'sun', onTap:openToday},
    {id:'week', label:'Plan', icon:'calendar-days', onTap:openWeek}
  ],
  on: 'today',
  onLayout: layout
});
KitTabs.select('week');
KitPrefs.watch(function () { KitTabs.refresh(); KitMenu.refresh(); });
```

`refresh()` redraws only when Icons changes. It sets `.k-tabs-with-icons` on the
body before `onLayout`, so an app can adjust its content and page-number offsets
before repagination. Leave space for the number even on a single page. The shared
row is inset 32px and 24px above the bottom; it is 96px tall in A, 112px in B.
Landscape hides it while `.k-menu-open` is set; `.k-page-number` centres in the
remaining left pane. An app can retain page arrows when it has no other page-turn
binding; reading screens with KitPages show the lone number.

## Controls card

`card.js` and `card.css` ship as `kit-card.js` and `kit-card.css`. Load the script
immediately after `kit.js`, before app event handlers. It mounts its own modal;
F9 (keysym `F9`, keyCode 120) toggles it, × / scrim / Esc close it. While closed,
ordinary keys and gestures pass through (including old WebKit character-code 120, lowercase x); while open, captured events cannot turn
the page, type or play the game underneath. It leaves the page mounted and restores
editor focus on dismissal. No reflow, navigation or animation is needed.

The transport is Home's existing cache-busted, timeout-guarded GET to 8382;
no relay key is read or constructed here (that still belongs only in `kit.js`).
Unknown control state asks for a refresh instead of guessing a radio toggle.
Controls refresh when opened; closed non-Home apps make no controls requests.
Home supplies launcher-only hooks through `KitCard.start({home:true, ...})` in
its `controls.js`; other apps start automatically. Home keeps Settings and Rotate;
other apps omit both and widen Front light. `KitCard.isOpen()` exposes modal state.
The [three dots in the chevron's place](../../device/home/chevron/README.md) send the same F9 without
bringing Home forward. Tests: `tests/card.test.js`, and `tests/card-case.js` within
each app's language suite (including Loom and all four games).

App registration generates `kit.js` from the port configuration and `kit-source.js`.
Edit `kit-source.js` for kit behaviour, then regenerate and refresh the copies:
[app registration](../README.md#adding-an-app).
