# Testing

Every command here runs on the Mac from the repository root unless it says otherwise. Run the
tests for what you touched, plus the docs check, before you open a pull request. What runs on
the device is in [working-on-the-device.md](working-on-the-device.md).

## Commands by area

| Area | Command |
|---|---|
| Python helpers (all of `apps/`, the docs check included; takes a few minutes) | `cd apps && python3 -B -m unittest discover -s . -t . -p 'test_*.py'` |
| Loom | `cd loom && python3 -B -m unittest discover -s tests && node tests/pages.test.js && node tests/nodemenu.test.js && node tests/language.test.js` (the second is the page arithmetic, hold slop and immersive thirds; the third the node menu underlining its node; the fourth is the synthetic-route browser check, skipping successfully without Playwright/Chromium) |
| Reader page (tables, touch, lifecycle) | `for t in apps/reader/tests/*.test.js; do node $t; done` |
| Chess | `for t in apps/chess/tests/*.test.js; do node $t; done` |
| Minesweeper | `for t in apps/mines/tests/*.test.js; do node $t; done` |
| Reader, Notes, Bible, relay | in the Python helpers' command above |
| 2048, Sokoban, launcher popup | `for t in apps/game2048/tests/*.test.js apps/sokoban/tests/*.test.js apps/home/tests/*.test.js; do node $t; done` |
| Puzzles: every puzzle drawn, saved and fuzzed | `sh games/puzzles/test.sh [folder for PNGs]` (default `/tmp/puzzles-shots`) |
| Puzzles' how-to texts (markup extraction, no colour words left) | run by `games/puzzles/test.sh`; alone: `cd games/puzzles/help && python3 -B -m unittest test_extract` |
| Doom's drag pad maths | `cc -Wall -Wextra -Igames/doom/src -o /tmp/steer-test games/doom/test.c games/doom/src/steer.c -lm && /tmp/steer-test` |
| Doom's D-pad holds and taps | `cc -Wall -Wextra -Igames/doom/src -o /tmp/hold-test games/doom/test_hold.c games/doom/src/hold.c && /tmp/hold-test` |
| `touch.py` drag paths | `cd device/tools && python3 -B -m unittest test_touch` |
| Snake rules | `cc -Igames/snake/src -o /tmp/snake-test games/snake/test.c games/snake/src/snake.c && /tmp/snake-test` |
| Native idle deadlines, screen repair and Doom's partial frames | `sh games/test/idle.sh` (ASan and UBSan; also runs in CI) |
| Shared lifecycle / Loom hidden retry | `node apps/kit/tests/lifecycle.test.js && node apps/kit/tests/loom-lifecycle.test.js`; launcher tests run with Python helpers (`apps/test_page_lifecycle.py`) |
| Shared hold | `node apps/kit/tests/hold.test.js`; panel coverage runs once in `apps/relay/tests/test_panel.py` with the Python helpers |
| Device lease | `cd apps && python3 -B -m unittest test_kindle_lock` (temporary `KINDLE_LOCK`, no device access) |
| Shell scripts | `sh -n <script>`; launch ordering is exercised with disposable device-command stand-ins by `apps/test_page_lifecycle.py` |

## The docs check

`apps/test_docs.py` fails when the docs and the code disagree on facts it can check:

- every app in `apps/` with a `static/` folder, every `device/launcher/*.sh`, every `bin/*`
  script, every game in `games/` and every helper port is named in
  [feature-map.md](feature-map.md);
- every boot job (`device/**/*.conf`) and flag file is named in [device.md](device.md);
- the port in an app's code matches the port its library entry passes, and no two apps claim
  one port;
- every repository path (including `design/`) written in backticks in a doc
  exists, and every relative link resolves.

It runs with the Python helpers' command above. When it fails, fix the doc in the same pull
request; when a check is wrong, fix the check.

## Web pages in a headless browser

Each helper takes `--dev`: it serves its page over HTTP on its usual port and asks for no page
key, so a desktop browser can drive it. Check the port is free first (`lsof -iTCP:<port>
-sTCP:LISTEN`), use throwaway folders for state, and stop the helper when you finish. A helper
writes `/tmp/relay-<port>.pid` on the Mac and `static/key.js` (ignored by git); delete both
afterwards, and run `git clean -ndX` to see what else it left.

| App | Run from `apps/` | Open |
|---|---|---|
| Notes | `NOTES_DIR=$(mktemp -d) NOTES_PREFS=/tmp/notes-prefs.json NOTES_BACKUP_SSH=true python3 -m notes --dev` | `http://127.0.0.1:8381/` |
| Reader | `READER_CACHE=$(mktemp -d) READER_SAVED=$(mktemp -d) READER_STATE=/tmp/reader-state.json python3 -m reader --dev` | `http://127.0.0.1:8380/` |
| Bible | `BIBLE_TEXT=<built text folder> BIBLE_DATA=$(mktemp -d) python3 -m bible --dev` | `http://127.0.0.1:8383/` |
| Loom | From `loom/`: `LOOM_HOME=$(mktemp -d) LOOM_CONFIG=/tmp/loom.json python3 -m loomlib --touch --engine fake` | `http://127.0.0.1:8377/` |
| Chess, Minesweeper, 2048, Sokoban, launcher | `python3 -m http.server 8090 -d apps/<app>/static` from the repo root | `http://127.0.0.1:8090/` |

