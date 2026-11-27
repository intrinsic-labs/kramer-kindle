"""Connection settings are resolved without ever reaching an SSH server."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class ConnectionConfig(unittest.TestCase):
    def test_required_host_and_environment_precedence(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            ssh = folder / 'ssh'
            ssh.write_text('#!/bin/sh\nprintf "%s\\n" "$@"\n')
            ssh.chmod(0o755)
            env = dict(PATH=tmp + ':' + os.environ['PATH'], HOME=tmp,
                       KINDLE_CONFIG=str(folder / 'absent'))
            result = subprocess.run([str(ROOT / 'bin/k'), 'true'], env=env, text=True, capture_output=True)
            self.assertNotEqual(result.returncode, 0)
            config = folder / 'settings'
            config.write_text('KINDLE_HOST=sample-device\nKINDLE_PORT=2223\nKINDLE_HOST_KEY_ALIAS=stable-device\n')
            env['KINDLE_CONFIG'] = str(config)
            result = subprocess.run([str(ROOT / 'bin/k'), 'echo safe'], env=env, text=True, capture_output=True, check=True)
            args = result.stdout.splitlines()
            self.assertEqual(args[:2], ['-p', '2223'])
            self.assertIn('HostKeyAlias=stable-device', args)
            self.assertEqual(args[-2:], ['root@sample-device', 'echo safe'])
            result = subprocess.run([str(ROOT / 'bin/k')], env=dict(env, KINDLE_HOST='override-device', KINDLE_PORT='2224'), text=True, capture_output=True, check=True)
            self.assertEqual(result.stdout.splitlines()[:2], ['-p', '2224'])
            self.assertEqual(result.stdout.splitlines()[-1], 'root@override-device')

    def test_user_config_is_found_from_any_checkout(self):
        if (ROOT / 'config/local.env').exists():
            self.skipTest('a checkout-local config takes precedence here')
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            ssh = folder / 'ssh'
            ssh.write_text('#!/bin/sh\nprintf "%s\\n" "$@"\n')
            ssh.chmod(0o755)
            settings = folder / '.config/kramer-kindle'
            settings.mkdir(parents=True)
            (settings / 'local.env').write_text('KINDLE_HOST=user-device\nKINDLE_LOCK=' + tmp + '/shared.lock\n')
            env = dict(PATH=tmp + ':' + os.environ['PATH'], HOME=tmp)
            result = subprocess.run([str(ROOT / 'bin/k'), 'true'], env=env, text=True, capture_output=True, check=True)
            self.assertEqual(result.stdout.splitlines()[-2], 'root@user-device')
            subprocess.run([str(ROOT / 'bin/kindle-lock'), 'take', '--who', 'test'], env=env, check=True, capture_output=True)
            self.assertTrue((folder / 'shared.lock').exists())
