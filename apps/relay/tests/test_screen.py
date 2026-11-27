import tempfile
import unittest

from relay.screen import Screen
from relay.shelf import Shelf


class ReadAhead(unittest.TestCase):
    def setUp(self):
        self.screen = Screen(Shelf(tempfile.mkdtemp()), "today", lambda link, q: {"via": link},
                             "site", "behind", key_of=lambda q: q.get("n", ""))

    def test_a_read_ahead_not_held_is_fetched_on_the_background_connection(self):
        self.assertEqual(self.screen.reply({"n": "1", "ahead": "1"})["via"], "behind")

    def test_a_tap_not_held_is_fetched_on_the_connection_it_waits_on(self):
        self.assertEqual(self.screen.reply({"n": "2"})["via"], "site")


if __name__ == "__main__":
    unittest.main()
