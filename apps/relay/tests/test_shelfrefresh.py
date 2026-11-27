"""A refresh asked for while the key's fetch is in flight is never lost: the worker's keeping of what it fetched, its
choice to ask again and its letting go of the key are one step under the lock, so a drop and a refresh landing at
any point after the fetch returns are either seen by that step (asked again) or come after it (fetched anew)
(cross-family release review: the retirement decision and the busy cleanup were two lock acquisitions)."""
import shutil
import tempfile
import threading
import unittest

from relay import shelf as S

KEY = "chat:t|catchup|1"


class Releases:
    """Stands in for the shelf's lock: once armed, runs `hook` on the worker thread right after the worker's n-th
    outermost release of the lock, so a call can be placed at every point where the worker lets go of it."""

    def __init__(self, real, n, hook):
        self.real, self.n, self.hook = real, n, hook
        self.depth = threading.local()
        self.worker = None
        self.fired = False
        self.pending = False      # the hook is decided but hasn't finished: the worker looks settled, the test isn't

    def __enter__(self):
        self.real.__enter__()
        self.depth.n = getattr(self.depth, "n", 0) + 1
        return self

    def __exit__(self, *exc):
        self.depth.n -= 1
        # Decided while the lock is still held, so a settle() that sees the worker idle also sees the hook pending:
        # decided after the release, settle() could wake in the gap and read the shelf before the hook's drop/refresh.
        fire = False
        if self.worker is threading.current_thread() and self.depth.n == 0 and not self.fired:
            self.n -= 1
            if self.n == 0:
                fire = self.fired = self.pending = True
        out = self.real.__exit__(*exc)
        if fire:
            try:
                self.hook()      # still after the worker lets go of the lock: the point under test
            finally:
                with self.real:
                    self.pending = False
                    self.real.notify_all()
        return out

    def __getattr__(self, name):      # wait, wait_for, notify_all
        return getattr(self.real, name)


class RefreshDuringFetch(unittest.TestCase):
    def shelf(self):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d, True)
        return S.Shelf(d)

    def settle(self, sh):
        with sh._changed:
            self.assertTrue(sh._changed.wait_for(lambda: not sh._busy and not getattr(sh._changed, "pending", False), 5),
                            "the worker never settled")

    def sweep(self, drop_in_fetch):
        """For every point k at which the worker lets go of the lock after its fetch returns: the key is dropped
        (during the fetch, or at k), then asked for again at k. What the Mac says after the drop must be held."""
        covered = 0
        for k in range(1, 8):
            sh = self.shelf()
            calls = []
            lock = Releases(sh._changed, k, None)

            def fetch():
                calls.append(1)
                if len(calls) > 1:
                    return {"v": "after the drop"}
                if drop_in_fetch:
                    sh.drop(KEY)
                lock.worker = threading.current_thread()      # the worker's releases from here on are counted
                return {"v": "before the drop"}

            def hook():
                if not drop_in_fetch:
                    sh.drop(KEY)
                sh.refresh(KEY, fetch, S.NOW)
            lock.hook = hook
            sh._changed = lock
            sh.refresh(KEY, fetch, S.NOW)
            self.settle(sh)
            if not lock.fired:      # fewer than k releases after the fetch: every point has been tried
                break
            covered += 1
            self.assertEqual(sh.peek(KEY), {"v": "after the drop"},
                             "a refresh at release %d after the fetch was lost" % k)
            self.assertEqual(len(calls), 2, "asked again once, at release %d" % k)
        self.assertGreaterEqual(covered, 1, "the refresh was never placed: the test proved nothing")

    def test_dropped_in_flight_then_asked_again_at_any_release(self):
        self.sweep(drop_in_fetch=True)

    def test_dropped_and_asked_again_at_any_release(self):
        self.sweep(drop_in_fetch=False)

    def test_asked_again_during_its_second_fetch_is_not_lost(self):
        sh = self.shelf()
        calls = []

        def fetch():      # two writes in a row, each landing while the key's fetch is out
            calls.append(1)
            if len(calls) <= 2:
                sh.drop(KEY)
                sh.refresh(KEY, fetch, S.NOW)
                return {"v": "before write %d" % len(calls)}
            return {"v": "after both writes"}
        sh.refresh(KEY, fetch, S.NOW)
        self.settle(sh)
        self.assertEqual(len(calls), 3)
        self.assertEqual(sh.peek(KEY), {"v": "after both writes"})

    def test_dropped_in_flight_and_not_asked_again_stays_gone(self):
        sh = self.shelf()
        calls = []

        def fetch():
            calls.append(1)
            sh.drop(KEY)
            return {"v": "before the drop"}
        sh.refresh(KEY, fetch, S.NOW)
        self.settle(sh)
        self.assertIsNone(sh.peek(KEY))
        self.assertEqual(len(calls), 1)
        self.assertEqual(sh._retired, set())


if __name__ == "__main__":
    unittest.main()
