"""Real recovery commands over a local-directory SSH stand-in; no device access."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / 'tools'))
from kindle_data.backup import verify
from kindle_data.paths import allowed


class RecoveryTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name).resolve()
        self.device = self.base / 'device'
        self.device.mkdir()
        self.dest = self.base / 'backup'
        self.calls = self.base / 'calls'
        k = self.base / 'k'
        k.write_text('#!' + sys.executable + '\n' + '''
import os, pathlib, subprocess, sys
base = pathlib.Path(os.environ['FIX'])
root = str(base / 'device')
source = sys.argv[1]
with (base / 'calls').open('a') as f: f.write(source + '\\n')
for p in ['/mnt/us', '/var/tmp/alpine', '/var/local', '/etc/upstart', '/etc/udev/rules.d', '/proc/mounts']:
    source = source.replace(p, root + p)
source = source.replace('tar -cf - -C / -T -', 'tar -cf - -C ' + root + ' -T -')
source = source.replace('p=/$name', 'p=' + root + '/$name')
source = source.replace('(cd / &&', '(cd ' + root + ' &&')
data = sys.stdin.buffer.read()
if source.startswith('xargs'):
    for p in ['/mnt/us', '/var/tmp/alpine', '/var/local']:
        data = data.replace(p.encode(), (root + p).encode())
if os.environ.get('TRUNCATE') and 'restore.$$' in source:
    # Corrupt a file payload, leaving valid tar framing.
    data = data.replace(b'imported text', b'corrupt! text', 1)
r = subprocess.run(['sh', '-c', source], input=data, capture_output=True)
# Binary tar output must not be rewritten. Checksums have remote absolute paths.
out = r.stdout if source.startswith('tar ') else r.stdout.replace(root.encode(), b'')
sys.stdout.buffer.write(out)
sys.exit(r.returncode)
''')
        k.chmod(0o755)
        self.env = dict(os.environ, FIX=str(self.base), KINDLE_K=str(k),
                        KINDLE_LOCK=str(self.base / 'lease'), KINDLE_CONFIG=str(self.base / 'none'),
                        PYTHONDONTWRITEBYTECODE='1', COPYFILE_DISABLE='1')
        self.put('/proc/mounts', 'image ' + str(self.device) + '/var/tmp/alpine ext4 rw 0 0\n')
        (self.device / 'var/tmp/alpine/root').mkdir(parents=True)
        self.data = {
            '/mnt/us/notes/a note.md': 'private note',
            '/mnt/us/notes/.trash/old.md': 'trash',
            '/mnt/us/bible/text/book/1.json': 'imported text',
            '/mnt/us/kindle-button-mapper/config.ini': 'bindings',
            '/mnt/us/kindle_hid_passthrough/config.ini': 'preferences',
            '/mnt/us/kindle_hid_passthrough/devices.conf': 'synthetic pairing',
            '/mnt/us/kindle_hid_passthrough/cache/pairing_keys.json': 'synthetic key',
            '/mnt/us/bible/marks.json': '{}',
            '/mnt/us/klinux/config/device.env': 'TOKEN=secret-value',
            '/mnt/us/klinux/prefs/icons': '1',
            '/mnt/us/klinux/games/snake/best': '42',
            '/mnt/us/klinux/games/puzzles/saves/test.sav': 'puzzle',
            '/mnt/us/klinux/games/doom/.savegame/doom1.dsg': 'doom',
            '/mnt/us/klinux/games/freedoom/phase2/default.cfg': 'setting',
            '/var/tmp/alpine/root/.config/notes/prefs.json': '{}',
            '/var/tmp/alpine/root/.local/share/reader/state.json': 'progress',
            '/var/tmp/alpine/root/looms/tree.json': 'tree',
            '/var/tmp/alpine/root/.ssh/utility': 'credential',
            '/var/local/mesquite/net.klinux.chess/localstorage.db': 'chess',
        }
        for p, value in self.data.items():
            self.put(p, value)
        for p in ['/mnt/us/klinux/alpine.img', '/mnt/us/klinux/models/model',
                  '/mnt/us/klinux/games/doom/doom1.wad', '/mnt/us/klinux/games/puzzles/puzzles']:
            self.put(p, 'rebuilt')
        for app, entry in [('home', 'Home.sh'), ('notes', 'Notes.sh')]:
            self.put('/mnt/us/klinux/apps/' + app + '/manifest.json',
                     json.dumps({'id': app, 'entry': entry, 'kind': 'web'}))
        (self.device / 'mnt/us/klinux/device').mkdir()
        self.put('/etc/upstart/klinux-home.conf', 'job')
        self.put('/etc/upstart/unrelated.conf', 'other job')
        (self.base / 'lease').mkdir()
        (self.base / 'lease/owner').write_text('\n%d\ncodex-uninstall\n' % time.time())

    def put(self, path, value):
        target = self.device / path.lstrip('/')
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(value)
        return target

    def run_command(self, name, *args):
        return subprocess.run([str(REPO / 'bin' / name), *map(str, args)], env=self.env,
                              capture_output=True, text=True, timeout=30)

    def backup(self):
        result = self.run_command('kindle-backup', self.dest)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn('private note', result.stdout + result.stderr)
        return verify(self.dest)[0]

    def test_roundtrip_and_exclusions(self):
        manifest = self.backup()
        self.assertEqual(set(manifest['files']), {p.lstrip('/') for p in self.data})
        for p in self.data:
            (self.device / p.lstrip('/')).unlink()
        result = self.run_command('kindle-restore', self.dest)
        self.assertEqual(result.returncode, 0, result.stderr)
        for p, value in self.data.items():
            self.assertEqual((self.device / p.lstrip('/')).read_text(), value)
        self.assertNotIn('secret-value', result.stdout + result.stderr)

    def test_corrupt_backup_refuses_restore_and_uninstall_before_device(self):
        self.backup()
        (self.dest / 'files/mnt/us/notes/a note.md').write_text('corrupt')
        self.calls.unlink()
        for command, args in [('kindle-restore', [self.dest]),
                              ('kindle-uninstall', ['--backup', self.dest])]:
            result = self.run_command(command, *args)
            self.assertNotEqual(result.returncode, 0)
            self.assertFalse(self.calls.exists())

    def test_dry_run_is_default_read_only_and_ordered(self):
        self.backup()
        before = {str(p): p.read_bytes() for p in self.device.rglob('*') if p.is_file()}
        result = self.run_command('kindle-uninstall', '--backup', self.dest)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('DRY RUN', result.stdout)
        labels = ['Disable Home', 'Disable tailnet', 'Stop project Upstart',
                  'Remove project Upstart', 'Stop retained', 'Unmount screensaver',
                  'Unmount every Alpine', 'Remove verified deploy wrapper', 'Remove /mnt/us/klinux',
                  'Manual last step']
        positions = [result.stdout.index(label) for label in labels]
        self.assertEqual(positions, sorted(positions))
        self.assertNotIn('unrelated.conf', result.stdout)
        self.assertEqual(before, {str(p): p.read_bytes() for p in self.device.rglob('*') if p.is_file()})

    def test_stale_changed_missing_backup_and_other_lock_refused(self):
        self.assertNotEqual(self.run_command('kindle-uninstall', '--backup', self.dest).returncode, 0)
        self.backup()
        path = self.dest / 'manifest.json'
        original = path.read_text()
        manifest = json.loads(original)
        manifest['created'] -= 86401
        path.write_text(json.dumps(manifest))
        self.assertNotEqual(self.run_command('kindle-uninstall', '--backup', self.dest).returncode, 0)
        path.write_text(original)
        (self.base / 'lease/owner').write_text('\n%d\nsomeone-else\n' % time.time())
        self.assertNotEqual(self.run_command('kindle-uninstall', '--backup', self.dest).returncode, 0)
        (self.base / 'lease/owner').write_text('\n%d\ncodex-uninstall\n' % time.time())
        self.put('/mnt/us/notes/new.md', 'new data')
        self.assertNotEqual(self.run_command('kindle-uninstall', '--backup', self.dest).returncode, 0)

    def test_unsafe_manifest_and_symlinks(self):
        self.backup()
        manifest = self.dest / 'manifest.json'
        data = json.loads(manifest.read_text())
        data['files']['../../escape'] = '0' * 64
        manifest.write_text(json.dumps(data))
        self.assertNotEqual(self.run_command('kindle-restore', self.dest).returncode, 0)
        for path in ['/etc/passwd', '/mnt/us/notes/../escape', '/mnt/us/klinux/alpine.img']:
            self.assertFalse(allowed(path))

    def test_truncated_restore_preserves_existing_file(self):
        self.backup()
        first = sorted(self.data)[0]
        self.put(first, 'existing data')
        self.env['TRUNCATE'] = '1'
        result = self.run_command('kindle-restore', self.dest)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual((self.device / first.lstrip('/')).read_text(), 'existing data')
        self.assertEqual(list(self.device.rglob('*.restore.*')), [])

    def test_delete_refuses_mounted_image(self):
        from unittest.mock import patch
        from kindle_data.uninstall import execute
        with patch.dict(os.environ, self.env):
            with self.assertRaises(ValueError):
                execute('delete')
        self.assertTrue((self.device / 'mnt/us/klinux/alpine.img').exists())

    def test_uninstall_preserves_jobman_external_entry(self):
        from unittest.mock import patch
        from kindle_data.uninstall import entries, execute
        from kindle_extras.releases import RELEASES
        app = json.loads((REPO / 'apps/jobman/manifest.json').read_text())
        self.put('/mnt/us/klinux/apps/jobman/manifest.json', json.dumps(app))
        jobman = self.put('/mnt/us/documents/jobman.sh', 'third-party Jobman entry')
        for entry in ('Home.sh', 'Notes.sh'):
            self.put('/mnt/us/documents/' + entry, 'project wrapper')
            self.put('/mnt/us/klinux/device/launcher/' + entry, 'project wrapper')
        # Extras can remove only entries named in their own release receipts.
        self.assertNotIn('jobman.sh', [r['entry'] for r in RELEASES.values()])
        with patch.dict(os.environ, self.env):
            wrappers = entries()
            self.assertEqual(wrappers, ['Home.sh', 'Notes.sh'])
            for entry in wrappers:
                execute(('wrapper', entry))
            self.put('/proc/mounts', '')
            execute('delete')
        self.assertEqual(jobman.read_text(), 'third-party Jobman entry')
        self.assertFalse((self.device / 'mnt/us/klinux').exists())

    def test_changed_library_document_is_preserved(self):
        self.backup()
        self.put('/mnt/us/documents/Home.sh', 'user content')
        self.put('/mnt/us/klinux/device/launcher/Home.sh', 'project launcher')
        result = self.run_command('kindle-uninstall', '--backup', self.dest)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual((self.device / 'mnt/us/documents/Home.sh').read_text(), 'user content')

    def test_deploy_editor_config_excluded_extra_app_data_included(self):
        self.put('/var/tmp/alpine/root/.config/nvim/init.lua', 'rebuilt')
        self.put('/var/tmp/alpine/root/.config/extra/prefs.json', 'extra config')
        self.put('/var/tmp/alpine/root/.local/share/extra/state.json', 'extra data')
        manifest = self.backup()
        self.assertNotIn('var/tmp/alpine/root/.config/nvim/init.lua', manifest['files'])
        self.assertIn('var/tmp/alpine/root/.config/extra/prefs.json', manifest['files'])
        self.assertIn('var/tmp/alpine/root/.local/share/extra/state.json', manifest['files'])


class UnmountTests(unittest.TestCase):
    def test_nested_mounts_fail_closed(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            mounts = root / 'mounts'
            mounts.write_text('img /var/tmp/alpine ext4 rw\n'
                              'bind /var/tmp/alpine/unexpected/deep none rw\n')
            (root / 'env.sh').write_text('ROOT=/var/tmp/alpine\n')
            script = (REPO / 'device/umount.sh').read_text().replace('/proc/mounts', str(mounts))
            (root / 'umount.sh').write_text(script)
            (root / 'umount').write_text('#!/bin/sh\necho "$1" >> "$CALLS"\nexit 1\n')
            (root / 'umount').chmod(0o755)
            env = dict(os.environ, PATH=folder + ':' + os.environ['PATH'], CALLS=str(root / 'calls'))
            result = subprocess.run(['sh', str(root / 'umount.sh')], env=env, capture_output=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual((root / 'calls').read_text().splitlines(),
                             ['/var/tmp/alpine/unexpected/deep', '/var/tmp/alpine'])
            self.assertIn(b'mounts remain', result.stderr)


class RootWriteTests(unittest.TestCase):
    def test_failed_install_still_remounts_read_only(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder).resolve()
            for name, source in {
                'k': '#!/bin/sh\nexec sh -c "$1"\n',
                'mntroot': '#!/bin/sh\necho "$1" >> "$CALLS"\n',
                'cp': '#!/bin/sh\nexit 1\n',
            }.items():
                path = root / name
                path.write_text(source)
                path.chmod(0o755)
            env = dict(os.environ, KINDLE_K=str(root / 'k'), CALLS=str(root / 'calls'),
                       PATH=str(root) + ':' + os.environ['PATH'])
            result = subprocess.run([str(REPO / 'bin/kindle-root'), 'install', 'klinux-test.conf'],
                                    input=b'job', env=env, capture_output=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual((root / 'calls').read_text().splitlines(), ['rw', 'ro'])
            (root / 'calls').unlink()
            result = subprocess.run([str(REPO / 'bin/kindle-root'), 'install', 'klinux-$(echo bad).conf'],
                                    input=b'job', env=env, capture_output=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertFalse((root / 'calls').exists())
