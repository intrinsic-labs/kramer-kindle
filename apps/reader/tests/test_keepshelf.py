import tempfile
import unittest

from reader.keepshelf import HELD_MOST, KeepShelf


class Kept(unittest.TestCase):
    def setUp(self):
        self.shelf = KeepShelf(tempfile.mkdtemp())

    def test_a_read_article_is_not_fetched_again_after_the_settle_time(self):
        self.shelf.put("article:a", {"blocks": [1]})
        self.shelf._held["article:a"]["at"] -= 600
        fetched = []
        entry, stale = self.shelf.get("article:a", lambda: self.fail("asked"), lambda: fetched.append(1))
        self.assertEqual((entry["data"], stale, fetched, self.shelf._busy), ({"blocks": [1]}, False, [], set()))

    def test_a_failed_article_and_other_screens_still_refresh(self):
        self.shelf.put("article:f", {"failed": "no"})
        self.shelf.put("news:", {"stories": []})
        for key in ("article:f", "news:"):
            self.shelf._held[key]["at"] -= 600
            self.assertTrue(self.shelf.get(key, lambda: {}, lambda: {})[1])

    def test_a_read_ahead_is_taken_as_the_relay_asks_for_it(self):
        # relay/screen.py passes `ahead` positionally; a narrower signature broke every Reader read (TypeError)
        self.shelf.put("news:", {"stories": [1]})
        entry, _ = self.shelf.get("news:", lambda: {}, lambda: {}, False, True)
        self.assertEqual(entry["data"], {"stories": [1]})

    def test_its_get_takes_everything_the_shelf_it_extends_takes(self):
        import inspect
        from relay.shelf import Shelf
        self.assertEqual(list(inspect.signature(KeepShelf.get).parameters), list(inspect.signature(Shelf.get).parameters))

    def test_fresh_asks_again(self):
        self.shelf.put("article:a", {"blocks": [1]})
        entry, _ = self.shelf.get("article:a", lambda: {"blocks": [2]}, lambda: {}, fresh=True)
        self.assertEqual(entry["data"], {"blocks": [2]})

    def test_memory_is_bounded_and_evicted_copies_come_back_from_disk(self):
        for n in range(HELD_MOST + 10):
            self.shelf.put("comments:%d" % n, {"n": n})
        self.assertEqual(len(self.shelf._held), HELD_MOST)
        self.assertIn("comments:%d" % (HELD_MOST + 9), self.shelf._held)
        self.assertEqual(self.shelf.peek("comments:0"), {"n": 0})


if __name__ == "__main__":
    unittest.main()
