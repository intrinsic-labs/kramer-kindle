"""Small recovery entry points; never echo remote diagnostics or data."""
import argparse
import sys
import tarfile
from .backup import backup, verify
from .restore import restore


def main(action):
    parser = argparse.ArgumentParser()
    parser.add_argument('destination')
    if action == 'backup':
        parser.add_argument('--verify', action='store_true')
    args = parser.parse_args()
    try:
        operation = verify if getattr(args, 'verify', False) else {'backup': backup, 'restore': restore}[action]
        manifest, size = operation(args.destination)
        print('Verified: %d files, %d bytes' % (len(manifest['files']), size))
    except (OSError, ValueError, KeyError, TypeError, tarfile.TarError) as error:
        if type(error) is ValueError:
            print(str(error), file=sys.stderr)
        print('Recovery failed: backup, path, checksum or device check failed; no contents displayed', file=sys.stderr)
        return 1
    return 0
