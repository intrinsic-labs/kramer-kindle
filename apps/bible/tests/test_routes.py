"""The page's routes, called as the helper's server calls them."""
import json
import os
import tempfile
import unittest

from relay.httpd import App, Blob
from relay.upstream import UpstreamError

from bible import routes
from bible.kept import Kept
from bible.marks import Marks
from bible.place import Place
from bible.tests.test_data import chapter_file
from bible.text import Text


class Routes(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        root = self.dir.name
        self.text_dir = os.path.join(root, "text")
        static = os.path.join(root, "static")
        os.makedirs(static)
        self.app = App(static)
        marks, place = Marks(os.path.join(root, "marks.json")), Place(os.path.join(root, "place.json"))
        text = Text(self.text_dir)
        kept = Kept(static, text, place.read)
        routes.mount(self.app, text, marks, place, kept)

    def tearDown(self):
        self.dir.cleanup()

    def get(self, path, **query):
        return self.app.gets[path](query)

    def post(self, path, **body):
        return self.app.posts[path]({}, body)

    def install(self):
        chapter_file(self.text_dir, "JHN", 3, '<p class="p"><span class="v16"><b class="vn">16</b>Made up words.</span></p>')
        with open(os.path.join(self.text_dir, "index.json"), "w") as f:
            f.write("{}")

    def test_no_text_yet(self):
        self.assertFalse(self.get("/api/state")["text"])
        with self.assertRaises(UpstreamError) as err:
            self.get("/api/chapter", b="JHN", c="3")
        self.assertEqual(err.exception.status, 404)
        self.assertIn("bin/bible-put", str(err.exception))

    def test_chapter(self):
        self.install()
        got = self.get("/api/chapter", b="JHN", c="3")
        self.assertIsInstance(got, Blob)
        self.assertEqual(json.loads(got.body)["c"], 3)
        for b, c in (("JHN", "4"), ("JHN", "x"), ("../etc", "1")):
            with self.assertRaises(UpstreamError):
                self.get("/api/chapter", b=b, c=c)

    def test_place_marks_prefs(self):
        self.install()
        self.assertEqual(self.post("/api/place", at="JHN.3.16", jump=True)["recent"], ["JHN.3.16", "GEN.1.1"])
        with self.assertRaises(UpstreamError):
            self.post("/api/place", at="JHN.30.1")
        self.post("/api/mark", r="JHN.3.16", h=True, n="mine")
        listed = self.get("/api/marks")["marks"]
        self.assertEqual(listed[0]["ref"], "John 3:16")
        self.assertEqual(listed[0]["words"], "Made up words.")
        with self.assertRaises(UpstreamError):
            self.post("/api/mark", r="JHN.3.16", n="x" * 5000)
        self.assertEqual(self.post("/api/prefs", size="l")["prefs"]["size"], "l")
        state = self.get("/api/state")
        self.assertEqual((state["at"], state["prefs"]["size"], state["text"]), ("JHN.3.16", "l", True))
        self.assertTrue(state["marks"]["JHN.3.16"]["h"])

    def test_hold_poll_with_no_panel_answers_empty(self):
        self.assertEqual(self.get("/api/hold"), {})

    def test_bookmarks(self):
        self.assertEqual(self.get("/api/state")["bookmarks"], [None, None])
        self.assertEqual(self.post("/api/bookmark", n=2, at="JHN.12.25")["bookmarks"], [None, "JHN.12.25"])
        self.assertEqual(self.get("/api/state")["bookmarks"], [None, "JHN.12.25"])
        for body in ({"n": 3, "at": "GEN.1.1"}, {"n": 1, "at": "JHN.99.1"}, {"at": "GEN.1.1"}):
            with self.assertRaises(UpstreamError) as err:
                self.post("/api/bookmark", **body)
            self.assertEqual(err.exception.status, 400)
        self.assertEqual(self.post("/api/bookmark", n=2, at="")["bookmarks"], [None, None])


if __name__ == "__main__":
    unittest.main()
