import json
import os
import subprocess
import tempfile
import unittest

from reader.ids import article_id
from reader.mac import config, kindle
from reader.mirror import mirror
from reader.state import State
from reader.store import Saved

A, B, C, D, E = ("%012x" % n for n in range(1, 6))


def article(item, origin):
    return {"id": item, "url": "https://x.test/" + item, "title": item, "site": "x", "saved": "2026-01-01T00:00:00Z",
            "from": origin, "blocks": [{"k": "p", "t": "hi"}]}


class Mirror(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.saved, self.state = Saved(os.path.join(self.dir, "saved")), State(os.path.join(self.dir, "state.json"))
        for item, origin in ((A, "safari"), (B, "brave"), (C, "manual"), (D, "news")):
            self.saved.add(article(item, origin))
            self.state.at_page(item, 3)
        with open(os.path.join(self.dir, "saved", E + ".json"), "w") as f:      # dropped in by hand: no "from"
            json.dump({"url": "u", "title": "Hand", "blocks": []}, f)

    def ids(self):
        return sorted(i["id"] for i in self.saved.list())

    def test_bookmark_removed_article_deleted_with_its_marks(self):
        self.assertEqual(mirror(self.saved, self.state, {"safari": [], "brave": [B]}), 1)
        self.assertEqual(self.ids(), [B, C, D, E])
        self.assertEqual(self.state.of(A), {})

    def test_unreadable_source_keeps_its_articles(self):
        self.assertEqual(mirror(self.saved, self.state, {"safari": None, "brave": []}), 1)
        self.assertEqual(self.ids(), [A, C, D, E])

    def test_manual_and_news_never_deleted(self):
        mirror(self.saved, self.state, {"safari": [], "brave": []})
        self.assertEqual(self.ids(), [C, D, E])

    def test_a_page_the_other_browser_still_lists_stays_with_its_mark_and_place(self):
        self.assertEqual(mirror(self.saved, self.state, {"safari": [], "brave": [A, B]}), 0)
        self.assertEqual(self.ids(), [A, B, C, D, E])
        self.assertEqual(self.state.of(A), {"read": True, "page": 3})
        self.assertEqual(mirror(self.saved, self.state, {"safari": [], "brave": []}), 2)

    def test_missing_or_malformed_folder_deletes_nothing(self):
        for bad in (None, [], "x", {"safari": "no", "brave": []}, {"safari": [], "brave": ["../x"]}, {"safari": 1}):
            self.assertEqual(mirror(self.saved, self.state, bad), 0)
        self.assertEqual(len(self.ids()), 5)


class MacMirror(unittest.TestCase):
    """The same rules, run by bin/kindle-save through the shell on the Kindle (here: sh -c on a temp dir)."""

    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.saved = Saved(self.dir)
        for item, origin in ((A, "safari"), (B, "brave"), (C, "manual"), (D, "news")):
            self.saved.add(article(item, origin))
        config.SSH, config.SAVED = "sh -c", self.dir

    def ids(self):
        return sorted(i["id"] for i in self.saved.list())

    def test_rules(self):
        self.assertEqual(kindle.mirror({"safari": [], "brave": None}), 1)
        self.assertEqual(self.ids(), [B, C, D])
        self.assertEqual(kindle.mirror({"safari": [], "brave": []}), 1)
        self.assertEqual(self.ids(), [C, D])
        self.assertEqual(kindle.mirror({"safari": None, "brave": None}), 0)

    def test_a_page_the_other_browser_lists_stays(self):
        self.assertEqual(kindle.mirror({"safari": [], "brave": [A, B]}), 0)
        self.assertEqual(len(self.ids()), 4)
        self.assertEqual(kindle.mirror({"safari": [], "brave": [B]}), 1)
        self.assertEqual(self.ids(), [B, C, D])

    def test_listed_ids_stay(self):
        self.assertEqual(kindle.mirror({"safari": [A], "brave": [B]}), 0)
        self.assertEqual(len(self.ids()), 4)


if __name__ == "__main__":
    unittest.main()
