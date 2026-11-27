import json
import os
import tempfile
import unittest
from unittest import mock

from reader.store import Saved

ART = {"url": "https://x.test/a", "title": "T", "site": "x.test", "saved": "2026-01-02T03:04:05Z", "blocks": [{"k": "p", "t": "hi"}]}
A, B = "0123456789ab", "0123456789ac"


class ListIndex(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        first = Saved(self.dir)
        first.add(dict(ART, id=A))
        first.add(dict(ART, id=B, title="Other"))
        first.list()

    def reads(self, saved):
        with mock.patch.object(Saved, "get", wraps=saved.get) as get:
            titles = sorted(i["title"] for i in saved.list())
        return titles, get.call_count

    def test_a_restart_reads_no_article(self):
        self.assertEqual(self.reads(Saved(self.dir)), (["Other", "T"], 0))

    def test_a_changed_file_is_read_again_and_the_index_is_not_an_article(self):
        with open(os.path.join(self.dir, A + ".json"), "w") as f:
            json.dump(dict(ART, id=A, title="Edited by hand"), f)
        titles, reads = self.reads(Saved(self.dir))
        self.assertEqual((titles, reads), (["Edited by hand", "Other"], 1))
        self.assertTrue(os.path.exists(os.path.join(self.dir, ".heads.json")))

    def test_a_removed_article_leaves_the_index(self):
        saved = Saved(self.dir)
        saved.remove(A)
        saved.list()
        with open(os.path.join(self.dir, ".heads.json")) as f:
            self.assertEqual(list(json.load(f)), [B])

    def test_a_damaged_index_is_ignored(self):
        with open(os.path.join(self.dir, ".heads.json"), "w") as f:
            f.write("{nope")
        self.assertEqual(self.reads(Saved(self.dir)), (["Other", "T"], 2))


if __name__ == "__main__":
    unittest.main()
