"""A drop outranks every read still out for its key, the page's own (foreground) reads too: a key dropped while one
was out is answered to that read but not kept, in memory or on disk, unless the key is asked for again (refresh, warm
or put), which brings its own copy. So a catch-up mark chatroutes.py trimmed stays gone and the shelf stays bounded
(cross-family release review: foreground reads bypassed the retirement)."""
import os
import shutil
import tempfile
import threading
import unittest
from unittest import mock

from relay import shelf as S


class Base(unittest.TestCase):
    key = "chat:t|catchup|1"

    def shelf(self, directory=None):
        d = directory or tempfile.mkdtemp()
        if directory is None:
            self.addCleanup(shutil.rmtree, d, True)
        return S.Shelf(d)

    def settle(self, sh):
        with sh._changed:
            self.assertTrue(sh._changed.wait_for(lambda: not sh._busy, 5), "the worker never settled")

    def gone(self, sh):
        self.assertIsNone(sh.peek(self.key))
        self.assertNotIn(self.key, sh._held)
        self.assertFalse(os.path.exists(sh._file(self.key)), "kept on disk after its drop")


class ForegroundReadAfterDrop(Base):
    def read(self, fresh):
        sh = self.shelf()

        def now():      # a newer catch-up trims this mark while the Mac is still answering it
            sh.drop(self.key)
            return {"v": "answer"}
        entry, stale = sh.get(self.key, now, lambda: {"v": "later"}, fresh=fresh)
        self.assertEqual(entry["data"], {"v": "answer"}, "the read that asked is still answered")
        self.assertFalse(stale)
        self.assertTrue(entry["stamp"])
        self.gone(sh)

    def test_an_opening_read_dropped_mid_read_is_answered_not_kept(self):
        self.read(fresh=True)

    def test_a_first_read_dropped_mid_read_is_answered_not_kept(self):
        self.read(fresh=False)

    def test_dropped_while_waiting_on_a_landing_fetch_is_not_kept(self):
        sh = self.shelf()
        gate, started = threading.Event(), threading.Event()

        def slow():
            started.set()
            gate.wait(5)
            return {"v": "background"}
        sh.refresh(self.key, slow, S.NOW)
        started.wait(5)
        landing, got = threading.Event(), []
        real = sh._landing

        def spy(key, *a):
            landing.set()
            return real(key, *a)
        sh._landing = spy
        reader = threading.Thread(target=lambda: got.append(sh.get(self.key, lambda: {"v": "answer"}, lambda: None)))
        reader.start()
        self.assertTrue(landing.wait(5))
        sh.drop(self.key)      # the reader has begun and waits on the fetch in flight: the trim lands now
        gate.set()
        reader.join(5)
        self.assertEqual(got[0][0]["data"], {"v": "answer"})
        self.settle(sh)
        self.gone(sh)

    def test_dropped_then_asked_again_keeps_the_new_ask_s_copy(self):
        sh = self.shelf()

        def now():
            sh.drop(self.key)
            sh.refresh(self.key, lambda: {"v": "re-warmed"}, S.NOW)
            return {"v": "answer"}
        entry, _ = sh.get(self.key, now, lambda: None, fresh=True)
        self.assertEqual(entry["data"], {"v": "answer"})
        self.settle(sh)
        self.assertEqual(sh.peek(self.key), {"v": "re-warmed"})

    def test_a_read_nothing_dropped_is_kept(self):
        sh = self.shelf()
        entry, _ = sh.get(self.key, lambda: {"v": "answer"}, lambda: None, fresh=True)
        self.assertEqual(sh.peek(self.key), {"v": "answer"})
        self.assertTrue(os.path.exists(sh._file(self.key)))


class DiskLoadAfterDrop(Base):
    def test_a_copy_read_from_disk_as_it_is_dropped_is_not_put_back(self):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d, True)
        self.shelf(d).put(self.key, {"v": "kept"})
        sh = self.shelf(d)      # a restarted relay: the copy is only on disk
        real, fired = S.json.load, []

        def load(*a, **k):      # the file is read, then the trim lands before the copy is held
            entry = real(*a, **k)
            if not fired:
                fired.append(1)
                sh.drop(self.key)
            return entry
        with mock.patch.object(S.json, "load", side_effect=load):
            self.assertIsNone(sh.peek(self.key))
        self.assertEqual(fired, [1])
        self.gone(sh)


if __name__ == "__main__":
    unittest.main()
