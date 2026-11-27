"""Only receipts from our installer authorize removal of third-party files."""
import json
import re
from pathlib import PurePosixPath

from kindle_data.transport import quote, remote
from .releases import RELEASES, mutable, receipt_path


def read_receipt(tool):
    raw = remote('p=' + quote(receipt_path(tool)) + '; [ ! -L "$p" ] && '
                 '{ [ ! -f "$p" ] || cat "$p"; }')
    if not raw:
        return None
    receipt = json.loads(raw)
    if not isinstance(receipt, dict):
        raise ValueError('Invalid extras receipt')
    release = RELEASES[tool]
    prefix = '/mnt/us/' + release['directory'] + '/'
    files = receipt.get('files', {})
    if (receipt.get('tool') != tool or receipt.get('format') != 1 or not files or
            not isinstance(files, dict)):
        raise ValueError('Invalid extras receipt')
    fixed = {'/mnt/us/documents/' + release['entry'],
             '/etc/upstart/' + release['job'], '/etc/udev/rules.d/' + release['rule']}
    for path, checksum in files.items():
        relative = path[len(prefix):] if path.startswith(prefix) else ''
        if (str(PurePosixPath(path)) != path or '..' in PurePosixPath(path).parts or
                not re.fullmatch(r'[/A-Za-z0-9_.+\-]+', path) or
                not re.fullmatch('[0-9a-f]{64}', checksum) or
                not (path in fixed or (relative and not mutable(relative)))):
            raise ValueError('Unsafe extras receipt')
    required = {prefix + release['binary'], '/mnt/us/documents/' + release['entry'],
                '/etc/udev/rules.d/' + release['rule']}
    if not required.issubset(files):
        raise ValueError('Incomplete extras receipt')
    return receipt


def verify_receipt(receipt):
    job = '/etc/upstart/' + RELEASES[receipt['tool']]['job']
    command = 'set -e; '
    if job not in receipt['files']:
        command += 'test ! -e ' + quote(job) + '; test ! -L ' + quote(job) + '; '
    for path, checksum in receipt['files'].items():
        command += ('p=' + quote(path) + '; a=$p; while [ "$a" != / ]; do '
                    '[ ! -L "$a" ]; a=${a%/*}; [ -n "$a" ] || a=/; done; '
                    '[ "$(sha256sum "$p" | cut -d " " -f 1)" = ' + quote(checksum) + ' ]; ')
    remote(command)


def installed():
    result = []
    for tool in RELEASES:
        receipt = read_receipt(tool)
        if receipt:
            verify_receipt(receipt)
            result.append(receipt)
    return result
