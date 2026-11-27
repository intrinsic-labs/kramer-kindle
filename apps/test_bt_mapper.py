"""Run the mapper gate with disposable paths and stand-in device commands."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class BluetoothMapper(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / 'bt').mkdir()
        self.conf = self.root / 'mapper.conf'
        self.conf.touch()
        self.counter = self.root / 'boot_attempts'
        self.counter.write_text('3\n')
        source = (ROOT / 'device/bt/mapper.sh').read_text().replace(
            '/etc/upstart/kindle-button-mapper.conf', str(self.conf)).replace(
            '/mnt/us/kindle-button-mapper/boot_attempts', str(self.counter)).replace(
            '/tmp/klinux-bt-mapper.lock', str(self.root / 'lock'))
        self.script = self.root / 'bt/mapper.sh'
        self.script.write_text(source)
        # The shared lock has its own concurrency and stale-owner tests.
        (self.root / 'lock.sh').write_text('''lock_take() { [ "$BUSY" != 1 ]; }
lock_give() { :; }
''')
        commands = {
            'lipc-get-prop': '''echo "lipc $*" >>"$FIX/calls"
[ "$BT_FAIL" != 1 ] || { echo unreadable >&2; exit 1; }
printf '%s\\n' "$BT"
''',
            'initctl': '''echo "initctl $*" >>"$FIX/calls"
case "$1" in
  status) [ "$STATUS_FAIL" != 1 ] || exit 1; printf '%s\\n' "$STATE" ;;
  start) printf 'counter=%s\\n' "$(cat "$FIX/boot_attempts")" >>"$FIX/calls"
         echo '1' >"$FIX/boot_attempts" ;;
esac
''',
        }
        for name, body in commands.items():
            command = self.root / name
            command.write_text('#!/bin/sh\n' + body)
            command.chmod(0o755)

    def call(self, bt='1', state='stop/waiting', **extra):
        env = dict(os.environ, FIX=str(self.root), BT=bt,
                   STATE='kindle-button-mapper ' + state,
                   PATH=str(self.root) + ':' + os.environ['PATH'])
        result = subprocess.run(['sh', str(self.script), 'sync'],
                                env=dict(env, **extra), capture_output=True, text=True)
        self.assertEqual((result.returncode, result.stdout, result.stderr), (0, '', ''))
        calls = self.root / 'calls'
        return calls.read_text().splitlines() if calls.exists() else []

    def test_on_stopped_resets_before_start(self):
        calls = self.call()
        self.assertEqual(calls, [
            'lipc com.lab126.btfd BTstate',
            'initctl status kindle-button-mapper',
            'initctl start kindle-button-mapper', 'counter=0'])
        # Simulated pre-start increment; repeated BT cycles don't reach three.
        self.assertEqual(self.counter.read_text(), '1\n')
        self.call()
        self.assertEqual(self.counter.read_text(), '1\n')

    def test_on_running_does_nothing(self):
        calls = self.call(state='start/running, process 1354')
        self.assertEqual(len(calls), 2)
        self.assertEqual(self.counter.read_text(), '3\n')

    def test_off_running_stops_through_upstart(self):
        self.assertEqual(self.call(bt='0', state='start/running, process 1354')[-1],
                         'initctl stop kindle-button-mapper')
        self.assertEqual(self.counter.read_text(), '3\n')

    def test_off_stopped_does_nothing(self):
        self.assertEqual(len(self.call(bt='0')), 2)
        self.assertEqual(self.counter.read_text(), '3\n')

    def test_not_installed_does_nothing_at_all(self):
        self.conf.unlink()
        self.assertEqual(self.call(), [])
        self.assertEqual(self.counter.read_text(), '3\n')

    def test_unreadable_bluetooth_does_not_query_or_change_job(self):
        for extra in [{}, {'BT_FAIL': '1'}]:
            with self.subTest(extra=extra):
                (self.root / 'calls').unlink(missing_ok=True)
                self.assertEqual(self.call(bt='', **extra), ['lipc com.lab126.btfd BTstate'])
                self.assertEqual(self.counter.read_text(), '3\n')

    def test_busy_sync_skips_without_commands(self):
        self.assertEqual(self.call(BUSY='1'), [])

    def test_unknown_job_status_does_not_reset_or_start(self):
        for state in ['start/pre-start', 'stop/post-stop', 'unexpected']:
            with self.subTest(state=state):
                (self.root / 'calls').unlink(missing_ok=True)
                self.assertEqual(len(self.call(state=state)), 2)
                self.assertEqual(self.counter.read_text(), '3\n')

    def test_status_failure_does_not_reset_or_start(self):
        self.assertEqual(len(self.call(STATUS_FAIL='1')), 2)
        self.assertEqual(self.counter.read_text(), '3\n')

    def test_counter_write_failure_prevents_start(self):
        self.counter.unlink()
        self.counter.mkdir()
        self.assertEqual(len(self.call()), 2)

    def test_hooks_and_shell_syntax(self):
        for name in ['radios.sh', 'watch.sh', 'boot.sh']:
            script = ROOT / 'device/home' / name
            self.assertIn('/../bt/mapper.sh" sync', script.read_text())
            subprocess.run(['sh', '-n', str(script)], check=True)
        subprocess.run(['sh', '-n', str(ROOT / 'device/bt/mapper.sh')], check=True)
