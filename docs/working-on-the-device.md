# Working on the device

How to reach the Kindle, see what it is doing, open and close apps, read logs, deploy, and undo.
Read [AGENTS.md](../AGENTS.md) for the rules first; paths and ports are in
[device.md](device.md).

## Before you touch it

1. **Is the device owner using it?** Check what is in front (below). If they are reading, writing or playing,
   don't drive the screen; work on the Mac or ask.
2. **Is another agent on it?** Take the [device lock](#device-lock) before launching, closing or deploying anything.
3. **Plan your undo.** Every change below has its way back in [Undo and recovery](#undo-and-recovery).

## Device lock

Run `bin/kindle-lock take --wait 60 --who NAME` before device work, with a name
that is yours alone (your branch or task). The lease belongs to that name, not to a
shell, so it holds across your separate commands. Run `bin/kindle-lock refresh --who NAME`
during long checks, before 20 minutes pass, and `bin/kindle-lock give --who NAME` when
done. Taking it again under your own name renews it. `bin/kindle-lock who` shows the
holder. A lease without a refresh for 20 minutes (`KINDLE_LOCK_TTL` seconds) is reclaimed,
naming the previous holder, as is a bare `mkdir` lock that old. `--pid PID` is optional:
give it a process that lives as long as the work (a test runner), and the lease ends
when that process does. `KINDLE_LOCK` overrides the shared Mac-side path. The lock coordinates
agents; still check whether the owner is using the Kindle.

## Reach it

Set `KINDLE_HOST` and optionally `KINDLE_PORT` (default 2222), or copy
`config/example.env` to the ignored local settings file. `KINDLE_CONFIG` can name
a settings file outside the checkout. `bin/k` uses the configured host-key alias
and the local SSH identity. It fails before SSH if no host was configured.


`bin/k <command>` runs a command on the Kindle as root. With no command it opens a shell.

`bin/k true` (exit 0) is the cheapest check that it is reachable.

## See what it is doing

| Question | Command |
|---|---|
| What is in front | `bin/k 'lipc-get-prop com.lab126.appmgrd activeApp'` |
| Launcher, flags, memory | `bin/kindle-home status` |
| Is it held awake | `bin/k 'lipc-get-prop com.lab126.powerd preventScreenSaver; ls /tmp/klinux-awake.d'` |
| Battery | `bin/k 'lipc-get-prop com.lab126.powerd battLevel'` |
| Free memory | `bin/k 'grep MemAvailable /proc/meminfo'` |
| Helpers running | `bin/k 'netstat -ltnp \| grep 127.0.0.1:83'` |
| Native game running | `bin/k 'pidof doom snake puzzles'` (Freedoom runs as `doom`) |
| tmux sessions | `bin/k 'sh /mnt/us/klinux/device/enter.sh tmux ls'` |

`activeApp` values: `net.klinux.home` (the launcher), `net.klinux.<app>` (one of our web apps),
`com.lab126.KPPMainApp` (Amazon's home), `tech.hackerdude.shell_integration.launcher` (the
scriptlet runner, which stays in front under the terminal and a game).

## Awake holds

A transfer or a long check needs the Kindle awake with Wi-Fi out of power saving.

- `bin/kindle-hold 600` holds for ten minutes and gives back by itself (an hour at most).
- `bin/kindle-hold off` gives back now. Run it when you finish, even after a failure.
- Never set `preventScreenSaver` by hand; a forgotten one drains the battery.
- STAY AWAKE in the launcher's controls is the user's own hold (`stay` in `/tmp/klinux-awake.d`). Leave
  it as the user set it: your hold and the user's switch are counted apart, so neither ends the other.

`bin/deploy` and the `bin/put-*` scripts take and give back their own hold.

## Open and close apps

Open an app exactly as the tile does, by running its library entry detached, so the SSH
session does not wait on it:

```sh
bin/k 'setsid sh /mnt/us/documents/Reader.sh >/tmp/open-reader.log 2>&1 </dev/null &'
```

Any `device/launcher/*.sh` except `webapp.sh` and `page.sh` works the same way (the copies in
`/mnt/us/documents` are the same files). Do not start an app with `lipc-set-prop com.lab126.appmgrd
start`: the library entry also starts the helper, shows the page and keeps it warm. The launch logs to `/tmp/klinux-<app>-launch.log`;
launches serialize, and repeated requests reuse the current page.

Bring the launcher to the front, which is what every app's Close does:

```sh
bin/k 'sh /mnt/us/klinux/device/home/show.sh'
```

The page stays warm; the keeper shuts its helper independently. Check with
`lipc-get-prop com.lab126.appmgrd activeApp` (the launcher is `net.klinux.home`). When opening a different app, the shared gate confirms the old page is gone
(`pgrep -f "mesquite -l net[.]klinux[.]<app>"`, `pidof doom snake puzzles`): two copies of a
heavy app at once can hang the Kindle. A native game closes with its QUIT; the terminal with
`Ctrl-b d` or `exit`.

## Screenshots and taps

The main session has used these methods throughout. The scripts below package them; they were
not re-run on the device when they were committed.

**Screenshot.** `bin/kindle-shot <out.png>` reads the framebuffer (`/dev/fb0`) over SSH and
crops it to the screen. It is half size by default, which is cheap to look at; tap coordinates
are then the picture's ×2. `--full` keeps the screen's own pixels. It works for everything on
screen: web apps, the terminal, native games. Look at every screenshot before reporting.

**Taps in web apps, the launcher and the terminal.** `bin/kindle-tap X Y` (screen pixels) clicks
through X with `xdotool` inside the image. Keys go the same way:

```sh
bin/k 'sh /mnt/us/klinux/device/enter.sh sh -c "DISPLAY=:0 xdotool key Return"'
```

`xdotool` comes with the image (`device/provision.sh`, [device.md](device.md#the-alpine-image)).

**Taps in native games.** These take the touch panel for themselves, so an X tap
never reaches them. Write a finger to the panel instead:

```sh
bin/k 'sh /mnt/us/klinux/device/enter.sh python3 /mnt/us/klinux/device/tools/touch.py X Y'
```

`device/tools/touch.py` writes one multitouch contact (tracking id, position, `BTN_TOUCH`,
`SYN_REPORT`; down, a hold, up; `--hold SECONDS` makes a long-press, e.g. `--hold 0.8`) to `/dev/input/event2`, the goodix panel, whose axes run
0..1072 and 0..1448 the upright way (checked 2026-11-15; `--dev` picks another node). It works in
web apps too. A page is sent nothing from a press of half a second or more (the browser drops it), so a hold
is seen only by a helper that reads the panel itself (`apps/relay/panel.py`, shared by Bible and Loom); `--hold 1.0` drives those.

**Drags and two fingers.** `--finger "X,Y>X,Y>..."` lands a finger on the first point, moves it
through the rest in steps of at most 12 px (`--step` seconds apart) and holds `--hold` seconds on the
last; give it twice for two fingers at once (FIRE held while dragging in Doom). Details in the
script's docstring. Whether a web app takes a synthetic drag as a swipe is unproven (2048 did not
2026-11-15); the native games' drags are checked this way.

**Power button.** A `KEY_POWER` press written to `/dev/input/event0` has worked as a synthetic
power-button press. There is no tool for it. It puts the Kindle to sleep and so ends your SSH
session.

**On the Mac.** Pages can also be driven in headless Chromium at the Kindle's page size
([testing.md](testing.md#web-pages-in-a-headless-browser)). Headless Chromium is not WebKit 534 and does not reproduce the Kindle's
timing.

## Logs

| Log on the Kindle | Written by |
|---|---|
| `/tmp/klinux-<app>-launch.log` | The library entry and `webapp.sh`, with the Kindle's uptime per step |
| `/tmp/loom-touch.log` | The loom's helper |
| `/tmp/klinux-session.log` | The terminal (`device/session.sh`) |
| `/tmp/klinux-home.log` | The library entry Home |
| `/tmp/klinux-game.log` | The native game running now (`device/games/run.sh`) |
| `/var/tmp/alpine/var/log/tailscaled.log` | tailscaled |
| `/mnt/us/klinux/battery.log` | The keeper's battery notes |

Read them with targeted commands (`tail -n 40`, `grep`), not whole-file dumps.

## Single live file

Use `bin/kindle-place LOCAL_FILE DEVICE_PATH` to change one live file, with the same
exclusive access and deployment authorization as a full deploy:

```sh
bin/kindle-place apps/home/static/apps.js /mnt/us/klinux/apps/home/static/apps.js
```

It checks JavaScript with `node --check`, shell with `sh -n`, and JSON with Python before
sending anything. The destination must be under `/mnt/us/klinux/`. It uploads to a sibling
temporary file, verifies its byte count, preserves an existing target's permissions, then
renames it over the target. `KINDLE_HOST`, `KINDLE_PORT` and `KINDLE_CONFIG` select the connection as with `bin/k`.
Keep the previous local version to undo: put that version back with the same command.

**Never edit live device files in place with sed/echo; use `bin/kindle-place` (or `bin/deploy`).**
A running page can reload between writes and read broken JavaScript. Atomic replacement keeps
the previous complete file visible until the new one is ready.

## Deploy

```sh
bin/deploy
```

Deploy changes what the user is running. Deploy only when the work is meant for the device, from
an explicitly selected release tag or dev commit, only while
`bin/k 'lipc-get-prop com.lab126.appmgrd activeApp'` says `net.klinux.home`, and say what you
deployed.

Deploy first builds an isolated runtime tree, including any `KINDLE_EXTRA_APPS`
roots, then sends a whole verified archive. It never regenerates private registries
in the checkout. See [extra-apps.md](extra-apps.md) for staging without a device.

Other things that go to the device:

| What | Script |
|---|---|
| Freedoom Phase 1 and 2 (needs Doom's binary) | `bin/put-freedoom` |
| Doom with its WAD; Snake; Puzzles | `bin/put-doom`, `bin/put-snake`, `bin/put-puzzles` (after `games/build.sh`) |
| kterm | `bin/put-kterm` |
| A big file in pieces (llama.cpp binaries) | `bin/kindle-put <file> <path on the Kindle>` |
| Models | `bin/k 'sh /mnt/us/klinux/device/llm/fetch-models.sh'` (downloads on the Kindle) |
| Bible text | `bin/bible-put <outdir>` |

## Undo and recovery

| To undo | From the Mac | Without SSH |
|---|---|---|
| The launcher as home screen, lean mode | `bin/kindle-home off` | Delete `klinux/home-launcher` over USB and restart |
| Lean mode only | `bin/kindle-home on` | As above |
| Always on the tailnet | `bin/kindle-tailnet off` | Delete `klinux/tailnet-always` over USB and restart |
| Own sleep pictures | `bin/kindle-wallpapers off` | — |
| An awake hold | `bin/kindle-hold off` | — |
| A stuck app | Bring the launcher forward (above); the keeper stops its helper | The library entry Home |

Each boot job stays on the system partition after its flag is gone and does nothing without it.
Full removal uses the guarded uninstall flow in [installation recovery](install.md#undo-and-recovery);
only explicit removal authorization permits deleting jobs or the Alpine image.

## After testing

- Give back every awake hold and confirm `preventScreenSaver` is `0` (or `1` with the user's STAY AWAKE
  switch on, which you leave as it is).
- Delete what you created: test notes in `/mnt/us/notes`, Bible marks, loom trees, game saves
  (Puzzles' in `/mnt/us/klinux/games/puzzles/saves/`),
  scripts copied to `/tmp`.
- Leave the launcher in front, or what the user had in front, and say what you changed.

## Last-app device check

The owner performs this after deploy, with exclusive device access and throwaway content.
No device evidence is implied by Mac checks. Read the
[lifecycle contract](device.md#last-app-lifecycle) before interpreting the results.
