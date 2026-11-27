"""His own data: marks, the place and settings, and the kept copies the page opens from."""
import json
import os
import tempfile
import unittest

from bible import jsonfile, refs
from bible.kept import Kept
from bible.marks import MarkError, Marks
from bible.place import Place
from bible.text import Text


def chapter_file(root, code, c, html):
    os.makedirs(os.path.join(root, code), exist_ok=True)
    with open(os.path.join(root, code, "%d.json" % c), "w", encoding="utf-8") as f:
        json.dump({"b": code, "c": c, "n": 1, "html": html, "f": [], "x": []}, f)


class Refs(unittest.TestCase):
    def test_parse_and_step(self):
        self.assertEqual(refs.parse("JHN.3.16"), ("JHN", 3, 16))
        for bad in ("JHN.22.1", "XYZ.1.1", "JHN.3", "JHN.0.1", "", None, "JHN.3.x"):
            self.assertIsNone(refs.parse(bad), bad)
        self.assertEqual(refs.step("MAL", 4, 1), ("MAT", 1))
        self.assertEqual(refs.step("MAT", 1, -1), ("MAL", 4))
        self.assertIsNone(refs.step("GEN", 1, -1))
        self.assertIsNone(refs.step("REV", 22, 1))


class MarksTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.dir.name, "marks.json")
        self.marks = Marks(self.path)

    def tearDown(self):
        self.dir.cleanup()

    def test_highlight_note_and_clear(self):
        self.marks.set("JHN.3.16", highlight=True)
        self.marks.set("JHN.3.16", note="  mine  ")
        self.marks.set("GEN.1.1", highlight=True)
        got = self.marks.all()
        self.assertEqual((got["JHN.3.16"]["h"], got["JHN.3.16"]["n"]), (True, "mine"))
        self.assertEqual([m["r"] for m in self.marks.listed()], ["GEN.1.1", "JHN.3.16"])
        self.marks.set("JHN.3.16", highlight=False)
        self.assertNotIn("h", self.marks.all()["JHN.3.16"])
        self.marks.set("JHN.3.16", note="")
        self.assertNotIn("JHN.3.16", self.marks.all())
        with open(self.path, encoding="utf-8") as f:
            self.assertEqual(list(json.load(f)["marks"]), ["GEN.1.1"])
        self.assertFalse(os.path.exists(self.path + ".part"))

    def test_refuses(self):
        with self.assertRaises(MarkError):
            self.marks.set("NOPE.1.1", highlight=True)
        with self.assertRaises(MarkError):
            self.marks.set("GEN.1.1", note="x" * 4001)

    def test_damaged_file_reads_as_empty(self):
        with open(self.path, "w") as f:
            f.write("{not json")
        self.assertEqual(self.marks.all(), {})


class PlaceTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.place = Place(os.path.join(self.dir.name, "place.json"))

    def tearDown(self):
        self.dir.cleanup()

    def test_defaults(self):
        kept = self.place.read()
        self.assertEqual(kept["at"], "GEN.1.1")
        self.assertEqual(kept["prefs"], {"size": "m", "face": "cardo", "xr": False, "vn": True})
        self.assertEqual(kept["bookmarks"], [None, None])

    def test_turning_and_jumping(self):
        self.place.go("GEN.1.5")
        self.assertEqual(self.place.read()["recent"], [])
        self.place.go("PSA.23.1", jump=True)
        self.place.go("PSA.23.4")
        self.place.go("JHN.3.16", jump=True)
        kept = self.place.read()
        self.assertEqual(kept["at"], "JHN.3.16")
        self.assertEqual(kept["recent"], ["JHN.3.16", "PSA.23.4", "GEN.1.5"])
        with self.assertRaises(ValueError):
            self.place.go("JHN.99.1")

    def test_prefs(self):
        self.place.prefer({"size": "xl", "face": "comic", "xr": 1})
        self.assertEqual(self.place.read()["prefs"], {"size": "xl", "face": "cardo", "xr": True, "vn": True})

    def test_verse_numbers_are_remembered(self):
        self.place.prefer({"vn": 0})
        self.assertFalse(Place(self.place.path).read()["prefs"]["vn"])
        self.place.prefer({"vn": "yes", "size": "s"})
        self.assertTrue(Place(self.place.path).read()["prefs"]["vn"])

    def test_two_bookmarks(self):
        self.place.bookmark(2, "JHN.12.25")
        self.assertEqual(self.place.read()["bookmarks"], [None, "JHN.12.25"])
        self.place.bookmark(1, "ROM.8.28")
        self.place.go("GEN.1.2")                 # a turn, a jump and a setting leave them be
        self.place.go("PSA.23.1", jump=True)
        self.place.prefer({"size": "l"})
        self.assertEqual(Place(self.place.path).read()["bookmarks"], ["ROM.8.28", "JHN.12.25"])
        self.place.bookmark(1, "")
        self.assertEqual(self.place.read()["bookmarks"], [None, "JHN.12.25"])
        for slot, ref in ((3, "GEN.1.1"), (0, "GEN.1.1"), (1, "JHN.99.1"), (1, "nonsense")):
            with self.assertRaises(ValueError):
                self.place.bookmark(slot, ref)
        self.assertEqual(self.place.read()["bookmarks"], [None, "JHN.12.25"])

    def test_a_damaged_bookmark_list_reads_as_empty_slots(self):
        jsonfile.write(self.place.path, {"bookmarks": ["JHN.12.25", 7, "x"]})
        self.assertEqual(self.place.read()["bookmarks"], ["JHN.12.25", None])


class KeptTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.text = os.path.join(self.dir.name, "text")
        self.static = os.path.join(self.dir.name, "static")
        os.makedirs(self.static)
        for c in (1, 2, 3):
            chapter_file(self.text, "JHN", c, '<p class="p"><span class="v1">w%d </span></p>' % c)
        self.state = {"at": "JHN.2.1"}
        self.kept = Kept(self.static, Text(self.text), lambda: dict(self.state))

    def tearDown(self):
        self.dir.cleanup()

    def read(self, name):
        with open(os.path.join(self.static, name), encoding="utf-8") as f:
            return f.read()

    def test_moved_writes_place_and_chapters(self):
        self.kept.moved("JHN.2.1")
        self.assertEqual(self.read("kept-place.js"), 'var BIBLE_AT = {"at": "JHN.2.1"};\n')
        body = self.read("kept-text.js")
        self.assertTrue(body.startswith("var BIBLE_KEPT = "))
        data = json.loads(body[len("var BIBLE_KEPT = "):-2])
        self.assertEqual(sorted(data["chapters"]), ["JHN.1", "JHN.2", "JHN.3"])
        self.assertEqual(data["state"], {"at": "JHN.2.1"})
        self.assertNotIn(" ", body)            # escaped for the old engine

    def test_text_only_rewritten_on_a_new_chapter(self):
        self.kept.moved("JHN.2.1")
        os.remove(os.path.join(self.static, "kept-text.js"))
        self.kept.moved("JHN.2.9")
        self.assertFalse(os.path.exists(os.path.join(self.static, "kept-text.js")))
        self.state["at"] = "JHN.2.9"
        self.kept.changed()
        self.assertIn('"at": "JHN.2.9"', self.read("kept-text.js"))


if __name__ == "__main__":
    unittest.main()
