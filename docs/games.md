# Native games

Further-port research: [3D and pseudo-3D candidates](3d-games.md), a dated survey
with its verification limits recorded.

Snake, Puzzles and Doom draw directly on the e-ink screen and use touch
controls. You build their ARMv7 executables yourself. The browser games
(Chess, 2048, Minesweeper and Sokoban) arrive with the ordinary app deployment
and need no native build or WAD.

Complete [installation](install.md), including SSH configuration, before any
command here that sends files to the Kindle. Run commands from the repository
root. These are instructions for your device; they have not been exercised on
a fresh Kindle as part of writing this guide.

## Build machine and shared build

On macOS, install Git’s command-line tools with `xcode-select --install`, install
Python 3.9 or newer, and install and start Docker using the
[official Mac installation guide](https://docs.docker.com/desktop/setup/install/mac-install/).
You also need curl, unzip, shasum, file and the normal shell utilities. The data
helpers use macOS md5. A Linux Docker host can cross-build the executables, but
the install/data helper commands below target macOS.

```sh
docker version
git --version
python3 --version
games/build.sh
file dist/snake/snake dist/puzzles/puzzles dist/doom/doom
```

There is one build entry point, not a separate build script per game.
`games/build.sh` invokes `games/Dockerfile`, whose Debian container installs
make, Git and the ARM hard-float GCC/libc cross toolchain. It fetches pinned
FBInk and doomgeneric source and compiles all three games as static ARM ELF
executables. No host ARM compiler or on-device compilation is needed.

| Game | Sources | Build output | Installed executable |
|---|---|---|---|
| Snake | `games/snake/src/`, `games/kindle/` | dist/snake/snake | /mnt/us/klinux/games/snake/snake |
| Puzzles | `games/puzzles/src/`, `games/puzzles/upstream/`, `games/puzzles/stb/`, `games/kindle/` | dist/puzzles/puzzles | /mnt/us/klinux/games/puzzles/puzzles |
| Doom / Freedoom | Fetched doomgeneric plus `games/doom/src/`, `games/kindle/` | dist/doom/doom | /mnt/us/klinux/games/doom/doom |

The build also runs `games/puzzles/help/make.sh` to fetch the pinned upstream
manual and generate dist/puzzles/help, and places Cardo-Regular.ttf beside it.
The public packaging change must update the font source path in games/build.sh;
the current path is not yet portable to the public app set. Keep the font’s LICENSE-Cardo notice with copies.
The already-vendored puzzle sources do not need to be fetched again; vendor.sh
is for maintainers updating the pin, not an installation prerequisite.

The temporary container and build image are removed on success. KEEP_IMAGE=1
keeps the image for a later build; use it only if you want that disk usage.
The binaries stay in dist. See [third-party notices](../THIRD_PARTY.md) before
redistributing linked builds.

## Snake

After the shared build:

```sh
bin/deploy
bin/k 'test -x /mnt/us/klinux/games/snake/snake'
```

Deploy installs the executable, runner and library entry. Open Games → Snake
in Home (or Snake in the stock library). Start a game, try each direction on
the pad, then tap QUIT and release your finger. Home should return. The game
keeps its best score in its own game folder.

## Puzzles

The same shared build creates Puzzles, its help and reading font:

```sh
bin/deploy
bin/put-puzzle-help
bin/k 'test -x /mnt/us/klinux/games/puzzles/puzzles && test -d /mnt/us/klinux/games/puzzles/help && test -f /mnt/us/klinux/games/puzzles/Cardo-Regular.ttf'
```

Deploy already calls put-puzzle-help; the explicit command is useful if only
help changed. Open Games → Puzzles. Choose a puzzle, open its how-to text,
make a move, try UNDO, quit and reopen. It should keep the puzzle in progress.
A long press acts as the right mouse button where a puzzle needs one.

## Doom engine with Freedoom

Freedoom is original, freely licensed game data, separate from the Doom engine.
The [official download page](https://freedoom.github.io/download.html) links
Phase 1+2 and release checksums. The
[v0.13.0 release](https://github.com/freedoom/freedoom/releases/tag/v0.13.0)
contains the [official game-data ZIP](https://github.com/freedoom/freedoom/releases/download/v0.13.0/freedoom-0.13.0.zip)
used by the helper’s fallback checksum. That archive was downloaded and its
SHA-256 matched the recorded value; both WADs and both notice files were present.
The helper normally
resolves the latest release and checks its published SHA-256; it refuses a
newer release without a usable checksum.

The shared build and deploy install the engine without downloading commercial
Doom data. Then fetch and send Freedoom:

```sh
bin/deploy
bin/put-freedoom
bin/k 'test -x /mnt/us/klinux/games/doom/doom && ls -l /mnt/us/klinux/games/freedoom'
```

The helper downloads freedoom1.wad and freedoom2.wad from the project’s official
GitHub release, together with COPYING.txt and CREDITS.txt, into
/mnt/us/klinux/games/freedoom. Phase 1 and Phase 2 use separate phase1 and phase2
save/settings folders. You do **not** need to run put-doom for Freedoom after
deploy has installed the engine, despite the older helper’s final message.

Open Games → Freedoom, then Freedoom 2. For each, start a level, move using the
touch pad and quit back Home before opening the other. Try a save: ESC → Save
Game → choose a slot → ENTER twice. Empty slots receive a default SAVE name.
Load Game should restore it. The launch entries set a larger heap, and the
installer disables the original save-size limit for Freedoom’s larger levels.

## Optional: Doom shareware

The project does not ship Doom’s copyrighted game data. For the original first
episode, `bin/put-doom` downloads the shareware data from
[Debian’s package directory](https://deb.debian.org/debian/pool/non-free/d/doom-wad-shareware/).
The exact package is
[doom-wad-shareware_1.9.fixed-5_all.deb](https://deb.debian.org/debian/pool/non-free/d/doom-wad-shareware/doom-wad-shareware_1.9.fixed-5_all.deb).
Debian’s [source packaging and copyright record](https://deb.debian.org/debian/pool/non-free/d/doom-wad-shareware/doom-wad-shareware_1.9.fixed-5.debian.tar.xz)
includes id Software’s shareware terms and its distribution clarification. This
is shareware, not an open-content substitute for Freedoom.

```sh
bin/put-doom
bin/k 'ls -l /mnt/us/klinux/games/doom/doom /mnt/us/klinux/games/doom/doom1.wad'
```

The helper needs curl, ar, tar with xz support and shasum. It verifies the
package SHA-256 and extracted WAD SHA-1 before sending the engine and doom1.wad
to /mnt/us/klinux/games/doom. Open Games → Doom, start Episode 1, move, save,
load and quit as above. The remaining episodes require purchased game data.

## Optional: your purchased DOOM.WAD

Copy DOOM.WAD from a legally owned Doom installation to dist/doom/DOOM.WAD
on your Mac. Do not commit or redistribute it. Keep that filename distinct
from the shareware file:

```sh
bin/k 'mkdir -p /mnt/us/klinux/games/doom'
bin/kindle-put dist/doom/DOOM.WAD /mnt/us/klinux/games/doom/DOOM.WAD
bin/k 'setsid sh /mnt/us/klinux/device/games/run.sh /mnt/us/klinux/games/doom ./doom -iwad DOOM.WAD >/dev/null 2>&1 </dev/null &'
```

Close any running native game first. The existing Doom tile explicitly selects
doom1.wad; uploading DOOM.WAD does not change that. The command above selects
your purchased file through the same game runner. You can also run it from a
Kindle SSH shell without the outer bin/k. Do not rename full-game data as
shareware. A permanent separate tile requires a launcher change.

## When a game does not open

Check the installed executable with test -x and confirm the WAD path and case
match the launch command. Inspect the runner’s log:

```sh
bin/k 'cat /tmp/klinux-game.log'
```

An Exec format error usually means a host binary was copied instead of the
ARM build. Permission denied calls for checking the executable mode; ordinary
deploy sets it. Missing WAD errors need the data install step, not another
engine build. Open one native game at a time and wait for it to close before
relaunching. QUIT, the power button and ten minutes without a touch end a game.

After a test, release transfer holds with `bin/kindle-hold off`. The game runner
releases its own awake hold when it exits. Home’s STAY AWAKE switch remains
yours to control. Do not remove saves merely to test an installation.
