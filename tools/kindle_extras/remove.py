"""Remove only receipt-verified package files; leave user configuration in place."""
from kindle_data.transport import REPO, quote, remote
from .install import root_write
from .ownership import read_receipt, verify_receipt
from .releases import receipt_path


def remove(tool):
    receipt = read_receipt(tool)
    if not receipt:
        raise ValueError('Missing extras receipt')
    verify_receipt(receipt)
    # The device script is passed as input. Its argument is a fixed release key.
    remote('sh -s -- ' + tool, (REPO / 'device/bt/stop.sh').read_bytes())
    verify_receipt(receipt)
    root_write('remove-extra', tool)
    for path in receipt['files']:
        if not path.startswith('/etc/'):
            remote('rm -f ' + quote(path))
    remote('rm -f ' + quote(receipt_path(tool)))
    remote('initctl reload-configuration; udevadm control --reload-rules')
