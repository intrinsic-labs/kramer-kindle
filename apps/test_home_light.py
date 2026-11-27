"""Real control.sh against disposable lipc/state stand-ins, never a device."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class FrontLight(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        source = (ROOT / 'device/home/control.sh').read_text()
        self.script = self.root / 'control.sh'
        self.script.write_text(source.replace('/mnt/us/klinux', str(self.root))
                               .replace('/tmp/klinux-', str(self.root / 'tmp-')))
        (self.root / 'radios.sh').write_text('printf \' ,"wifi":1,"bt":0,"plane":0\'\n')
        self.command('lipc-get-prop', '''case "$2" in
flMaxIntensity) echo 24 ;;
flIntensity) cat "$FIX/intensity" ;;
epdcMode) echo Y8 ;;
*) echo 0 ;; esac''')
        self.command('lipc-set-prop', '''[ "$2" != flIntensity ] || printf '%s' "$3" >"$FIX/intensity"''')
        self.level(12)

    def command(self, name, text):
        path = self.root / name
        path.write_text('#!/bin/sh\n' + text + '\n')
        path.chmod(0o755)

    def level(self, n):
        (self.root / 'intensity').write_text(str(n))

    def request(self, path):
        result = subprocess.run(['sh', str(self.script)], text=True, capture_output=True,
                                input='GET ' + path + ' HTTP/1.0\r\n\r\n', check=True,
                                env=dict(os.environ, FIX=str(self.root), PATH=str(self.root) + ':' + os.environ['PATH']))
        return json.loads(result.stdout.split('\n\n', 1)[1])

    def test_off_on_restores_across_handler_processes(self):
        self.assertEqual(self.request('/frontlight?to=0&n=1')['light'], 0)
        self.assertEqual(self.request('/state')['lastLight'], 12)
        self.assertEqual(self.request('/frontlight?to=1&n=2')['light'], 12)
        self.assertEqual((self.root / 'home-light').read_text(), '12\n')

    def test_brightness_steps_update_memory_but_zero_does_not(self):
        self.assertEqual(self.request('/light?to=7')['lastLight'], 7)
        self.assertEqual(self.request('/light?to=0')['lastLight'], 7)
        self.assertEqual(self.request('/frontlight?to=1')['light'], 7)

    def test_observes_amazon_brightness_before_switching_off(self):
        self.request('/state')
        self.level(18)
        self.request('/frontlight?to=0')
        self.assertEqual(self.request('/frontlight?to=1')['light'], 18)

    def test_first_on_and_invalid_memory(self):
        self.level(0)
        self.assertEqual(self.request('/frontlight?to=1')['light'], 12)
        self.level(0)
        (self.root / 'home-light').write_text('broken')
        self.assertEqual(self.request('/frontlight?to=1')['light'], 12)

    def test_invalid_requests_do_not_change_light_or_memory(self):
        self.request('/state')
        for path in ['/light?to=25', '/light?to=-1', '/frontlight?to=8']:
            self.assertEqual(self.request(path)['light'], 12)
            self.assertEqual(self.request(path)['lastLight'], 12)
        self.assertFalse(list(self.root.glob('home-light.*')))
