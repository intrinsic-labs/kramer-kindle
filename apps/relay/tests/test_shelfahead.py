"""Reads ahead (Kit.warm) wait behind what he opened: a copy only minutes old is taken as it is, an older one is
fetched again last, and a screen read ahead and then opened moves up the queue (the 2026-11-17 audit, proposal 2)."""
import shutil
import tempfile
import threading
import time
import unittest

from relay import shelf as S


class Ahead(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir, True)
        self.sh = S.Shelf(self.dir)
        self.fetched = []

    def aged(self, key, seconds):
        self.sh.put(key, {"v": key})
        self.sh._held[key]["at"] -= seconds

    def fetch(self, key):
        return lambda: (self.fetched.append(key), {"v": key + " again"})[1]

    def test_a_copy_minutes_old_is_taken_as_it_is(self):
        self.aged("chat:a", 120)
        entry, stale = self.sh.get("chat:a", None, self.fetch("chat:a"), ahead=True)
        self.assertFalse(stale)
        self.assertNotIn("chat:a", self.sh._busy)

    def test_the_same_copy_opened_is_read_again(self):
        self.aged("chat:a", 120)
        entry, stale = self.sh.get("chat:a", None, self.fetch("chat:a"))
        self.assertTrue(stale)

    def test_an_older_copy_read_ahead_is_fetched_last(self):
        self.aged("chat:a", S.AHEAD + 60)
        gate = self.hold()
        _, stale = self.sh.get("chat:a", None, self.fetch("chat:a"), ahead=True)
        self.sh.refresh("chat:b", self.fetch("chat:b"), S.SOON)
        self.assertTrue(stale)
        gate.set()
        self.until(lambda: len(self.fetched) == 2)
        self.assertEqual(self.fetched, ["chat:b", "chat:a"])

    def test_read_ahead_then_opened_it_moves_up(self):
        self.aged("chat:a", S.AHEAD + 60)
        gate = self.hold()
        self.sh.get("chat:a", None, self.fetch("chat:a"), ahead=True)      # queued last
        self.sh.refresh("chat:b", self.fetch("chat:b"), S.SOON)
        self.sh.get("chat:a", None, self.fetch("chat:a"))                   # he opened it: now
        gate.set()
        self.until(lambda: len(self.fetched) >= 2)
        time.sleep(0.2)
        self.assertEqual(self.fetched, ["chat:a", "chat:b"], "fetched first, and once")

    def hold(self):
        """The worker kept busy until the gate opens, so what is queued meanwhile is fetched in the queue's order."""
        gate, started = threading.Event(), threading.Event()
        self.sh.refresh("held", lambda: (started.set(), gate.wait(5), {})[2], S.NOW)
        started.wait(5)
        return gate

    def until(self, ok):
        end = time.time() + 5
        while not ok() and time.time() < end:
            time.sleep(0.01)


if __name__ == "__main__":
    unittest.main()
