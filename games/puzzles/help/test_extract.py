"""Checks of the how-to texts: the markup reader on small samples, then every
puzzle's text as made from the real manual (the folder named by HELP_OUT, as
test.sh sets it, when there is one).  python3 -B -m unittest discover -s games/puzzles/help"""
import os
import re
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import extract  # noqa: E402
from puzzles import MARKS, PUZZLES  # noqa: E402
from reword import GREY, HOLD  # noqa: E402

SAMPLE = r"""\C{demo} \i{Demo}

\cfg{winhelp-topic}{games.demo}

You have a 4\by\.4 grid. Click on the \e{left} \q{button}.
I first saw this in a magazine. It is a \cw{real} game.

\b First rule, continued
on a second line.

\b Second rule (see \k{demo}).

\c  diagram
\c  lines

Credit for this puzzle goes to Nikoli \k{nikoli-demo}.

\B{nikoli-demo}
\W{https://example.org/}\cw{https://example.org/}

\H{demo-controls} \i{Demo controls}

Not part of the rules.
"""


class Reader(unittest.TestCase):
    def chapter(self):
        chs = extract.chapters(SAMPLE)
        title, intro = chs["demo"]
        return title, extract.tidy(extract.blocks(intro, {"demo": "Demo"}))

    def test_title_and_rules_only(self):
        title, paras = self.chapter()
        self.assertEqual(title, "Demo")
        self.assertEqual(paras[0], "You have a 4×4 grid. Click on the left “button”. It is a real game.")
        self.assertEqual(paras[1], "- First rule, continued on a second line.")
        self.assertEqual(paras[2], "- Second rule (see Demo).")
        self.assertEqual(len(paras), 3, paras)         # no diagram, credit, bibliography or controls

    def test_reword_must_still_apply(self):
        with self.assertRaises(SystemExit):
            extract.reword("cube", "text with none of the words")


@unittest.skipUnless(os.environ.get("HELP_OUT"), "needs HELP_OUT, the folder make.sh wrote")
class Made(unittest.TestCase):
    def texts(self):
        for name in PUZZLES:
            with open(os.path.join(os.environ["HELP_OUT"], name + ".txt"), encoding="utf-8") as f:
                yield name, f.read()

    def test_every_puzzle_has_rules_and_touch_notes(self):
        for name, t in self.texts():
            self.assertTrue(t.startswith("# "), name)
            self.assertIn("\n## On the Kindle\n", t, name)
            rules = t.split("\n## On the Kindle\n")[0]
            self.assertGreater(len(rules), 200, "%s has hardly any rules text" % name)
            self.assertEqual(MARKS[name], HOLD in t, "%s: MARK explained only where it is offered" % name)

    def test_no_colour_words_left(self):
        word = re.compile(r"\b(red|green|blue|yellow|orange|purple|pink|brown|colou?r\w*)\b", re.I)
        for name, t in self.texts():
            body = t.replace(GREY, "")
            self.assertIsNone(word.search(body), "%s still speaks of colour: %s" % (name, word.search(body)))

    def test_no_markup_or_first_person_left(self):
        for name, t in self.texts():
            self.assertNotRegex(t, r"\\[A-Za-z#]", name)
            self.assertNotRegex(t, r"\b(I|my|me)\b(?!\.e)", name)


if __name__ == "__main__":
    unittest.main()