These runs are checks, not the look: screens for a report come from the Kindle itself ([AGENTS.md](../AGENTS.md)). Headless Chromium runs modern JavaScript the Kindle can't. Read the diff for ES5 yourself
([device.md](device.md#web-app-platform)) and look at every screenshot before you report.

The hold source is `apps/kit/hold.js`, copied into the Bible's and Loom's static
folders, and Loom carries a copy of `apps/relay/panel.py` because it ships as its own
package. The copies are committed, like `kit.js`'s; edit the source, then run the copy
lines from `bin/deploy` (or deploy). `apps/test_copies.py` fails when a copy differs. The panel tests run only in relay.

## Native games

`sh games/test/idle.sh` checks screen repair and sleep deadlines against a fake clock and
framebuffer, including refresh retries and a narrow overwritten patch. It also checks Doom's
changed-row refresh bounds and the picture rows recreated for repairs. On Linux (including CI)
it checks power-button polling and short-tap release deadlines; that check needs Linux input
headers and is skipped on the Mac. These host checks do
not measure CPU use or establish e-ink behavior on the device.
The Puzzles rendering checks also ensure that a still finger postpones cleaning without
leaving a deadline that makes the game loop spin.

`games/puzzles/test.sh` builds every puzzle with our front end against a fake screen
(`games/puzzles/test/fake_eink.c`), plays each through its real pages into PNG frames (look at
them), checks the save is kept and restored and that the glass never misses a change, then
taps at random on every puzzle under ASan and UBSan (`TOUCHES`, default 400; `SEED`; a puzzle's
name as `PUZZLE` limits it). `games/snake/test.c` checks Snake's rules. `games/doom/test.c` checks Doom's drag maths and `games/doom/test_hold.c` its D-pad holds and taps. The how-to texts are extracted from the manual by `games/puzzles/help/` and checked by `test_extract.py` (every puzzle has rules and a touch section, no colour words, no markup left); `test.sh` also screenshots every how-to page.
The `help-portrait` and `help-landscape` output folders render all help pages and
missing-text/font fallbacks with a simulated clock. Checks reject help ink in the
shared Kindle status area or against the bottom buttons. Landscape is a host
layout check at the panel's rotated dimensions; the device binary currently
accepts portrait only.

## Kindle-like engine and device scripts

`emu/shot.sh` renders a page in QtWebKit 534.34 (the Kindle browser's engine generation) to a 16-gray PNG, and `emu/run-device.sh` runs a device script in an armv7 Alpine container with stubs for `lipc` and `eips`. What they do and do not stand in for: [emu/README.md](../emu/README.md). They add to, and do not replace, the Kindle itself.

## Cross-builds

```sh
games/build.sh      # dist/doom/doom, dist/snake/snake, dist/puzzles/puzzles
llm/build.sh        # dist/llm/llama-completion, llama-server, llama-bench
```

Both build in Docker (`debian:trixie-slim` with an armhf cross toolchain) and remove their build
image when done (`KEEP_IMAGE=1` keeps the games image). Leave every other container and image on
the Mac alone. `dist/` is ignored by git.

## Last-app verification

Run every Node suite (including browser suites) and all helper/docs tests.

CI ([`.github/workflows/ci.yml`](../.github/workflows/ci.yml)) runs this set on every pull request, on Linux with the Python and Node versions declared in the workflow.

## Shared asset copies and export checks

Refresh core assets without deploying or contacting a device:

```sh
python3 -B apps/generate_manifests.py
python3 -B -c 'import sys; from pathlib import Path; sys.path.insert(0,"apps"); from manifest import load; from manifest.assets import copy_assets; copy_assets(Path("."), load(Path(".")))'
```

This is the asset-copy operation used by `bin/deploy` in its isolated staging tree.
Run `python3 -B tools/scan-public` for the public boundary, and
`python3 -B tools/stage-deploy <new-temporary-directory>` for a no-device runtime
bundle. See [extra-apps.md](extra-apps.md) for optional app roots and local config.
Run browser tests sequentially, one file at a time, with `CHROME` naming your
headless Chromium executable. Never run concurrent browser suites.

CI installs pinned Playwright and its Chromium headless shell using the official CLI,
then sets `CHROME` for the sequential Node loop. Locally, the browser helper also
finds a global Playwright install and the standard macOS or Linux browser cache
(`PLAYWRIGHT_BROWSERS_PATH` overrides the cache). Missing prerequisites fail when
`CI` is set; otherwise the suite prints a skip, which is not browser evidence.
Synthetic page routes serve the shared Controls assets from the kit sources, so
browser suites do not depend on ignored deploy copies.
