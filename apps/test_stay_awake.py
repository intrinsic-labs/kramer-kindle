"""Awake and launcher boot scripts with disposable paths and device commands."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

REPO = Path(__file__).resolve().parents[1]


class StayAwakeTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.kl = self.root / 'kl'
        self.tmp = self.root / 'tmp'
        self.tmp.mkdir()
        commands = self.root / 'bin'
        commands.mkdir()
        self.env = dict(os.environ, PATH=str(commands) + ':' + os.environ['PATH'],
                        FIX=str(self.root))
        for name in ['power/awake.sh', 'lock.sh', 'home/boot.sh', 'home/marks.sh']:
            source = (REPO / 'device' / name).read_text()
            source = source.replace('/mnt/us/klinux', str(self.kl))
            source = source.replace('/tmp/klinux-', str(self.tmp / 'klinux-'))
            source = source.replace('"/proc/$1/stat"', '"$FIX/proc/$1/stat"')
            self.write(self.kl / 'device' / name, source)
        for name, source in {
            'lipc-get-prop': 'cat "$FIX/block"',
            'lipc-set-prop': 'echo "$3" >"$FIX/block"',
            'wl': 'if [ $# = 3 ]; then cat "$FIX/radio"; else echo "$4" >"$FIX/radio"; fi',
            'sleep': 'exit 0',
        }.items():
            path = commands / name
            self.write(path, '#!/bin/sh\n' + source + '\n')
            path.chmod(0o755)
        self.write(self.root / 'block', '0')
        self.write(self.root / 'radio', '2')
        self.mark = self.kl / 'stay-awake'
        self.hold = self.tmp / 'klinux-awake.d/stay'

    def write(self, path, source):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(source)

    def run_script(self, name, *args):
        result = subprocess.run(['sh', str(self.kl / 'device' / name), *args],
                                env=self.env, capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_take_check_and_give_stay(self):
        self.run_script('power/awake.sh', 'take', 'stay')
        self.assertTrue(self.mark.exists())
        self.run_script('power/awake.sh', 'check')
        self.run_script('power/awake.sh', 'give', 'other')
        self.assertTrue(self.hold.exists())
        self.assertEqual((self.root / 'block').read_text().strip(), '1')
        self.assertEqual((self.root / 'radio').read_text().strip(), '0')
        self.run_script('power/awake.sh', 'give', 'stay')
        self.assertFalse(self.mark.exists())
        self.assertFalse(self.hold.exists())
        self.assertEqual((self.root / 'block').read_text().strip(), '0')
        self.assertEqual((self.root / 'radio').read_text().strip(), '2')

    def test_boot_restores_stay_only_with_mark(self):
        self.write(self.kl / 'home-launcher', '')
        self.write(self.kl / 'device/home/show.sh', 'exit 0\n')
        self.write(self.kl / 'device/home/watch.sh', 'exit 0\n')
        # Three successful front checks finish the real boot path without waiting.
        self.write(self.kl / 'device/home/marks.sh',
                   'amazon_asked() { return 1; }\nfront() { echo com.lab126.KPPMainApp; }\n')
        self.run_script('home/boot.sh')
        self.assertFalse(self.hold.exists())
        self.mark.touch()
        self.run_script('home/boot.sh')
        self.assertTrue(self.hold.exists())
        self.assertEqual((self.root / 'block').read_text().strip(), '1')
        self.assertEqual((self.root / 'radio').read_text().strip(), '0')
