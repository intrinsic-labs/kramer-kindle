# One Kindle: the design language

[Specimens](mockups/) preserve prototype stages; some predate the final bar and drawer
decisions below. They are design references, not device verification. The Bible frames
reference local, ignored `content/bible.js`; licensed text is not included. Optional
local fonts are ignored too; other hosts use the declared fallback faces.

The platform’s design decisions:

- **Home:** the moon launcher only, with cloud A (one cloud behind the moon, one in front). The other launcher looks are retired. KOReader is gone from the system.
- **The three-dot card stays as today's card.** Its one change is that LOOK becomes **FRONT LIGHT** (off, or on at the last brightness), and KINDLE SETTINGS becomes **SETTINGS**, which opens the full-screen Settings (specimen `15`). Settings ends with a row into Amazon's own settings.
- **Icons are a setting.** Menus look the same with or without icons. Settings has an **Icons** on/off row, which applies to every app's menus. The default is off (the dot leaders carry the rows). The icon registry still names every action, so turning icons on is consistent across apps.
- **Three dots replace the status bar's chevron** and open the shared controls over the current kit app, without switching to Home. Other apps get Amazon's brightness card for now (see the control card section).

The quiet look in Notes, the reworked Bible menu, Reader and Loom's compact bar becomes the system. Two things change across the board:
- the mono face is for apps that show code or conversation, such as Loom and the terminal; extra apps may opt in via the manifest's `mono` field
- the bordered, black-fill style of Home and the games moves to match the rest

## Type

| Role | Face | Size and setting | Fallback outside the Kindle |
|---|---|---|---|
| Reading (body text, menu rows, titles) | **Bookerly**, the Kindle's own book face. Cardo is the one alternative, under **Face** in each reading app. | Body: the app's S/M/L/XL. Menu rows: 40px. Titles: 44px. | Georgia, serif |
| Interface (labels, buttons, page numbers, choices) | **Amazon Ember**, the Kindle's own system face (as SF is on iOS) | Labels: 24px regular, uppercase, letter-spacing 0.12em. Buttons: 26px, the same setting. Page number: 24px. | Helvetica, Arial, sans-serif |
| Code and conversation | Departure Mono | Apps that show code or conversation, such as Loom and the terminal; extra apps opt in via the manifest’s `mono` field | monospace |

- No bold anywhere in the interface, except a title the app needs to stand out.
- Bookerly and Ember live on the Kindle. The public kit names them with fallbacks and never ships them. Only OFL faces (Cardo, Departure Mono) are bundled.

## Chrome

- **The top bar** is the same 96px in every app:
  - at the left, **Back** only when there is an in-app screen to return to: a CSS chevron ‹ in a 34px box, made of two 3px strokes, with the left 140px as its tap area. Otherwise the corner is empty; Back never closes an app
  - the title, in the reading face, **centred on the screen**
  - at the right, **☰/×**, inset 32px, with the right 140px as its tap area: two crisp 34px lines, 3px thick, with an 11px gap. One app action at most sits immediately to its left, with its own non-overlapping tap area. The text-size action is the standard **Aa icon**: two serif A's side by side, a small one (26px) then a large one (42px), drawn in the reading face (Bookerly, Georgia fallback), never a caps label
  - no rule under it
