# Chevron controls: three dots in the chevron's place

With the launcher enabled (`bin/kindle-home on` or `lean`), the status bar's chevron
is hidden and three dots stand in its place. A tap on them opens controls over the
app in front. It never brings Home forward or pauses an app. Device-verified
27 Nov 2026 on Home and Notes (portrait).

- **The dots** are `dots.py`, run in Alpine (python3 + libX11 through ctypes, no
  fonts): a 160x90 override-redirect X window centred at the top (y 4), over the
  hidden pill. Each dot is an 11x11 pixel box, with centres 19 pixels apart.
  The window manager neither moves nor focuses it, so the app keeps
  its keyboard and every touch outside the dots; a touch on the dots never reaches
  the page. It prints `tap` when a touch on it lifts (lifts under 400 ms apart are
  one tap), re-centres when the root window changes size. Idle it blocks in `select()`:
  no polling, about 5 MB.
- **`daemon.sh`** reads those lines and runs `open.sh` for each, outside Alpine
  where lipc is. `sleep.sh` sends an initial `show` only when powerd's `state` is
  `active` (`hide` otherwise), then watches `goingToScreenSaver` / `outOfScreenSaver`
  with `lipc-wait-event -m` and sends `hide` / `show`. The dots start unmapped;
  hiding unmaps the whole white window, and waking maps it again. Commands are
  read directly from the pipe, including bursts and partial lines. EOF ends the
  dots so the launcher watcher can restart the daemon. The device's LIPC listener
  flushes each event into a pipe; multi-event lines start with the event name,
  followed by parameters (for example `goingToScreenSaver 2 `).
- Home, Bible, Notes, Reader, Loom, Chess, 2048, Minesweeper and Sokoban:
  `open.sh` sends F9 through `device/enter.sh` and Alpine's xdotool to the front
  X window. `action.sh` uses the manifest `kit_card` capability; unknown IDs
  use the stock fallback. The page's shared `apps/kit/card.js` toggles the card.
- Anything else, including Books: `open-card.sh` opens pillow's stock
  `light_dialog`. It offers brightness only, with outside-tap dismissal.
  The native games draw straight to the framebuffer and take the touch panel,
  so the dots are likely not usable over them (not verified).
- In kit apps: ×, outside tap, Esc or F9 closes. Page, scroll and typed text stay
  in the mounted app. Home retains Settings and Rotate; other apps omit them.

## Lifecycle and recovery

`show.sh` starts `chevron.sh on`; `watch.sh` repeats it on its existing watch pass
and stops it when the launcher flag disappears. `bin/kindle-home off` also stops
it immediately. `on` checks the launcher flag while holding the command lock,
so a queued Home return cannot restart it after off, and the Home library entry
alone does not take over the chevron. The daemon PID is `/tmp/chevron/daemon.pid` (a setsid session leader; `off` signals its process group, which ends the dots too); on/off commands are
serialised with the shared `device/lock.sh` owner/start-time lock at
`/tmp/chevron/lock`, which recovers a dead command's lock; only that daemon PID is signalled. Never kill
Lua broadly: `kaf.lua` owns the sleep button.

`on` hides the pill with `lipc-set-prop -i com.lab126.chromebar configurePill 0`;
`off` restores it with `1`. A changed `pidof statusbar pillowd KPPMainApp` fingerprint
(`/tmp/chevron/chrome`) re-hides it on the next watcher pass. An empty fingerprint is treated as unknown and re-hides on every watcher pass;
a failed hide is retried without starting the dots. Exact process names
and hide recovery need device verification; a firmware component that changes
the pill without restarting may escape that check. To force a fresh hide,
stop and start just this helper (`sh device/home/chevron/chevron.sh off`, then
`on`) on the device. `status` checks its PID. Output: `/tmp/chevron/daemon.out`.

Device-verified: hide/show commands unmap/remap the dots while awake, and the
restarted daemon still opens and closes the controls card.

Device checks still open: landscape placement (the pill's place when turned),
Books (KPPMainApp may show the pill again until
the next watcher pass re-hides it). No rootfs changes.

## Why this design (prototype findings, 26 November 2026)

A visible pill writes `configurePillState=openedByTap` to KPPMainApp rather than
broadcasting an LIPC event. A hidden pill is inert, so something of ours has to take the tap. A first
build read the touch panel (`/dev/input/event2`) in Lua; an X window of our own over the
pill (27 Nov) is simpler, draws the dots and gets the tap from X, so it replaced that.
An X-injected tap worked reliably; direct input-event injection did not. Switching
to Home took roughly 1.2–1.5 seconds and lost the app in front, so that prototype
was discarded. The stock brightness dialog kept Notes active and appeared in
about 0.17 seconds warm (first open 2.7 seconds). Stock Quick Actions drew nothing
without KPPMainApp. Custom pillow HTML required modifying the read-only rootfs;
a hand-launched mesquite page made no overlay window. Keeping the custom card
inside each kit page avoids both problems. Asher (27 Nov): the dots replace the
chevron rather than sitting beside it; the dots open our card.
