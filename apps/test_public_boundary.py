"""Boundary checks fail on mixed case, URLs, full-size credentials and text."""
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from public_boundary import scan


class PublicBoundary(unittest.TestCase):
    def test_forbidden_content_and_paths_are_detected_without_echoing_values(self):
        fixtures = [
            'Vi' + 'Sr', 'cui' + 'sine', 'Ty' + 'cho', 'homie' + 'bro',
            'intrinsic' + 'OS', 'example.' + 'ts' + '.net', '/' + 'Users' + '/someone',
            '.'.join(['100', '80', '2', '3']), '.'.join(['192', '168', '5', '4']),
            '.'.join(['10', '1', '2', '3']), '.'.join(['172', '16', '4', '3']),
            'dev.example.' + 'A' * 43, 'var RELAY_KEY = "' + 'B' * 24 + '";',
            'sk-' + 'a' * 40, '-----BEGIN ' + 'OPENSSH PRIVATE KEY-----',
            'In the beginning ' + 'God created the heavens',
            '{"box": "' + 'X' * 45 + '"}', ''.join('%' + code for code in ['76', '69', '73', '72']),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for value in fixtures:
                (root / 'example').write_text(value)
                self.assertTrue(scan(root), value[:8])
            (root / 'example').write_text('ordinary data')
            (root / ('vi' + 'sr.txt')).write_text('ordinary')
            self.assertTrue(scan(root))

    def test_private_is_excluded_but_other_directories_are_scanned(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'private/apps').mkdir(parents=True)
            (root / 'private/apps/example').write_text('vi' + 'sr')
            self.assertEqual(scan(root), [])
            (root / 'public').write_text('vi' + 'sr')
            self.assertTrue(scan(root))

    def test_notices_have_only_exact_reviewed_exceptions(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            page = root / 'apps/bible/static/index.html'
            page.parent.mkdir(parents=True)
            source = (ROOT / 'apps/bible/static/index.html').read_text()
            page.write_text(source)
            self.assertEqual(scan(root), [])
            page.write_text(source + '\n' + 'English Standard ' + 'Version')
            self.assertTrue(scan(root))