- **The bottom:** reading screens show only the page number, centred.
- **App tool bars** (Loom's generate/write, game controls) sit at the bottom, above the page number. The top bar keeps Back, the centred title, one action and the right-hand menu.
- Spacing separates things, and lines are rare. The only rules are:
  - the 2px line along the bottom of a portrait menu or the left edge of a landscape drawer
  - the selection blocks (below)
  - the hold popover's border
  - borders on outline buttons (games, Home)
  - a table's horizontal rules, 1px (below)

Back owns the left corner; the menu and its closing × move together to the right. Close <App> remains the last menu row.

## Tab bar

The shared Icons setting chooses the treatment: A when icons are off, B when they
are on. Apps use either look without a second setting.

- **A, words only:** five equal columns inset 32px, 96px tall, Ember caps 24px.
  The chosen word has a centred 96×5px black underline, 12px above the row's bottom.
  No boxes or borders.
- **B, icons over words:** the same columns, 112px tall, 44px Lucide icons over
  Ember caps 20px words, black on white. The chosen icon is filled and its word
  is bold at the same size; the others use outline icons and regular words.
- The entire column is tappable. Both rows sit 24px above the screen's bottom.
- The 24px Ember page number sits alone, centred above the tabs, with its line's
  space reserved when there is one page. Tabbed apps use KitPages outer-third taps
  and horizontal swipes, with no page arrows; day/week arrows remain in an app’s header when present.
  Screens without those tools bring the page up to 32px below the subtitle.
- In landscape the tabs span the page and hide while the right menu drawer is
  open; the page number moves into the left pane.

Example tab registry names are `sun`, `calendar-days`, `book-open`, `package`,
and `list-checks`; each app supplies its destination labels.

## The menu

- **The ☰ toggles to ×.** Tap ☰ to open; it turns into a × **in the same spot** (the right of the head). Tap the × to close, or tap outside the menu. Back and the app action are hidden while the navigation menu is open. In Reader's Aa sheet, Aa toggles to × in its action position left of ☰; ☰ stays ☰.
- **Shape:** it drops from the top over the page, full width, white, with a 2px rule along its bottom edge. Its head row is the top bar itself.
- **Rows:**
  - when icons are on (the Settings row **Icons**; off by default), a row starts with its **icon** (registry below), 40px; then the label in the app's reading face (Bookerly by default; the Bible keeps Cardo), 40px
  - its value, options or a › chevron sits on the right, joined to the label by **dot leaders** (below)
  - choices are **blocks** (below)
- **Page 1 always ends with "Close <App>"** (icon `close-app`), after a gap. Anything beyond one screen goes on page 2, reached by a swipe or a tap on the menu’s "1 / 2" page number.

### Dot leaders

Between a row's label and its value, options or chevron, a row of small periods runs across, like a table of contents. Rows with a chevron get leaders too, since they read as a contents list. A row with nothing on the right (Close <App>) has none. The periods are Ember 24px, black, about 0.45em apart, and sit on the baseline.

**Technique (ES5, WebKit 534):** the row is `position: relative; overflow: hidden`. The kit inserts one absolutely positioned `<span class="dots">` holding a long run of "." (a few hundred), `white-space: nowrap`, `overflow: hidden`, `letter-spacing: .22em`, behind the content. The label and the value each get `background: #fff`, a higher `z-index` and about 14px of padding on the gap side, so they hide the dots beneath them and the leader appears only in the gap. Dots start at the same x in every row, so they line up down the menu. CSS: `.mrow .dots` in `design/mockups/language.css`; helper `leaders.js`.

### Selection: blocks

Every choice is an empty 2px box with Ember caps inside. The chosen one is a **solid black box with white text** (chosen over mid-grey, which dithers on e-ink). Boxes are 54px tall, 12px apart. The same blocks serve menus, Minesweeper's Dig/Flag and board size, and any other choice. CSS: `.ch` and `.ch.on` in `design/mockups/language.css`. Destination tabs have their own selection treatment (see Tab bar); other underlines mark the text a hold acts on.

### Icons

When icons are on, every menu row has one. Set: **Lucide** (ISC licence, free to ship), vendored in `design/mockups/icons/` with `LICENSE-Lucide`; 40px, stroke 1.2 of 24 so it draws 2px, black. Specimen: `12-icons`. **One name, one icon, in every app.** An app asks for an icon by registry name and never draws its own.

| Name | Icon | Used for |
|---|---|---|
| close-app | log-out | Close <App> |
| text-size | our own glyph: small serif A + large serif A (same as the Aa action) | Text size |
| face | type | Face, Font |
| search | search | Search |
| bookmarks | bookmark | Bookmark here |
| underlines | highlighter | Underlines & notes |
| notes | sticky-note | All notes |
| about | info | About |
| settings | settings | Settings |
| back | arrow-left | Back one screen |
| new | plus | New note, new tree |
| new-folder | folder-plus | New folder |
| delete | trash | Delete |
| save | save | Save |
| share | send | Send, share |
| sync | cloud-upload | Back up, sync |
| tag | tag | #tag lists |
| verse-numbers | hash | Verse numbers |
| cross-references | link | Cross-references |

New names are added here first, then to the kit.

## Gestures

The Kindle's browser (WebKit 534) has no touch events, so every gesture is built from mouse events.

- **Tap the thirds:** on any reading screen, a tap in the left third goes back a page, in the right third goes on. The middle third does nothing.
- **Swipe:** a drag from mousedown to mouseup with an x-delta over 80px and mostly horizontal turns the page (left swipe goes on, right swipe goes back).
- **Full page (immersive):** tap the **page number**. It toggles the bars away and back, but only in apps whose manifest says `immersive: true`: Reader and Loom yes, the Bible no. This replaces the three immersive modes and the middle-third tap.
- **Menu:** tap ☰/× to toggle; a tap outside an open menu closes it.
- **Holding:** press and hold on text and a **hold popover** opens just above the text, or below it when there's no room above:
  - it's one row of Ember caps actions, e.g. EDIT · STAR
  - 2px border, square corners, 24px inner padding, 48px between actions
  - no ×; a tap anywhere else dismisses it
  - the text it acts on is underlined, 2px, while it's open
  - when an action needs more than four choices, a bottom sheet is used instead (the Bible's verse sheet)

## Tables

Horizontal rules only: **1px** between rows and under the header (Ember caps header, Bookerly cells). No outline around the table and no vertical rules; there is no rule after the last row.

## Controls (games, Home)

- **Buttons come in three standard styles**, all in the kit, all Ember caps 26px and at least 88px tall:
  - **plain**: no box, as in a chat app. Loom's style: its tool row (↑ ‹ › ↓ GENERATE WRITE) is plain, in Departure Mono caps
  - **outline**: a 2px border, square corners (games, Home)
  - **filled**: black with white text, for the one main action of a screen
  - plain and outline go black with white text only as the brief pressed state
  - specimen: frame `11-buttons`
- **Segmented choices** (Dig/Flag, board size, difficulty): the same **blocks** as menus.
- **Closing a game:** "Close <Game>" in the menu, like every other app. The games gain the standard top bar with the ☰ in place of the bordered × in the top-right corner. NEW is an outline button.
- **Home** keeps its own layout. It's the launcher, as the springboard is on iOS.
  - **Font rule:** every app name on Home and every game name in the Games popup is one face, **Bookerly** in mixed case (42px on Home, 44px in the popup), as on the deployed build today. Home's names do not move to Ember caps. Only small labels (GAMES, the date line) are Ember.
  - **Games card:** today's card, kept as it is: 720 x 624, two centred columns of names, a 2px border and square corners, a GAMES label at the left of the head. Its only change is that the word CLOSE is dropped and the head ends in just the × glyph, as everywhere else. While it is open the date and the app names under it are hidden (as today), so nothing is half-visible around it.

## Landscape

Landscape is the page area turned: 1448 x 972 under the status bar (specimens `L-1` to `L-10` and `L-13`, proposed only). Nothing in the language changes (same bar, rows, blocks, icons, thirds); only layout does.

- **Reading measure:** portrait gives about 52 characters a line. In landscape, Bible and Reader set **two columns** of about 34 characters at the same text size, filling the left column then the right. Why: one wide line would run 75+ characters and a capped single column leaves dead margins on an e-ink page that already turns by page; columns keep the line short and the type large. Page turns, thirds and swipes work on the page as a whole. A table sits inside one column.
- **Menu: a right drawer, paginated.** Portrait menus drop from the top; a landscape menu is a **half-screen drawer** that opens from the right edge, where ☰/× sits. The top bar stays (☰ turns to × in place), and the drawer runs from under the bar to the bottom, 690px wide, with a 2px rule on its left edge. The page **reflows into the left half** (one column, 40px margins) while the drawer is open, so every visible line is whole, and its page number moves to the bottom-centre of that half; the drawer's own "1 / 2" sits at the bottom-centre of the drawer, with clear space between the two. Rows run in one column, and the drawer is **paginated** with "1 / 2" at its bottom: it fills page 1, the rest goes on page 2, and "Close <App>" always ends page 1. A page turn is a swipe in the drawer or a tap on its page number. A drawer that fits on one page (Reader's Aa sheet) shows no number. Why a drawer: the portrait drop-down would cover the page's full width, and the rows do not fit 876px in one column, so pages are the honest answer; two columns of rows fought the dot leaders and were harder to scan.
- **Behind a portrait menu:** the page must never show a partial line, so the menu's bottom is padded until its rule falls between two lines. (A drawer's vertical edge falls between the columns, so it needs no such padding.)
- **Notes list:** the date and tags move to the end of the title line, so each note is two lines instead of three.
- **Loom:** the text keeps a ~930px column on the left; the tool bar becomes a **right-hand rail** (node caption, the four arrows, Generate, Write), 400px wide. Why: height is the scarce axis in landscape, so a bottom row would cost a line of text.
- **Games card:** the same small card as portrait (720 x 624, two centred columns), centred over the launcher half; the app names beneath it are hidden while it is open, so nothing shows around it.
- **Minesweeper:** the board (90px cells) on the left, its controls stacked at the right: status, Dig/Flag, New, size.
- **Home:** moon, clouds and date on the left, the launcher grid on the right. Controls open from the top dots.
- **Control panel:** Home keeps its small control card; Settings uses the shared bar with Back to Home and no menu.
- **Thirds still apply**, and so does tapping the page number for full page where allowed.

