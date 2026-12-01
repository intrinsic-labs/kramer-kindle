# Verify a change

Use a topic branch, Python 3.9+ and Node 22. The fake-device tests need
`sha256sum` on PATH; on macOS without it, put a two-line wrapper that runs
`shasum -a 256 "$@"` on PATH first. No device or downloaded content is
needed for CI. Read [AGENTS.md](AGENTS.md), [installation risks and recovery](docs/install.md)
and the [area-specific checks](docs/testing.md). Use throwaway data.

## Run the CI checks

From the repository root, prepare the assets using the two commands in
[shared asset copies](docs/testing.md#shared-asset-copies-and-export-checks), then
run the exact commands from [CI](.github/workflows/ci.yml):

```sh
failed=""
for t in apps/*/tests/*.test.js; do
  echo "::group::$t"
  node "$t" || failed="$failed $t"
  echo "::endgroup::"
done
[ -z "$failed" ] || { echo "Failed:$failed"; exit 1; }
(cd apps && python3 -B -m unittest discover -s . -t . -p 'test_*.py')
(cd loom && python3 -B -m unittest discover -s tests)
python3 -B tools/scan-public
python3 -B tools/scan-public --history --since origin/dev
sh games/test/idle.sh
if [ -f private/run-tests ]; then python3 -B private/run-tests; fi
```

Run commands separately and resolve every failure. Browser suites fail in CI without Playwright/Chromium and may skip locally;
a local skip is not browser evidence. Run them sequentially
with the browser setup in [testing](docs/testing.md#web-pages-in-a-headless-browser).
CI does not currently run the additional Loom Node suites listed there.

The tree scanner checks tracked files and unignored additions. CI's history mode checks
only the new commits of a pull request or push (`--since`). Without `--since` it checks
every commit reachable from HEAD, including merged parents, each complete tree
(including deleted files) and each commit message. It refuses shallow clones;
CI checks out with fetch-depth 0. Run both modes again with KINDLE_PRIVATE_TERMS
pointing to your private regex file outside the checkout. Diagnostics show only
file:line or commit:path:line and rule, never matched text. Commit the change,
then repeat history mode so the new commit is included. A release must pass the
full-history scan (no `--since`), on the history that will be published. Pattern checks are not a
complete content or license audit; review [THIRD_PARTY.md](THIRD_PARTY.md) too.

## Check an app without a device

Follow the [worked external-app example](docs/extra-apps.md#worked-example-a-static-app).
It creates an app outside the checkout and uses `tools/stage-deploy` to check the
runtime bundle and generated launcher entry without SSH or awake holds. Staging
is the deploy dry run; it does not prove an upload or a device launch works.

[emu/](emu/README.md) supplies QtWebKit 534.34 rendering at the Kindle's screen or
page size, converted to 16-gray PNGs, and armv7 Alpine device-script execution
with logging command stubs. Follow its setup and examples; inspect the PNGs.
It does not boot firmware or reproduce Amazon's WebKit fork, app manager,
real touch/hold input, font metrics, timing, power/network services or e-ink
refresh and ghosting. Modern Chromium tests likewise cannot establish device
compatibility. Run one headless browser at a time.

## Device checks (only with authorization)

Follow [device access and locking](docs/working-on-the-device.md#before-you-touch-it):
check the screen, acquire `bin/kindle-lock take --wait 60 --who YOUR-TASK`,
refresh during long work and never displace another operator or an active user.
Only deploy with Home in front and after the offline checks pass.

[Deploy](docs/working-on-the-device.md#deploy) owns the transfer commands:
`bin/deploy` stages apps (including configured extra roots), device scripts,
rootfs overlay, Loom and library launch wrappers; it also sends available native
builds and puzzle help. It updates an existing Alpine image, not a fresh device.
`bin/kindle-place` atomically replaces one live file. The separate put helpers
install native games, Freedoom data, kterm, models or imported Bible data; the
base deploy does not supply those downloads.

Launch through the installed library wrapper. Use `bin/kindle-shot` before and
after actions and inspect every screenshot; `bin/kindle-tap X Y` uses full-screen
pixel coordinates (double coordinates from a default half-size shot). Native
games require the separate touch-panel helper. See [screenshots and taps](docs/working-on-the-device.md#screenshots-and-taps).
Check opening, meaningful interaction, Close, reopen and return to Home on the
actual panel. Record the commit, checks, screenshots and any skipped checks.

For an authorized removal rehearsal, follow [Undo and recovery](docs/install.md#undo-and-recovery).
Run kindle-backup to a destination outside every repository, verify it locally,
and inspect kindle-uninstall's default dry-run under the same device lock.
Only explicit removal authorization permits --yes; use Jobman SSH for it because
Tailscale must stop before Alpine unmounts. A backup older than 24 hours, changed
data or another lock holder must refuse. Record only file counts/bytes and plan,
never config contents. Fake-device recovery tests run in the Python suite and
exercise restore, ordering, backup rejection and failed unmounts without SSH.

## Clean up

Remove only your temporary app, staging tree, state, generated keys and screenshots.
Check ports before starting helpers, record their PIDs and stop only your own
servers; [browser testing](docs/testing.md#web-pages-in-a-headless-browser) lists
helper leftovers. Emulator calls remove their containers; stop its VM only if
you started it and no one else is using it. Do not remove shared caches/images.
After authorized device testing, remove your test data, release your awake holds,
preserve STAY AWAKE and confirm preventScreenSaver is zero unless that switch
is on. Restore the screen and release your device lock. Follow
[device cleanup](docs/working-on-the-device.md#after-testing) and
[recovery](docs/install.md#undo-and-recovery) if anything failed.
