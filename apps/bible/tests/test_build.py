"""The build, on a made-up ePub (tests/fixture.py)."""
import contextlib
import io
import json
import os
import tempfile
import unittest

from bible import canon
from bible.build.cli import main
from bible.build.convert import convert
from bible.plain import verse_text
from bible.tests import fixture


class Build(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.TemporaryDirectory()
        cls.epub = os.path.join(cls.dir.name, "made-up.epub")
        fixture.make(cls.epub)
        cls.books, cls.index, cls.problems = convert(cls.epub)

    @classmethod
    def tearDownClass(cls):
        cls.dir.cleanup()

    def test_whole_canon(self):
        self.assertEqual(self.problems, [])
        self.assertEqual(len(self.books), 66)
        self.assertEqual(self.index["chapters"], 1189)
        self.assertEqual([b["b"] for b in self.index["books"]], [b[0] for b in canon.BOOKS])

    def test_omitted_verse_is_listed_not_a_problem(self):
        self.assertEqual(self.index["omitted"], ["MAT.1.2"])
        self.assertEqual(self.books["MAT"][1]["n"], 3)

    def test_verses_headings_and_marks(self):
        gen1 = self.books["GEN"][1]
        html = gen1["html"]
        self.assertTrue(html.startswith('<p class="h">The Made <span class="sc">Up</span> Start</p>'), html)
        self.assertIn('<span class="v1"><b class="vn">1</b>Alpha words <sup class="x">a</sup>beta. </span>', html)
        self.assertIn('<sup class="f">1</sup>', html)
        self.assertEqual(gen1["f"], [[2, 'Or <i>made</i> <span class="sc">up</span>']])
        self.assertEqual(gen1["x"], [[1, "a", [["John 3:16", "JHN.3.16"], "; ", ["Ps. 1:2", "PSA.1.2"]]]])
        self.assertEqual(verse_text(html, 2), "Gamma delta epsilon.")

    def test_paragraph_over_a_chapter_start_is_cut(self):
        self.assertTrue(self.books["GEN"][1]["html"].endswith("Zeta eta theta.</span></p>"))
        gen2 = self.books["GEN"][2]["html"]
        self.assertTrue(gen2.startswith('<p class="p"><span class="v1"><b class="vn">1</b>Iota kappa.'), gen2)
        # a heading belongs to the chapter of the verse after it
        self.assertIn('<p class="h">A Second Heading</p><p class="p"><span class="v2">', gen2)

    def test_poetry(self):
        html = self.books["PSA"][1]["html"]
        self.assertIn('<p class="pt">A made up song.</p>', html)
        self.assertIn('<p class="l s"><span class="v1"><b class="vn">1</b>First line here,</span></p>', html)
        self.assertIn('<p class="l2"><span class="v1">indented line <span class="sl">Selah</span></span></p>', html)
        self.assertEqual(verse_text(html, 1), "First line here, indented line Selah")

    def test_cli_writes_the_text_folder(self):
        out = os.path.join(self.dir.name, "out")
        with contextlib.redirect_stdout(io.StringIO()) as said:
            self.assertEqual(main([self.epub, out]), 0)
        self.assertIn("66 books, 1189 chapters", said.getvalue())
        with open(os.path.join(out, "text", "GEN", "1.json"), encoding="utf-8") as f:
            self.assertEqual(json.load(f)["b"], "GEN")
        with open(os.path.join(out, "text", "index.json"), encoding="utf-8") as f:
            self.assertEqual(json.load(f)["chapters"], 1189)
        self.assertFalse(os.path.exists(os.path.join(out, "text.new")))

    def test_cli_refuses_a_short_epub(self):
        short = os.path.join(self.dir.name, "short.epub")
        fixture.make(short, books=[1, 2])
        out = os.path.join(self.dir.name, "short-out")
        with contextlib.redirect_stderr(io.StringIO()) as said:
            self.assertEqual(main([short, out]), 1)
        self.assertIn("books found: 2", said.getvalue())
        self.assertFalse(os.path.exists(out))

    def test_cli_not_an_epub(self):
        junk = os.path.join(self.dir.name, "junk.epub")
        with open(junk, "wb") as f:
            f.write(b"not a zip")
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(main([junk, os.path.join(self.dir.name, "x")]), 1)


if __name__ == "__main__":
    unittest.main()
