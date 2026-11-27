"""Reviewable removal plan; all inspection stays read-only until --yes."""
import argparse
import json
import os
import re
import subprocess
import sys

from .backup import inventory, verify
from .transport import REPO, quote, remote

# Executable hashes from the checksum-verified archives in bin/put-kterm.
KTERM_RELEASES = {'de52ccaef116371a48bcef4d88880b7bb3066f2ebd657ea2a19d7ab3ec21b30e',
                  '5fb6756fac8a557e4a9764761628e34d052ef0240a3c2fef24c84444a9609a25'}

MANUAL = ('Manual last step (ends Jobman SSH): in the Kindle search bar run ;kpm uninstall jobman\n'
          'https://kindlemodding.org/jailbreaking/whats-next/jailbreaking-manager/#uninstallation')


def entries():
    raw = remote('for f in /mnt/us/klinux/apps/*/manifest.json; do '
                 '[ ! -f "$f" ] || { cat "$f"; printf "\\n"; }; done').decode()
    decoder = json.JSONDecoder()
    result = set()
    while raw.strip():
        app, end = decoder.raw_decode(raw.lstrip())
        raw = raw.lstrip()[end:]
        if app.get('kind') != 'external':
            entry = app['entry']
            if not re.fullmatch(r'[A-Za-z0-9_-]+\.sh', entry):
                raise ValueError('Unsafe library entry')
            result.add(entry)
    if not result:
        raise ValueError('Installed manifests missing')
    return sorted(result)


def plan(wrappers, jobs, kterm, extras=()):
    result = [
        ('Disable Home startup: kindle-home off', 'home'),
        ('Disable tailnet startup: kindle-tailnet off', 'tailnet'),
        ('Stop project Upstart jobs: ' + ', '.join(jobs), 'jobs'),
        ('Remove project Upstart jobs with guarded mntroot rw; return root read-only', 'root'),
        ('Stop retained apps, helpers, terminal sessions and project network daemon; verify gone', 'processes'),
        ('Unmount screensaver overlays; remove project sleep pictures', 'screensavers'),
        ('Unmount every Alpine bind mount and image; FAIL if any mount remains under /var/tmp/alpine', 'unmount'),
    ]
    for receipt in extras:
        result.append(('Remove verified Bluetooth package (preserve user config): ' + receipt['tool'],
                       ('extra', receipt['tool'])))
    for entry in wrappers:
        result.append(('Remove verified deploy wrapper: /mnt/us/documents/' + entry, ('wrapper', entry)))
    if kterm:
        result.append(('Remove put-kterm extension: /mnt/us/extensions/kterm', 'kterm'))
    result.append(('Remove /mnt/us/klinux (user Notes and Bible data stay in place)', 'delete'))
    return result


