import os
import tempfile
import unittest

from reader.ids import article_id
from reader.mac.outbox import Outbox
from reader.mac.seen import Seen
from reader.mac.sweep import sweep

URL = "https://both.test/a"
ID = article_id(URL)


def read(url):
    return {"url": url, "title": "T", "site": "s", "blocks": [{"k": "p", "t": "x"}]}


class InBothFolders(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.box, self.seen = Outbox(os.path.join(self.dir, "out")), Seen(os.path.join(self.dir, "seen.json"))

    def test_leaving_one_browser_neither_forgets_nor_resends_it(self):
        sweep(self.box, self.seen, {"safari": [URL], "brave": [URL]}, read)
        self.box.drop(ID)                                                # sent
        sweep(self.box, self.seen, {"safari": [], "brave": [URL]}, read)
        self.assertTrue(self.seen.has(ID))
        self.assertEqual(self.box.pending(), [])

    def test_leaving_both_forgets_it(self):
        sweep(self.box, self.seen, {"safari": [URL], "brave": [URL]}, read)
        self.box.drop(ID)
        sweep(self.box, self.seen, {"safari": [], "brave": []}, read)
        self.assertFalse(self.seen.has(ID))

    def test_waiting_in_the_outbox_stays_while_the_other_browser_lists_it(self):
        sweep(self.box, self.seen, {"safari": [URL], "brave": [URL]}, read)
        sweep(self.box, self.seen, {"safari": [], "brave": [URL]}, read)
        self.assertEqual(self.box.pending(), [ID])
        sweep(self.box, self.seen, {"safari": [], "brave": []}, read)
        self.assertEqual(self.box.pending(), [])


if __name__ == "__main__":
    unittest.main()
