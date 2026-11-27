"""The shipped hold script, with disposable paths and no Kindle access."""
import os
import signal
from pathlib import Path
import subprocess
import tempfile
import time
import unittest

REPO = Path(__file__).resolve().parents[1]


class Hold(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.bin = self.root / 'bin'
        self.bin.mkdir()
        self.env = dict(os.environ, PATH=str(self.bin) + ':' + os.environ['PATH'], FIX=str(self.root))
        self.workers = []
        self.script = self.root / 'hold.sh'
        source = (REPO / 'device/power/hold.sh').read_text()
        source = source.replace('/tmp/klinux-', str(self.root / 'klinux-'))
        source = source.replace('/mnt/us/klinux/device/power/awake.sh', str(self.root / 'awake.sh'))
        source = source.replace('/proc/uptime', str(self.root / 'uptime'))
        self.script.write_text(source)
        (self.root / 'uptime').write_text('100.0 0\n')
        # Real shell processes and signals. Only setsid, the wait and hardware are faked.
        self.command('setsid', '''touch "$FIX/spawned"
while [ -f "$FIX/pause" ]; do /bin/sleep .01; done
exec "$@"''')
        self.command('sleep', 'exec /bin/sleep .01')
        (self.root / 'awake.sh').write_text('''case "$1" in
 take) echo "$3" >"$FIX/token" ;;
 give) if [ -z "$3" ] || [ "$(cat "$FIX/token" 2>/dev/null)" = "$3" ]; then rm -f "$FIX/token"; fi ;;
esac
''')
        self.addCleanup(self.release)

    def command(self, name, source):
        p = self.bin / name
        p.write_text('#!/bin/sh\n' + source + '\n')
        p.chmod(0o755)

    def run_hold(self, *args):
        result = subprocess.run(['sh', str(self.script), *args], env=self.env,
                                capture_output=True, text=True, timeout=5)
        self.assertEqual(result.returncode, 0, result.stderr)
        if args[0] not in ('off', '--run'):
            name = 'klinux-writer-hold.pid' if 'writer' in args else 'klinux-hold.pid'
            self.workers.append(int((self.root / name).read_text()))

    def release(self):
        self.run_hold('off', 'writer')
        self.run_hold('off')
        # Reap the detached fixture workers before deleting the fake /tmp root.
        # Their EXIT cleanup may still be waiting for the release's lock.
        for pid in self.workers:
            deadline = time.monotonic() + 2
            while time.monotonic() < deadline:
                try:
                    os.kill(pid, 0)
                except ProcessLookupError:
                    break
                time.sleep(.01)
            else:
                os.kill(pid, signal.SIGKILL)

    def until(self, condition):
        deadline = time.monotonic() + 4
        while time.monotonic() < deadline:
            if condition():
                return
            time.sleep(.01)
        self.fail('hold did not reach expected state')

    def test_release_wins_before_worker_starts(self):
        (self.root / 'pause').touch()
        self.run_hold('180', 'writer')
        pid = self.root / 'klinux-writer-hold.pid'
        self.assertTrue(pid.read_text().strip(), 'starter publishes PID before returning')
        self.until(lambda: (self.root / 'spawned').exists())
        self.run_hold('off', 'writer')
        (self.root / 'pause').unlink()
        time.sleep(.05)
        self.assertFalse(pid.exists())
        self.assertFalse((self.root / 'token').exists())
        self.assertFalse((self.root / 'klinux-writer-hold.pid.lock').exists())

    def test_release_running_and_expiry_remove_token(self):
        self.run_hold('180', 'writer')
        self.until(lambda: (self.root / 'token').exists())
        self.run_hold('off', 'writer')
        self.until(lambda: not (self.root / 'token').exists())
        self.run_hold('180', 'writer')
        self.until(lambda: (self.root / 'token').exists())
        (self.root / 'uptime').write_text('1000.0 0\n')
        self.until(lambda: not (self.root / 'klinux-writer-hold.pid').exists())
        self.assertFalse((self.root / 'token').exists())

    def test_old_worker_cannot_release_replacement(self):
        self.run_hold('180', 'writer')
        self.until(lambda: (self.root / 'token').exists())
        old = (self.root / 'token').read_text()
        self.run_hold('180', 'writer')
        self.until(lambda: (self.root / 'token').exists() and (self.root / 'token').read_text() != old)
        current = (self.root / 'token').read_text()
        time.sleep(.05)
        self.assertEqual((self.root / 'token').read_text(), current)
        self.assertEqual((self.root / 'klinux-writer-hold.pid').read_text(), current)
