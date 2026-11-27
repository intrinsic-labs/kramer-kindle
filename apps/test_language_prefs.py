"""Run the real request handler against a disposable replacement for /mnt/us/klinux."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class LanguagePrefs(unittest.TestCase):
    def test_set_get_and_persistence(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = (ROOT / 'device/home/control.sh').read_text()
            self.assertIn('prefs=/mnt/us/klinux/prefs', source)
            script = root / 'control.sh'
            script.write_text(source.replace('/mnt/us/klinux', str(root)))

            def request(path):
                result = subprocess.run(['sh', str(script)], input='GET ' + path + ' HTTP/1.0\r\n\r\n',
                                        text=True, capture_output=True, check=True)
                self.assertIn('Access-Control-Allow-Origin: *', result.stdout)
                return json.loads(result.stdout.split('\n\n', 1)[1])

            self.assertEqual(request('/prefs'), {'icons': 0})
            self.assertEqual(request('/prefs?icons=1'), {'icons': 1})
            self.assertEqual((root / 'prefs/icons').read_text(), '1\n')
            self.assertEqual(request('/prefs'), {'icons': 1})
            self.assertEqual(request('/prefs?icons=0'), {'icons': 0})
            self.assertEqual(request('/prefs'), {'icons': 0})
            self.assertEqual(list((root / 'prefs').iterdir()), [root / 'prefs/icons'])
