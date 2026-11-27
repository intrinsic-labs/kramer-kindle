"""Install release files, preserving user state; root writes use kindle-root."""
import argparse
import hashlib
import json
import subprocess
import sys
import tarfile

from kindle_data.transport import REPO, quote, remote
from .ownership import read_receipt, verify_receipt
from .package import bundle, download, unpack
from .releases import RELEASES, mutable, receipt_path


def root_write(action, name, data=None):
    subprocess.run([str(REPO / 'bin/kindle-root'), action, name], input=data,
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def install(tool, files, autostart=None):
    release = RELEASES[tool]
    base = '/mnt/us/' + release['directory']
    entry = '/mnt/us/documents/' + release['entry']
    job = '/etc/upstart/' + release['job']
    rule = '/etc/udev/rules.d/' + release['rule']
    for required in (release['binary'], 'config.ini', 'illusion/' + release['entry'],
                     'assets/' + release['rule']):
        if required not in files:
            raise ValueError('Incomplete release')
    files = dict(files)
    files['LICENSE'] = ((REPO / 'docs/licenses/LICENSE-Bluetooth-Tools').read_bytes(), 0o644)
    files['SOURCE.txt'] = (('Upstream source: https://github.com/' + release['repo'] +
                            '/tree/' + release['tag'] + '\nGPL-3.0-or-later; package dependencies retain their own terms.\n').encode(), 0o644)
    receipt = read_receipt(tool)
    if receipt:
        verify_receipt(receipt)
    else:
        # Do not silently take ownership of independent/KPM installations.
        untouched = [entry, job, rule]
        untouched += [base + '/' + name for name in files if not mutable(name)]
        remote('set -e; for p in ' + ' '.join(quote(p) for p in untouched) +
               '; do [ ! -e "$p" ]; [ ! -L "$p" ]; done')
    # Frozen HID Python uses its bundled loader as argv[0]. Match the entire
    # package path, not every ARM loader or unrelated Python daemon.
    remote("if pgrep -f " + quote('[/]mnt/us/' + release['directory'] + '/') +
           ' >/dev/null; then exit 1; fi')
    # Validate destination ancestry before staging or writing any package file.
    destinations = [base + '/' + name for name in files]
    destinations += [entry, job, rule, receipt_path(tool)]
    remote('set -e; for p in ' + ' '.join(quote(p) for p in destinations) +
           '; do a=$p; while [ "$a" != / ]; do [ ! -L "$a" ]; '
           'a=${a%/*}; [ -n "$a" ] || a=/; done; done')
    previous_job = bool(receipt and job in receipt['files'])
    with_job = tool == 'mapper' or autostart is True or (previous_job and autostart is None)
    hashes = {}
    for name, (data, _) in files.items():
        if not mutable(name):
            hashes[base + '/' + name] = hashlib.sha256(data).hexdigest()
    hashes[entry] = hashlib.sha256(files['illusion/' + release['entry']][0]).hexdigest()
    hashes[rule] = hashlib.sha256(files['assets/' + release['rule']][0]).hexdigest()
    job_data = (REPO / 'device/bt' / release['job']).read_bytes()
    if with_job:
        hashes[job] = hashlib.sha256(job_data).hexdigest()
    # Stage on userstore and checksum every file before any copy. Config is
    # copied only when absent. No upstream installer, restart or UART access.
    checks = ''.join(hashlib.sha256(data).hexdigest() + '  ' + name + '\n'
                     for name, (data, _) in sorted(files.items()))
    payload = dict(files, checksums=(checks.encode(), 0o600))
    command = ('set -e; umask 077; t=$(mktemp -d /mnt/us/klinux/.extras.XXXXXX); '
               'trap \'rm -rf "$t"\' EXIT; trap \'exit 1\' HUP INT TERM; '
               'tar -xf - -C "$t"; (cd "$t" && sha256sum -c checksums >/dev/null); ')
    for name in sorted(files):
        path = base + '/' + name
        command += 'p=' + quote(path) + '; a=$p; while [ "$a" != / ]; do [ ! -L "$a" ]; a=${a%/*}; [ -n "$a" ] || a=/; done; mkdir -p "${p%/*}"; '
        if mutable(name):
            command += '[ -e "$p" ] || cp "$t/' + name + '" "$p"; '
        else:
            command += '[ ! -e "$p.extras-new" ]; [ ! -L "$p.extras-new" ]; cp "$t/' + name + '" "$p.extras-new"; mv "$p.extras-new" "$p"; '
    command += 'cp ' + quote(base + '/illusion/' + release['entry']) + ' ' + quote(entry)
    remote(command, bundle(payload))
    if previous_job and not with_job:
        root_write('remove-extra', tool)
    root_write('install-rule', release['rule'], files['assets/' + release['rule']][0])
    if with_job:
        root_write('install', release['job'], job_data)
    receipt = {'format': 1, 'tool': tool, 'tag': release['tag'], 'files': hashes}
    # A failed copy/root write never produces an ownership receipt.
    verify_receipt(receipt)
    remote('set -e; mkdir -p /mnt/us/klinux/extras; p=' + quote(receipt_path(tool)) +
           '; [ ! -L "$p" ]; [ ! -e "$p.new" ]; [ ! -L "$p.new" ]; cat >"$p.new"; mv "$p.new" "$p"',
           (json.dumps(receipt, sort_keys=True) + '\n').encode())
    remote('initctl reload-configuration; udevadm control --reload-rules')


def main(tool):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--who', default='extras-install', help='existing device lock holder')
    if tool == 'hid':
        boot = parser.add_mutually_exclusive_group()
        boot.add_argument('--autostart', dest='autostart', action='store_const', const=True, default=None,
                          help='opt in to HID startup at boot')
        boot.add_argument('--no-autostart', dest='autostart', action='store_const', const=False,
                          help='disable HID startup at boot through the guarded root helper')
    args = parser.parse_args()
    try:
        subprocess.run([str(REPO / 'bin/kindle-lock'), 'refresh', '--who', args.who],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        files = unpack(download(RELEASES[tool]))
        install(tool, files, getattr(args, 'autostart', None))
        print('Installed pinned ' + tool + ' release; no daemon started. Root returned read-only.')
        return 0
    except (OSError, ValueError, KeyError, TypeError, tarfile.TarError, subprocess.CalledProcessError):
        print('Install refused or incomplete: check release, lock, existing ownership and stopped processes. No device details displayed.', file=sys.stderr)
        return 1
