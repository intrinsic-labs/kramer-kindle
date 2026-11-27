import os
import unittest

from reader.extract import extract
from reader.hnviews import comments

FIXTURE = os.path.join(os.path.dirname(__file__), "fixtures", "risk_table.html")


def page():
    with open(FIXTURE, "rb") as f:
        return extract(f.read(), "https://example.test/review")


class Tables(unittest.TestCase):
    def test_a_data_table_stays_one_block_with_its_header_and_rows(self):
        blocks = page()["blocks"]
        table = [b for b in blocks if b["k"] == "table" and b["head"]][0]
        self.assertEqual(table["head"], ["Size", "Plants", "Watering schedule"])
        self.assertEqual(len(table["rows"]), 3)
        self.assertEqual(table["rows"][0][0], "Low")
        self.assertEqual(table["rows"][1][1], "Tomatoes, cucumbers, and larger plants such as beans")
        self.assertTrue(all(len(r) == 3 for r in table["rows"]))
        self.assertEqual(table["rows"][2], ["High", "The tallest climbing plants", ""])      # a short row is padded

    def test_it_sits_between_the_paragraphs_around_it(self):
        blocks = page()["blocks"]
        kinds = [b["k"] for b in blocks]
        at = [i for i, b in enumerate(blocks) if b["k"] == "table" and b["head"]][0]
        self.assertEqual(kinds[at - 1], "p")
        self.assertEqual(kinds[at + 1], "p")

    def test_its_cells_are_not_loose_paragraphs(self):
        texts = [b["t"] for b in page()["blocks"] if b["k"] == "p"]
        for cell in ("Low", "Every morning", "Basil, chives, parsley, and small flowers planted behind the house"):
            self.assertNotIn(cell, texts)

    def test_the_block_also_says_its_words_in_one_line(self):
        table = [b for b in page()["blocks"] if b["k"] == "table"][0]
        self.assertIn("Size Plants Watering schedule Low Basil", table["t"])

    def test_layout_tables_are_still_running_text(self):
        blocks = page()["blocks"]
        texts = " ".join(b["t"] for b in blocks if b["k"] != "table")
        self.assertIn("one row, a layout table", texts)      # one row: not data
        self.assertIn("nested", texts)                       # a table around a table is layout; the inner one is data
        self.assertEqual([b["rows"] for b in blocks if b["k"] == "table" and not b["head"]], [[["a", "b"], ["c", "d"]]])

    def test_a_table_without_header_cells_has_an_empty_head(self):
        html = "<article><p>%s</p><table><tr><td>a<td>b<tr><td>c<td>d</table></article>" % ("word " * 40)
        table = [b for b in extract(html.encode(), "https://x.test/")["blocks"] if b["k"] == "table"][0]
        self.assertEqual((table["head"], table["rows"]), ([], [["a", "b"], ["c", "d"]]))

    def test_a_table_in_a_comment_reads_as_a_paragraph(self):
        tree = {"children": [{"author": "a", "created_at_i": 1, "children": [],
                              "text": "see<table><tr><td>a</td><td>b</td></tr><tr><td>c</td><td>d</td></tr></table>"}]}
        blocks = comments(tree, "1")["blocks"]
        self.assertTrue(all(b["k"] == "p" and "rows" not in b for b in blocks))
        self.assertIn("a b c d", " ".join(b["t"] for b in blocks))




MD = os.path.join(os.path.dirname(__file__), "fixtures", "pipe_tables.md")


def markdown_page(kind="text/plain", url="https://example.test/release.md"):
    with open(MD, "rb") as f:
        return extract(f.read(), url, kind=kind)


class PipeTables(unittest.TestCase):
    def tables(self):
        return [b for b in markdown_page()["blocks"] if b["k"] == "table"]

    def test_a_pipe_table_is_a_table_block_with_header_alignment_and_rows(self):
        first = self.tables()[0]
        self.assertEqual(first["head"], ["Step", "Command", "Who"])
        self.assertEqual(first["align"], ["left", "center", "right"])
        self.assertEqual(first["rows"][0], ["Build", "make all", "CI"])
        self.assertEqual(first["rows"][2], ["Ship", "deploy", ""])          # a short row is padded; inline marks are flattened

    def test_inline_code_and_an_escaped_pipe_stay_in_their_cell(self):
        row = self.tables()[0]["rows"][1]
        self.assertEqual(row, ["Pick", "a | b", "Sam"])

    def test_a_table_with_no_outer_pipes_is_one(self):
        second = self.tables()[1]
        self.assertEqual((second["head"], second["rows"]), (["Item", "Count"], [["Apples", "3"], ["Pears", "12"]]))

    def test_text_with_a_pipe_is_not_a_table(self):
        page = markdown_page()
        self.assertEqual(len(self.tables()), 2)           # code, a lone header line and prose make none
        texts = [b["t"] for b in page["blocks"] if b["k"] != "table"]
        self.assertTrue(any("Use a|b to mean either one" in t for t in texts))
        self.assertTrue(any(t == "| only | a header |" or t == "only | a header" for t in texts))
        self.assertIn("a list item with a | pipe in it", texts)

    def test_fenced_code_is_code_even_when_it_looks_like_a_table(self):
        code = [b["t"] for b in markdown_page()["blocks"] if b["k"] == "code"]
        self.assertEqual(code[0], "| not | a table |")
        self.assertEqual(len(code), 3)

    def test_the_first_heading_is_the_title_and_the_page_is_markdown_by_type_or_by_address(self):
        page = markdown_page()
        self.assertEqual(page["title"], "Release checklist")
        self.assertNotEqual(page["blocks"][0]["t"], "Release checklist")
        for kind, url in (("text/markdown", "https://example.test/notes"), ("", "https://example.test/x.md")):
            self.assertEqual(len([b for b in markdown_page(kind, url)["blocks"] if b["k"] == "table"]), 2)

    def test_html_is_still_html_even_when_served_as_plain_text(self):
        html = b"<html><body><article><p>" + b"word " * 40 + b"</p><table><tr><th>a<th>b<tr><td>1<td>2</table></article></body></html>"
        self.assertTrue(any(b["k"] == "table" for b in extract(html, "https://example.test/p", kind="text/plain")["blocks"]))


if __name__ == "__main__":
    unittest.main()
