"""Checksummed, content-silent backup and restore over the existing SSH helper."""
import hashlib
import json
import os
from pathlib import Path
import re
import tarfile
import time
import tempfile
import shutil

from .paths import ROOTS, FLAGS, allowed
from .transport import REPO, remote, quote


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def inventory():
    roots = ' '.join(quote(p) for p in ROOTS)
    flags = ' '.join(quote('/mnt/us/klinux/' + f) for f in FLAGS)
    listing = remote('set -e; test -d /var/tmp/alpine/root; '
                     'grep -q " /var/tmp/alpine " /proc/mounts; '
                     'for p in ' + roots + ' ' + flags +
                     ' /var/local/mesquite/net.klinux.*; do '
                     '[ ! -L "$p" ] || exit 1; '
                     r'[ ! -e "$p" ] || find "$p" \( -type f -o -type l \) -print0; done')
    paths = []
    for raw in listing.split(b'\0'):
        if not raw:
            continue
        path = raw.decode()
        if any(c in path for c in '\n\r\\'):
            raise ValueError('Unsupported filename')
        if allowed(path):
            paths.append(path)
    # A failed checksum must fail the transport, not become a false find
    # predicate that silently drops an unreadable user file from the backup.
    result = remote('xargs -0 -r sha256sum', b''.join(p.encode() + b'\0' for p in paths))
    files = {}
    for line in result.decode().splitlines():
        match = re.fullmatch(r'([0-9a-f]{64})  (/.+)', line)
        if not match:
            raise ValueError('Unsupported filename or checksum response')
        checksum, path = match.groups()
        if allowed(path):
            files[path[1:]] = checksum
    return dict(sorted(files.items()))


def verify(dest, recent=False):
    dest = Path(dest)
    if dest.is_symlink() or (dest / 'manifest.json').is_symlink():
        raise ValueError('Backup must not be a symlink')
    dest = dest.resolve()
    manifest = json.loads((dest / 'manifest.json').read_text())
    if manifest.get('format') != 1 or not isinstance(manifest.get('files'), dict):
        raise ValueError('Not a kindle-backup manifest')
    age = time.time() - manifest['created']
    if recent and not 0 <= age <= 86400:
        raise ValueError('Backup must be less than 24 hours old')
    size = 0
    for name, checksum in manifest['files'].items():
        if not allowed('/' + name) or not re.fullmatch('[0-9a-f]{64}', checksum):
            raise ValueError('Invalid backup entry')
        path = dest / 'files' / name
        if any(p.is_symlink() for p in [path, *path.parents]) or not path.is_file():
            raise ValueError('Missing or unsafe backup file')
        if digest(path) != checksum:
            raise ValueError('Backup checksum mismatch')
        size += path.stat().st_size
    if any(p.is_symlink() for p in (dest / 'files').rglob('*')):
        raise ValueError('Unsafe backup symlink')
    actual = {str(p.relative_to(dest / 'files')) for p in (dest / 'files').rglob('*') if p.is_file()}
    if actual != set(manifest['files']):
        raise ValueError('Backup file set mismatch')
    return manifest, size


def backup(dest):
    dest = Path(dest)
    if dest.resolve() == REPO or REPO in dest.resolve().parents:
        raise ValueError('Backup must be outside the checkout')
    dest.mkdir(mode=0o700)  # never overwrite a previous backup
    os.chmod(dest, 0o700)
    files = inventory()
    (dest / 'files').mkdir(mode=0o700)
    # One SSH stream keeps transfers practical over high-latency links. Extract
    # only regular, allowlisted members; tarfile.extractall is deliberately unused.
    with tempfile.TemporaryFile() as archive:
        remote('tar -cf - -C / -T -', ''.join(n + '\n' for n in files).encode(), archive)
        archive.seek(0)
        seen = set()
        with tarfile.open(fileobj=archive, mode='r|') as bundle:
            for member in bundle:
                if member.name not in files or member.name in seen or not member.isfile():
                    raise ValueError('Unsafe or unexpected archive member')
                seen.add(member.name)
                path = dest / 'files' / member.name
                path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
                with path.open('xb') as stream:
                    os.chmod(path, 0o600)
                    shutil.copyfileobj(bundle.extractfile(member), stream)
                if digest(path) != files[member.name]:
                    raise ValueError('File changed or transfer incomplete')
        if seen != set(files):
            raise ValueError('Incomplete archive')
    if inventory() != files:
        raise ValueError('Device data changed during backup; retry while apps are idle')
    (dest / 'manifest.json').write_text(json.dumps(
        {'format': 1, 'created': time.time(), 'files': files}, indent=2) + '\n')
    os.chmod(dest / 'manifest.json', 0o600)
    return verify(dest)
