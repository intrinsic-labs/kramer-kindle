"""A background fetch that finished before a write must not put its copy back after the write's drop(), even
when the drop lands between the fetch's check and its keeping the copy (review H5)."""
import tempfile
import threading
import time
import unittest
from unittest import mock

from relay import shelf as S


class DropBetweenCheckAndKeep(unittest.TestCase):
    def test_a_write_landing_mid_store_wins(self):
        sh = S.Shelf(tempfile.mkdtemp())
        sh.put("chat:x", {"v": "before"})
        real = S.json.dumps
        fired = []

        def dumps(obj, *a, **k):      # called while keeping the fetched copy: the write's drop lands right here
            if isinstance(obj, dict) and obj.get("v") == "pre-write" and not fired:
                fired.append(1)
                sh.drop("chat:x")
            return real(obj, *a, **k)
        with mock.patch.object(S.json, "dumps", side_effect=dumps):
            answers = [{"v": "pre-write"}, {"v": "after the write"}]
            sh.refresh("chat:x", lambda: answers.pop(0) if answers else {"v": "after the write"}, S.NOW)
            end = time.time() + 5
            while fired == [] and time.time() < end:
                time.sleep(0.01)
            time.sleep(0.3)
        self.assertEqual(fired, [1])
        got = sh.peek("chat:x")
        self.assertNotEqual(got, {"v": "pre-write"}, "the pre-write copy was put back after the write dropped it")
        self.assertIn(got, (None, {"v": "after the write"}), "asked again: what the Mac says after the write")


class DropRetiresPending(unittest.TestCase):
    """A drop retires the fetches still pending for its key: one queued or in flight when the key was dropped is
    discarded when it lands, never stored, unless the key was asked for again since (cross-family release review)."""

    def setUp(self):
        self.sh = S.Shelf(tempfile.mkdtemp())
        self.fetched = []

    def fetch(self, key, gate=None, started=None):
        def run():
            if started is not None:
                started.set()
            if gate is not None:
                gate.wait(5)
            self.fetched.append(key)
            return {"v": key}
        return run

    def hold(self):
        gate, started = threading.Event(), threading.Event()
        self.sh.refresh("held", self.fetch("held", gate, started), S.NOW)
        started.wait(5)
        return gate

    def settle(self):
        end = time.time() + 5
        while self.sh._busy and time.time() < end:
            time.sleep(0.01)
        self.assertFalse(self.sh._busy)

    def test_a_queued_fetch_of_a_dropped_key_is_not_stored(self):
        gate = self.hold()
        self.sh.refresh("chat:a", self.fetch("chat:a"), S.NOW)
        self.sh.drop("chat:a")
        gate.set()
        self.settle()
        self.assertIsNone(self.sh.peek("chat:a"))
        self.assertNotIn("chat:a", self.fetched, "retired before it reached the Mac")

    def test_an_in_flight_fetch_of_a_dropped_key_is_not_stored_or_asked_again(self):
        gate, started = threading.Event(), threading.Event()
        self.sh.refresh("chat:a", self.fetch("chat:a", gate, started), S.NOW)
        started.wait(5)
        self.sh.drop("chat:a")
        gate.set()
        self.settle()
        self.assertIsNone(self.sh.peek("chat:a"))
        self.assertEqual(self.fetched, ["chat:a"], "fetched once, not asked again")

    def test_dropped_then_asked_again_while_queued_is_stored(self):
        gate = self.hold()
        self.sh.refresh("chat:a", self.fetch("chat:a"), S.NOW)
        self.sh.drop("chat:a")
        self.sh.refresh("chat:a", self.fetch("chat:a"), S.NOW)      # chatroutes opening(): drop, then refresh
        gate.set()
        self.settle()
        self.assertEqual(self.sh.peek("chat:a"), {"v": "chat:a"})

    def test_dropped_then_asked_again_while_in_flight_is_stored(self):
        gate, started = threading.Event(), threading.Event()
        self.sh.refresh("chat:a", self.fetch("chat:a", gate, started), S.NOW)
        started.wait(5)
        self.sh.drop("chat:a")
        self.sh.refresh("chat:a", self.fetch("chat:a"), S.NOW)
        gate.set()
        self.settle()
        self.assertEqual(self.sh.peek("chat:a"), {"v": "chat:a"})
        self.assertEqual(self.fetched, ["chat:a", "chat:a"], "the copy from before the drop is asked for once more")

    def test_a_tombstone_does_not_outlive_its_fetch(self):
        self.sh.drop("chat:idle")
        gate = self.hold()
        self.sh.refresh("chat:a", self.fetch("chat:a"), S.NOW)
        self.sh.drop("chat:a")
        gate.set()
        self.settle()
        self.assertEqual(self.sh._retired, set())
