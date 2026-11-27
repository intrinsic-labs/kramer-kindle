import json
import os
import plistlib
import stat
import tempfile
import unittest

from reader.errors import ReadError
from reader.ids import article_id
from reader.mac import bookmarks
from reader.mac.outbox import Outbox
from reader.mac.seen import Seen
from reader.mac.sweep import sweep


def leaf(url):
    return {"WebBookmarkType": "WebBookmarkTypeLeaf", "URLString": url, "URIDictionary": {"title": "t"}}


def folder(title, kids):
    return {"WebBookmarkType": "WebBookmarkTypeList", "Title": title, "Children": kids}


def brave_url(url):
    return {"type": "url", "name": "n", "url": url}


def brave_folder(name, kids):
    return {"type": "folder", "name": name, "children": kids}


class Fixtures(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.safari = os.path.join(self.dir, "Bookmarks.plist")
        os.makedirs(os.path.join(self.dir, "Default"))
        self.brave = os.path.join(self.dir, "*", "Bookmarks")
        self.said = []

    def write_safari(self, tree):
        with open(self.safari, "wb") as f:
            plistlib.dump(tree, f, fmt=plistlib.FMT_BINARY)

    def write_brave(self, roots):
        with open(os.path.join(self.dir, "Default", "Bookmarks"), "w") as f:
            json.dump({"roots": roots, "version": 1}, f)

    def urls(self):
        found = {"safari": bookmarks.safari(self.safari, self.said.append), "brave": bookmarks.brave(self.brave)}
        return [url for url, _ in bookmarks.tagged({k: [u for u in v if bookmarks.is_web_url(u)] if v is not None else None for k, v in found.items()})]


class Reading(Fixtures):
    def test_nested_folder_case_insensitive_and_other_folders_ignored(self):
        self.write_safari(folder("", [folder("BookmarksBar", [folder("Stuff", [folder("KINDLE", [leaf("https://a.test/1"), folder("sub", [leaf("https://a.test/2")])])]),
                                                               folder("Private", [leaf("https://private.test/x")]), leaf("https://loose.test/")])]))
        self.assertEqual(self.urls(), ["https://a.test/1", "https://a.test/2"])

    def test_no_folder(self):
        self.write_safari(folder("", [leaf("https://loose.test/")]))
        self.write_brave({"bookmark_bar": brave_folder("Bar", [brave_url("https://loose.test/")]), "other": brave_folder("Other", [])})
        self.assertEqual(self.urls(), [])

    def test_missing_files(self):
        self.assertIsNone(bookmarks.safari(os.path.join(self.dir, "nope"), self.said.append))
        self.assertIsNone(bookmarks.brave(self.brave))
        self.assertEqual(self.said, [])

    def test_readable_file_without_folder_is_empty_not_none(self):
        self.write_safari(folder("", [leaf("https://loose.test/")]))
        self.assertEqual(bookmarks.safari(self.safari), [])

    def test_unreadable_safari_is_one_line_and_brave_still_read(self):
        self.write_safari(folder("", [folder("Kindle", [leaf("https://s.test/")])]))
        os.chmod(self.safari, 0)
        self.addCleanup(os.chmod, self.safari, stat.S_IRUSR | stat.S_IWUSR)
        self.write_brave({"bookmark_bar": brave_folder("Bar", [brave_folder("kindle", [brave_url("https://b.test/1")])])})
        self.assertEqual(self.urls(), ["https://b.test/1"])
        self.assertEqual(len(self.said), 1)
        self.assertIn("Safari", self.said[0])

    def test_duplicate_in_both_and_non_http(self):
        self.write_safari(folder("", [folder("Kindle", [leaf("https://dup.test/a"), leaf("javascript:alert(1)"), leaf("file:///etc/passwd")])]))
        self.write_brave({"other": brave_folder("Other", [brave_folder("Kindle", [brave_url("https://dup.test/a"), brave_url("ftp://x.test/f"), brave_url("https://b.test/2")])])})
        self.assertEqual(self.urls(), ["https://dup.test/a", "https://b.test/2"])

    def test_files_are_not_touched(self):
        self.write_safari(folder("", [folder("Kindle", [leaf("https://a.test/")])]))
        before = os.stat(self.safari).st_mtime_ns
        bookmarks.safari(self.safari)
        self.assertEqual(os.stat(self.safari).st_mtime_ns, before)


class Sweeping(Fixtures):
    def setUp(self):
        super().setUp()
        self.box, self.seen = Outbox(os.path.join(self.dir, "out")), Seen(os.path.join(self.dir, "seen.json"))
        self.lines = []

    def read(self, url):
        if "bad" in url:
            raise ReadError("no article")
        return {"url": url, "title": "T " + url, "site": "s", "blocks": [{"k": "p", "t": "x"}]}

    def test_once_even_when_unreadable_and_after_removal(self):
        urls = {"safari": ["https://ok.test/1", "https://bad.test/2"], "brave": None}
        self.assertEqual(sweep(self.box, self.seen, urls, self.read, say=self.lines.append), 2)
        self.assertEqual(self.box.pending(), [article_id("https://ok.test/1")])
        self.assertEqual(self.box.read(article_id("https://ok.test/1"))["from"], "safari")
        self.assertEqual(len(self.lines), 1)
        self.assertIn("bad.test", self.lines[0])
        self.box.drop(article_id("https://ok.test/1"))              # sent, then deleted on the Kindle

        self.assertEqual(sweep(self.box, self.seen, urls, self.read, say=self.lines.append), 0)
        self.assertEqual(self.box.pending(), [])
        self.assertEqual(len(self.lines), 1)

    def test_limit_leaves_the_rest(self):
        urls = {"safari": ["https://ok.test/%d" % i for i in range(5)], "brave": None}
        self.assertEqual(sweep(self.box, self.seen, urls, self.read, limit=3), 3)
        self.assertEqual(sweep(self.box, self.seen, urls, self.read, limit=3), 2)
        self.assertEqual(len(self.box.pending()), 5)

    def test_both_browsers_first_read_wins(self):
        both = {"safari": ["https://dup.test/a"], "brave": ["https://dup.test/a", "https://b.test/2"]}
        sweep(self.box, self.seen, both, self.read)
        self.assertEqual([self.box.read(i)["from"] for i in self.box.pending()].count("safari"), 1)
        self.assertEqual(sorted(self.box.read(i)["from"] for i in self.box.pending()), ["brave", "safari"])

    def test_removed_bookmark_is_forgotten_and_comes_back_when_readded(self):
        url = "https://ok.test/1"
        sweep(self.box, self.seen, {"safari": [url], "brave": []}, self.read)
        self.box.drop(article_id(url))                                # sent
        sweep(self.box, self.seen, {"safari": [], "brave": []}, self.read)
        self.assertFalse(self.seen.has(article_id(url)))
        sweep(self.box, self.seen, {"safari": [url], "brave": []}, self.read)
        self.assertEqual(self.box.pending(), [article_id(url)])      # sent again

    def test_unreadable_source_keeps_its_ids(self):
        url = "https://ok.test/1"
        sweep(self.box, self.seen, {"safari": [url], "brave": None}, self.read)
        self.box.drop(article_id(url))
        sweep(self.box, self.seen, {"safari": None, "brave": []}, self.read)
        self.assertTrue(self.seen.has(article_id(url)))
        sweep(self.box, self.seen, {"safari": [url], "brave": []}, self.read)
        self.assertEqual(self.box.pending(), [])                     # still seen: not sent twice

    def test_unbookmarked_before_sent_leaves_the_outbox(self):
        url = "https://ok.test/1"
        sweep(self.box, self.seen, {"safari": [url], "brave": None}, self.read)
        sweep(self.box, self.seen, {"safari": [], "brave": None}, self.read)
        self.assertEqual(self.box.pending(), [])


if __name__ == "__main__":
    unittest.main()