## The launcher: the moon

Only the moon launcher remains; the other styles and the LOOK option are gone. The moon has two **long, thin clouds** in e-ink engraving style (specimens `13` and `L-13`; direction A, the denser 6px hatch on bumpier shapes, was chosen over the sparser variant, now deleted):
- one passes **behind** the moon (the white disc hides part of it), one passes **in front** of its lower part and covers part of the disc (the front cloud has a solid white fill, so the moon's outline never shows through it);
- each is an SVG: a white-filled path with no stroke first (it hides the moon), then the hatching, then the 2px outline and one or two inner contour lines. Hatching is **plain short slanted line segments** computed along the top edge (one stroked path), not a clipPath group: this WebKit's SVG lets what is behind show through a clipPath group even when a solid fill sits underneath. No grey, no gradients. Files in `design/mockups/art/`;
- While the Games card is open, the front cloud and the app names are hidden.

## The control card and Settings

The top status-bar dots / F9 on Home open **today's small card, kept exactly as it is** (`apps/kit/card.js`, with launcher hooks in `apps/home/static/controls.js`; specimens `14` and `L-14`): CONTROLS and ×, Light with − / + and a level, Wi-Fi / Bluetooth / Airplane, Dark / Stay awake, Front light (lit; replaces Look · Moon, it turns the light off and back on at the remembered level) / Rotate, and a last row whose label is now **SETTINGS** (was Kindle settings). SETTINGS opens the **Settings screen** (`15`, `L-15`), the fuller menu below, shown **without icons**: labels flush left, dot leaders and blocks. It is a full screen (nothing of Home beneath it); in landscape it is two columns. Icons are compared on the app menus (3, 5, 7, L-2, L-4, L-6, with and without); the Settings screen is shown iconless only. Its last row, `Kindle settings ›`, reaches Amazon's own settings.

The rest of this section describes the Settings screen. Changes from the old control panel mockup:
- **LOOK is gone**, with the launcher-style choice.
- **Front light** is a new on/off pair. Off turns the light off; On returns it to the **brightness last set**, which is shown in the On block: **ON · 12**. Brightness stays as its own row (− 12 +).
- Wi-Fi, Bluetooth, Airplane mode, Dark mode and Stay awake are On/Off blocks. Rotate shows the current orientation. Kindle settings has a › chevron.
- New registry icons: `front-light` = sun, `brightness` = sun-dim, `wifi`, `bluetooth`, `airplane` = plane, `dark` = moon, `stay-awake` = coffee, `rotate` = rotate-cw (Lucide, in `design/mockups/icons/`).
- **The chevron.** While the launcher is enabled, a short tap in the hidden status-bar pill's zone sends F9 to the current kit app. The shared card appears over Home, Bible, Notes, Reader, Loom and the four web games; the app stays on the same page, with its text and focus retained. F9 toggles it; ×, Esc or a tap outside closes it. No animation. Settings and Rotate are omitted outside Home because they control the launcher. The remaining Front light control spans that row. Amazon's Books and native or unknown apps get the stock brightness card without switching apps. Implementation and prototype evidence: the public core’s `device/home/chevron/README.md`.

## Building an app (the kit's API, ES5 sketch)

This design sketch describes the intended API, not a callable example of the current kit.
Use [the kit API](../apps/kit/README.md) for implemented interfaces.
One stylesheet (`kit.css`) carries every token above; an app links it and adds almost no CSS of its own.

```js
KitBar.set({ title: 'Proverbs 18', action: { icon: 'text-size', onTap: openSizeSheet } });

KitMenu.set([
  { icon: 'underlines', label: 'Underlines & notes', onTap: openNotes },
  { icon: 'text-size', label: 'Text size', choices: ['S', 'M', 'L', 'XL'], value: 'L', onChoose: setSize }
  // { icon: 'close-app' } is added automatically as the last row of page 1
]);

KitPages.attach(el, { onTurn: render, immersive: manifest.immersive });  // thirds, swipes, page number
KitHold.attach(textEl, [{ label: 'Edit', onTap: edit }, { label: 'Star', onTap: star }]);
```

- **`KitBar`:** the 96px top bar: optional left Back, the centred title, one action and the right ☰/× toggle.
- **`KitMenu`:** declarative rows (icon from the registry, label, value or choices rendered as blocks, onChoose or onTap), the page break rule, the automatic `close-app` row.
- **`KitPages`:** page turns on the thirds and horizontal swipes, and the page-number tap for immersive when the manifest allows it.
- **`KitHold`:** the press-and-hold popover.
- **Manifest fields:** `face` (the default reading face), `mono` (for apps that show code or conversation, such as Loom and the terminal; extra apps may opt in), `immersive` (true for Reader and Loom).

## How this lands in the public kit (the survey's plan)

- **`apps/kit` holds the language:**
  - the type tokens and fallbacks (`kit.css`)
  - the top bar and menu (`menu.js`)
  - the hold popover (planned `hold-popover.js`, built on the existing `hold.js`)
  - the page-turn zones (`zone.js`, moved from Reader)
- **Every app links the kit.** That includes Loom. No app keeps a private copy of a face or a control.
- **Each app's manifest** declares its reading face and whether it uses the mono face. Apps that show code or conversation, such as Loom and the terminal, use it; extra apps may opt in via the manifest’s `mono` field.
- **The kit's README documents these conventions** as the platform's guidelines, so an outside app follows them by default.
