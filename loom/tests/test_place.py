import os
import tempfile
import unittest

from loomlib import config, session as session_module, store
from loomlib.engines.fake import FakeEngine
from loomlib.session import Session
from loomlib.web.service import Service


class PlaceTest(unittest.TestCase):
    """Moving about is written a moment later; words at once. A loom killed in between loses only the place."""

    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.kept, session_module.PLACE_KEPT_AFTER = session_module.PLACE_KEPT_AFTER, 60
        self.home, store.HOME = store.HOME, os.path.join(self.dir.name, "looms")
        settings = config._merge(config.DEFAULTS, {"engine": "fake", "branches": 2, "tokens": 3})
        settings["openrouter"]["key_file"] = os.path.join(self.dir.name, "no-key")
        self.session = Session(os.path.join(self.dir.name, "p.json"), FakeEngine(), settings)
        self.session.edit("Once ")
        self.a = self.session.write("upon ")
        self.session.move("parent")
        self.b = self.session.write("there ")
        self.session.flush()

    def tearDown(self):
        self.session.flush()
        session_module.PLACE_KEPT_AFTER, store.HOME = self.kept, self.home
        self.dir.cleanup()

    def on_disk(self):
        return store.load(self.session.path)

    def test_a_move_is_not_written_until_flushed(self):
        self.session.move("prev")
        self.assertIs(self.session.tree.current, self.a)
        self.assertEqual(self.on_disk().current.id, self.b.id)       # killed now: one place back, every word
        self.session.flush()
        self.assertEqual(self.on_disk().current.id, self.a.id)

    def test_words_are_written_at_once_with_the_place(self):
        self.session.move("prev")
        self.session.star()
        disk = self.on_disk()
        self.assertEqual((disk.current.id, disk.current.starred), (self.a.id, True))

    def test_generate_and_opening_another_tree_write_the_place_first(self):
        self.session.move("prev")
        self.session.generate()
        self.assertEqual(self.on_disk().current.parent.id, self.a.id)
        service = Service(self.session)
        service.session.move("parent")
        old = service.session.path
        service.do("new", {"text": "Another one"})
        self.assertEqual(store.load(old).current.id, self.a.id)      # back up from the new branch

    def test_the_place_is_written_shortly_after_by_itself(self):
        session_module.PLACE_KEPT_AFTER = 0.05
        self.session.move("prev")
        self.session._timer.join(2)
        self.assertEqual(self.on_disk().current.id, self.a.id)


if __name__ == "__main__":
    unittest.main()
