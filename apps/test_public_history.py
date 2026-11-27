"""Exercise removed files, parent branches, messages and redacted history reports."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from public_history import scan_history


class HistoryBoundary(unittest.TestCase):
    def git(self, *args):
        return subprocess.check_output(['git', '-C', str(self.repo), *args],
                                       stderr=subprocess.DEVNULL).decode().strip()

    def commit(self, message):
        self.git('add', '.')
        self.git('commit', '-qm', message)
        return self.git('rev-parse', 'HEAD')

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.repo = Path(self.tmp.name) / 'repo'
        self.repo.mkdir()
        self.git('init', '-q')
        self.git('config', 'user.name', 'Test')
        self.git('config', 'user.email', 'test@example.org')
        # Isolate tests from machine-specific terms and Git signing hooks.
        self.env = patch.dict(os.environ, {'KINDLE_PRIVATE_TERMS': '',
                                          'GIT_CONFIG_COUNT': '2',
                                          'GIT_CONFIG_KEY_0': 'commit.gpgsign',
                                          'GIT_CONFIG_VALUE_0': 'false',
                                          'GIT_CONFIG_KEY_1': 'core.hooksPath',
                                          'GIT_CONFIG_VALUE_1': '/dev/null'})
        self.env.start()
        self.addCleanup(self.env.stop)

    def test_deleted_blob_and_message_on_merged_parent(self):
        (self.repo / 'clean').write_text('ordinary')
        self.commit('root')
        main = self.git('branch', '--show-current')
        self.git('checkout', '-qb', 'side')
        bad = 'sk-' + 'Z' * 40
        (self.repo / 'removed').write_text(bad)
        first = self.commit('ordinary subject\n\n' + bad)
        (self.repo / 'removed').unlink()
        self.commit('remove fixture')
        self.git('checkout', main)
        (self.repo / 'another').write_text('ordinary')
        self.commit('main change')
        self.git('merge', '--no-ff', '-qm', 'merge', 'side')
        hits = scan_history(self.repo)
        self.assertIn((first + ':removed', 1, 'provider-key'), hits)
        self.assertIn((first + ':COMMIT_MESSAGE', 3, 'provider-key'), hits)
        result = subprocess.run([sys.executable, '-B', str(ROOT / 'tools/scan-public'),
                                 '--history', str(self.repo)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 1)
        self.assertNotIn(bad, result.stdout + result.stderr)

    def test_private_terms_in_paths_utf16_and_url_encoded_message(self):
        terms = Path(self.tmp.name) / 'terms'
        terms.write_text('zebracorp')
        (self.repo / 'zebracorp').write_text('ordinary')
        (self.repo / 'private').mkdir()
        (self.repo / 'private/fixture').write_text('zebracorp')
        (self.repo / 'font').write_bytes('ZEBRACORP'.encode('utf-16-be'))
        commit = self.commit('%7Aebracorp')
        with patch.dict(os.environ, {'KINDLE_PRIVATE_TERMS': str(terms)}):
            hits = scan_history(self.repo)
        for name in ('zebracorp', 'font', 'private/fixture', 'COMMIT_MESSAGE'):
            self.assertTrue(any(h[0] == commit + ':' + name and h[2] == 'private-name' for h in hits))
        self.assertEqual(scan_history(self.repo), [])

    def test_shallow_clone_is_refused(self):
        (self.repo / 'clean').write_text('ordinary')
        self.commit('root')
        clone = Path(self.tmp.name) / 'shallow'
        subprocess.check_call(['git', 'clone', '-q', '--depth=1', self.repo.as_uri(), str(clone)])
        with self.assertRaisesRegex(ValueError, 'full clone'):
            scan_history(clone)
