# kramer-kindle agent guide

The public Kindle platform: Home, shared kit and relay, public apps, device scripts,
deploy tools and tests. Amazon’s system remains underneath; nothing is flashed.

Start at [docs/feature-map.md](docs/feature-map.md), [docs/device.md](docs/device.md),
[docs/working-on-the-device.md](docs/working-on-the-device.md) and
[docs/testing.md](docs/testing.md). Extensions use [docs/extra-apps.md](docs/extra-apps.md).
The platform’s design rules and specimens live in [design/language.md](design/language.md).

- Work on a branch. Never push to main or merge your own pull request. The owner
  tests on the device and decides when to merge. Integration is owner-managed.
- Stage only your own files; other agents use other worktrees.
- Never deploy or drive a device without task authorization. Check the screen and
  acquire the device lock first; one operator at a time. Use throwaway data.
- Never edit live device files in place: use `bin/kindle-place` or `bin/deploy`.
- Never reboot, stop a keyboard service, open the Bluetooth UART, or toggle Wi-Fi
  or airplane controls during remote testing. Never replace Amazon’s UI entirely.
- Release awake holds after use. Preserve the user’s STAY AWAKE switch and confirm
  preventScreenSaver is zero unless that switch is on. Remount system read-only
  after an authorized system-partition change and report it.
- Verify process identity before stopping it; confirm it is gone before relaunch.
  Bracket a character in SSH process patterns. One heavy job at a time: 491 MB RAM.
- Device pages are ES5 / WebKit 534: no flexbox, fetch, promises, let/const, arrow
  functions or touch events. Pages are paged. E-ink has no animation; repaint only
  what changed. Keep files short with one concern each.
- Edit shared assets in `apps/kit/`, then run the asset-copy command documented
  in `docs/testing.md`. Commit tracked copies together.
- Helpers use the Python standard library (Pillow optional), bound to loopback.
  Keep credentials, publisher text, downloaded WADs, fonts owned by Amazon,
  model weights and generated page keys out of git and release artifacts.
- Read current upstream docs and licenses before adding dependencies. Use the
  supported SDK/bootstrap commands. Build native games using `games/build.sh`;
  remove only containers and build artifacts you created.
- Device UI work requires device screenshots inspected by the implementer when
  device access is authorized; host browser checks cannot establish e-ink behavior.
- App/tile/port/script/boot/flag changes update `docs/feature-map.md` and the owning
  fact doc in the same change. One home per fact. Run `apps/test_docs.py`.
- Never leave a development server you started running; check ports first and
  never stop someone else’s server or system services.
