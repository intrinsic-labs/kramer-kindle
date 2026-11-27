# emu: agent-drivable test environments

There is no emulator that boots Kindle firmware. This folder gives an agent two stand-ins that
run in Docker on the Mac (Apple Silicon), in their own Colima profile `kpub`:

| | Browser (`shot.sh`) | Device scripts (`run-device.sh`) |
|---|---|---|
| Emulates | The **engine generation** of the Kindle's browser: QtWebKit 2.2 from Qt 4.8.2, user agent `AppleWebKit/534.34 ... Qt/4.8.2 Safari/534.34`. Our HTML, CSS and ES5 at 1072×1448 or 1448×1072. | Our `sh` scripts in `device/` on the same Alpine 3.24 armv7 userland as the chroot (qemu-user), repo mounted read-only at `/klinux`. |
| Image | `kpub-browser` (Debian 7 armv7 under qemu, PySide, Xvfb, ImageMagick), plus `kpub-serve` (Python 3.12, serves the page or runs its helper) | `kpub-device` (the Alpine rootfs plus stubs) |
| Does not emulate | See below | See below |

## What is not emulated

- **Firmware, Amazon's `mesquite` runner and its WebKit fork.** Same WebKit number (534), not the
  same build: Amazon's patches, its JS engine settings and its quirks are absent. A page that works
  here can still fail on the Kindle, and the reverse. The exact 534.x revision of the Kindle's browser
  was not measured, so how close this is within 534 is unknown.
- **`window.kindle.*`.** Not defined, so the launcher's tiles do nothing (`--kindle-stub` defines a
  logging `kindle.appmgr.start/ongo` that only logs to the console; it is a stand-in, not the API).
- **E-ink**: no refresh, ghosting, flashing or partial update. The PNG is post-processed to 16 grays
  (`-colorspace Gray -depth 4`), which is the palette, not the panel.
- **Touch.** There is no input: a tap is `--js "document.querySelector('[data-tap=x]').click()"`.
  The Kindle's rules (taps fire on lift, a 0.6 s hold is no tap) are not reproduced.
- **300 ppi font rendering.** The fallback is DejaVu at 1× device pixels; Kindle hinting is not reproduced,
  so text width and line breaks can differ. Public OFL fonts live in
  [apps/kit/fonts](../apps/kit/fonts/); run the
  [asset-copy commands](../docs/testing.md#shared-asset-copies-and-export-checks)
  to populate app pages before rendering.
- **Jailbreak, lipc, eips, fbink, the keyboard, Wi-Fi, Bluetooth, battery, the status bar.** Device
  scripts get logging stubs only. A stub `lipc-get-prop` answers from a state file; it knows nothing
  of the real services.
- **Speed.** Both run under qemu on a shared Mac; timing means nothing.
- **Layout area.** The default render is the full 1072×1448 screen. Pages get 1072×1348 (1448×972 on
  their side) under the status bar: use `--page-area` for what a page really has.

## Driving the browser

```sh
emu/shot.sh home "$HOME/kindle-check/home.png"                                  # an app under apps/ (static folder)
emu/shot.sh game2048 "$HOME/kindle-check/2048.png" --landscape                  # 1448x1072
emu/shot.sh home "$HOME/kindle-check/h.png" --landscape --page-area             # 1448x972, the real page area
emu/shot.sh notes "$HOME/kindle-check/n.png" --js "document.title"              # result printed to stdout
emu/shot.sh game2048 "$HOME/kindle-check/x.png" --js "navigator.userAgent"
emu/shot.sh https://example.com "$HOME/kindle-check/e.png"                      # any URL the container can reach
```

Output: the `--js` result is the only thing on stdout (`js result: <value>`, UTF-8); the engine's user agent, console messages and `wrote ...` are on stderr. The exit status is non-zero, with no PNG left behind, when the page fails to load or no PNG is produced. Write the PNG under your home folder: Colima shares only `$HOME` with the VM, so `/tmp` fails (and says so).

Options: `--js "<snippet>"` (run after load; the page is settled, rendered again after),
`--settle MS` (wait after load, default 1500, for XHR and timers), `--landscape`, `--page-area`,
`--kindle-stub`. Console messages and the engine's user agent are printed on stderr. Apps such as
`game2048`, `sokoban`, `chess`, `mines`, `home` are plain static files. `notes` and `reader` also
run their Python helper (`python3 -m notes --dev`, on scratch state, from a copy of `apps/`, so the
repo and Kindle files are never written); Reader pulls live Hacker News, as it does on the Kindle.
`bible` and Loom need a built text or a stand-in server
([testing.md](../docs/testing.md#web-pages-in-a-headless-browser)) and are not wired in: point
`shot.sh` at a URL you run yourself. Each call starts and removes its own containers.

## Driving the device scripts

```sh
emu/run-device.sh -n device/power/awake.sh            # sh -n under armv7 busybox
emu/run-device.sh device/power/awake.sh take demo     # runs it, prints the stub calls
STUB_LIPC="com.lab126.powerd preventScreenSaver 1" emu/run-device.sh device/power/awake.sh give demo
```

The stubs `lipc-get-prop`, `lipc-set-prop`, `eips`, `fbink`, `initctl` and `wl` log `name args` to
stderr and to `/tmp/stub-calls.log`, which is printed after the run. `lipc-get-prop` answers from
`STUB_LIPC` (`"service prop value;..."`) or from what `lipc-set-prop` set earlier in the same run.
Each run is a fresh container, so state does not carry over. The script has 60 seconds; looping
scripts (`watch.sh`, `keeper.sh`) are cut off then. Scripts that need `sqlite3`, `mesquite`, `/mnt/us`
or the real `/var/local` (for example `device/home/show.sh`) fail on what is missing: it is not a
sandbox of the device.

## Setup, from a clean Mac

`emu/setup.sh` (safe to re-run) checks for `colima` and `docker` and `brew install`s what is
missing, starts the `kpub` profile (`colima start -p kpub --arch aarch64 --cpu 2 --memory 3`, with a private `DOCKER_CONFIG`) if it
is not running, registers qemu-arm (`tonistiigi/binfmt`) if armv7 containers will not run, imports the Alpine
rootfs, and builds the three images. The rootfs tarball `alpine-minirootfs-3.24.4-armv7.tar.gz` is
gitignored: it is looked for at `$KPUB_ROOTFS`, in this checkout's `dist/`, then in the main
checkout's `dist/` when this is a worktree (`KPUB_NO_MAIN_DIST=1` skips that). If none has it,
setup downloads it from dl-cdn.alpinelinux.org into `dist/` and checks it against a sha256 pinned
in `lib.sh` (the same as the published `.sha256`); a mismatch stops with an error. The first build takes a few minutes; a re-run takes
a second. Docker calls go to the kpub socket; no other Colima profile is touched.
Stop the VM with `emu/stop.sh` (the images stay). The scripts run `colima start` and `stop` with `DOCKER_CONFIG` pointed at a throwaway folder and talk to the VM's socket (`~/.colima/kpub/docker.sock`) directly, so the global docker context that other sessions use is never touched. A bare `colima start -p kpub` would switch it. `shot.sh` and `run-device.sh` start the VM themselves if it is stopped.

`emu/test.sh` checks the wrappers against shell stand-ins for docker and colima: failing renderer, `--js` on stdout, non-ASCII, a stopped VM, no context use.

The browser image uses Debian 7 "wheezy" from its archive because it is the last distribution with
Qt 4's own WebKit at 534.34. Ubuntu 18.04's `libqtwebkit4` is WebKit 537.21 (a newer engine than the
Kindle's), so it was not used.
