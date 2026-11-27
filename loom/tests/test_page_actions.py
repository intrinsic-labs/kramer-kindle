import os
import tempfile
import threading
import time
import unittest

from loomlib import config, store
from loomlib.engines import Engine
from loomlib.engines.fake import FakeEngine
from loomlib.session import Session
from loomlib.web.service import Service


class Holds(FakeEngine):
    """A model that takes its time to put down, and says when it was put down or dropped."""
    def __init__(self):
        self.closed, self.dropped, self.release = False, False, threading.Event()

    def close(self):
        self.release.wait(5)
        self.closed = True

    def drop(self):
        self.dropped = True


class Other(Engine):
    name = "other"


class PageActionTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.home, store.HOME = store.HOME, os.path.join(self.dir.name, "looms")
        self.settings = config._merge(config.DEFAULTS, {"engine": "fake"})
        self.settings["openrouter"]["key_file"] = os.path.join(self.dir.name, "no-key")
        self.engine = Holds()
        self.service = Service(Session(os.path.join(self.dir.name, "s.json"), self.engine, self.settings))
        self.service.do("edit", {"text": "Once "})

    def tearDown(self):
        self.engine.release.set()
        store.HOME = self.home
        self.dir.cleanup()

    def test_retire_refuses_busy_generation_then_fences_new_actions(self):
        self.service.busy = {"done": 0, "total": 1}
        self.assertFalse(self.service.retire())
        self.assertFalse(self.service.retiring)
        self.service.busy = None
        self.assertTrue(self.service.retire())
        before = self.service.session.tree.current.text
        reply = self.service.do("edit", {"text": "must not land"})
        self.assertTrue(reply["refused"])
        self.assertEqual(self.service.session.tree.current.text, before)

    def test_writing_refused_while_branches_come_says_so_and_changes_nothing(self):
        self.service.busy = {"done": 0, "total": 1, "text": "", "at": ""}
        for action in ("write", "edit", "new", "system"):
            state = self.service.do(action, {"text": "my paragraph", "on": True})
            self.assertTrue(state["refused"], action)
            self.assertIn("Stop first", state["status"])
        self.assertEqual(self.service.session.tree.count(), 1)
        self.service.busy = None
        state = self.service.do("write", {"text": "my paragraph"})
        self.assertFalse(state["refused"])
        self.assertEqual(state["text"], "my paragraph")

    def test_delete_asks_about_one_part_and_deletes_only_that_one(self):
        root = self.service.session.tree.root
        self.service.do("write", {"text": "a "})
        self.service.do("write", {"text": "b "})
        self.service.do("parent", {})
        asked = self.service.below()
        self.assertEqual((asked["below"], asked["is_root"]), (1, False))
        self.service.do("parent", {})            # the screen moved on since the question
        self.service.do("delete", {"id": asked["id"]})
        self.assertEqual(root.children[0].children[0].text, "b ")         # refused: not the part asked about
        self.service.do("child", {})
        self.service.do("delete", {"id": asked["id"]})
        self.assertEqual(root.children, [])
        self.assertTrue(self.service.below()["is_root"])

    def test_resume_clears_retirement_and_admits_writes(self):
        self.assertTrue(self.service.retire())
        self.assertTrue(self.service.do("write", {"text": "refused"})["refused"])
        self.service.resume()
        result = self.service.do("write", {"text": "kept"})
        self.assertFalse(result["refused"])
        self.assertEqual(result["text"], "kept")

    def test_closing_the_loom_puts_the_model_down_behind_the_reply(self):
        began = time.time()
        self.service.do("rest", {})
        self.assertLess(time.time() - began, 1)
        self.engine.release.set()
        for _ in range(100):
            if self.engine.closed:
                break
            time.sleep(0.01)
        self.assertTrue(self.engine.closed)

    def test_rest_preserves_busy_generation_and_fences_generate_during_unload(self):
        self.service.busy = {"done": 0, "total": 1}
        self.service.do("rest", {})
        self.assertIsNotNone(self.service.busy)
        self.assertFalse(self.service.resting)
        self.assertFalse(self.engine.closed)
        self.service.busy = None
        self.service.do("rest", {})
        self.assertTrue(self.service.resting)
        self.assertTrue(self.service.do("generate", {})["refused"])

    def test_another_kind_of_model_is_chosen_without_waiting_for_the_old_one(self):
        reads = []
        began = time.time()
        with self.service.session.lock:
            self.service.session.use(Other())
        reads.append(self.service.reader())
        self.assertLess(time.time() - began, 1)        # the old model still being put down
        self.assertFalse(self.engine.closed)
        self.assertEqual(reads[0]["engine"], "other")

    def test_leaving_drops_the_model_at_once_and_keeps_the_place(self):
        self.service.do("write", {"text": "a "})
        self.service.do("parent", {})
        self.service.leave()
        self.assertTrue(self.engine.dropped)
        self.assertFalse(self.engine.closed)
        self.assertEqual(store.load(self.service.session.path).current.id, self.service.session.tree.root.id)


if __name__ == "__main__":
    unittest.main()
