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

Open its new library entry. Jobman provides SSH; the jailbreak’s scriptlet
support runs this project’s library entries. See the
[Jobman setup guide](https://kindlemodding.org/jailbreaking/whats-next/jailbreaking-manager/).
KUAL and MRPI are not called by these install scripts and are not prerequisites
for this path. The kterm package lives under extensions, but the launcher calls
its executable directly.

Also check that the jailbreak environment supplies the FBInk utility at
/mnt/us/libkh/bin/fbink. The repository expects it there and does not install it.
Optional Bluetooth keyboard integrations are separate; they are not needed for
the touch apps. Do not stop the keyboard service as an installation step.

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

The public packaging change must relocate shared fonts and update their build
and deploy paths before this step is ready for a public checkout. Check
[third-party packaging notes](../THIRD_PARTY.md). Do not simply delete missing
font copy commands.

Reader’s delivery and Notes’ backup helpers also still have a fixed upstream
computer name in their app configuration. The public version needs an explicit
setup for READER_MAC and NOTES_MAC and their outbound SSH key. That setup is
not provided here; base installation does not establish article delivery from
your Mac or Notes backup. Keep your own USB copy of notes.

Once those prerequisites are satisfied:

```sh
bin/deploy
bin/put-kterm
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
front; use the ordinary on mode first. A reboot is not necessary to try Home.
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

## Undo and recovery

```sh
bin/kindle-home off
```

This restores Amazon’s home and framework and removes Home’s startup flags.
If you enabled always-available network access above, also run
`bin/kindle-tailnet off` to undo that setting.
Without SSH, connect USB, delete klinux/home-launcher from the Kindle drive,
eject it and restart normally. Nothing here flashes replacement firmware.

Turning Home off does not delete the Alpine image, Notes, reading progress or
game saves. That is the supported undo path here. Back up those files, plus any
imported Bible data under /mnt/us/bible, before considering full removal.

There is no complete uninstall script. Full removal requires ending generation,
closing retained apps, stopping their helpers and the project’s network daemon,
and unmounting every bind mount and the image before deleting files. The
current `device/umount.sh` exits successfully even when an individual unmount
fails: inspect `mount` to confirm nothing remains under /var/tmp/alpine.
Never delete a mounted image. Separately installed packages and the inert
startup job also remain when Home is turned off. This guide does not remove
the jailbreak or describe a factory reset.
