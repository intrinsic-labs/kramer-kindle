"""The cut is a reviewed file allowlist, not a recursive copy of a checkout."""
from pathlib import Path
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]


class PublicCut(unittest.TestCase):
    def test_allowlist_has_required_docs_and_omits_private_and_downloaded_artifacts(self):
        names = (ROOT / 'tools/public-files.txt').read_text().splitlines()
        self.assertEqual(names, sorted(set(names)))
        for name in ('LICENSE', 'README.md', 'THIRD_PARTY.md', 'docs/install.md', 'docs/games.md', 'docs/bible.md'):
            self.assertIn(name, names)
        for name in names:
            path = Path(name)
            self.assertFalse(path.is_absolute())
            self.assertNotIn('..', path.parts)
            self.assertNotIn(path.parts[0], ('private', '.git', 'dist', 'bible-out'))
            self.assertNotIn(path.suffix, ('.wad', '.img', '.gguf', '.sealed', '.pyc'))

    def test_every_tracked_core_file_is_decided(self):
        # Every tracked core file must be listed; only the private tree is withheld.
        try:
            tracked = subprocess.run(['git', 'ls-files'], cwd=ROOT, text=True, capture_output=True, check=True).stdout.splitlines()
        except (OSError, subprocess.CalledProcessError):
            self.skipTest('not a git checkout')
        listed = set((ROOT / 'tools/public-files.txt').read_text().splitlines())
        undecided = [n for n in tracked if not n.startswith('private/') and n not in listed]
        self.assertEqual(undecided, [])