def main():
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--dry-run', action='store_true')
    mode.add_argument('--yes', action='store_true')
    parser.add_argument('--backup', required=True)
    parser.add_argument('--who', default='codex-uninstall')
    args = parser.parse_args()
    try:
        manifest, _ = verify(args.backup, recent=True)
        # kindle-lock owns config resolution and the atomic ownership check. Refresh
        # refuses a different holder; never take over someone else's lease here.
        subprocess.run([str(REPO / 'bin/kindle-lock'), 'refresh', '--who', args.who],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if inventory() != manifest['files']:
            raise ValueError('Device data differs from backup; make a new backup')
        wrappers = entries()
        for entry in wrappers:
            remote('p=' + quote('/mnt/us/documents/' + entry) + '; s=' +
                   quote('/mnt/us/klinux/device/launcher/' + entry) + '; '
                   '[ ! -e "$p" ] || { [ ! -L "$p" ] && cmp -s "$p" "$s"; }')
        jobs = remote('for f in /etc/upstart/klinux-*.conf; do [ ! -f "$f" ] || basename "$f"; done').decode().splitlines()
        if any(not re.fullmatch(r'klinux-[A-Za-z0-9_-]+\.conf', j) for j in jobs):
            raise ValueError('Unsafe Upstart job')
        kterm_sum = remote('if [ -f /mnt/us/extensions/kterm/bin/kterm ]; then sha256sum /mnt/us/extensions/kterm/bin/kterm; fi').decode().split()
        kterm = bool(kterm_sum and kterm_sum[0] in KTERM_RELEASES)
        from kindle_extras.ownership import installed
        extras = installed()
        actions = plan(wrappers, jobs, kterm, extras)
        print('Verified recent backup; device lock owned by caller')
        for index, (label, _) in enumerate(actions, 1):
            print('%02d. %s' % (index, label))
        if not kterm:
            print('Unrecognized kterm, if present, is preserved; inspect ownership before removing it manually')
        if args.yes:
            # Tailscale lives inside the image. An SSH connection through it cannot
            # carry the teardown: require Jobman's independent non-loopback listener.
            remote('set -- $SSH_CONNECTION; [ "$#" = 4 ] && [ "$3" != 127.0.0.1 ] && [ "$4" != 2222 ]')
            for label, action in actions:
                subprocess.run([str(REPO / 'bin/kindle-lock'), 'refresh', '--who', args.who],
                               check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                print('Executing: ' + label, flush=True)
                execute(action)
            print('Uninstall complete; user data, jailbreak and Jobman preserved')
        else:
            print('DRY RUN: no device changes performed')
        print(MANUAL)
        return 0
    except (OSError, ValueError, KeyError, TypeError, subprocess.CalledProcessError) as error:
        if type(error) is ValueError:
            print(str(error), file=sys.stderr)
        print('Uninstall refused or stopped: lock, backup, connection or device safety check failed', file=sys.stderr)
        return 1


def execute(action):
    env = dict(os.environ)
    # Existing off helpers share the testable transport seam too.
    if action in ('home', 'tailnet'):
        subprocess.run([str(REPO / ('bin/kindle-' + action)), 'off'], env=env,
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if action == 'home':
            remote('set -e; n=0; until initctl status framework | grep -q running && '
                   'initctl status kppmainapp | grep -q running; do '
                   'n=$((n+1)); [ "$n" -le 120 ] || exit 1; sleep 2; done')
    elif action == 'jobs':
        remote('set -e; for f in /etc/upstart/klinux-*.conf; do [ -f "$f" ] || continue; '
               'j=${f##*/}; j=${j%.conf}; '
               'if initctl status "$j" | grep -q running; then initctl stop "$j"; fi; '
               'if initctl status "$j" | grep -q running; then exit 1; fi; done')
    elif action == 'root':
        subprocess.run([str(REPO / 'bin/kindle-root'), 'remove'], check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    elif action == 'processes':
        remote('sh -s', (REPO / 'device/uninstall-stop.sh').read_bytes())
    elif action == 'screensavers':
        remote('set -e; while grep -q " /usr/share/blanket/screensaver " /proc/mounts; do '
               'umount /usr/share/blanket/screensaver; done; '
               'rm -rf /var/local/screensavers /var/local/screensavers-wide')
    elif action == 'unmount':
        # Use the fixed implementation, even when the installed one predates it.
        source = (REPO / 'device/umount.sh').read_text().replace(
            '. "$(dirname "$0")/env.sh"', 'ROOT=/var/tmp/alpine')
        remote('sh -s', source.encode())
    elif isinstance(action, tuple) and action[0] == 'extra':
        from kindle_extras.remove import remove
        remove(action[1])
    elif isinstance(action, tuple):
        entry = action[1]
        remote('set -e; p=' + quote('/mnt/us/documents/' + entry) + '; s=' +
               quote('/mnt/us/klinux/device/launcher/' + entry) + '; '
               '[ ! -e "$p" ] || { [ ! -L "$p" ]; cmp -s "$p" "$s"; rm "$p"; }')
    elif action == 'kterm':
        remote('rm -rf /mnt/us/extensions/kterm')
    elif action == 'delete':
        remote('set -e; if awk \'$2 == "/var/tmp/alpine" || index($2, "/var/tmp/alpine/") == 1 {f=1} END {exit !f}\' /proc/mounts; then exit 1; fi; '
               'rm -rf /mnt/us/klinux')
