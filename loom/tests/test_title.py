import os
import tempfile
import unittest

from loomlib import config, store
from loomlib.engines.fake import FakeEngine
from loomlib.session import Session
from loomlib.web.service import Service


class TitleTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.home, store.HOME = store.HOME, os.path.join(self.dir.name, "looms")
        self.settings = config._merge(config.DEFAULTS, {"engine": "fake"})
        self.settings["openrouter"]["key_file"] = os.path.join(self.dir.name, "no-key")

    def tearDown(self):
        store.HOME = self.home
        self.dir.cleanup()

    def service(self, name):
        return Service(Session(name, FakeEngine(), self.settings))

    def test_clean_title(self):
        self.assertEqual(store.clean_title("  The  rigs\n i hear "), "The rigs i hear")
        self.assertEqual(store.clean_title("a/b\\c:d*e?f\"g<h>i|j"), "abcdefghij")
        self.assertEqual(store.clean_title("../../etc/passwd"), "etcpasswd")
        self.assertEqual(store.clean_title(".hidden"), "hidden")
        self.assertEqual(store.clean_title("..."), "")
        self.assertEqual(store.clean_title("\t\x00"), "")
        self.assertEqual(len(store.clean_title("x" * 200)), store.TITLE_MAX)

    def test_rename_moves_the_file_keeps_the_words_and_the_place(self):
        svc = self.service("old")
        svc.do("write", {"text": "Once "})
        svc.do("write", {"text": "upon"})
        svc.do("parent", {})
        reply = svc.do("title", {"text": "A new name"})
        self.assertFalse(reply["refused"])
        self.assertEqual(reply["title"], "A new name")
        self.assertEqual(store.names(), ["A new name"])
        self.assertFalse(os.path.exists(os.path.join(store.HOME, "old.json")))
        again = self.service("A new name")          # a fresh helper, from disk
        self.assertEqual(again.reader()["title"], "A new name")
        self.assertEqual(again.reader()["text"], "Once ")
        again.do("edit", {"text": "Changed"})        # later saves go to the new file
        self.assertEqual(store.names(), ["A new name"])

    def test_the_place_moved_but_not_yet_saved_is_kept_in_the_renamed_file(self):
        svc = self.service("old")
        svc.do("write", {"text": "Once "})
        svc.do("write", {"text": "upon"})
        svc.do("parent", {})                         # a move: written only after a few seconds
        svc.do("title", {"text": "moved"})
        svc.session.flush()
        self.assertEqual(self.service("moved").reader()["text"], "Once ")
        self.assertEqual(store.names(), ["moved"])

    def test_a_taken_name_is_refused_and_the_other_loom_untouched(self):
        other = self.service("other")
        other.do("write", {"text": "Other words"})
        mine = self.service("mine")
        mine.do("write", {"text": "My words"})
        for name in ("other", "OTHER"):
            reply = mine.do("title", {"text": name})
            self.assertTrue(reply["refused"])
            self.assertIn("already called", reply["status"])
        self.assertEqual(reply["title"], "mine")
        self.assertEqual(sorted(store.names()), ["mine", "other"])
        self.assertEqual(self.service("other").reader()["text"], "Other words")
        self.assertEqual(self.service("mine").reader()["text"], "My words")

    def test_a_loom_not_saved_yet_still_refuses_a_taken_name(self):
        self.service("other").do("write", {"text": "Other words"})
        fresh = self.service("fresh")                # no file yet
        self.assertTrue(fresh.do("title", {"text": "other"})["refused"])
        self.assertFalse(fresh.do("title", {"text": "free"})["refused"])
        fresh.do("write", {"text": "Words"})
        self.assertEqual(sorted(store.names()), ["free", "other"])

    def test_an_empty_or_unusable_title_is_refused(self):
        svc = self.service("keep")
        svc.do("write", {"text": "Words"})
        for text in ("", "   ", "///", None, 5):
            self.assertTrue(svc.do("title", {"text": text})["refused"])
        self.assertEqual(store.names(), ["keep"])

    def test_the_same_title_is_a_no_op_and_a_name_cannot_leave_the_folder(self):
        svc = self.service("same")
        svc.do("write", {"text": "Words"})
        self.assertFalse(svc.do("title", {"text": " same "})["refused"])
        svc.do("title", {"text": "../escape"})
        self.assertEqual(store.names(), ["escape"])
        self.assertEqual(os.listdir(self.dir.name), ["looms"])

    def test_no_rename_while_branches_are_being_written(self):
        svc = self.service("busy")
        svc.do("write", {"text": "Words"})
        svc.busy = {"done": 0, "total": 1, "text": "", "at": ""}
        reply = svc.do("title", {"text": "other"})
        self.assertTrue(reply["refused"])
        self.assertEqual(store.names(), ["busy"])


if __name__ == "__main__":
    unittest.main()
