import os
import tempfile
import unittest
import urllib.error
from unittest import mock

from reader import web
from reader.errors import ReadError
from reader.ids import article_id
from reader.mac.outbox import Outbox
from reader.mac.seen import Seen
from reader.mac.sweep import sweep

URL = "https://flaky.test/a"
ID = article_id(URL)


class Kinds(unittest.TestCase):
    def failing(self, error):
        with mock.patch.object(web._OPENER, "open", side_effect=error):
            with self.assertRaises(ReadError) as caught:
                web.fetch("https://x.test/")
        return caught.exception

    def test_server_and_network_trouble_is_transient_the_page_itself_is_not(self):
        http = lambda code: urllib.error.HTTPError("https://x.test/", code, "no", {}, None)
        self.assertTrue(self.failing(http(503)).transient)
        self.assertTrue(self.failing(http(429)).transient)
        self.assertFalse(self.failing(http(404)).transient)
        self.assertTrue(self.failing(urllib.error.URLError("down")).transient)
        self.assertTrue(self.failing(TimeoutError()).transient)


class Retrying(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.box, self.seen = Outbox(os.path.join(self.dir, "out")), Seen(os.path.join(self.dir, "seen.json"))
        self.found = {"safari": [URL], "brave": None}
        self.said, self.calls = [], 0

    def sweep(self, read):
        return sweep(self.box, self.seen, self.found, read, say=self.said.append)

    def down(self, url):
        self.calls += 1
        raise ReadError("The site answered 503.", transient=True)

    def test_transient_failure_is_asked_again_three_times_then_given_up_with_the_reason(self):
        for _ in range(2):
            self.sweep(self.down)
            self.assertFalse(self.seen.has(ID))
        self.sweep(self.down)
        self.assertTrue(self.seen.has(ID))
        self.assertIn("503", self.seen._all()[ID]["why"])
        self.sweep(self.down)
        self.assertEqual(self.calls, 3)                                 # not asked a fourth time

    def test_it_arrives_when_the_site_comes_back(self):
        self.sweep(self.down)
        self.sweep(lambda url: {"url": url, "title": "T", "site": "s", "blocks": [{"k": "p", "t": "x"}]})
        self.assertEqual(self.box.pending(), [ID])
        self.assertTrue(self.seen.has(ID))
        self.assertEqual(self.seen._all()[ID].get("why"), None)

    def test_permanent_failure_is_marked_seen_at_once(self):
        def gone(url):
            self.calls += 1
            raise ReadError("The site answered 404 Not Found.")
        self.sweep(gone)
        self.sweep(gone)
        self.assertEqual(self.calls, 1)
        self.assertIn("404", self.seen._all()[ID]["why"])

    def test_tries_of_a_bookmark_that_left_are_dropped(self):
        self.sweep(self.down)
        self.found = {"safari": [], "brave": []}
        self.sweep(self.down)
        self.found = {"safari": [URL], "brave": None}
        for _ in range(2):
            self.sweep(self.down)
        self.assertFalse(self.seen.has(ID))                              # counting started over: two tries, not three


if __name__ == "__main__":
    unittest.main()
