import json
import os
import tempfile
import unittest

from reader.state import State
from reader.store import Saved

ART = {"id": "0123456789ab", "url": "https://x.test/a", "title": "T", "site": "x.test", "saved": "2026-01-02T03:04:05Z", "blocks": [{"k": "p", "t": "hi"}]}


class SavedStore(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.saved = Saved(self.dir)

    def test_add_never_rewrites(self):
        self.assertTrue(self.saved.add(ART))
        path = os.path.join(self.dir, "0123456789ab.json")
        before = os.stat(path).st_mtime_ns
        self.assertFalse(self.saved.add(dict(ART, title="changed")))
        self.assertEqual(self.saved.get("0123456789ab")["title"], "T")
        self.assertEqual(os.stat(path).st_mtime_ns, before)

    def test_dropped_in_file_appears_newest_first(self):
        self.saved.add(ART)
        with open(os.path.join(self.dir, "aaaaaaaaaaaa.json"), "w") as f:
            json.dump({"url": "u", "title": "Dropped", "saved": "2027-01-01T00:00:00Z", "blocks": []}, f)
        for bad in ("junk.json", "zzzzzzzzzzzz.json", "aaaaaaaaaaaa.json.part"):
            open(os.path.join(self.dir, bad), "w").write("{")
        self.assertEqual([i["title"] for i in self.saved.list()], ["Dropped", "T"])

    def test_state_is_separate(self):
        state = State(os.path.join(self.dir, "state", "s.json"))
        self.assertEqual(state.opened("0123456789ab"), 0)
        state.at_page("0123456789ab", 4)
        self.assertEqual(state.opened("0123456789ab"), 4)
        state.at_page("0123456789ab", 2, 17)
        self.assertEqual(state.of("0123456789ab")["block"], 17)
        state.at_page("0123456789ab", 3)
        self.assertNotIn("block", state.of("0123456789ab"))
        state.at_page("0123456789ab", 5, 20, "960x1100 cardo m")
        self.assertEqual((state.of("0123456789ab")["page"], state.of("0123456789ab")["sig"]), (5, "960x1100 cardo m"))
        state.at_page("0123456789ab", 6, 22)
        self.assertNotIn("sig", state.of("0123456789ab"))      # a turn without one forgets the old
        state.forget("0123456789ab")
        self.assertEqual(state.of("0123456789ab"), {})


if __name__ == "__main__":
    unittest.main()
