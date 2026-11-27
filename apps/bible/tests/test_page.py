"""What the page is built from: its book list matches the canon, and nothing in
it reaches past this Kindle."""
import html
import json
import os
import re
import unittest

from bible import canon

STATIC = os.path.join(os.path.dirname(__file__), "..", "static")


def read(name):
    with open(os.path.join(STATIC, name), encoding="utf-8") as f:
        return f.read()


class Page(unittest.TestCase):
    def test_books_js_is_the_canon(self):
        body = read("books.js")
        listed = re.search(r"var BOOKS = (\[.*?\]);", body, re.S).group(1)
        self.assertEqual([tuple(b) for b in json.loads(listed)], list(canon.BOOKS))
        self.assertIn("OLD: %d" % canon.OLD, body)

    def test_no_network(self):
        for name in sorted(os.listdir(STATIC)):
            if name.endswith((".js", ".html", ".css")) and not name.startswith(("kept-", "key")):
                body = read(name)
                self.assertNotRegex(body, r"https?://(?!127\.0\.0\.1)", name)

    def test_every_script_and_style_the_page_names_is_there(self):
        page = read("index.html")
        for name in re.findall(r'(?:src|href)="([^"]+)"', page):
            if not name.startswith(("key.js", "kept-")):
                source = os.path.join(STATIC, name)
                # bin/deploy copies apps/kit/<name> in as kit-<name> (gitignored here).
                match = re.fullmatch(r'kit-(\w+\.(?:js|css))', name)
                if match or name == 'lang.css':
                    source = os.path.join(STATIC, '../../kit', match.group(1) if match else name)
                self.assertTrue(os.path.exists(source), name)

    def test_the_esv_notice_is_crossways_wording_exactly(self):
        # https://www.crossway.org/permissions/ (digital works), read 2026-11-24
        notice = ("Scripture quotations are from the ESV\u00ae Bible (The Holy Bible, English Standard Version\u00ae), "
                  "\u00a9 2001 by Crossway, a publishing ministry of Good News Publishers. ESV Text Edition: 2025. "
                  "The ESV text may not be quoted in any publication made available to the public by a Creative Commons license. "
                  "The ESV may not be translated in whole or in part into any other language. Used by permission. All rights reserved.")
        found = re.search(r'<p id="esv">(.*?)</p>', read("index.html"), re.S).group(1)
        self.assertEqual(html.unescape(found), notice)

    def test_about_credits_only_the_faces_the_page_loads(self):
        credits = html.unescape(re.search(r'<p id="type">(.*?)</p>', read("index.html"), re.S).group(1))
        self.assertIn("Cardo", credits)
        self.assertNotIn("Departure", credits)
        self.assertNotIn("Noto", credits)
        self.assertNotIn("Emoji", read("fonts.css"))

    def test_no_monospace_face_and_no_immersive_mode(self):
        # Audit app-owned styles; shared language tokens include other apps' modes.
        linked = set(re.findall(r'<link[^>]+href="([^"]+\.css)"', read("index.html")))
        for name in sorted(os.listdir(STATIC)):
            if (name in linked and name != "lang.css") or name.endswith(".html") or name in ("menu.js", "look.js", "reader.js", "app.js"):
                body = read(name)
                self.assertNotRegex(body, r"(?i)departure|monospace|courier", name)
                self.assertNotRegex(body, r"(?i)immersive", name)
        self.assertFalse(os.path.exists(os.path.join(STATIC, "immersive.js")))

    def test_the_menu_button_is_a_toggle(self):
        self.assertIn("onMenu:Menu.toggle", read("reader.js"))
        self.assertIn("if (KitMenu.isOpen()) { shut(); }", read("menu.js"))

    def test_page_gestures_use_the_shared_kit(self):
        self.assertIn("KitPages.attach(view", read("reader.js"))
        self.assertNotIn("immersive:true", read("reader.js"))
        self.assertNotRegex(read("reader.js"), r"touchstart|touchmove|touchend")

    def test_a_tap_on_a_verse_opens_nothing(self):
        tap = re.search(r"function tap\(e\) \{.*?\n  \}", read("reader.js"), re.S).group(0)
        self.assertNotIn("Sheet.verse", tap)
        self.assertIn("Sheet.verse", re.search(r"function held\(t\) \{.*?\n  \}", read("reader.js"), re.S).group(0))


if __name__ == "__main__":
    unittest.main()
