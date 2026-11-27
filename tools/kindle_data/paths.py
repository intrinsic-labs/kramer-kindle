"""Persistent data, traced from app configs, native runners and browser storage.

The Alpine mount must already exist: backup never mounts or changes a device.
Recreated binaries, WADs, fonts, static pages and models are deliberately absent.
"""
import fnmatch
from pathlib import PurePosixPath

ROOTS = (
    '/mnt/us/notes', '/mnt/us/bible', '/mnt/us/klinux/config',
    '/mnt/us/klinux/prefs', '/mnt/us/klinux/games',
    '/var/tmp/alpine/root/.config', '/var/tmp/alpine/root/.local/share',
    '/var/tmp/alpine/root/.cache/reader',
    '/var/tmp/alpine/root/looms', '/var/tmp/alpine/root/.ssh',
    '/mnt/us/kindle-button-mapper/config.ini',
    '/mnt/us/kindle_hid_passthrough/config.ini',
    '/mnt/us/kindle_hid_passthrough/devices.conf',
    '/mnt/us/kindle_hid_passthrough/cache',
    '/var/local/screensavers', '/var/local/screensavers-wide',
)
FLAGS = ('home-side', 'home-light', 'stay-awake', 'disable-button-mapper')


def allowed(path):
    if not path.startswith('/') or any(c in path for c in '\n\r\x00\\'):
        return False
    p = PurePosixPath(path)
    if '..' in p.parts or str(p) != path:
        return False
    if path.startswith('/var/tmp/alpine/root/.config/nvim/'):
        return False  # deploy's editor overlay
    if path.startswith('/var/local/mesquite/net.klinux.'):
        return len(p.parts) > 4
    if path in ['/mnt/us/klinux/' + f for f in FLAGS]:
        return True
    if path.startswith('/mnt/us/klinux/games/'):
        rel = path[len('/mnt/us/klinux/games/'):]
        return (rel == 'snake/best' or rel.startswith('puzzles/saves/') or
                any(fnmatch.fnmatchcase(rel, pattern) for pattern in
                    ('doom/*.cfg', 'doom/.savegame/*', 'doom/*.dsg',
                     'freedoom/phase?/*.cfg', 'freedoom/phase?/.savegame/*',
                     'freedoom/phase?/*.dsg')))
    return any(path == root or path.startswith(root + '/') for root in ROOTS
               if root != '/mnt/us/klinux/games')
