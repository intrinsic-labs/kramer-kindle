---
feature-map: 1
root: ..
revision: 78e961a86b731a21669020e389c9e33f5997fd58
reconciled: 2026-11-17
---
# Feature map

One entry per thing Asher can see or do on the Kindle, from the launcher tile to the files, the
port, the state on the device, the Mac-side scripts and the tests. Use it to go from "X is
broken in app Y" to the code. How to reach and drive the device is in
[working-on-the-device.md](working-on-the-device.md); the device itself (paths, ports, boot
jobs, flags) is in [device.md](device.md); test commands are in [testing.md](testing.md).

Paths in **Code**, **Tests** and **Mac** are relative to the repository root. Paths on the
Kindle are absolute. `<image>` is the Alpine image as the Kindle mounts it,
`/var/tmp/alpine`; a helper's `~` is `/root` inside it.

**Keep it current.** A change that adds, moves or removes an app, tile, library entry, port,
boot job, flag file, Mac script, state or secret location updates its entry here in the same
pull request. `apps/test_docs.py` fails when this map and the code disagree on the facts it can
check ([testing.md](testing.md#the-docs-check)).

Every web app shares the same launch path, so it is described once here and not in each
entry: the tile runs its library entry, which runs `device/launcher/webapp.sh <name> [port]`.
That registers the page as a Kindle app (`net.klinux.<name>`, run by the Kindle's `mesquite`
from `/mnt/us/klinux/apps/<name>/static/`). It prepares the helper inside the image
(`python3 -m <name>`, or `loom --touch`) and then shows or reuses the page. Lifecycle
and safe switching are owned by [device.md](device.md#last-app-lifecycle). The page and helper share
`apps/kit/` (copied into each `static/` by `bin/deploy`) and `apps/relay/`
(see [Shared web-app plumbing](#shared-web-app-plumbing)).

## Launcher

### Launcher (home screen)
- **ID:** `home.launcher`
- **Purpose:** The klinux home screen: the apps in two rows of categories (Work; then Games, Bible and Books) drawn beneath the moon and two engraved clouds; Games is a folder tile on the same row as Bible and Books ([Folders](#folders-and-categories)).
- **Where:** The whole screen once `bin/kindle-home on` or `lean` is set; otherwise the library entry Home.
- **Reach:** Boot (with the launcher on), any app's Close, or the library entry Home.
- **Requires:** `/mnt/us/klinux/home-launcher` for the boot job and the watcher; none for the library entry.
- **Selector:** working — `[data-tap="open"]` tiles carry `data-at="<shelf>:<tile>"` (shelves as `apps/home/static/shelves.js` makes them) (`apps/home/static/looks.js`); read from code.
- **Code:** `apps/home/static/app.js`, `device/home/control.sh`, `apps/home/static/apps.js#SHELVES` (generated from app manifests; [registration](../apps/README.md)), `apps/home/static/shelves.js`, `apps/home/static/looks.js`, `apps/home/static/look-*.js`, `apps/home/static/look-*.css`, `apps/home/static/moonphase.js`, `apps/home/static/today.js`, `apps/home/static/cloud-1.svg`, `apps/home/static/cloud-2.svg`
- **Backend:** Web-app tiles call allowlisted `GET http://127.0.0.1:8382/open?app=<name>` → `device/home/control.sh` → detached existing entry script. The open/resume allowlist is generated in `device/home/apps.generated.sh` by `apps/generate_manifests.py` from the installed manifests. Other entries first require success from exact `GET http://127.0.0.1:8382/switch`, then use `app://tech.hackerdude.shell_integration.launcher` with the library path. Unsuccessful web-app controls requests fall back to their gated entry scripts. Both transports use the [shared launch guards](device.md#last-app-lifecycle).
- **Status:** live
- **Launch:** `device/launcher/Home.sh` → `device/home/show.sh` (registers `net.klinux.home`, starts the controls helper, turns the window to the kept side).
- **State:** legacy saved looks are ignored; the side in `/mnt/us/klinux/home-side`.
- **Mac:** `bin/kindle-home on|lean|off|status`.
- **Tests:** `apps/home/tests/launch.test.js`, `apps/home/tests/language.test.js`, `apps/test_page_lifecycle.py` (real scripts with disposable device-command fixtures).
- **Notes:** The Bluetooth tile runs `BTManager.sh`, the upstream library entry installed by `bin/put-hid-passthrough`.

### Controls panel
- **ID:** `home.controls`
- **Purpose:** Light (one level a tap up to 8, then by twos), the radios (Wi-Fi, Bluetooth and airplane mode, in place of Amazon's quick settings, which lean mode stops), dark mode, STAY AWAKE (no sleep while it is on, for working on the Kindle), FRONT LIGHT, ROTATE and Settings, from the top dots / F9 on Home. FRONT LIGHT switches off and restores the remembered brightness; SETTINGS opens the full-screen [Settings](#settings).
- **Where:** A card over the launcher; a tap outside closes it. Background words that intersect the card hide as whole lines, so its edges never clip a name or date.
- **Reach:** Launcher → top dots / F9. The same shared card opens over every kit app (see [Chevron controls](#chevron-controls)).
- **Requires:** the controls helper listening on 127.0.0.1:8382 (started by `show.sh`).
- **Selector:** working — `[data-tap="shut"]`, `[data-tap="dim"]`, `[data-tap="lift"]`, `[data-tap="dark"]`, `[data-tap="wifi"]`, `[data-tap="bt"]`, `[data-tap="plane"]`, `[data-tap="awake"]`, `[data-tap="frontlight"]`, `[data-tap="turn"]`, `[data-tap="more"]`; read from code.
- **Code:** `apps/home/static/controls.js`, `apps/kit/card.js`, `apps/kit/card.css`, `apps/home/static/turn.js`, `device/home/controls.sh`, `device/home/control.sh`, `device/home/radios.sh`, `device/home/turn.sh`, `device/home/settings.sh`, `device/screensaver/side.sh`, `device/power/awake.sh` (STAY AWAKE)
- **Backend:** `GET http://127.0.0.1:8382/state|/frontlight?to=0|1|/light?to=N|/dark?to=0|1|/wifi?to=0|1|/bt?to=0|1|/plane?to=0|1|/turn?to=0|1|/awake?to=0|1` → the Kindle's own `nc -lk` running `control.sh` per request → `lipc-set-prop` on powerd and winmgr; the radios through `radios.sh` (airplane is `com.lab126.cmd wirelessEnable` 0, Wi-Fi `com.lab126.wifid enable`, Bluetooth `com.lab126.btfd BTenable` `1:1`/`0:1`, read back from `BTstate`); STAY AWAKE through `device/power/awake.sh take|give stay`.
- **Status:** live
- **State:** `/mnt/us/klinux/home-side` (ROTATE); light, dark and the radios are the Kindle's own settings, read at each answer; STAY AWAKE is kept across restarts by the persistent mark documented in [device power](device.md#power-and-the-keeper), restored by `device/home/boot.sh` into `/tmp/klinux-awake.d/stay`, and drawn lit only while that file is there and `preventScreenSaver` reads `1`, both read at each answer.
- **Mac:** none.
- **Tests:** `apps/home/tests/language.test.js`, `apps/test_home_light.py`, `apps/test_bt_mapper.py`.
- **Bluetooth mapper:** `device/bt/mapper.sh sync`, called by `device/home/radios.sh`, `device/home/watch.sh` and `device/home/boot.sh`, runs the optional third-party button mapper only while Bluetooth is on; [job, counter and idle CPU rationale](device.md#bluetooth-button-mapper).
- **Notes:** WI-FI off and AIRPLANE on cut SSH and the tailnet; never tap them while testing remotely. WI-FI on turns airplane mode off, as on the stock Kindle. BLUETOOTH is turned on only by his tap, never by a script ([why](device.md#hard-lessons)); never ask btfd to scan (`triggerBTscan`, `ListDiscovered`), which has hung it. STAY AWAKE is Asher's: agents leave it as he set it ([awake holds](device.md#power-and-the-keeper)); like every awake hold it also keeps Wi-Fi out of power saving.

### Chevron controls
- **ID:** `home.chevron`
- **Purpose:** Three dots in the hidden chevron's place open shared controls over the current kit app, without returning to Home; stock brightness over other apps.
- **Where:** The dots: an X window over the hidden status-bar pill (top centre), unmapped for sleep and mapped again on waking; the card is centred over the page.
- **Reach:** Tap the top-centre dots (launcher on or lean), or F9 in a kit page. ×, scrim, Esc or F9 dismiss; no navigation underneath.
- **Requires:** Launcher enabled; Alpine's python3 and xdotool, X, and the controls helper.
- **Selector:** working — `#controls`, `#scrim`, `#shut`; browser-tested.
- **Code:** `apps/kit/card.js`, `apps/kit/card.css`, `device/home/chevron/dots.py`, `device/home/chevron/daemon.sh`, `device/home/chevron/sleep.sh`, `device/home/chevron/chevron.sh`, `device/home/chevron/action.sh`, `device/home/chevron/open.sh`, `device/home/chevron/focus.sh`, `device/home/chevron/log.sh`, `device/home/chevron/open-card.sh`, `device/home/show.sh`, `device/home/watch.sh`
- **Backend:** Kit apps use the [controls helper](#controls-panel) at 8382; others use pillow's `light_dialog`.
- **Status:** live — device-verified on Home and Notes, portrait (27 Nov 2026); hide/show unmap/remap checked while awake; landscape and Books unchecked.
- **State:** `/tmp/chevron/daemon.pid`, chrome process fingerprint and short command lock; persistent boot diagnostics, focus targeting and bounded startup visibility recovery are described with lifecycle and recovery in the [daemon guide](../device/home/chevron/README.md).
- **Mac:** `bin/kindle-home on|lean|off` controls its lifecycle with the launcher.
- **Tests:** `apps/test_chevron.py`, `apps/test_chevron_dots.py`, `apps/kit/tests/card.test.js`, each app's language browser suite.
- **Notes:** Outside Home, Settings and Rotate are omitted; the current app is retained, not paused. Only apps declaring `kit_card` receive it.

### Settings
- **ID:** `home.settings`
- **Purpose:** A full-screen, iconless set of device controls using kit leaders and selection blocks, plus the shared Icons preference and a final link to Amazon's settings.
- **Where:** Home's SETTINGS card row; the kit bar’s left Back returns to Home, with no menu.
- **Reach:** Launcher → top dots / F9 → SETTINGS.
- **Requires:** the same loopback controls helper as the card.
- **Selector:** working — `[data-tap="setting"]` carries `data-key` and `data-to`; `[data-tap="settingRotate"]`, `[data-tap="settingAmazon"]`, `#settings .k-back`.
- **Code:** `apps/home/static/settings.js`, `apps/home/static/settings.css`, `apps/home/static/controls.js`, `apps/kit/menu.js`, `apps/kit/lang.css`, `apps/kit/prefs.js`, `device/home/settings.sh`.
- **Backend:** Device rows share the [card's guarded transport](#controls-panel). Icons uses `KitPrefs.set('icons', value)` → `/prefs?icons=0|1`; Kindle settings uses the original runner path to Amazon's settings.
- **Status:** live
- **State:** device state refreshed asynchronously on open; [remembered light and shared preferences](device.md#flag-files) persist on the Kindle. Settings paints before waiting for either helper read, with five-second request watches.
- **Mac:** render with `emu/shot.sh`, using synthetic state only.
- **Tests:** `apps/home/tests/language.test.js`, `apps/test_home_light.py`, `apps/test_language_prefs.py`.
- **Notes:** One column upright, two in landscape. Settings never shows row icons, including when Icons is on.

### Folders and categories
- **ID:** `home.folders`
- **Purpose:** The launcher reads generated shelves from app manifests: Work and Books, with Games as a nested folder tile. A category marked `folder: true` is itself a single tile that opens its apps in a popup.
- **Where:** Launcher, the Games tile → popup (a thin-ruled box with unboxed names and an unboxed cross, two columns in both orientations, MORE past fourteen apps; the cross or a tap outside shuts it).
- **Reach:** Launcher → Games.
- **Requires:** nothing beyond the launcher.
- **Selector:** working — `[data-tap="folderApp"]` with `data-i`, `[data-tap="folderShut"]`, `[data-tap="folderMore"]`, `#folderscrim`; read from code.
- **Code:** `apps/home/static/apps.js#SHELVES` (generated from app manifests; [registration](../apps/README.md)), `apps/home/static/shelves.js`, `apps/home/static/folder.js`, `apps/home/static/folder.css`, `apps/home/static/cover.js`, `apps/home/static/look-*.css` (the popup keeps its two-column card in both orientations)
- **Backend:** none — a tap on an app shuts the popup and starts its library entry like any tile.
- **Status:** live
- **State:** none.
- **Mac:** none.
- **Tests:** `apps/home/tests/cover.test.js` (where the popup may sit); `apps/home/tests/language.test.js` checks visibility and close behavior, with emulator rendering for both orientations ([testing.md](testing.md#web-pages-in-a-headless-browser)).
- **Notes:** Add a manifest and library entry, then regenerate the registries ([Adding an app](../apps/README.md#adding-an-app)). The popup is centred upright and over the launcher half in landscape. The app names, date and front cloud hide while it is open.

### Launcher reload after a deploy
- **ID:** `home.fresh`
- **Purpose:** A launcher page older than its files reloads itself; opening a hosted app refreshes its page if that app's files changed.
- **Where:** The launcher, whenever it comes to the front.
- **Reach:** `bin/deploy` (brings a launcher already in front forward again), or any app's Close.
- **Requires:** the controls helper on 127.0.0.1:8382.
- **Selector:** none — no control.
- **Code:** `apps/home/static/fresh.js`, `apps/home/static/shell.js`, `apps/home/static/repaint.js`, `device/home/control.sh`, `apps/home/static/app.js`
- **Backend:** `GET http://127.0.0.1:8382/state` answers `page`, an MD5 of `/mnt/us/klinux/apps/home/static/*`; the page keeps the first one it hears and reloads on another, unless an app is opening. `/shell-open?app=<name>` returns the app's static-file sum; Home keeps an unchanged iframe warm and replaces a changed one at open (never the app on screen). The helper behind it is not reloaded here: an obsolete retained helper is still replaced by `device/launcher/webapp.sh`, which Home falls back to when `/shell-open` cannot start the app.
- **Status:** live
- **State:** none.
- **Mac:** `bin/deploy` (its last step).
- **Tests:** `apps/home/tests/shell-fresh.test.js`, `apps/test_page_lifecycle.py`.
- **Notes:** The page asks on the app manager's go (`window.kindle.appmgr.ongo`), at start and when the panel opens. The same answer carries `repaint` once after a native game ends (`device/games/run.sh` leaves `/tmp/klinux-repaint`): the game puts back the picture it found, often the Kindle's empty window, behind the window system's back, so the page hides and shows itself to be painted whole (`repaint.js`); without it the launcher stayed blank after a Puzzles QUIT (2026-11-15). Never kill the launcher's `mesquite` to reload it: that raises a stock error dialog.

### Jobman tile

- **Purpose:** Open the jailbreak's SSH and update manager without starting Amazon's library.
- **Where:** Home → Work, after Bluetooth.
- **Code:** `apps/jobman/manifest.json`; the existing external launch path in `apps/home/static/app.js`.
- **Requires:** Jobman's independently installed library entry `/mnt/us/documents/jobman.sh` ([installation](install.md)). The tile remains visible if the entry is absent, like Bluetooth.
- **Ownership:** The external manifest supplies only a tile. Deploy supplies no Jobman wrapper; uninstall skips external entries and preserves Jobman's file.
- **Checks:** `apps/test_manifest.py`, `apps/test_extra_apps.py`, `apps/test_kindle_recovery.py`.

### Books tile and lean mode
- **ID:** `home.books`
- **Purpose:** Books opens Amazon's library; in lean mode Amazon's home app and Java framework are stopped while the launcher is in front and started again for Books or Settings, then left running until reboot to avoid framework crashes from repeated stop/start.
- **Where:** Launcher, Books, Books; Settings in the controls panel.
- **Reach:** Launcher → Books. Back with the library entry Home.
- **Requires:** lean mode only with `/mnt/us/klinux/home-lean` and `home-launcher`.
- **Selector:** working — the Books tile is `[data-tap="open"]` like every tile; read from code.
- **Code:** `device/home/amazon.sh`, `device/home/lean.sh`, `device/home/button.sh`, `device/home/kaf.lua`, `device/home/marks.sh`, `device/home/watch.sh`, `device/home/boot.sh`
- **Backend:** none — upstart (`start`/`stop framework`, `kppmainapp`) and `lipc` on the Kindle.
- **Status:** live
- **State:** marks in `/tmp` (`marks.sh`): `klinux-books`, `klinux-settings`, `klinux-leaning`, `klinux-nolean`; `/tmp/klinux-kaf.pid`, `/tmp/klinux-home-watch.pid`.
- **Mac:** `bin/kindle-home lean` turns it on, `on` turns it off.
- **Tests:** none.
- **Notes:** Starting Amazon's side from lean mode takes about two minutes. Boot job: `device/home/klinux-home.conf` ([device.md](device.md#boot-jobs-on-the-system-partition)).

## Web apps

### Reader
- **ID:** `app.reader`
- **Purpose:** The Hacker News front page, articles as readable text (tables kept as tables), comment threads, and Saved pages sent from the Mac.
- **Where:** Launcher, Work, Reader.
- **Reach:** Tile → News. The shared ☰ menu reaches News and Saved and the current screen's actions (Refresh or Fetch; Comments and Save in a story; Refresh and Remove for a saved page, with browser bookmarks removed in their browser). Left Back returns an article to its list, and comments to wherever they were opened from (the article, at the same page, or the list). Aa immediately left of the right-hand ☰ opens only text size and face; it becomes × in place. Close Reader ends page one of the navigation menu. Labels use Amazon Ember; reading and menu text use Cardo or Bookerly. Landscape reading uses two columns at the same size, reflowing into the left half beside an open menu drawer. The top dots / F9 open [shared controls](#chevron-controls) over this page; closing preserves it.
- **Requires:** network for News; the utility key on the Kindle for Saved pages from the Mac.
- **Selector:** working — `.k-mbtn`, `.k-act`, `.k-row`, `.k-ch` and `data-tap` handlers in `apps/reader/static/*.js`; read from code.
- **Code:** `apps/reader/`, `apps/reader/extract/`, `apps/reader/static/`
- **Backend:** helper `127.0.0.1:8380` → Algolia's HN API and HN's Firebase (`apps/reader/hn.py`); Saved pages pulled from the Mac over ssh with the utility key (`apps/reader/pull.py` → `bin/kindle-utility reading` → `bin/kindle-outbox`).
- **Status:** live
- **Launch:** `device/launcher/Reader.sh` → `webapp.sh reader 8380`.
- **State:** `<image>/root/.cache/reader/` (`READER_CACHE`), `<image>/root/.local/share/reader/saved/` and `state.json` (`READER_SAVED`, `READER_STATE`); `<image>/root/.ssh/utility`.
- **Mac:** `bin/kindle-save`, `bin/kindle-outbox`, `apps/reader/mac/`; queue in `~/.local/share/kindle-reader/outbox`. Bookmarks in folders named Kindle in Safari and Brave are swept in (`apps/reader/mac/sweep.py`, `bookmarks.py`).
- **Tests:** `apps/reader/tests/` (Python; `screens.test.js`, `touch.test.js`, `zone.test.js`, `lifecycle.test.js` and `language.test.js` run with node from the repository root)
- **Notes:** `python3 -m reader.extract <url>` (from `apps/`) runs the extractor on the Mac. Reading gestures use `apps/kit/pages.js`: outer thirds and fast horizontal swipes turn the whole page; the middle, holds, short text drags, links and controls do not. The page number toggles immersive reading, keeping the reader's place and leaving the number reachable to restore the bar. Markdown and GFM pipe tables (`extract/markdown.py`, `extract/pipes.py`) become table blocks; `static/tables.js` repeats a header at either column's start. The shared pager splits long blocks at whole lines and keeps original block indexes; saved positions use page and layout signature when unchanged, otherwise the original block. A saved article's Refresh action (`POST /api/refresh`) reads its address again, retaining its place by the block's words; the helper refuses failed or severely shortened replacements. Cardo is copied in by `bin/deploy`; Bookerly and Ember are system faces. `static/chrome.js` owns navigation rows and keyboard routing; `static/sheet.js` owns the two Aa choices. Browser coverage: `apps/reader/tests/language.test.js`.

### Notes
- **ID:** `app.notes`
- **Purpose:** Plain-text notes kept on the Kindle as files (`.md` names, no markup rendered): the first line is the title, larger by position only; the list shows it with the next line as a preview. A note opens to reading (left Back to its list, EDIT beside the right-hand ☰); EDIT writes, with DONE to put the keyboard away and SAVED when saved. The note’s ☰ menu holds move, delete, font, size, orientation and keyboard help. The list's ☰ menu holds All notes, Search, folders, tags and backup, with Close Notes always ending page one. Both use the [shared language](../apps/kit/README.md); the list's page number is centred and outer-third taps or horizontal swipes turn its pages. NEW sits in the bar left of ☰. Filtered lists and keyboard help show Back to the preceding list; writing shows Back to save and return to the list, and DONE to read the note. Search and new-folder prompts show Back to cancel to their originating screen, their named action and no menu. One level of folders, tags in the text, search, Bluetooth-keyboard writing, backup to the Mac. An older note's leading `# ` is left off its displayed title only; stored text is never rewritten.
- **Where:** Launcher, Work, Notes.
- **Reach:** Tile → note list. The top dots / F9 open [shared controls](#chevron-controls) over this page; closing preserves it.
- **Requires:** nothing for notes; Tailscale and the utility key for a backup (the helper starts and stops Tailscale itself).
- **Selector:** working — `data-tap` handlers in `apps/notes/static/*.js`; read from code.
- **Code:** `apps/notes/`, `apps/notes/static/`
- **Backend:** helper `127.0.0.1:8381`, files only (`apps/notes/library.py`; titles `names.py`; reading pages `reading.py`); backup is a tar over ssh (`apps/notes/backup.py` → `bin/kindle-utility notes` → `bin/kindle-notes`).
- **Status:** live
- **Launch:** `device/launcher/Notes.sh` → `NET=no webapp.sh notes 8381` (no Tailscale at launch).
- **State:** `/mnt/us/notes/` (`NOTES_DIR`; deleted notes in `.trash`), `<image>/root/.config/notes/prefs.json`.
- **Mac:** `bin/kindle-notes` mirrors backups into `~/kindle-notes` (`KINDLE_NOTES`) and commits each to that folder's git repository. One way: nothing comes back to the Kindle.
- **Tests:** `apps/notes/tests/`

### Bible
- **ID:** `app.bible`
- **Purpose:** A paged Bible reader with underlines and notes, two bookmarks and an About page, opening where he left off.
- **Where:** Launcher, Books, Bible.
- **Reach:** Tile → the page he left. The centred title opens the book grid (three recent places and two bookmarks), then the chapter grid. The shared ☰ menu holds Underlines & notes, About (ESV notice and type credits), text size, face, verse numbers, cross-references and Bookmark 1 / 2 here; Close Bible always ends page one. Choices are blocks; icons follow the shared preference. ☰/×, the MENU key and an outside tap close the menu; dismissal suppresses the following click for 0.6 s. Reading has no Back. Books returns to reading, chapters to Books, and Underlines & notes and About to reading; the verse-note editor’s Back cancels and its Save action sits left of ☰. Aa cycles text size. Labels are Amazon Ember and reading/menu text Cardo or Bookerly. Outer thirds and horizontal swipes turn pages; a hold opens the existing verse underline/note sheet. Bible has no immersive mode. Landscape uses two columns at the same size; an open menu is a paged right drawer with the page reflowed at the left. The top dots / F9 open [shared controls](#chevron-controls) over this page; closing preserves it.
- **Requires:** the text built and sent from the Mac (`bin/bible-build`, `bin/bible-put`).
- **Selector:** working — `.k-mbtn`, `.k-title`, `.k-act`, `.k-row`, `.k-ch` and `data-tap` handlers in `apps/bible/static/*.js`; read from code.
- **Code:** `apps/bible/`, `apps/bible/static/`, `apps/bible/build/`
- **Backend:** helper `127.0.0.1:8383`, files only (`apps/bible/routes.py`).
- **Status:** live
- **Launch:** `device/launcher/Bible.sh` → `NET=no webapp.sh bible 8383`.
- **State:** `/mnt/us/bible/text/` (the publisher's text), `/mnt/us/bible/marks.json`, `/mnt/us/bible/place.json` (place, recent places, `bookmarks` [two verses or null], prefs including `vn`, whether verse numbers show); `kept-*.js` copies written into the app's `static/` on the Kindle (`apps/bible/kept.py`).
- **Mac:** `bin/bible-build <epub> <outdir>`, `bin/bible-put <outdir>`.
- **Tests:** `apps/bible/tests/`
- **Notes:** The text is never committed (`.gitignore`: `bible-out/`). Hold detection uses `apps/kit/hold.js` and `apps/relay/panel.py`. The ESV notice in `static/index.html` is Crossway's digital-works wording (crossway.org/permissions), tested exactly in `apps/bible/tests/test_page.py`.

### Chess
- **ID:** `app.chess`
- **Purpose:** Chess for two players passing the Kindle, or against the Kindle at four levels.
- **Where:** Launcher, Games folder, Chess.
- **Reach:** Tile → the board (resumes a kept game). The top dots / F9 open [shared controls](#chevron-controls) over this page; closing preserves it.
- **Requires:** nothing.
- **Selector:** working — `data-tap` handlers in `apps/chess/static/app.js`; read from code.
- **Code:** `apps/chess/static/`, `apps/chess/static/engine.js#p4wn`, `apps/chess/static/chrome.js`, `apps/chess/static/language.css`, `apps/chess/art/`
- **Backend:** none — client-only; no helper.
- **Status:** live
- **Launch:** `device/launcher/Chess.sh` → `NET=no webapp.sh chess` (no port).
- **State:** `localStorage` keys `chess.game` (`static/save.js`) and `chess.prefs` (`static/prefs.js`); they survive relaunches ([device.md](device.md#web-app-storage)).
- **Mac:** `apps/chess/art/render.js` re-renders the original pieces; `apps/chess/art/shots.js` captures boards and measures their piece fill. [Art sizing, source and rendering](../apps/chess/art/README.md).
- **Tests:** `apps/chess/tests/game.test.js`, `apps/chess/tests/app.test.js`; `apps/chess/tests/language.test.js`
- **Notes:** Standard KitBar and KitMenu (`apps/kit/menu.js`), outline NEW and shared button styles (`apps/kit/lang.css`); Close Chess ends the menu. Player, side, board-turn and difficulty choices live in the menu. `engine.js` is p4wn, vendored unchanged (public domain / CC0); only `game.js` calls it.

### Minesweeper
- **ID:** `app.mines`
- **Purpose:** Minesweeper by touch at three sizes, with DIG and FLAG.
- **Where:** Launcher, Games folder, Mines.
- **Reach:** Tile → the board. The top dots / F9 open [shared controls](#chevron-controls) over this page; closing preserves it.
- **Requires:** nothing.
- **Selector:** working — `data-tap` handlers in `apps/mines/static/app.js`; read from code.
- **Code:** `apps/mines/static/`, `apps/mines/static/chrome.js`, `apps/mines/static/language.css`
- **Backend:** none — client-only; no helper.
- **Status:** live
- **Launch:** `device/launcher/Minesweeper.sh` → `NET=no webapp.sh mines` (no port).
- **State:** none kept.
- **Mac:** none.
- **Tests:** `apps/mines/tests/board.test.js`, `apps/mines/tests/clock.test.js`; `apps/mines/tests/language.test.js`

- **Notes:** Standard KitBar and KitMenu (`apps/kit/menu.js`), outline NEW and shared button styles (`apps/kit/lang.css`); Close Minesweeper ends the menu. Dig/Flag and size use shared choice blocks on the board screen and in the menu. Landscape puts the board left (90px cells at 9×9; larger grids fit the same area) and the status and controls in a right rail.

### 2048
- **ID:** `app.2048`
- **Purpose:** 2048 by touch: swipe anywhere or tap the four arrows under the board; score, best score, one UNDO, NEW.
- **Where:** Launcher, Games folder, 2048.
- **Reach:** Tile → the board (resumes the kept game). The top dots / F9 open [shared controls](#chevron-controls) over this page; closing preserves it.
- **Requires:** nothing.
- **Selector:** working — `data-tap` handlers in `apps/game2048/static/app.js`; read from code.
- **Code:** `apps/game2048/static/`, `apps/game2048/static/game.js`, `apps/game2048/static/swipe.js`, `apps/game2048/static/view.js`, `apps/game2048/static/save.js`, `apps/game2048/static/app.js`, `apps/game2048/static/chrome.js`, `apps/game2048/static/language.css`
- **Backend:** none — client-only; no helper.
- **Status:** live
- **Launch:** `device/launcher/2048.sh` → `NET=no webapp.sh game2048` (no port); the folder is `game2048` because a LIPC app id's parts may not start with a digit.
- **State:** `localStorage` keys `2048.game` (the game and its one move to take back) and `2048.best` (`static/save.js`).
- **Mac:** none.
- **Tests:** `apps/game2048/tests/game.test.js`, `apps/game2048/tests/swipe.test.js`, `apps/game2048/tests/app.test.js`; `apps/game2048/tests/language.test.js`
- **Notes:** Standard KitBar and KitMenu (`apps/kit/menu.js`), outline NEW and shared button styles (`apps/kit/lang.css`); Close 2048 ends the menu. `game.js` is the rules (pure), `swipe.js` hears the mouse a finger is reported as, `view.js` repaints only the squares that changed, `app.js` is the taps. Tiles differ by number, grey and a frame that thickens with the number; no colour or animation. On the Kindle (2026-11-15) the arrows worked; a swipe is unchecked there, since no synthetic drag reached the page.

### Sokoban
- **ID:** `app.sokoban`
- **Purpose:** Sokoban by touch on David W. Skinner's 155 Microban levels: direction pad, tap a square to walk there, tap a box to push it one step, UNDO, NEW (restarts, asks twice), PREV/NEXT, LEVELS.
- **Where:** Launcher, Games folder, Sokoban.
- **Reach:** Tile → the level in play (resumes it), with no Back; right ☰ → Levels → the paged level list (bar Back returns to play) (solved levels bordered, with their fewest moves). The top dots / F9 open [shared controls](#chevron-controls) over this page; closing preserves it.
- **Requires:** nothing.
- **Selector:** working — `data-tap` handlers in `apps/sokoban/static/app.js`; read from code.
- **Code:** `apps/sokoban/static/`, `apps/sokoban/static/levels.js`, `apps/sokoban/static/xsb.js`, `apps/sokoban/static/game.js`, `apps/sokoban/static/path.js`, `apps/sokoban/static/picker.js`, `apps/sokoban/static/progress.js`, `apps/sokoban/static/app.js`, `apps/sokoban/static/chrome.js`, `apps/sokoban/static/language.css`
- **Backend:** none — client-only; no helper.
- **Status:** live
- **Launch:** `device/launcher/Sokoban.sh` → `NET=no webapp.sh sokoban` (no port).
- **State:** `localStorage` keys `sokoban.game` (level and its moves as letters) and `sokoban.best` (fewest moves per solved level) (`static/progress.js`).
- **Mac:** none.
- **Tests:** `apps/sokoban/tests/` (`xsb`, `game`, `path`, `progress`, `view`, `app`, `levels`; `tests/solver.js` solves the first 40 levels); `apps/sokoban/tests/language.test.js`
- **Notes:** Standard KitBar and KitMenu (`apps/kit/menu.js`), outline NEW and shared button styles (`apps/kit/lang.css`); Close Sokoban ends the menu. The menu opens Levels or changes level; NEW restarts the current level with the existing two-tap guard. `xsb.js` reads and checks a level, `game.js` is the rules and unlimited undo (a tapped walk is undone whole), `path.js` finds walks (BFS, pushing nothing) and the push for a tapped box, `fit.js` sizes the squares, `picker.js` pages the level list, `view.js` repaints only changed squares. Microban is "freely distributed provided they remain unchanged and credited": `apps/sokoban/static/LICENSE-MICROBAN.txt`. Keep `levels.js` unchanged.

### Loom (touch)
- **ID:** `app.loom`
- **Purpose:** Branching writing with a base model, local on the Kindle or on OpenRouter.
- **Where:** Launcher, Work, Loom.
- **Reach:** Tile → the first tree in `store.names()` (`loom/loomlib/__main__.py`), or a new one named `first`. The top dots / F9 open [shared controls](#chevron-controls) over this page; closing preserves it.
- **Requires:** a model in `/mnt/us/klinux/models` and the llama.cpp binaries in `/mnt/us/klinux/bin`, or the OpenRouter key and the network.
- **Selector:** working — handlers in `loom/loomlib/web/static/app.js`; read from code.
- **Code:** `loom/loomlib/`, `loom/loomlib/web/`, `loom/loomlib/engines/`
- **Backend:** helper `127.0.0.1:8377` (`loom/loomlib/web/server.py`); local `llama-server` on a free loopback port (`engines/spawn.py`), or OpenRouter (`engines/openrouter.py`).
- **Status:** live
- **Launch:** `device/launcher/Loom.sh` → `webapp.sh loom 8377`; the shared page gate retires other apps first and preserves a current Loom helper. Busy generation blocks switching explicitly; resume clears retirement.
- **State:** `<image>/root/looms/` (trees, `LOOM_HOME`), `<image>/root/.config/loom/config.json`, `<image>/root/.config/loom/openrouter.key`, `<image>/root/.cache/loom/` (OpenRouter's model list).
- **Mac:** `bin/put-openrouter-key`; `llm/build.sh` and `bin/kindle-put` for the binaries; `device/llm/fetch-models.sh` runs on the Kindle.
- **Tests:** `loom/tests/`
- **Notes:** Depth: [loom/README.md](../loom/README.md). The reader uses KitBar and KitMenu (`loom/loomlib/web/static/chrome.js`): centred title, right ☰/×, state-backed model, sampling and system-prompt rows, all tree/note destinations, title edit and guarded deletion. The main reading page has no Back; the tree map returns to reading; tree, note and model lists return to the menu (model groups to the model list), model cards to their model list, and Settings and System prompt to the menu. Writing and node editing return to reading (a new tree returns to the menu); title editing cancels to reading. Editors keep Save left of ☰. Close Loom ends menu page one and puts the model down before returning Home. Departure Mono labels and plain kit tools (↑ ‹ › ↓ GENERATE WRITE) sit above the centred page number; landscape keeps a 936px text measure and puts the tools in a 400px right rail. The right drawer reflows reading into the left half. Whole-line pagination stays in `pages.js` and `reading.js`; the page number enters immersive reading (`immersive.js`, node text only), and its number restores the bars. Both reading views use shared thirds and swipes. Holding text uses `apps/kit/hold.js` and `apps/relay/panel.py` to open Edit/Star (`nodemenu.js`); the node remains underlined until dismissal. Tapping the title edits its file name (`titleedit.js`, `Session.rename` / `store.rename`, refused if taken). Browser coverage: `loom/tests/language.test.js` (synthetic routes, no device).

## Terminal

### Terminal
- **ID:** `term.terminal`
- **Purpose:** Alpine Linux in tmux (session `main`): a landscape xterm with a Bluetooth keyboard, or upright kterm with its own on-screen keyboard without one.
- **Where:** Launcher, Work, Terminal.
- **Reach:** Tile. Close with `Ctrl-b d` (detach) or `exit`; in kterm, two fingers open its menu with Quit.
- **Requires:** kterm in `/mnt/us/extensions/kterm` for the touch mode (`bin/put-kterm`).
- **Selector:** none — an X terminal, not a page.
- **Code:** `device/session.sh`, `device/term/start.sh`, `device/term/touch.sh`, `device/power/idle.sh`, `rootfs/root/.tmux.conf`, `rootfs/root/.profile`, `rootfs/root/.config/nvim/`
- **Backend:** none.
- **Status:** live
- **Launch:** `device/launcher/Terminal.sh` → `device/session.sh` (`MODE=keys|touch`, by default touch when no keyboard is connected).
- **State:** the whole image, `/mnt/us/klinux/alpine.img`.
- **Mac:** `bin/put-kterm`.
- **Tests:** none.
- **Notes:** Commands made for the Kindle are in `rootfs/usr/local/bin/`: `awake`, `guide` (shows `rootfs/root/GUIDE.md`), `light`, `llm`, `loom`, `tldr`. `device/provision.sh` installs the packages.

## Native games

Native game ports ship as source and local build recipes.

All of them draw on the e-ink framebuffer through FBInk, take the touch panel, and start through
`device/games/run.sh`, which allows one game at a time, holds the Kindle awake while it runs and
shows the launcher when it ends, which draws itself again ([Launcher reload](#launcher-reload-after-a-deploy)). QUIT, the power button or ten minutes without a touch close
one. Shared code is `games/kindle/`: `eink.c` (the screen, the game's own copy of it, the
refreshes: A2, GL16 `eink_grey`, clean and full), `keep.c` (puts back what the Kindle paints over
a game), `pad.c`, `touch.c` (fingers as keys, or one finger as a pointer with `touch_contact`),
`stop.c` (signals, the power button, idle time, the watchdog; `stop_busy` lengthens it once for
long work) and the stroke font every game writes with (`text.c`, `font.c`, `raster.c`,
`canvas.c`, `ink.c`): words are drawn into the game's own copy and copied out, never read back
from the framebuffer. Screen repair samples rotating 16-byte chunks rather than whole rows,
backing off to checks every two seconds after repeated clean looks. Snake and Puzzles sleep
until their next game deadline, short-tap release or `eink_rest()`; touch and power-button input wake them sooner
through `poll` (`touch_wait_for` also accepts another input fd). Doom watches its picture as
well as its pad: `eink_rows` recreates picture rows for repairs, and paused/menu frames run
every ten tics, drawing and refreshing only the changed rows.
`games/test/png.c` writes the Mac tests' frames. `games/build.sh`
cross-builds Doom, Snake and Puzzles in Docker into the Mac's `dist/` (Freedoom runs on Doom's),
and `bin/deploy` sends whichever it finds there.
`games/test/idle.sh` checks repair deadlines and Doom's partial frames on the host
([testing.md](testing.md#native-games)).

### Doom
- **ID:** `game.doom`
- **Purpose:** Doom with a user-supplied WAD on the top of the screen with a touch pad under it: a row of ESC, ENTER, YES, MAP, STRAFE and QUIT, the weapons 1 to 7, then one pad labelled DRAG OR HOLD (drag: where the finger lands is the origin, up and down walk, left and right turn, a dead zone of 30 px, full speed at 200 px; or hold or tap without moving: a D-pad, anywhere on the pad), FIRE and OPEN.
- **Where:** Launcher, Games folder, Doom.
- **Reach:** Tile. Save: ESC, Save Game, a slot, ENTER twice. STRAFE is a toggle (drawn inverted while on): the horizontal drag then sidesteps instead of turning. FIRE and a drag work at once (a finger each). A finger held still in the dead zone is a D-pad: its direction from the pad's centre, in eight 45-degree sectors, is up (forward), down (back), left or right (turn) or two keys on a diagonal; the centre circle (12% of the pad's short side, as a radius) has no angle and is forward. The arrow keys stay down while the finger does, and at least 3 tics (one picture) for a tap, about 5 degrees of turn; moving past the dead zone lets them go and the drag has the rest of that touch. With STRAFE on, left and right sidestep instead of turning (Doom's strafe latch). In the menus the drag sends an arrow key for every 70 px of lean.
- **Requires:** `doom1.wad` beside the binary (`bin/put-doom`).
- **Selector:** none — framebuffer-drawn.
- **Code:** `games/doom/src/`, `games/kindle/`, `games/Dockerfile`, `device/games/run.sh`
- **Backend:** none.
- **Status:** live
- **Launch:** `device/launcher/Doom.sh` → `run.sh /mnt/us/klinux/games/doom ./doom -iwad doom1.wad`.
- **State:** `/mnt/us/klinux/games/doom/` (binary, WAD, saves, settings).
- **Mac:** `games/build.sh`, `bin/put-doom /path/to/your.wad` (installs a locally supplied data file).
- **Tests:** `games/doom/test.c` checks the drag's maths (`steer.c`: dead zone, leash, easing, menu steps) and `games/doom/test_hold.c` the D-pad sectors, hold and tap (`hold.c`) ([testing.md](testing.md#native-games)).
- **Notes:** `drag.c` posts the drag to the engine as a mouse event each tic, `steer.c` is the pure maths (no Doom headers), `hold.c` the pure choice between the D-pad's keys and dragging, `strafe.c` the STRAFE button, `layout.c` the buttons; `games/kindle/touch.c` keeps the drag's finger apart from the buttons' fingers (`touch_drag`, and `touch_drag_missed` for a tap that came and went between two looks). `DOOM_GAMMA`, `DOOM_CONTRAST` and `DOOM_FRAME_MS` tune it; no sound. Never commit a WAD.

### Freedoom and Freedoom 2
- **ID:** `game.freedoom`
- **Purpose:** Freedoom Phase 1 and Phase 2, the free (BSD-3-Clause) game data for the Doom engine, on Doom's own binary and pad.
- **Where:** Launcher, Games folder, Freedoom and Freedoom 2.
- **Reach:** Tile. Saving, loading and QUIT as in Doom.
- **Requires:** Doom's binary (`bin/put-doom`) and the WADs (`bin/put-freedoom`).
- **Selector:** none — framebuffer-drawn.
- **Code:** `device/launcher/Freedoom.sh`, `device/launcher/Freedoom2.sh`, `games/doom/src/`, `device/games/run.sh`
- **Backend:** none.
- **Status:** live
- **Launch:** `Freedoom.sh` → `run.sh /mnt/us/klinux/games/freedoom/phase1 /mnt/us/klinux/games/doom/doom -iwad …/freedoom1.wad -mb 16`; `Freedoom2.sh` the same from `phase2` with `freedoom2.wad`.
- **State:** `/mnt/us/klinux/games/freedoom/` (`freedoom1.wad`, `freedoom2.wad`, `COPYING.txt`, `CREDITS.txt`); each phase's `default.cfg` and `.savegame/` in `phase1/` and `phase2/`, apart from Doom's.
- **Mac:** `bin/put-freedoom` (latest release, checked against its published SHA-256; seeds `default.cfg` with `vanilla_savegame_limit 0`).
- **Tests:** none.
- **Notes:** The engine runs from the phase's folder because it keeps settings and saves where it runs. `-mb 16` gives it a 16 MB heap for the larger levels. The WAD's DEHACKED lump is not loaded. Never commit a WAD. On the Kindle (2026-11-15) both phases started from the popup, played, saved, loaded and QUIT cleanly, with saves only under their phase folder and no memory errors. Opened from the Games popup, a pad label once kept a scrap of the launcher's closing repaint (Freedoom 2's ENTER); `eink_words` read the printed patch back from the framebuffer then, and no longer does.

### Snake
- **ID:** `game.snake`
- **Purpose:** Snake with a touch pad.
- **Where:** Launcher, Games folder, Snake.
- **Reach:** Tile.
- **Requires:** nothing.
- **Selector:** none — framebuffer-drawn.
- **Code:** `games/snake/src/`, `games/kindle/`
- **Backend:** none.
- **Status:** live
- **Launch:** `device/launcher/Snake.sh` → `run.sh /mnt/us/klinux/games/snake ./snake`.
- **State:** `/mnt/us/klinux/games/snake/` (binary, best score).
- **Mac:** `games/build.sh`, `bin/put-snake`.
- **Tests:** `games/snake/test.c` ([testing.md](testing.md#native-games)).
- **Notes:** `SNAKE_STEP_MS` sets the starting pace.

### Puzzles
- **ID:** `game.puzzles`
- **Purpose:** Simon Tatham's Portable Puzzle Collection, all forty puzzles by touch: a paged chooser, then the puzzle with BACK, NEW, RESTART, UNDO, REDO, SOLVE, TYPE (the presets), the keypad the puzzle asks for, and MARK.
- **Where:** Launcher, Games folder, Puzzles.
- **Reach:** Tile → the chooser → a how-to page (every time a puzzle is chosen; PAGE buttons when it runs over one screen; PLAY, one tap, starts it; BACK returns) → the puzzle (resumes the one in play). A press of half a second without moving is the right button (a cue shows it); MARK makes the next tap the right button.
- **Requires:** nothing.
- **Selector:** none — framebuffer-drawn.
- **Code:** `games/puzzles/src/`, `games/puzzles/upstream/` (the collection unmodified at a pinned commit, MIT, with its LICENCE; `games/puzzles/vendor.sh` changes the pin), `games/puzzles/help/` (the how-to texts: `make.sh` fetches the manual at that pin and `extract.py` writes each puzzle's rules, `reword.py` holds the touch notes and the colour rewording), `games/puzzles/stb/` (stb_truetype, public domain), `games/kindle/`
- **Backend:** none.
- **Status:** live
- **Launch:** `device/launcher/Puzzles.sh` → `run.sh /mnt/us/klinux/games/puzzles ./puzzles`.
- **State:** `/mnt/us/klinux/games/puzzles/` (binary, `help/<puzzle>.txt`, `Cardo-Regular.ttf` from `apps/kit/fonts/`); `saves/<puzzle>.sav` beside it, each puzzle in play written whole then renamed.
- **Mac:** `games/build.sh`, `bin/put-puzzles` (`bin/deploy` sends the binary and `bin/put-puzzle-help`'s texts and font too).
- **Tests:** `games/puzzles/test.sh [dir]` plays every puzzle on a fake screen into PNGs (the save kept and restored, the glass never missing a change), checks help clearance from the clock and bottom buttons in portrait and host landscape renders, and fuzzes each under ASan and UBSan ([testing.md](testing.md#native-games)).
- **Notes:** `help.c` and `helpdoc.c` the how-to page (laid out at run time, nothing remembered) set by `ttf.c` in Cardo, `chooser.c` the page of names, `play.c` the play page, `pointer.c` a finger as the mouse (`cue.c` the right-button cue), `board.c` upstream's drawing onto the screen, `palette.c` and `palette_fixes.c` colours to the sixteen greys with hatching where two would look alike, `screen.c` only what changed goes to the glass (A2 for black and white, GL16 for greys, a clean refresh after a solve or forty updates), `store.c` the saves, `quirks.c` an upstream Tracks fault kept away. Making a large puzzle may take long: the watchdog waits up to ten minutes for it (`stop_busy`). Puzzles played by dragging need a real finger: synthetic drags do not register ([working-on-the-device.md](working-on-the-device.md#screenshots-and-taps)).

## System

### Sleep-screen pictures
- **ID:** `sys.wallpapers`
- **Purpose:** Asher's own pictures on the sleep screen, with a turned set while the launcher is on its side.
- **Where:** The sleep screen.
- **Reach:** Sleep the Kindle.
- **Requires:** the boot job `klinux-screensavers.conf`.
- **Selector:** none — drawn by the Kindle.
- **Code:** `bin/kindle-wallpapers`, `device/screensaver/klinux-screensavers.conf`, `device/screensaver/side.sh`
- **Backend:** none.
- **Status:** live
- **State:** `/var/local/screensavers/`, `/var/local/screensavers-wide/`, `/tmp/klinux-sleepside`.
- **Mac:** `bin/kindle-wallpapers <folder>|wide|off` (needs ffmpeg and pngquant).
- **Tests:** none.

### Always on the tailnet
- **ID:** `sys.tailnet`
- **Purpose:** Keeps Tailscale and the key-only SSH server up whenever Wi-Fi is connected, not only while an app is open.
- **Where:** Nothing on screen.
- **Reach:** `bin/kindle-tailnet on`.
- **Requires:** `/mnt/us/klinux/tailnet-always` and the boot job `klinux-tailnet.conf`.
- **Selector:** none — background job.
- **Metadata:** [Tailnet capability](extra-apps.md#manifest-capabilities) is declared in each app manifest and projected into `device/home/apps.generated.sh`.
- **Code:** `device/net/always.sh`, `device/net/klinux-tailnet.conf`, `device/net/tailscale.sh`, `device/net/ssh.sh`
- **Backend:** none.
- **Status:** live
- **State:** `/tmp/klinux-tailnet.pid`; tailscaled state in `<image>/var/lib/tailscale`.
- **Mac:** `bin/kindle-tailnet on|off|status`.
- **Tests:** none.
- **Notes:** Costs some battery and about 25 MB of memory while the Kindle is awake. Asleep, it is off Wi-Fi and so off the tailnet.

### Local model in the terminal
- **ID:** `sys.llm`
- **Purpose:** `llm` in the terminal: one answer or a chat with the tiny local model.
- **Where:** Terminal.
- **Reach:** `llm "question"` or `llm`.
- **Requires:** `/mnt/us/klinux/bin/llama-completion` and a model in `/mnt/us/klinux/models`.
- **Selector:** none — command line.
- **Code:** `rootfs/usr/local/bin/llm`, `llm/Dockerfile`, `llm/build.sh`, `llm/measure.py`, `device/llm/fetch-models.sh`
- **Backend:** none.
- **Status:** live
- **State:** `/mnt/us/klinux/bin/`, `/mnt/us/klinux/models/`.
- **Mac:** `llm/build.sh` (Docker, into `dist/llm/`), `bin/kindle-put` to send a binary.
- **Tests:** none.

## Shared web-app plumbing

Not a feature of its own; every web-app entry above relies on it.

- `apps/kit/kit.js` (generated port configuration plus `apps/kit/kit-source.js`), `apps/kit/kit.css`: paging, taps (`data-tap` and `Kit.on`), requests that wait for the helper's key, the first screen drawn from a kept copy (`Kit.seed`, `Kit.first`; a copy kept under another build, `build.js`, is dropped), a long block run on across pages at line boundaries (`Kit.pager(…, { split: true })`, long-form content), memory cache (`Kit.load`, `Kit.keep`, `Kit.warm`), Close (`Kit.quit` opens `net.klinux.home`), show/hide hooks, helper recovery and current-route refresh (`Kit.refresh`). The copies in each `apps/*/static/` and `loom/loomlib/web/static/` are overwritten by `bin/deploy`; edit `apps/kit/`.
- **Design reference:** [platform language and specimens](../design/language.md); current API: [kit README](../apps/kit/README.md).
- `apps/kit/lang.css`, `apps/kit/menu.js`, `apps/kit/icons.js`, `apps/kit/prefs.js`, `apps/kit/pages.js`, `apps/kit/tabs.js`, `apps/kit/icons/`: opt-in design language (Notes uses it). Left Back only with an in-app destination, centred title, one action left of the right-hand ☰/×, paginated right menu/drawer, icon registry, shared preferences, pointer page turns and bottom destination tabs (opt-in apps). `KitMenu.keys(event, openMenu)` owns MENU (77/93), menu arrows, Enter and Esc (which goes Back when closed) for Loom, Notes, Bible, Reader and the web games; each app keeps its extra keys and input/sheet guards. New generated scripts use `kit-` prefixes in app folders to preserve existing private modules; see [the kit API](../apps/kit/README.md). Preferences use the [launcher store](device.md#flag-files).
- `apps/kit/hold.js`, `apps/relay/panel.py`: Bible and Loom press-and-hold detection; `bin/deploy` copies the script into the Bible’s and Loom’s static folders and the panel module into Loom’s separate Python package. The copies are committed and checked against their sources by `apps/test_copies.py`.
- `apps/relay/httpd.py`: the helper's loopback server, the page key (`static/key.js`), keep-warm and shut (`/tmp/relay-<port>.pid|.want|.name|.writing` inside the image; Loom also uses `.guard` and `.safe`).
- `apps/relay/shelf.py`, `apps/relay/screen.py`: last copy of each screen, drawn at once and refreshed behind; a copy kept by another build (`App.mark_build`, `relay/httpd.py`: a hash of the app's code, also written to `static/build.js` for the page; `bin/deploy` removes it) is never answered.
- `apps/relay/upstream.py`: kept-open HTTPS to a tailnet site through `localhost:1055`.
- `apps/relay/turn.py`, `apps/relay/keyboard.py`: turning the window, and telling the page a Bluetooth keyboard is connected.
- `apps/kit/tests/`, `apps/test_page_lifecycle.py`, `apps/test_helper_lifecycle.py`: shared menu keyboard/resize regression coverage, lifecycle, helper recovery, current-route freshness and serialized launch checks.
- `device/launcher/webapp.sh`, `device/launcher/page.sh`, `device/power/helpers.sh`, `device/power/keeper.sh`, `device/lock.sh`: launch, keep warm, shut and stop ([device.md](device.md#power-and-the-keeper)).

## Mac-side tools

Every script in `bin/`, with the entry it belongs to.

| Script | Does | Entry |
|---|---|---|
| `bin/k` | Run a command on the Kindle as root over SSH | [working-on-the-device.md](working-on-the-device.md) |
| `bin/kindle-place` | Check and atomically replace one live file | [working-on-the-device.md](working-on-the-device.md#single-live-file) |
| `bin/deploy` | Copy everything to the Kindle | [working-on-the-device.md](working-on-the-device.md#deploy) |
| `bin/kindle-lock` | Take, refresh, inspect and release the shared device lease | [working-on-the-device.md](working-on-the-device.md#device-lock) |
| `bin/kindle-shot` | Screenshot of the Kindle's screen | [working-on-the-device.md](working-on-the-device.md#screenshots-and-taps) |
| `bin/kindle-tap` | Tap the screen through X (web apps, launcher, terminal) | [working-on-the-device.md](working-on-the-device.md#screenshots-and-taps) |
| `bin/kindle-hold` | Hold the Kindle awake for a transfer | [working-on-the-device.md](working-on-the-device.md#awake-holds) |
| `bin/kindle-put` | Send one big file in resumable pieces | `sys.llm` |
| `bin/kindle-home` | Launcher on, lean or off | `home.launcher` |
| `bin/kindle-tailnet` | Always on the tailnet, on or off | `sys.tailnet` |
| `bin/kindle-wallpapers` | Sleep-screen pictures | `sys.wallpapers` |
| `bin/kindle-utility` | Forced command for the Kindle's utility key | `app.reader`, `app.notes` |
| `bin/kindle-outbox` | Reader's queue, as the utility key sees it | `app.reader` |
| `bin/kindle-save` | Queue pages for Reader and send them | `app.reader` |
| `bin/kindle-notes` | Keep Notes backups in `~/kindle-notes` | `app.notes` |
| `bin/bible-build` | Build the Bible text from an ePub | `app.bible` |
| `bin/bible-put` | Send the Bible text | `app.bible` |
| `bin/put-openrouter-key` | Put the OpenRouter key on the Kindle unseen | `app.loom` |
| `bin/put-button-mapper` | Install pinned upstream mapper and library editor | `sys.bluetooth` |
| `bin/put-hid-passthrough` | Install pinned upstream HID host and BT Manager | `sys.bluetooth` |
| `bin/put-kterm` | Install kterm 2.6 | `term.terminal` |
| `bin/put-doom` | Send Doom and its WAD | `game.doom` |
| `bin/put-freedoom` | Send Freedoom Phase 1 and 2 | `game.freedoom` |
| `bin/put-snake` | Send Snake | `game.snake` |
| `bin/put-puzzles` | Send Puzzles | `game.puzzles` |
| `bin/put-puzzle-help` | Send the puzzles' how-to texts and font | `game.puzzles` |

## Coverage

- `device/env.sh`, `device/mount.sh`, `device/umount.sh`, `device/enter.sh` — mounting and entering the image ([device.md](device.md))
- `device/mkimage.sh`, `device/provision.sh` — one-time image setup
- `device/power/` — awake holds, the keeper and the helpers ([device.md](device.md#power-and-the-keeper))
- `device/tools/touch.py` — synthetic panel taps, drags and two fingers for testing (`test_touch.py` checks its paths) ([working-on-the-device.md](working-on-the-device.md#screenshots-and-taps))
- `device/net/wifi-awake.sh` — not called by any script on `integration`
- `device/bt/mapper.sh` — optional Bluetooth button mapper gate ([device.md](device.md#bluetooth-button-mapper)); UART bring-up diagnostics are deliberately excluded.
- `apps/home/static/kit.js`, `apps/*/static/kit.*` — copies of `apps/kit/`

Helper startup identity (`relay-<port>.starting`), safe retained-helper replacement and busy Loom return follow [the device lifecycle](device.md#last-app-lifecycle). The Terminal entry closes retained pages in `device/session.sh`.

## Extension deployment and shared lifecycle

`apps/generate_manifests.py` and `apps/manifest/` validate per-app manifests and generate
Home shelves, resume ports and shell dispatch. `tools/stage-deploy` composes public
core and external roots into a disposable runtime directory; `bin/deploy` uploads that
staged tree. `bin/kindle-config` reads the local connection settings used by `bin/k`.
Configuration and lifecycle capabilities are defined in [extra-apps.md](extra-apps.md).
`device/launcher/page.sh` owns retained-page reuse and closure, with the helper drain
and identity checks in `device/power/helpers.sh` and the relay reopen hooks.

Puzzles’ library entry is `device/launcher/Puzzles.sh`; the runner is
`device/games/run.sh`, with frontend, upstream source and help under `games/puzzles/`.
`games/build.sh` builds it locally; no prebuilt FBInk-linked binary ships in a release.
Chess ships original MIT-licensed SVG sources and generated piece PNGs;
[artwork and rendering](../apps/chess/art/README.md) owns their provenance and recipe.
`apps/chess/static/view.js` keeps letter pieces as a fallback when an image fails to load.

## Backup and removal

- **ID:** platform.recovery
- **Purpose:** Verified user-data backup, fresh-install restore and guarded full removal.
- **Mac:** `bin/kindle-backup`, `bin/kindle-restore`, `bin/kindle-uninstall`, `bin/kindle-root`.
- **Code:** `tools/kindle_data/`, `device/uninstall-stop.sh`, `device/umount.sh`.
- **State:** External Mac backup and SHA-256 manifest; existing device lock.
- **Tests:** `apps/test_kindle_recovery.py`.
- **Recovery:** [Undo and recovery](install.md#undo-and-recovery) owns scope and commands.

## Bluetooth packages and firmware network stubs

- **ID:** sys.bluetooth
- **Purpose:** Pair Bluetooth input devices and bind buttons through upstream managers.
- **Reach:** Bluetooth tile (`apps/bluetooth/manifest.json`, external BTManager.sh);
  Button Mapper library entry remains upstream MapperManager.sh (not a generated wrapper).
- **Code:** `tools/kindle_extras/`, `device/bt/mapper.sh`,
  `device/bt/stop.sh`, `device/bt/kindle-button-mapper.conf`,
  `device/bt/hid-passthrough.conf`; `bin/kindle-root` owns system writes.
- **Install:** `bin/put-button-mapper`, `bin/put-hid-passthrough`; no daemon starts
  during installation. HID boot startup is opt-in.
- **Backend:** Upstream loopback management APIs: 127.0.0.1:8321 (HID) and
  127.0.0.1:8322 (mapper editor); no new LAN listeners.
- **State:** /mnt/us/kindle-button-mapper/config.ini, /mnt/us/kindle_hid_passthrough/config.ini,
  devices.conf and cache; private pairing keys are backed up, never committed.
  Ownership receipts live under /mnt/us/klinux/extras.
- **Tests:** `apps/test_kindle_extras.py`, `apps/test_kindle_recovery.py`, `apps/test_bt_mapper.py`.
- **Removal:** Guarded `bin/kindle-uninstall` removes receipt-owned program files,
  wrappers, rules and jobs; preserves user config and unknown installations.
- **USB networking / VNC:** Stock firmware job stubs, absent executables and enable
  flags on the inspected device. Not installed or removed by this project.
  [Installation scope and security](install.md#bluetooth-and-network-tools) owns the details.
