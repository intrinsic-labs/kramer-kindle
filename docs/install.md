# Install on a jailbroken Kindle

This guide is reconstructed from the scripts, not a fresh-device installation
trial. The tested hardware is a Paperwhite 4 (`rex`), firmware 5.18.1.1.1,
build 476968. Keep a USB backup of your documents and settings first.

## 1. Jailbreak and install the prerequisites

The tested device was jailbroken with **SpiderCat**; follow the
[Kindle Modding Wiki's SpiderCat guide](https://kindlemodding.org/jailbreaking/SpiderCat/),
which lists the supported models and firmware. This guide starts after a working
jailbreak; it does not install or remove one.

Install Jobman through the Kindle search bar:

```text
;kpm install jobman
```

Open its new library entry. Jobman also has a tile on Home. Jobman provides SSH; the jailbreak’s scriptlet
support runs this project’s library entries. See the
[Jobman setup guide](https://kindlemodding.org/jailbreaking/whats-next/jailbreaking-manager/).
KUAL and MRPI are not called by these install scripts and are not prerequisites
for this path. The kterm package lives under extensions, but the launcher calls
its executable directly.

Also check that the jailbreak environment supplies the FBInk utility at
/mnt/us/libkh/bin/fbink. The repository expects it there and does not install it.
The Bluetooth tools below are installed through pinned download helpers; they
are not needed for the touch apps. Do not stop the keyboard service as an installation step.

On the Mac, have Git, Python 3.9 or newer, OpenSSH, curl, tar, unzip, shasum and
md5 available. Node is needed for JavaScript checks when replacing a single
script. [Native games](games.md) additionally need Docker. Leave several GB free
on both machines; the example below allocates a 2 GiB Alpine image before any
models or game data.

## 2. Establish SSH and choose your address

Open Jobman’s Wi-Fi SSH page, enable SSH, and note the address and port it
shows. Keep Jobman open during initial setup. On the Mac, make a dedicated key:

```sh
ssh-keygen -t ed25519 -f "$HOME/.ssh/kindle_ed25519"
```

Copy the contents of kindle_ed25519.pub into the Kindle’s
/mnt/us/jobman/ssh/etc/dropbear/authorized_keys (one public key per line), using
USB. Preserve existing entries. The private key stays on the Mac. Jobman’s
[upstream SSH configuration](https://github.com/KindleTweaks/jobman/blob/main/companion/dist/jobman/ssh/etc/config.toml)
controls the port and password login. Verify key login before disabling password
login there with ALLOW_PASSWORD_LOGIN = false. Restart SSH through Jobman after
changing its configuration.

From the repository root, replace the two bracketed values below with what
Jobman shows; do not type the angle brackets:

```sh
mkdir -p "$HOME/.config/kramer-kindle"
cp config/example.env "$HOME/.config/kramer-kindle/local.env"
```

Edit `~/.config/kramer-kindle/local.env`: set `KINDLE_HOST` to the device
address and `KINDLE_PORT` to the SSH port. Keep `KINDLE_HOST_KEY_ALIAS` as a
stable name (for example `kindle`) so the host key stays valid when the address
changes. Every checkout and helper script reads this file; an environment
variable of the same name overrides it for one command. Then accept the host key
once, checking its fingerprint against what the device shows:

```sh
. "$HOME/.config/kramer-kindle/local.env"
ssh -p "$KINDLE_PORT" -i "$HOME/.ssh/kindle_ed25519" \
  -o IdentitiesOnly=yes -o IdentityAgent=none -o PasswordAuthentication=no \
  -o UserKnownHostsFile="$HOME/.ssh/kindle_known_hosts" \
  -o HostKeyAlias="$KINDLE_HOST_KEY_ALIAS" "root@$KINDLE_HOST" 'uname -a'
```

Use a distinct alias if you manage more than one Kindle.

```sh
bin/k 'uname -a; test -x /mnt/us/libkh/bin/fbink'
```

Keep the Kindle awake by hand until the project’s power helpers have been
installed. Do not change Wi-Fi or airplane mode during a remote transfer.

## 3. Bootstrap Alpine before deploying

`bin/deploy` updates an existing image; it neither creates nor provisions one.
For the first install, use USB to create a folder named klinux at the root of
the Kindle drive. Copy this checkout’s device and rootfs folders into it,
preserving their names. They become /mnt/us/klinux/device and
/mnt/us/klinux/rootfs. Eject the drive before SSH work.

Download the ARMv7 **minirootfs**, not an ISO or an aarch64 image. This example
uses the same pinned image as the repository’s device test environment;
its checksum was verified against Alpine’s published file, but it has not been
trialled here as a fresh physical-device install:

```sh
mkdir -p dist/alpine
cd dist/alpine
curl -fLO https://dl-cdn.alpinelinux.org/alpine/v3.24/releases/armv7/alpine-minirootfs-3.24.4-armv7.tar.gz
curl -fLO https://dl-cdn.alpinelinux.org/alpine/v3.24/releases/armv7/alpine-minirootfs-3.24.4-armv7.tar.gz.sha256
shasum -a 256 -c alpine-minirootfs-3.24.4-armv7.tar.gz.sha256
cd ../..
bin/kindle-put dist/alpine/alpine-minirootfs-3.24.4-armv7.tar.gz /mnt/us/klinux/alpine-minirootfs.tar.gz
bin/k 'sha256sum /mnt/us/klinux/alpine-minirootfs.tar.gz'
bin/k 'df -h /mnt/us; command -v mkfs.ext4; command -v chroot'
```

Confirm the remote SHA-256 matches the locally verified file. Stop if there
is not room for the image plus your books and data, or if either
required command is missing. `device/mkimage.sh` refuses to overwrite an existing
image. Choose the size before creating it; there is no resize installer here.

```sh
bin/k 'sh /mnt/us/klinux/device/mkimage.sh 2048 /mnt/us/klinux/alpine-minirootfs.tar.gz'
```

The provisioning script expects an SSH overlay which is intentionally absent
from a fresh clone. Create an empty one on the device; no outbound SSH account
is needed for local apps:

```sh
bin/k 'mkdir -p /mnt/us/klinux/rootfs/root/.ssh; chmod 700 /mnt/us/klinux/rootfs/root/.ssh; touch /mnt/us/klinux/rootfs/root/.ssh/config; chmod 600 /mnt/us/klinux/rootfs/root/.ssh/config'
bin/k 'sh /mnt/us/klinux/device/provision.sh'
bin/k 'sh /mnt/us/klinux/device/enter.sh python3 --version'
```

Provisioning installs Alpine packages over the network, including Python, tmux,
xterm, X utilities and command-line tools, then copies the rootfs overlay.
If it fails during a download, restore connectivity and rerun provision.sh;
do not recreate the image. Mounting copies the current DNS configuration.

## 4. Deploy and open Home

Shared public fonts and their notices live in apps/kit/fonts; deploy copies the
faces declared by each app's manifest. See [third-party notices](../THIRD_PARTY.md).
For Reader delivery and Notes backup, configure READER_MAC and NOTES_MAC in a
local device configuration file as described in [local configuration](extra-apps.md#machine-configuration).
Base installation does not establish outbound SSH keys or article delivery and
Notes backup. Keep a USB copy of notes.

Once those prerequisites are satisfied:

```sh
bin/deploy
bin/put-kterm
bin/kindle-lock take --wait 60 --who extras-install
bin/put-button-mapper
bin/put-hid-passthrough
bin/kindle-lock give --who extras-install
bin/k 'sh /mnt/us/klinux/device/home/show.sh'
```

Deploy copies the device scripts, apps and rootfs overlay to /mnt/us/klinux,
installs the library scriptlets into /mnt/us/documents, and compiles Python in
the image. The terminal package is downloaded separately by put-kterm and checked
against its recorded checksum. Home can be tried before making it the default.
Before touch-testing, close Jobman with its X: it captures touch even when
another app is in front. Its Wi-Fi SSH service may then be unavailable. For
SSH independent of Jobman’s window, the existing scripts provide a Tailscale
route. This requires Tailscale on your Mac and a network/account you control.
While Jobman is still open:

```sh
bin/k 'sh /mnt/us/klinux/device/net/tailscale.sh start'
bin/k 'sh /mnt/us/klinux/device/net/tailscale.sh up'
```

Follow the sign-in URL printed by the second command. Then configure forwarding
to the separate key-only SSH listener and read your device’s assigned address:

```sh
bin/k 'sh /mnt/us/klinux/device/enter.sh tailscale serve --bg --tcp 2222 tcp://127.0.0.1:2222'
bin/k 'sh /mnt/us/klinux/device/enter.sh tailscale ip -4'
```

Set `KINDLE_HOST` to that address and `KINDLE_PORT=2222` in
`~/.config/kramer-kindle/local.env`, keeping the same host-key alias, then:

```sh
bin/k 'uname -a'
```

The keeper can stop Tailscale when no app is in use. If you want it available
whenever Wi-Fi is connected, `bin/kindle-tailnet on` installs its guarded startup
job and flag; `bin/kindle-tailnet off` undoes that setting. This is optional
and uses more battery. Now close Jobman and verify `bin/k 'uname -a'` again
before continuing. If you
prefer not to configure Tailscale, do touch checks after closing Jobman and
reopen it whenever a later Mac command needs SSH. Reopen Home from its library
entry after closing Jobman.

Open Notes, create a disposable note, return Home, then reopen it. Try Reader,
a touch game, Books, and the terminal. Delete your test note afterwards.

To make Home appear at startup:

```sh
bin/kindle-home on
bin/kindle-home status
```

This writes /etc/upstart/klinux-home.conf once, remounting the system partition
writable only for that copy and returning it to read-only. The on mode keeps
Amazon’s framework running. The optional lean mode stops it while Home is in
front until Books or Settings is requested, then leaves it running until reboot;
use the ordinary on mode first. A reboot is not necessary to try Home.
On the next normal boot, its job mounts/launches what is needed automatically.

Before disconnecting:

```sh
bin/kindle-hold off
bin/k 'mount | grep " on / "; lipc-get-prop com.lab126.powerd preventScreenSaver'
```

The system partition should be read-only. The sleep-prevention value should be
0 unless you enabled Home’s STAY AWAKE switch; then 1 is expected. Leave that
switch as you set it. Game data and Bible text have separate
[game](games.md) and [Bible](bible.md) install steps. Loom’s local model/build
recipes are in llm and device/llm; model weights are optional downloads and are
not part of the base install.

## Bluetooth and network tools

### Button mapper

`bin/put-button-mapper` installs the pinned upstream release under
/mnt/us/kindle-button-mapper and its upstream MapperManager.sh library entry.
It supplies hardware-button bindings and a touchscreen binding editor.
The existing Home Bluetooth gate starts the mapper only with Bluetooth on.
The helper also installs this project's job from
`device/bt/kindle-button-mapper.conf` and the release's pointer udev rule.
Nothing is started during installation; opening Button Mapper starts its editor
helper. Source, author, license and release pins are in [third-party notices](../THIRD_PARTY.md).

To disable it persistently, create /mnt/us/klinux/disable-button-mapper over USB;
with authorized SSH access, stop the running job with
`bin/k 'initctl stop kindle-button-mapper'`. Remove the flag to allow the Home
gate to start it again. Closing the editor does not disable button mappings.

### HID keyboard passthrough

`bin/put-hid-passthrough` installs the pinned upstream release under
/mnt/us/kindle_hid_passthrough, its bundled Python runtime, matching kernel
modules, keyboard udev rule and upstream BTManager.sh library entry. Home's
Bluetooth tile already points to that entry. Open BT Manager to start the
userspace Bluetooth HID host and manage pairings; it takes control of Bluetooth
hardware and may interfere with audio. It does not turn on the radio at install.

Boot startup is off by default, matching the inspected device. For opt-in boot
startup, rerun the helper with `--autostart`; the job source is
`device/bt/hid-passthrough.conf`. To turn it off, stop the daemon in BT Manager,
then rerun the helper with `--no-autostart` under the device lock. Use these host
options for boot policy so root writes and ownership stay guarded. Upstream's
Start on boot control changes the job independently and can invalidate the
receipt. Keep Bluetooth off when unused. Never stop a keyboard service while relying on remote input.
The helper deliberately does not install KUAL menus or KOReader plugins.
The upstream managers listen only on loopback: HID on 8321 and mapper editor
on 8322; they do not expose network listeners to USB or Wi-Fi.

### USB networking

Not installed: /etc/upstart/usbnet-autostart.conf and usbnetd.conf on the
inspected firmware are Amazon jobs, not project scripts. They refer to
/usr/local/sbin/usbnetd and /usr/local/bin/run_fqc_commands.sh; both are absent.
The ENABLE_USBNET and ENABLE_FQC paths are firmware switches, not this project's
install flags. No matching public binary release or redistribution license was
established. These jobs do not identify the separate USBNetwork/usbnetlite hacks.

Leave the firmware switches absent to keep autoconnect off. USB networking can
expose services to a USB-connected computer; the jobs alone establish neither
an SSH server nor authentication policy. This installer never enables it and
uninstall preserves firmware jobs. Use the documented Jobman SSH path instead.

### VNC

Not installed: /etc/upstart/vnc.conf is an Amazon firmware job gated by
/mnt/base-us/ENABLE_VNC. Its /usr/local/bin/x11vnc executable and enable flag
are absent on the inspected device. The job runs x11vnc with `-nopw` and no
loopback restriction: if supplied and enabled, it would expose unauthenticated
screen viewing and input on reachable interfaces (normally TCP 5900).
Keep ENABLE_VNC absent. Do not add that flag to obtain remote access.
A separately packaged VNC server would require its own pinned Kindle release,
license review and explicit secure binding/authentication policy.

### Ownership, backup and removal

Run both Bluetooth helpers under the device lock, keeping the Kindle awake by
hand. They download and verify releases on the host, reject unsafe archives,
copy files without executing upstream installers, and route system writes
through `bin/kindle-root`. Root returns read-only even on copy failure.
The helper permits only the two exact upstream job names and two exact udev
rule names in addition to klinux-* jobs. Keeping the upstream names avoids
breaking upstream management apps; no legacy job migration is needed.
No USB or VNC names are added to that root-write allowlist.

Independent/KPM installations and running package processes are refused.
Do not overwrite an independent installation: back it up and use its own removal
procedure under separate device authorization before installing through this
project. Config-only directories retained by uninstall or restore are supported; existing
program files, wrappers, jobs or rules without receipts are refused.

Receipts under /mnt/us/klinux/extras record checksums of installed program files,
library entries, jobs and rules. `bin/kindle-uninstall` verifies receipts before
any changes, then stops only the identified package processes and removes those
files through guarded recovery. Changed or unreceipted installations are
preserved/refused rather than claimed. User config.ini files, devices.conf,
pairing cache and custom files stay in place; backups include mapper bindings,
HID settings, devices.conf and cache (which can contain pairing keys). Keep
backups private. Firmware USB/VNC jobs, jailbreak and Jobman are preserved.
A failed install may leave partial files without a receipt; inspect those before
retrying, rather than deleting an unrecognized directory automatically.

## Undo and recovery

Turning Home off is reversible and keeps apps and data:

```sh
bin/kindle-home off
bin/kindle-tailnet off
```

Without SSH, delete klinux/home-launcher over USB, eject and restart normally.
Nothing here flashes firmware or removes the jailbreak. For full removal, use
an independent **Jobman Wi-Fi SSH connection**, not the Tailscale forward on
port 2222: uninstall stops the daemon inside Alpine before unmounting it.
Open Jobman, enable its SSH and select its address/port in the Mac's local
configuration. Verify that connection before continuing. Do not change radios
or sleep controls to perform removal.

If that connection fails:

- Jobman's SSH has its own host key. Give it its own `KINDLE_HOST_KEY_ALIAS`
  (for example `kindle-jobman`) rather than replacing the 2222 entry.
- The Mac and Kindle must be on the same Wi-Fi network and able to see each
  other. Some routers keep wireless clients apart; if the Mac reaches the router
  but not the Kindle's address, use another network.
- On a tailnet with Tailscale SSH enabled, port 22 of the Kindle's Tailscale
  address is Tailscale's own SSH, not Jobman's.
- Turning on Jobman's SSH while Home runs has been seen to cut the 2222 forward
  until a restart. Turn it on only when you are ready to use it.
- A Kindle restarted while plugged into a computer can start in USB drive mode,
  which pauses Wi-Fi. Eject it on the computer before trying SSH.

### Back up, inspect and uninstall

Finish generation, save your work and leave the apps idle. Take the device lock
under your own name. Keep the backup outside all repositories; it contains notes,
imported text and potentially credentials. Use a new destination each time:

```sh
bin/kindle-lock take --wait 60 --who recovery
bin/kindle-backup "$HOME/kindle-backup"
bin/kindle-backup --verify "$HOME/kindle-backup"
bin/kindle-uninstall --dry-run --who recovery --backup "$HOME/kindle-backup"
# Only after reviewing the printed plan, with full removal authorized:
bin/kindle-uninstall --yes --who recovery --backup "$HOME/kindle-backup"
bin/kindle-lock give --who recovery
```

Uninstall defaults to dry-run. Both modes require the caller's existing lock and
a locally verified backup completed less than 24 hours ago whose file hashes
still match the device. A different lock holder, changed data, failed transfer,
unsafe filename or checksum mismatch stops the command. A partial backup has no
manifest and cannot authorize removal; retry into a new destination. Refresh the
lock during long work. Neither backup nor dry-run acquires an awake hold or
changes device files. Keep the device awake yourself if necessary.

Backup copies Notes including trash, the entire imported Bible folder, native
game saves/settings, shared prefs and device config, Reader saved pages/cache and
reading state, Alpine app configs/shared data (including Notes prefs and Loom config), Loom
trees, Alpine SSH credentials, browser
app storage and custom sleep pictures. The allowlist is in
[tools/kindle_data/paths.py](../tools/kindle_data/paths.py). It excludes the Alpine
image, minirootfs, models, binaries, WADs, fonts, help, deployed editor config and deployed pages. Terminal
packages and arbitrary files installed by hand inside Alpine are not backed up;
copy those separately before removal. Nonstandard app data paths require a
separate backup too. Every copied file has a SHA-256 entry in manifest.json;
verification reads every file and rejects missing, extra or changed files.
No file contents are printed. The local backup directory is private to its owner.

The plan disables Home and waits for the stock framework and library to start,
then disables tailnet startup, stops all klinux-* jobs and removes
only those job files using the same guarded root-write helper as kindle-home.
The system partition returns read-only even on failure. It then stops project
pages, retained helpers, terminal sessions and networking, removes screensaver
bind mounts, unmounts every descendant of /var/tmp/alpine and the image, and
**fails if any mount remains**. It never deletes a mounted image. Processes that
will not terminate stop removal; there is no forced kill. Busy generation must
be finished or stopped in Loom first.

Library wrappers come from installed app manifests; a document is removed only
when it still exactly matches its deployed launcher. User books and external
entries are preserved. The kterm extension is removed only when its executable
matches a checksum-verified release installed by put-kterm; an unrecognized
version is left for manual inspection. Finally /mnt/us/klinux is removed.
Notes and Bible data outside it remain in place. Amazon's app registry and
web-app storage are retained; they contain user state and inert runtime entries,
not boot jobs. Receipt-owned Bluetooth program files are removed as described above; their
user configuration and other packages are preserved.
If any step fails, stop and inspect: earlier actions may already have completed.
Do not bypass a failed mount or process check by deleting files manually.

### Last, remove Jobman manually

The scripted result keeps the jailbreak **and Jobman** so SSH remains available.
This project's prerequisite is separate from SpiderCat itself. When all checks
are complete, run `;kpm uninstall jobman` in the Kindle search bar. This removes
Jobman's folder and library entry and its optional recovery job; it ends the
Jobman SSH access needed by the Mac helpers. Follow the upstream
[Jobman uninstallation instructions](https://kindlemodding.org/jailbreaking/whats-next/jailbreaking-manager/#uninstallation).
Do not manually delete its files while relying on its SSH session.

### Reinstall and restore

Follow this guide from step 1, reinstalling Jobman and its SSH key access first,
then creating/provisioning a fresh Alpine image and deploying apps. Reinstall the
Bluetooth tools before restoring their config, and optional native games, models
and kterm through their put helpers as needed.
With apps closed and the image already mounted:

```sh
bin/kindle-lock take --wait 60 --who recovery
bin/kindle-backup --verify "$HOME/kindle-backup"
bin/kindle-restore "$HOME/kindle-backup"
bin/kindle-lock give --who recovery
```

Restore verifies the complete local backup before writing, replaces each file
only after its uploaded SHA-256 matches, then checks every restored file on the
device. It refuses symlink destinations and requires an installed, mounted image.
It merges saved data into the new installation; existing matching paths are
replaced, unrelated files remain. Keep apps closed until verification finishes.
It does not re-enable startup, Tailscale login, sleep pictures or STAY AWAKE;
choose those separately after checking your data. Real-device removal and
reinstallation still require an authorized device rehearsal; fake-device tests
cannot establish firmware behavior.

### What belongs to SpiderCat

Preserve the jailbreak footprint rather than guessing from unfamiliar names.
The [SpiderCat guide](https://kindlemodding.org/jailbreaking/SpiderCat/) installs
the jailbreak, hotfix/system patches, OTA blocking and KPM together; its
[post-jailbreak guide](https://kindlemodding.org/jailbreaking/whats-next/) requires
no separate hotfix install. Scriptlet/KPM usage is explained in
[Installing Homebrew](https://kindlemodding.org/jailbreaking/whats-next/installing-homebrew.html).
The payload and package sources, rather than that high-level guide, own paths:

- The [SpiderCat loader](https://github.com/KindleModding/SpiderCat/blob/main/build.py)
  downloads jb.so, which runs [the current jb.sh](https://kindlemodding.org/jb.sh).
  On /mnt/us, that chain creates privesc_marker.txt, documents/JAILBROKEN.txt
  and libkh/bin/fbink (including parent directories). The sideloaded exploit is
  documents/spidercat.azw3, with Kindle-generated sidecars possible. With debug
  explicitly enabled it also writes jb.sh.log; jb.sh.debug is an input switch,
  and jb.sh.runmode0/1/2 are consumed input switches, not installed output files.
- The current jb.sh bundles KPM under /var/local/kmc and installs its persistent
  package state under /mnt/us/kmc/kpm: kpm.db, packages/, tmp/ and cache/. Preserve the entire kmc tree. See
  [KPM path inventory](https://github.com/KindleModding/kpm/blob/main/paths.md)
  and [package hooks](https://github.com/KindleModding/kpm/blob/main/README.md). KPM itself does not install an Upstart job.
- The monolithic jb.sh system-patch stage creates /etc/upstart/kmc.conf.
  Older [Hotfix installs](https://github.com/KindleModding/Hotfix/blob/rewrite-lite/src/install.sh)
  likewise install kmc.conf, remove the obsolete bridge.conf and create
  documents/Run Hotfix.run_hotfix. Its
  [FBInk setup](https://github.com/KindleModding/Hotfix/blob/rewrite-lite/src/kmc/hotfix/jobs/setup_fbink.sh)
  owns libkh/bin/fbink: libkh is not this project's directory. Preserve either
  hotfix layout and all jailbreak files outside these two inspected mounts.
- [Jobman](https://kindlemodding.org/jailbreaking/whats-next/jailbreaking-manager/)
  is installed separately with KPM: /mnt/us/jobman and documents/jobman.sh;
  /etc/upstart/jobman_recovery.conf is optional, not part of the bare jailbreak.
  Its [installer](https://github.com/KindleTweaks/jobman/blob/main/companion/jobman_1.3.0_kindlehf/install.sh)
  temporarily uses config.toml.bak and authorized_keys.bak at the USB root when
  upgrading. Its [uninstaller](https://github.com/KindleTweaks/jobman/blob/main/companion/jobman_1.3.0_kindlehf/uninstall.sh)
  removes its files and restores system_setup_after_shpm.conf's recovery hook.

Filler files, downloaded update packages, optional homebrew and ordinary firmware
jobs are not jailbreak output. KUAL, MRPI and KOReader are optional; uninstall
never removes them. This footprint describes the linked payloads, not a claim
that every SpiderCat-era version leaves identical optional diagnostics.
