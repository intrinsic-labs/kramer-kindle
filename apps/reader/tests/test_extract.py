import unittest

from reader.errors import ReadError
from reader.extract import extract

PAGE = """<html><head><title>Big News | Daily Paper</title><meta property="og:site_name" content="Daily Paper"></head>
<body><nav><a href="/">Home</a><a href="/world">World</a></nav>
<div class="share-bar"><a href="#">Share</a></div>
<article><h1>Big News</h1><p>%s</p><h2>Details</h2><p>Second paragraph &amp; more.<p>Unclosed third.
<ul><li>one<li>two</ul><pre><code>x = 1\n\ty = 2</code></pre>
<script>var evil = 1;</script></article>
<div class="comments"><p>%s</p></div><footer>Copyright</footer></body></html>""" % ("Lorem ipsum dolor sit amet. " * 12, "A reader comment. " * 20)


class Extract(unittest.TestCase):
    def test_article_only(self):
        page = extract(PAGE.encode(), "https://www.example.com/a")
        text = " ".join(b["t"] for b in page["blocks"])
        self.assertEqual(page["title"], "Big News")
        self.assertEqual(page["site"], "Daily Paper")
        for junk in ("Home", "Share", "reader comment", "Copyright", "evil"):
            self.assertNotIn(junk, text)
        kinds = [b["k"] for b in page["blocks"]]
        self.assertIn("h", kinds)
        self.assertEqual(kinds.count("li"), 2)
        self.assertIn({"k": "code", "t": "    y = 2"}, page["blocks"])
        self.assertIn("Second paragraph & more.", text)

    def test_a_long_paragraph_cut_in_pieces_says_where_it_goes_on(self):
        text = " ".join("Sentence number %d goes here." % n for n in range(40))
        blocks = [b for b in extract(("<article><p>%s</p><p>Next paragraph is short but there." % text).encode(), "https://x.test/")["blocks"]]
        self.assertGreater(len(blocks), 3)
        self.assertEqual([b.get("more", False) for b in blocks], [True] * (len(blocks) - 2) + [False, False])

    def test_no_text_says_so(self):
        with self.assertRaises(ReadError):
            extract(b"<html><body><div id=app></div><script>render()</script></body></html>", "https://x.test/")

    def test_pdf(self):
        with self.assertRaises(ReadError):
            extract(b"%PDF-1.7 ...", "https://x.test/a.pdf")

    def test_latin1_page(self):
        body = ("<html><head><meta charset='iso-8859-1'></head><body><p>%s caf\xe9</p></body></html>" % ("word " * 40)).encode("latin-1")
        self.assertIn("café", extract(body, "https://x.test/")["blocks"][0]["t"])

    def test_hostile_nesting(self):
        deep = "<div>" * 5000 + "<p>" + "text " * 60 + "</p>" + "</div>" * 5000
        self.assertTrue(extract(deep.encode(), "https://x.test/")["blocks"])


if __name__ == "__main__":
    unittest.main()
