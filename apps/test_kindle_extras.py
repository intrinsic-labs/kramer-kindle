"""Pinned download and full installer/removal over the recovery fake-device seam."""
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tarfile
import unittest
from unittest.mock import patch

import test_kindle_recovery as recovery
REPO = recovery.REPO
from kindle_extras.install import main, install
from kindle_extras.ownership import installed
from kindle_extras.package import bundle, download, unpack
from kindle_extras.releases import RELEASES, receipt_path
from kindle_extras.remove import remove


class ExtrasTests(unittest.TestCase):
    setUp = recovery.RecoveryTests.setUp
    put = recovery.RecoveryTests.put
    run_command = recovery.RecoveryTests.run_command
    backup = recovery.RecoveryTests.backup

    def prepare(self):
        # Recovery fixtures include user config. Fresh installs have no package;
        # restore that data only after installation when testing preservation.
        import shutil
        for tool in RELEASES.values():
            shutil.rmtree(self.device / 'mnt/us' / tool['directory'], ignore_errors=True)
        self.commands = self.base / 'commands'
        self.commands.mkdir()
        for name, source in {
            'mntroot': 'echo "$1" >>"$FIX/remounts"',
            'pgrep': 'exit 1',
            'initctl': '[ "$1" != status ] || { echo "job stop/waiting"; exit 0; }',
            'udevadm': ':', 'lipc-set-prop': ':',
        }.items():
            p = self.commands / name
            p.write_text('#!/bin/sh\n' + source + '\n')
            p.chmod(0o755)
        self.env['PATH'] = str(self.commands) + ':' + os.environ['PATH']
        (self.device / 'mnt/us/documents').mkdir(parents=True, exist_ok=True)
        (self.device / 'etc/udev/rules.d').mkdir(parents=True, exist_ok=True)

    def files(self, tool):
        release = RELEASES[tool]
        return {release['binary']: (b'fake binary', 0o755),
                'config.ini': (b'default config', 0o600),
                'illusion/' + release['entry']: (b'#!/bin/sh\nexit 0\n', 0o755),
                'assets/' + release['rule']: (b'# fake rule\n', 0o644)}

    def test_both_cli_helpers_install_remove_and_keep_user_state(self):
        self.prepare()
        for tool in RELEASES:
            data = bundle(self.files(tool))
            release = dict(RELEASES[tool], sha256=hashlib.sha256(data).hexdigest())
            with patch.dict(os.environ, self.env), patch.dict(RELEASES, {tool: release}), \
                    patch('urllib.request.urlopen', return_value=io.BytesIO(data)), \
                    patch.object(sys, 'argv', ['put', '--who', 'codex-uninstall']):
                self.assertEqual(main(tool), 0)
            path = self.device / receipt_path(tool).lstrip('/')
            receipt = json.loads(path.read_text())
            job = self.device / 'etc/upstart' / release['job']
            self.assertEqual(job.exists(), tool == 'mapper')
            self.assertTrue((self.device / 'mnt/us/documents' / release['entry']).exists())
            self.assertEqual(len(receipt['files']), 8 if tool == 'mapper' else 7)
            base = '/mnt/us/' + release['directory']
            self.put(base + '/config.ini', 'user config')
            self.put(base + '/cache/synthetic.json', 'pairing secret')
            self.put(base + '/custom-script.sh', 'user script')
            with patch.dict(os.environ, self.env):
                self.assertTrue(installed())
                install(tool, self.files(tool))
                from kindle_data.uninstall import execute
                execute(('extra', tool))
            self.assertFalse(path.exists())
            self.assertFalse(job.exists())
            self.assertFalse((self.device / 'mnt/us/documents' / release['entry']).exists())
            self.assertEqual((self.device / (base + '/config.ini').lstrip('/')).read_text(), 'user config')
            self.assertEqual((self.device / (base + '/cache/synthetic.json').lstrip('/')).read_text(), 'pairing secret')
            self.assertTrue((self.device / (base + '/custom-script.sh').lstrip('/')).exists())
        self.assertEqual((self.base / 'remounts').read_text().splitlines(), ['rw', 'ro', 'ro'] * 8)

    def test_boot_opt_out_keeps_rule_and_updates_ownership(self):
        self.prepare()
        with patch.dict(os.environ, self.env):
            install('hid', self.files('hid'), autostart=True)
            install('hid', self.files('hid'), autostart=False)
            self.assertTrue(installed())
            self.assertFalse((self.device / 'etc/upstart/hid-passthrough.conf').exists())
            self.assertTrue((self.device / 'etc/udev/rules.d/99-hid-keyboard.rules').exists())
            remove('hid')

    def test_checksum_failure_never_contacts_device(self):
        self.prepare()
        self.calls.unlink(missing_ok=True)
        with patch('urllib.request.urlopen', return_value=io.BytesIO(b'corrupt')):
            with self.assertRaises(ValueError):
                download(RELEASES['mapper'])
        self.assertFalse(self.calls.exists())

    def test_changed_and_unowned_installations_refused(self):
        self.prepare()
        with patch.dict(os.environ, self.env):
            install('hid', self.files('hid'))
            self.put('/mnt/us/documents/BTManager.sh', 'user modification')
            with self.assertRaises(ValueError):
                remove('hid')
            with self.assertRaises(ValueError):
                install('hid', self.files('hid'))
            self.put('/mnt/us/kindle-button-mapper/kindle-button-mapper', 'independent package')
            with self.assertRaises(ValueError):
                install('mapper', self.files('mapper'))
        self.assertEqual((self.device / 'mnt/us/documents/BTManager.sh').read_text(), 'user modification')

    def test_autostart_and_changed_job_are_guarded_by_uninstall_dry_run(self):
        self.prepare()
        with patch.dict(os.environ, self.env):
            install('hid', self.files('hid'), autostart=True)
        self.assertTrue((self.device / 'etc/upstart/hid-passthrough.conf').exists())
        self.backup()
        result = self.run_command('kindle-uninstall', '--backup', self.dest)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('Remove verified Bluetooth package', result.stdout)
        self.put('/etc/upstart/hid-passthrough.conf', 'changed job')
        result = self.run_command('kindle-uninstall', '--backup', self.dest)
        self.assertNotEqual(result.returncode, 0)
        self.assertNotIn('Executing:', result.stdout)

    def test_symlink_and_running_process_refuse_install(self):
        self.prepare()
        with patch.dict(os.environ, self.env):
            install('hid', self.files('hid'))
            target = self.device / 'mnt/us/kindle_hid_passthrough/config.ini'
            target.unlink()
            target.symlink_to(self.device / 'mnt/us/notes/a note.md')
            with self.assertRaises(ValueError):
                install('hid', self.files('hid'))
            target.unlink()
            (self.commands / 'pgrep').write_text('#!/bin/sh\nexit 0\n')
            with self.assertRaises(ValueError):
                install('hid', self.files('hid'))

    def test_unexpected_job_and_unsafe_receipt_refuse_removal(self):
        self.prepare()
        with patch.dict(os.environ, self.env):
            install('hid', self.files('hid'))
            job = self.put('/etc/upstart/hid-passthrough.conf', 'independent job')
            with self.assertRaises(ValueError):
                remove('hid')
            self.assertEqual(job.read_text(), 'independent job')
            job.unlink()
            receipt = self.device / receipt_path('hid').lstrip('/')
            record = json.loads(receipt.read_text())
            record['files']['/etc/unrelated.conf'] = '0' * 64
            receipt.write_text(json.dumps(record))
            with self.assertRaises(ValueError):
                remove('hid')
        self.assertTrue((self.device / 'mnt/us/documents/BTManager.sh').exists())

    def test_rule_copy_failure_remounts_read_only_and_names_are_scoped(self):
        from kindle_extras.install import root_write
        self.prepare()
        cp = self.commands / 'cp'
        cp.write_text('#!/bin/sh\nexit 1\n')
        cp.chmod(0o755)
        with patch.dict(os.environ, self.env):
            with self.assertRaises(subprocess.CalledProcessError):
                root_write('install-rule', '99-hid-keyboard.rules', b'rule')
            self.assertEqual((self.base / 'remounts').read_text().splitlines(), ['rw', 'ro'])
            (self.base / 'remounts').unlink()
            for action, name in [('install', 'vnc.conf'), ('install', 'usbnetd.conf'),
                                 ('install-rule', '../unrelated'), ('remove-extra', 'other')]:
                with self.assertRaises(subprocess.CalledProcessError):
                    root_write(action, name, b'ignored')
            self.assertFalse((self.base / 'remounts').exists())

    def test_archive_links_and_traversal_refused(self):
        for name, kind in [('../escape', tarfile.REGTYPE), ('/absolute', tarfile.REGTYPE),
                           ('link', tarfile.SYMTYPE), ('hard', tarfile.LNKTYPE)]:
            stream = io.BytesIO()
            with tarfile.open(fileobj=stream, mode='w') as archive:
                member = tarfile.TarInfo(name)
                member.type, member.linkname = kind, '/etc/passwd'
                archive.addfile(member)
            with self.assertRaises(ValueError):
                unpack(stream.getvalue())
