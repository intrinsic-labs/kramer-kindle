"""Reads of one key that overlap keep the newest: a copy is kept only if its read began after the key's last drop and
after the read whose copy is held, whichever finishes first (release review of #86: two foreground reads invalidated
each other, so the older one finishing first left its answer held over the newer). And what the shelf keeps to judge
that is kept only while a read of the key is out, so it stays bounded across the many keys a relay sees in a day."""
import shutil
import tempfile
import threading
import unittest

from relay import shelf as S


def maps(obj, at="shelf"):
    """The size of every dict and set the shelf keeps, and those of the relay objects it keeps."""
    sizes = {}
    for name, v in vars(obj).items():
        if isinstance(v, (dict, set)):
            sizes[at + "." + name] = len(v)
        elif type(v).__module__.startswith("relay."):
            sizes.update(maps(v, at + "." + name))
    return sizes


class Base(unittest.TestCase):
    def shelf(self):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d, True)
        return S.Shelf(d)

    def settle(self, sh):
        with sh._changed:
            self.assertTrue(sh._changed.wait_for(lambda: not sh._busy, 5), "the worker never settled")


class Read:
    """A foreground read held open until let go: started() once it is out asking the Mac."""

    def __init__(self, sh, key, answer, fresh=True):
        self.out, self.gate, self.got = threading.Event(), threading.Event(), []

        def now():
            self.out.set()
            self.gate.wait(5)
            return answer
        self.thread = threading.Thread(target=lambda: self.got.append(sh.get(key, now, lambda: None, fresh=fresh)))
        self.thread.start()
        assert self.out.wait(5), "the read never asked"

    def finish(self):
        self.gate.set()
        self.thread.join(5)
        return self.got[0][0]["data"]


class OverlappingReads(Base):
    key = "chat:t|20"

    def test_the_older_read_finishing_first_does_not_outlast_the_newer(self):
        sh = self.shelf()
        older = Read(sh, self.key, {"v": "older"})
        newer = Read(sh, self.key, {"v": "newer"})
        self.assertEqual(older.finish(), {"v": "older"})
        self.assertEqual(newer.finish(), {"v": "newer"}, "each read is answered with its own copy")
        self.assertEqual(sh.peek(self.key), {"v": "newer"}, "the newer read's copy is the one held")

    def test_the_older_read_finishing_last_does_not_overwrite_the_newer(self):
        sh = self.shelf()
        older = Read(sh, self.key, {"v": "older"})
        newer = Read(sh, self.key, {"v": "newer"})
        self.assertEqual(newer.finish(), {"v": "newer"})
        self.assertEqual(older.finish(), {"v": "older"})
        self.assertEqual(sh.peek(self.key), {"v": "newer"})

    def test_a_first_read_and_an_opening_read_overlapping_keep_the_newer(self):
        sh = self.shelf()
        older = Read(sh, self.key, {"v": "older"}, fresh=False)
        newer = Read(sh, self.key, {"v": "newer"}, fresh=True)
        older.finish()
        newer.finish()
        self.assertEqual(sh.peek(self.key), {"v": "newer"})

    def test_a_background_fetch_asked_for_after_a_read_began_outranks_it(self):
        sh = self.shelf()
        sh.put(self.key, {"v": "first"})
        older = Read(sh, self.key, {"v": "older"})
        sh.refresh(self.key, lambda: {"v": "fetched after"}, S.NOW)
        self.settle(sh)
        older.finish()
        self.assertEqual(sh.peek(self.key), {"v": "fetched after"})

    def test_a_drop_between_the_reads_still_outranks_the_older_only(self):
        sh = self.shelf()
        older = Read(sh, self.key, {"v": "older"})
        sh.drop(self.key)      # a write: the older read is from before it, the newer from after
        newer = Read(sh, self.key, {"v": "newer"})
        newer.finish()
        older.finish()
        self.assertEqual(sh.peek(self.key), {"v": "newer"})


class Bounded(Base):
    def test_the_marks_kept_to_judge_reads_stay_bounded_across_many_catchup_keys(self):
        """A day of reopens: each a new catch-up key read, some failing, some fetched behind, some trimmed while their
        read is out, the older marks dropped as chatroutes.py does. Every map the shelf keeps stays within the two
        marks still live."""
        sh = self.shelf()
        live = []
        for i in range(400):
            key = "chat:t|catchup|%d" % i

            def now(i=i, key=key):
                if i % 7 == 0:
                    raise OSError("the Mac is away")
                if i % 5 == 0:
                    sh.drop(key)      # trimmed while its own read is out
                return {"v": i}
            try:
                sh.get(key, now, lambda: None, fresh=True)
            except OSError:
                pass
            if i % 3 == 0:
                sh.refresh(key, lambda i=i: {"v": "behind %d" % i}, S.NOW)
            live.append(key)
            gone, live[:] = live[:-2], live[-2:]
            sh.drop(*gone)
        self.settle(sh)
        sizes = maps(sh)
        self.assertTrue(all(n <= 2 for n in sizes.values()), "grows with the keys seen: %r" % sizes)


if __name__ == "__main__":
    unittest.main()
