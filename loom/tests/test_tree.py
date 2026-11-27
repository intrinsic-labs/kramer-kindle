import os
import tempfile
import unittest

from loomlib import store
from loomlib.engines.fake import FakeEngine
from loomlib.session import Session
from loomlib.tree import AI, Tree
from loomlib.tui.wrap import wrap


class TreeTest(unittest.TestCase):
    def setUp(self):
        self.tree = Tree()
        self.tree.root.text = "Once "
        self.a = self.tree.add_child("upon ")
        self.b = self.tree.add_child("there ")
        self.a1 = self.tree.add_child("a time", parent=self.a)

    def test_text_and_path(self):
        self.tree.go(self.a); self.tree.go(self.a1)
        self.assertEqual(self.tree.text_through(), "Once upon a time")
        self.assertEqual(self.tree.text_before(), "Once upon ")
        self.assertEqual(self.a1.depth, 2)

    def test_child_returns_to_last_visited(self):
        self.tree.go(self.b); self.tree.to_parent()
        self.assertTrue(self.tree.to_child())
        self.assertIs(self.tree.current, self.b)

    def test_siblings_wrap_around(self):
        self.tree.go(self.b)
        self.tree.to_sibling(1)
        self.assertIs(self.tree.current, self.a)
        self.assertFalse(Tree().to_sibling(1))

    def test_delete_moves_to_neighbour_and_keeps_root(self):
        self.tree.go(self.a); self.tree.go(self.a1)
        self.assertTrue(self.tree.delete(self.a))
        self.assertIs(self.tree.current, self.b)
        self.tree.go(self.tree.root)
        self.assertFalse(self.tree.delete())

    def test_save_and_load_round_trip(self):
        self.a1.starred = True
        self.tree.go(self.a); self.tree.go(self.a1)
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "t.json")
            store.save(self.tree, path)
            again = store.load(path)
        self.assertEqual(again.text_through(), "Once upon a time")
        self.assertTrue(again.current.starred)
        self.assertEqual(again.count(), 4)


class SessionTest(unittest.TestCase):
    def test_generate_adds_branches_and_moves_to_first(self):
        with tempfile.TemporaryDirectory() as d:
            settings = {"branches": 3, "tokens": 5, "temperature": 1.0, "context_chars": 100}
            s = Session(os.path.join(d, "g.json"), FakeEngine(), settings)
            s.edit("The door ")
            seen = []
            made = s.generate(lambda done, total, text: seen.append((done, total)) if not text else None)
            self.assertEqual(len(made), 3)
            self.assertEqual(seen, [(0, 3), (1, 3), (2, 3), (3, 3)])
            self.assertIs(s.tree.current, made[0])
            self.assertEqual(made[0].source, AI)
            self.assertEqual(store.load(s.path).count(), 4)

    def test_knobs_step_and_stop_at_their_limits(self):
        with tempfile.TemporaryDirectory() as d:
            os.environ["LOOM_CONFIG"] = os.path.join(d, "c.json")
            import importlib
            from loomlib import config
            importlib.reload(config)
            import loomlib.session as session_module
            session_module.config = config
            s = Session(os.path.join(d, "k.json"), FakeEngine(), {"branches": 3, "tokens": 8})
            self.assertEqual(s.adjust("tokens", True), 12)
            self.assertEqual(s.adjust("tokens", False), 8)
            self.assertEqual(s.adjust("tokens", False), 4)
            self.assertEqual(s.adjust("tokens", False), 4)
            self.assertEqual(config.load()["tokens"], 4)

    def test_prompt_is_the_tail(self):
        with tempfile.TemporaryDirectory() as d:
            s = Session(os.path.join(d, "p.json"), FakeEngine(), {"context_chars": 4})
            s.edit("abcdefgh")
            self.assertEqual(s.prompt(), "efgh")
            s.edit("abcdefghi")   # the window start moves in steps of half the limit
            self.assertEqual(s.prompt(), "ghi")
            s.edit("abcdefghij")
            self.assertEqual(s.prompt(), "ghij")


class WrapTest(unittest.TestCase):
    def test_offsets_point_back_into_the_text(self):
        text = "one two three four\nfive verylongwordthatmustbesplit six"
        for offset, line in wrap(text, 8):
            self.assertEqual(text[offset:offset + len(line)], line)
            self.assertLessEqual(len(line), 8)


if __name__ == "__main__":
    unittest.main()
