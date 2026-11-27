import importlib.util
import os
import tempfile
import unittest

from loomlib import config, notes, opening, store
from loomlib.engines.fake import FakeEngine
from loomlib.web.service import Service
from loomlib.session import Session

NOTES_NAMES = os.path.join(os.path.dirname(__file__), "..", "..", "apps", "notes", "names.py")


def put(folder, name, text, at=None):
    path = os.path.join(folder, name)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    if at:
        os.utime(path, (at, at))


class NotesTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.notes, notes.FOLDER = notes.FOLDER, os.path.join(self.dir.name, "notes")
        self.home, store.HOME = store.HOME, os.path.join(self.dir.name, "looms")

    def tearDown(self):
        notes.FOLDER, store.HOME = self.notes, self.home
        self.dir.cleanup()

    def test_no_folder_or_no_notes_is_an_empty_list(self):
        self.assertEqual(notes.listing(), [])
        os.makedirs(notes.FOLDER)
        self.assertEqual(notes.listing(), [])

    def test_newest_first_with_notes_titles(self):
        os.makedirs(os.path.join(notes.FOLDER, "Sub"))
        put(notes.FOLDER, "Old.md", "# **Old** one\nline two\n\nline three", 1000)
        put(notes.FOLDER, "New.md", "\n\nNew words\n", 2000)
        put(notes.FOLDER, "readme.txt", "not a note", 3000)
        put(notes.FOLDER, ".hidden.md", "hidden", 3000)
        put(os.path.join(notes.FOLDER, "Sub"), "Deep.md", "in a folder", 3000)
        self.assertEqual(notes.listing(), [{"id": "New.md", "title": "New words", "line": ""},
                                           {"id": "Old.md", "title": "**Old** one", "line": "line two line three"}])

    def test_titles_are_the_notes_apps(self):
        if not os.path.exists(NOTES_NAMES):
            self.skipTest("apps/notes is not beside the loom")
        spec = importlib.util.spec_from_file_location("notes_names", NOTES_NAMES)
        theirs = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(theirs)
        for text in ["", "\n\n  ", "# Heading\nbody", "###### six", "####### seven", "**bold** `code` __x__", "x" * 300, "\n  spaced  \n"]:
            self.assertEqual(notes.title(text), theirs.title(text))

    def test_only_plain_note_names_are_read(self):
        os.makedirs(notes.FOLDER)
        put(self.dir.name, "secret.md", "outside")
        put(notes.FOLDER, "Real.md", "words")
        os.symlink(os.path.join(self.dir.name, "secret.md"), os.path.join(notes.FOLDER, "Link.md"))
        self.assertEqual(notes.read("Real.md"), "words")
        for bad in ["../secret.md", "/etc/passwd", "sub/Real.md", "Real.txt", "Missing.md", "Link.md", ".md", "", None, ["Real.md"], "..", "Real.md\n"]:
            with self.assertRaises(notes.NoteError, msg=repr(bad)):
                notes.read(bad)
        self.assertEqual([n["id"] for n in notes.listing()], ["Real.md"])

    def test_long_text_keeps_its_last_stretch(self):
        short, cut = opening.fit("abc")
        self.assertEqual((short, cut), ("abc", False))
        text = "".join("line %d\n" % i for i in range(5000))
        kept, cut = opening.fit(text)
        self.assertTrue(cut)
        self.assertLessEqual(len(kept), opening.LONGEST)
        self.assertTrue(kept.startswith("line ") and text.endswith(kept))

    def test_the_list_reads_only_the_head_of_each_note(self):
        os.makedirs(notes.FOLDER)
        put(notes.FOLDER, "Long.md", "# Long one\nfirst line\n" + "words " * 200000)
        asked = []
        whole = notes._text
        notes._text = lambda path, most=notes.BIGGEST: asked.append(most) or whole(path, most)
        try:
            rows = notes.listing()
        finally:
            notes._text = whole
        self.assertEqual(asked, [notes.HEAD])
        self.assertEqual((rows[0]["title"], rows[0]["line"][:10]), ("Long one", "first line"))
        self.assertGreater(len(notes.read("Long.md")), notes.HEAD)     # starting a tree still takes all of it

    def test_starting_a_tree_copies_the_note_and_leaves_it_alone(self):
        os.makedirs(notes.FOLDER)
        put(notes.FOLDER, "Idea.md", "# The lighthouse\nIt stood alone.\n", 1000)
        before = os.stat(os.path.join(notes.FOLDER, "Idea.md")).st_mtime
        settings = config._merge(config.DEFAULTS, {"engine": "fake"})
        settings["openrouter"]["key_file"] = os.path.join(self.dir.name, "no-key")
        service = Service(Session("x", FakeEngine(), settings))
        state = service.do("from_note", {"id": "Idea.md"})
        self.assertEqual(state["title"], "the-lighthouse-it-stood")
        self.assertEqual(state["text"], "# The lighthouse\nIt stood alone.\n")
        self.assertEqual(store.load(store.path_for(state["title"])).root.children[0].text, state["text"])
        self.assertEqual(os.stat(os.path.join(notes.FOLDER, "Idea.md")).st_mtime, before)
        refused = service.do("from_note", {"id": "../x.md"})
        self.assertEqual((refused["title"], refused["status"]), (state["title"], "That is not a note."))
        self.assertEqual(store.names(), ["the-lighthouse-it-stood"])


if __name__ == "__main__":
    unittest.main()
