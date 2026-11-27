"""Public release identities. SHA-256 values match GitHub asset digests."""
RELEASES = {
    'mapper': {
        'repo': 'zampierilucas/kindle-button-mapper-rs', 'tag': 'v1.8.1',
        'asset': 'kindle-button-mapper-armv7.tar.gz',
        'sha256': '44f51f9e380d18225d7b93a75f06c90bc3699602104c9d17f868ac3e0163eae9',
        'directory': 'kindle-button-mapper', 'binary': 'kindle-button-mapper',
        'entry': 'MapperManager.sh', 'app': 'com.lzampier.mappermanager',
        'job': 'kindle-button-mapper.conf',
        'rule': '99-kindle-button-mapper-pointer.rules',
    },
    'hid': {
        'repo': 'zampierilucas/kindle-hid-passthrough', 'tag': 'v3.20.0',
        'asset': 'kindle-hid-passthrough-armv7.tar.xz',
        'sha256': '8187566567e3901df8b9a454d7e475d9b119acd543cec224a3307b8cb4b9794d',
        'directory': 'kindle_hid_passthrough', 'binary': 'kindle-hid-passthrough',
        'entry': 'BTManager.sh', 'app': 'com.lzampier.btmanager',
        'job': 'hid-passthrough.conf', 'rule': '99-hid-keyboard.rules',
    },
}


def mutable(name):
    return (name in ('config.ini', 'devices.conf', 'boot_attempts', 'boot.log',
                     'last_kmsg.txt') or name.startswith('cache/'))


def receipt_path(tool):
    return '/mnt/us/klinux/extras/' + tool + '.json'
