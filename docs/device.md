# The device

What the Kindle is, where things live on it, what we installed and what a reboot puts back.
How to reach and drive it is in [working-on-the-device.md](working-on-the-device.md); which
files own each app is in [feature-map.md](feature-map.md).

## Hardware and firmware

| | |
|---|---|
| Model | Kindle Paperwhite 4 (2018, codename `rex`), firmware 5.18.1.1.1 (build 476968) |
| SoC | Freescale i.MX6 SoloLite: one ARMv7 Cortex-A9 core, NEON and VFPv3, no half-float NEON |
| RAM | 491 MB in all, about 170 MB free with Amazon's UI running; zram swap |
| Kernel | 4.1.15-lab126; modules allowed; no TUN, no UHID or uinput |
| Display | 1072×1448 e-ink, 16 greys, behind Xorg and the `awesome` window manager |
| Jailbreak | SpiderCat, then Jobman (`;kpm install jobman`) for SSH |

These were recorded on the device; the code relies on the screen size (`games/kindle/eink.h`),
the single core (`llm/Dockerfile`) and the missing TUN (`device/net/tailscale.sh`).

Third-party pieces on the Kindle that this repo does not install: Jobman (`/mnt/us/jobman`,
its dropbear is our SSH server) and FBInk (`/mnt/us/libkh/bin/fbink`).
Bluetooth releases use the [installation helpers](install.md#bluetooth-and-network-tools). kterm is installed by `bin/put-kterm`.
KOReader was removed on 2026-11-26 at Asher's request; to bring it back, install the upstream KOReader Kindle package the usual way.

## Bluetooth button mapper

The downloaded third-party Kindle Button Mapper lives at `/mnt/us/kindle-button-mapper`,
with the Upstart job `/etc/upstart/kindle-button-mapper.conf`. It consumed about 7.5% CPU
even with Bluetooth off (150 ticks in 20 seconds, sleeping in `hrtimer_nanosleep`: a poll
loop). `device/bt/mapper.sh sync` gates that job on `com.lab126.btfd BTstate`: on starts
it if stopped; off stops it through Upstart, including its normal cleanup. The radio
switch calls it after settling, the launcher watcher calls it each pass, and the home
boot script calls it before its launcher checks. An absent job or unreadable Bluetooth
state does nothing. It never enables Bluetooth or changes the rootfs job.

The binary's stable-run reset of `boot_attempts` is unknown. Immediately before each
start it issues, the gate resets `/mnt/us/kindle-button-mapper/boot_attempts` to zero,
so deliberate Bluetooth cycles cannot exhaust the job's three-start boot guard. This
counter is the only mapper file it writes; a failed reset prevents the start.
The disable-button-mapper flag blocks sync. The
short shared lock `/tmp/klinux-bt-mapper.lock` keeps overlapping callers from resetting
the counter during another start. Upstart still owns respawn and crash handling.

## Chevron controls

The launcher hides the stock pill and puts three dots of ours in its place (an
X window, `dots.py` in Alpine). Its watcher checks chrome process IDs and repairs
the hide after a restart, and restarts the dots if they died; launcher off stops
only the dots and restores the pill. State is under `/tmp/chevron/` (daemon pid,
chrome fingerprint, command lock and output). See the [daemon guide](../device/home/chevron/README.md)
for the key/stock-card decision, what is still unchecked and recovery. No system files change.

## Storage

| Mount | What it is |
|---|---|
| `/` | Amazon's system partition, read-only. `mntroot rw` / `mntroot ro` around a write. We write only the three boot jobs below |
| `/var/local` | Amazon's persistent partition: the app registry (`appreg.db`), web-app caches (`mesquite/`), our sleep-screen pictures |
| `/mnt/us` | The user FAT storage (FUSE), visible over USB. Everything of ours lives here |
| `/mnt/base-us` | The same FAT storage mounted raw: faster, `noexec`, so scripts run as `sh script.sh` |
| `/tmp` | tmpfs: cleared at every boot |

Plugging the Kindle into a computer turns on USB mass storage and pulls `/mnt/us` out from
under the image. Close the terminal and apps first.

### Our files

| Path on the Kindle | What |
|---|---|
| `/mnt/us/klinux/` | The deployed tree: `device/`, `apps/`, `loom/`, `rootfs/` (`bin/deploy`) |
| `/mnt/us/klinux/alpine.img` | The Alpine Linux image (ext4); `device/env.sh` prefers the `/mnt/base-us` path |
| `/var/tmp/alpine` | Where the image is mounted (`device/mount.sh`) |
| `/mnt/us/documents/*.sh` | Library entries, copied from `device/launcher/` by `bin/deploy` |
| `/mnt/us/klinux/bin/` | llama.cpp binaries (`llm/build.sh`, `bin/kindle-put`) |
| `/mnt/us/klinux/models/` | `.gguf` models (`device/llm/fetch-models.sh`) |
| `/mnt/us/klinux/games/<game>/` | Native game binaries, Doom's WAD, saves and best scores |
| `/mnt/us/klinux/games/freedoom/` | Freedoom's WADs and licence (`bin/put-freedoom`); `phase1/` and `phase2/` hold each phase's `default.cfg` and saves, run on Doom's binary |
| `/mnt/us/klinux/battery.log` | Battery level every ten minutes while something of ours is in use (`device/power/keeper.sh`) |
| `/mnt/us/klinux/jobman-config.toml.orig` | Jobman's original SSH config, before password login was turned off |
| `/mnt/us/extensions/kterm/` | kterm (`bin/put-kterm`) |
| `/mnt/us/notes/` | Notes app files |
| `/mnt/us/bible/` | Bible text, marks and place |
| `/var/local/screensavers/`, `/var/local/screensavers-wide/` | Sleep-screen pictures (`bin/kindle-wallpapers`) |

### The Alpine image

`device/mkimage.sh` makes it once and `device/provision.sh` installs the packages and copies
`rootfs/` in. `device/mount.sh` loop-mounts it at `/var/tmp/alpine` with `/dev`, `/dev/pts`,
`/proc`, `/sys`, `/mnt/us` and the X socket bound in, and copies the Kindle's `resolv.conf` and
time zone into it. It is idempotent and locked (`device/lock.sh`). `device/enter.sh` runs a
command inside it with a clean environment. `device/umount.sh` undoes it.

`xprop` and `xdotool` (which `bin/kindle-tap` uses) are installed by `device/provision.sh`;
on the current device `xdotool` was added by hand with `apk add` before it was in the recipe.

The image's `resolv.conf` is a copy. After the Kindle changes network every lookup inside the
image fails until it is copied again; `device/power/busy.sh` and every app launch do that.

## Boot jobs on the system partition

Upstart jobs installed through guarded `bin/kindle-root` writes in /etc/upstart.
Bluetooth helpers additionally install their exact-name udev rules. Root returns
read-only on success or failure. Bluetooth job names remain upstream-compatible.

| Job | Source | Installed by | Starts on | Does |
|---|---|---|---|---|
| `klinux-home.conf` | `device/home/klinux-home.conf` | `bin/kindle-home on` or `lean` | `framework_ready` | With `home-launcher`: `device/home/boot.sh` restores STAY AWAKE from `stay-awake`, shows the launcher and runs `watch.sh` |
| `klinux-tailnet.conf` | `device/net/klinux-tailnet.conf` | `bin/kindle-tailnet on` | `framework_ready` | With `tailnet-always`: `device/net/always.sh` |
| `klinux-screensavers.conf` | `device/screensaver/klinux-screensavers.conf` | `bin/kindle-wallpapers` | `mounted_varLocal` | Bind-mounts `/var/local/screensavers` over the stock pictures, if it holds any |
| `kindle-button-mapper.conf` | `device/bt/kindle-button-mapper.conf` | `bin/put-button-mapper` | userstore | With Bluetooth on and no disable-button-mapper flag: mapper, three-attempt crash guard |
| `hid-passthrough.conf` | `device/bt/hid-passthrough.conf` | `bin/put-hid-passthrough --autostart` only | framework_ready | HID host; off by default, Upstart respawn limit |

## Flag files

| Flag | Set by | Means |
|---|---|---|
| `/mnt/us/klinux/disable-button-mapper` | USB / authorized operator | Persistent mapper disable; stop a running mapper separately |
| `/mnt/us/klinux/home-launcher` | `bin/kindle-home on` or `lean` | The launcher is the home screen. Delete it over USB and restart to get the stock Kindle back |
| `/mnt/us/klinux/home-lean` | `bin/kindle-home lean` | Stop Amazon's home app and framework while the launcher is in front |
| `/mnt/us/klinux/prefs/icons` | `device/home/control.sh` `/prefs?icons=0` or `/prefs?icons=1` | Shared menu icons; absent or `0`: off, `1`: on. GET `/prefs` returns all shared prefs; apps cache the answer for first paint and refresh asynchronously |
| `/mnt/us/klinux/home-light` | `device/home/control.sh` | Last observed non-zero front-light level, atomically saved. `/frontlight?to=0` turns off; `to=1` restores it (12 on first use). `/light?to=N` still adjusts brightness; `/state` returns `light` and `lastLight` |
| `/mnt/us/klinux/home-side` | ROTATE in the controls panel (`device/home/turn.sh`) | `1`: launcher on its side, and the turned sleep pictures |
| `/mnt/us/klinux/stay-awake` | `device/power/awake.sh take stay` (removed by `give stay`) | Keep STAY AWAKE on across restarts; the launcher boot path restores the hold |
| `/mnt/us/klinux/tailnet-always` | `bin/kindle-tailnet on` | Keep Tailscale up whenever Wi-Fi is connected |
| `/mnt/us/klinux/tailnet-smart` | `bin/kindle-tailnet smart` | Pause `tailscaled` when reading offline-only apps with no active SSH; wake on networked app or `outOfScreenSaver` |

## Ports

Everything listens on loopback only, except what `tailscale serve` forwards.

| Port | Who | Source |
|---|---|---|
| 22 (tailnet) | Tailscale SSH (asks for a browser check) | `device/net/tailscale.sh up --ssh` |
| 2222 | Jobman's dropbear, key-only; tailnet port 2222 is forwarded to it | `device/net/ssh.sh` |
| 1055 | tailscaled's SOCKS5 and HTTP proxy, the helpers' way to tailnet sites | `device/net/tailscale.sh` |
| 8376 | Shared Python helper daemon (`relayd`) | `apps/relay/daemon.py` |
| 8377 | Loom helper | `loom/loomlib/web/server.py` |
| 8380 | Reader helper | `apps/reader/config.py` |
| 8381 | Notes helper | `apps/notes/config.py` |
| 8382 | Shared controls (`nc` running `control.sh`) | `device/home/controls.sh` |
| 8383 | Bible helper | `apps/bible/config.py` |
| any free | `llama-server` for the loom | `loom/loomlib/engines/spawn.py` |

A new helper takes the next free port and adds a row here and in its feature-map entry.

## Power and the keeper

`device/power/awake.sh` owns named, process-bound holds. The user’s persistent
STAY AWAKE switch is separate from timed transfer and composer holds. The keeper
checks process identity before counting a helper’s `.writing` marker as activity;
no idle timeout kills a retained helper with an outstanding write.

The `retain_helper` manifest capability protects an app through page closure,
helper trimming and deployment. Reopening an obsolete helper closes its page,
sends open intent, and waits for a fresh key before replacement. The relay fences
requests, settles writes, and invokes app-registered close/reopen hooks before
publishing the key. A hook failure leaves the page keyless and safe to retry.
Home's hosted open uses the same fresh-key proof before replacing an obsolete
retained helper. It checks the helper's pid stamp against the deploy stamp; the
relay then loads the app's new Python before Home mounts its page.
Loom’s generation/retirement handshake remains its own public-app policy.


### Last-app lifecycle

Going home keeps the last non-launcher page indefinitely. `device/launcher/webapp.sh` owns
all touch launches, including Loom; `device/launcher/page.sh` owns page reuse and closure.
Launcher web-app tiles use the loopback controls helper's allowlisted `/open?app=<name>`
(`device/home/control.sh`) to detach the existing entry script with no standard I/O. This
avoids the scriptlet runner's screen blank and appmgr handoff delay. Terminal, native games,
Books, Bluetooth and unlisted entries use the runner only after the exact loopback
`/switch` endpoint closes retained pages through the shared `page.sh` gate. A refusal is shown
in the launcher; an unavailable gate asks for a retry without starting the runner. Web-app tiles
fall back to their gated entry scripts if the controls helper does not answer successfully.
The global `/tmp/klinux-page-switch` lock serializes launches with keeper page cleanup.
App locks still serialize helper changes. A different app's ordinary helper is stopped and its
`mesquite` process confirmed gone before the new page starts. Repeated launches reuse
one current page. The scriptlet runner alone does not trigger cleanup: the keeper checks
for a terminal or native game process, so a tile's transient runner cannot evict
the page it is about to reuse.

Each `/tmp/klinux-page-<app>` records the retained page's PID, process start identity and creation age. A missing
marker, a different process or the deploy stamp in the same or a later second than the marker requires a cold page.
Busy Loom alone can reuse an obsolete page so Stop stays reachable; it goes cold on the next idle open.
Reuse preserves the marker's age and leaves the page cache intact. There is no page timeout.
Focus polling uses elapsed `/proc/uptime`, with one logged `start re-asked` after six
seconds and a fifteen-second overall wait cap (a runner-delayed cold start can take about nine),
including time spent checking the front app. A front read that lands past the cap and finds the
page in front still counts as in front, so the page is recorded and its next open can reuse it.
Launch decisions and uptime timestamps appear both in the app's launch log and in
`/tmp/klinux-page.log`.

Loom acknowledges retirement only while no generation is busy, under the lock that admits
Generate. Its PID-matched `.guard` proves signal support; `.safe` acknowledges a fenced
helper. A late acknowledgment remains valid on the next stop attempt. Resuming guarded Loom
clears retirement and its acknowledgment before new actions. Legacy Loom without a guard can
be stopped only without its busy hold. A blocked switch logs `switch blocked` and leaves a
one-shot message in `/tmp/klinux-launch-error`, consumed by the launcher's next state refresh.
Finish or Stop Loom generation, then retry. Launcher-requested page closes ignore a front-app
change; keeper cleanup retains its front check and skips busy Loom until its hold clears.
Loom Close puts down an idle model; a busy generation survives Close. Generate is fenced during unload.

`Kit.onShow` and `Kit.onHide` deduplicate window focus/blur and optional visibility events;
appmgr's `ongo` also handles an explicit reopen. Close calls hide directly. On show, the
controls helper's allowlisted `/resume?app=<name>` runs the shared launch path only while
that app is still in front. An already-open helper is left alone: no signal, key rotation,
registration, mount, trim or network start. A launch-to-bind `.starting` marker holds the child PID and process identity, preventing a
second helper start during focus recovery. A missing helper is started; a shut helper is
reopened. Notes keeps its offline `NET=no` policy. Requests recover a changed page key through
the normal refused-key path before freshness completes.
A late recovery response cannot run a hidden page's show hooks.

Whether mesquite itself pauses timers, and which focus/visibility notifications it delivers
through sleep, must be measured on the Kindle; Mac mocks do not establish that behavior.

## Web-app platform

Pages run in Amazon's `mesquite` web-app runner: WebKit 534 (2011).

- No flexbox, grid, `calc`, viewport units, promises, `fetch`, arrow functions, `let`/`const`,
  template strings, `Function.bind` or touch events. Write ES5.
- It has XHR with CORS, JSON, `localStorage`, `classList`, `@font-face` with TrueType (no woff2),
  and taps arrive as clicks, only once the finger lifts; a finger held 0.6 s makes no tap at all
  (measured with `device/tools/touch.py`, 2026-11-16). Repainting a whole full-screen sheet takes
  seconds here, so change only the nodes that need it.
- Pages are absolute boxes and tables, and page instead of scrolling. E-ink: no animation,
  repaint only what changed.
- The page area under the status bar is 1072×1348 upright and 1448×972 on its side
  (`emu/shot.sh --page-area`).
- `config.xml` makes a folder a Kindle app; `configureSearchBar` `none` removes the top bar with
  the X, so the page offers its own Close (`Kit.quit`).
- The window manager shows a window only with a structured title
  (`L:A_N:application_ID:..._PC:N_O:R`); `_O:R` turns it to landscape (`device/term/start.sh`,
  `device/home/turn.sh`, `apps/relay/turn.py`).

### Web-app storage

The shared relay fingerprints each app build and the kit rejects retained views
from incompatible builds. Local state survives page reuse; a fresh deployment
removes generated build stamps. Device-generated keys never enter a bundle.


## Secrets on the device

None of these are files in this repository; never commit or print them.

| Secret | On the Kindle | Put there by |
|---|---|---|
| OpenRouter key | `<image>/root/.config/loom/openrouter.key` (mode 600) | `bin/put-openrouter-key` |
| Utility key (Kindle → Mac, one forced command) | `<image>/root/.ssh/utility` | by hand; authorised on the Mac for `bin/kindle-utility` from the Kindle's tailnet address only |
| Outbound SSH key (Kindle → Mac) | `<image>/root/.ssh/id_ed25519` | by hand; authorised on the Mac from the Kindle's tailnet address only |
| SSH host keys | `/mnt/us/jobman/ssh/etc/dropbear/` | Jobman |
| Tailscale node state | `<image>/var/lib/tailscale` | `tailscale up` |

On the Mac: `~/.ssh/kindle_ed25519` (the key into the Kindle) and `~/.ssh/kindle_known_hosts`.
The chroot's SSH config (rootfs/root/.ssh) is ignored by git and stays on the machine.

## What a reboot puts back

- `/tmp` is empty: its marks, holds, locks and pid files are gone. With `home-launcher`,
  the boot job restores STAY AWAKE if `/mnt/us/klinux/stay-awake` exists.
- The image is unmounted until the first launch mounts it. No helper, keeper or tailscaled runs
  until an app opens, unless `tailnet-always` starts Tailscale.
- Amazon's framework and home app start. With `home-launcher`, the boot job shows the launcher;
  with `home-lean` too, the launcher stops them again once it is in front.
- The sleep-screen job mounts the upright pictures; the turned set is mounted again when the
  launcher next applies `home-side`.
- Files on `/mnt/us`, `/var/local` and in the image stay.

## Hard lessons

- **A sleep block set by hand outlives the SSH session.** `preventScreenSaver 1` left on kept
  the Kindle awake until the battery died. Use `bin/kindle-hold` (it gives back by itself) and
  check `lipc-get-prop com.lab126.powerd preventScreenSaver` is `0` when you finish (`1` is right
  only while Asher's STAY AWAKE switch is on: `/tmp/klinux-awake.d/stay`).
- **Never open `/dev/ttymxc2` cold.** Opening the Bluetooth UART before Amazon's `bsa_server`
  has warmed the chip hangs the kernel until the watchdog resets the device. Do not run
  UART bring-up diagnostics on a reading device.
- **Stopping the keyboard service can reset the Kindle.** Killing `main.bin --daemon` usually
  works, but once the device dropped off the network and rebooted minutes later.
- **A keyboard service searching for a keyboard knocks Wi-Fi over** and takes much of the one
  core. So nothing of ours turns Bluetooth on by itself: BT Manager or the launcher's BLUETOOTH
  control does, at Asher's tap, and apps use a keyboard already connected. Asking btfd to
  scan (`triggerBTscan`, `ListDiscovered`) has hung it until the watchdog dumped a core.
- **`pgrep -f` / `pkill -f` over SSH match the SSH command itself**, because the pattern is in
  its command line. Write the pattern as `main[.]bin`.
- **Wi-Fi power saving makes SSH crawl:** about 1.2 s per round trip against 0.2 s with
  `wl PM 0`. The awake holds turn power saving off.
- **Big answers over the tailnet stall** now and then (100–220 KB reads taking 20–50 s). The
  helpers ask for gzip and draw from the last copy at once (`apps/relay/shelf.py`).
- **No TUN device**, so tailscaled runs in userspace networking: inbound works directly,
  outbound goes through the proxy on `localhost:1055` or `tailscale nc` (the image's SSH config
  uses `ProxyCommand tailscale nc %h %p`).
- **A fresh TLS connection costs 2 to 3.5 s**, so the helpers keep theirs open
  (`apps/relay/upstream.py`).
- **Jobman grabs the touchscreen while it runs**, even under another app. Close it with its X.
- **The Cortex-A9 has no half-float NEON:** llama.cpp needs `-DGGML_LLAMAFILE=OFF`.
- **Reading a prompt costs about half a second per token** on this CPU; writing is slower when
  memory is full. Measure with `llm/measure.py` inside the image.
