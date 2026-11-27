import os
import tempfile
import unittest

from loomlib import config, params, store
from loomlib.engines.fake import FakeEngine
from loomlib.session import Session
from loomlib.web.service import Service


class UnreadableTest(unittest.TestCase):
    """A tree or settings file that cannot be read never stops the loom: it is set aside and said."""

    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.path, config.PATH = config.PATH, os.path.join(self.dir.name, "config.json")
        self.problem = config.problem

    def tearDown(self):
        config.PATH, config.problem = self.path, self.problem
        self.dir.cleanup()

    def write(self, name, text):
        path = os.path.join(self.dir.name, name)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        return path

    def test_a_broken_tree_is_set_aside_and_a_fresh_one_started(self):
        for broken in ('{"root": {"text": "cut off', '[1, 2]', '{"selected_node_id": "x"}'):
            path = self.write("story.json", broken)
            session = Session(path, FakeEngine(), dict(params.DEFAULTS))
            self.assertEqual(session.tree.count(), 1)
            self.assertIn("could not be read", session.note)
            self.assertFalse(os.path.exists(path))
            aside = [f for f in os.listdir(self.dir.name) if f.endswith(".bad")]
            self.assertTrue(aside)
            kept = []
            for name in aside:
                with open(os.path.join(self.dir.name, name), encoding="utf-8") as f:
                    kept.append(f.read())
            self.assertIn(broken, kept)               # kept whole, to be mended by hand
            session.write("Again ")
            self.assertEqual(store.load(path).count(), 2)
            os.remove(path)

    def test_the_page_is_told(self):
        path = self.write("story.json", "not json")
        settings = config._merge(config.DEFAULTS, {"engine": "fake"})
        service = Service(Session(path, FakeEngine(), settings))
        self.assertIn("story.json.bad", service.reader()["status"])

    def test_broken_settings_give_the_defaults_and_are_set_aside(self):
        self.write("config.json", '{"branches": 5,')
        settings = config.load()
        self.assertEqual(settings["branches"], config.DEFAULTS["branches"])
        self.assertIn("config.json.bad", config.problem)
        self.assertTrue(os.path.exists(config.PATH + ".bad"))
        self.write("config.json", "[]")
        self.assertEqual(config.load()["engine"], config.DEFAULTS["engine"])
        self.assertEqual(len([f for f in os.listdir(self.dir.name) if f.endswith(".bad")]), 2)


if __name__ == "__main__":
    unittest.main()
