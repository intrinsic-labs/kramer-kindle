"""The shared hold code is copied, not linked: each copy must be its source, byte for byte.

bin/deploy refreshes them; a copy edited by hand, or a source edited without
running deploy, fails here before it reaches the Kindle."""
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
COPIES = {
    'apps/kit/hold.js': ['apps/bible/static/hold.js', 'loom/loomlib/web/static/hold.js'],
    'apps/relay/panel.py': ['loom/loomlib/panel.py'],
}


class CopiesTest(unittest.TestCase):
    def test_each_copy_is_its_source(self):
        for source, copies in COPIES.items():
            for copy in copies:
                with self.subTest(copy=copy):
                    self.assertEqual((ROOT / copy).read_bytes(), (ROOT / source).read_bytes(),
                                     '%s differs from %s: run the copy line in bin/deploy' % (copy, source))


if __name__ == '__main__':
    unittest.main()
