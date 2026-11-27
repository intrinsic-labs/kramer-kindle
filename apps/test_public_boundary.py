"""Boundary checks fail on mixed case, URLs, full-size credentials and text."""
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import os
import subprocess

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from public_boundary import scan


class PublicBoundary(unittest.TestCase):
    def test_forbidden_content_and_paths_are_detected_without_echoing_values(self):
        fixtures = [
            'example.' + 'ts' + '.net', '/' + 'Users' + '/someone',
            '.'.join(['100', '80', '2', '3']), '.'.join(['192', '168', '5', '4']),
            '.'.join(['10', '1', '2', '3']), '.'.join(['172', '16', '4', '3']),
            'dev.example.' + 'A' * 43, 'var RELAY_KEY = "' + 'B' * 24 + '";',
            'sk-' + 'a' * 40, '-----BEGIN ' + 'OPENSSH PRIVATE KEY-----',
            'In the beginning ' + 'God created the heavens',
            '{"box": "' + 'X' * 45 + '"}',
        ]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for value in fixtures:
                (root / 'example').write_text(value)
                self.assertTrue(scan(root), value[:8])
            (root / 'example').write_text('ordinary data')
            self.assertEqual(scan(root), [])

    def test_private_is_excluded_but_other_directories_are_scanned(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'private/apps').mkdir(parents=True)
            (root / 'private/apps/example').write_text('dev.example.' + 'A' * 43)
            self.assertEqual(scan(root), [])
            (root / 'public').write_text('dev.example.' + 'A' * 43)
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

    def test_optional_private_terms_and_redacted_cli_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / 'tree'
            root.mkdir()
            terms = Path(tmp) / 'terms.txt'
            terms.write_text('# Local rules\n\nzebracorp # invented organization\norbit[0-9]+\n')
            (root / 'example').write_text('ordinary\nZeBrAcOrP\norbit42\n%7Aebracorp')
            with patch.dict(os.environ, {}, clear=True):
                self.assertEqual(scan(root), [])
            with patch.dict(os.environ, {'KINDLE_PRIVATE_TERMS': str(terms)}):
                self.assertEqual(scan(root), [('example', n, 'private-name') for n in (2, 3, 4)])
                result = subprocess.run([sys.executable, '-B', str(ROOT / 'tools/scan-public'), str(root)], capture_output=True, text=True)
                self.assertEqual(result.returncode, 1)
                self.assertEqual(result.stdout, ''.join('example:%d: private-name\n' % n for n in (2, 3, 4)))
                (root / 'example').unlink()
                (root / 'zebracorp.txt').write_text('ordinary')
                self.assertEqual(scan(root), [('zebracorp.txt', 0, 'private-name')])

    def test_private_term_configuration_errors_do_not_echo_terms(self):
        with tempfile.TemporaryDirectory() as tmp:
            terms = Path(tmp) / 'terms.txt'
            with patch.dict(os.environ, {'KINDLE_PRIVATE_TERMS': str(terms)}):
                with self.assertRaisesRegex(ValueError, '^Cannot read KINDLE_PRIVATE_TERMS file$'):
                    scan(tmp)
                terms.write_text('zebracorp[')
                with self.assertRaisesRegex(ValueError, '^Invalid private regex at line 1$'):
                    scan(tmp)
