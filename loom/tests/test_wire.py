import socket
import time
import unittest
from unittest import mock

from loomlib.engines import EngineError, wire


class Reply:
    status, will_close = 200, False

    def read(self):
        return b'{"ok": 1}'


class Line:
    """A stand-in HTTPS connection: no network. `dead` ones fail as a dropped line does."""
    made = []

    def __init__(self, host="", timeout=0, dead=None):
        self.dead = Line.next_dead if dead is None else dead
        self.closed, self.asked, self.sock = False, 0, None
        Line.made.append(self)

    def request(self, *args):
        self.asked += 1
        if self.dead:
            raise self.dead

    def getresponse(self):
        return Reply()

    def close(self):
        self.closed = True


class WireTest(unittest.TestCase):
    def setUp(self):
        Line.made, Line.next_dead = [], None
        patches = [mock.patch.object(wire.http.client, "HTTPSConnection", Line), mock.patch.object(wire.time, "sleep"),
                   mock.patch.object(wire.busy, "touch")]
        for p in patches:
            p.start()
            self.addCleanup(p.stop)
        self.wire = wire.Wire()

    def keep(self, line, idle=0.0):
        self.wire._idle.append((line, time.monotonic() - idle))

    def test_lines_the_site_dropped_do_not_use_up_the_tries(self):
        dropped = [Line(dead=ConnectionResetError()) for _ in range(4)]
        Line.made = []
        for line in dropped:
            self.keep(line)
        self.assertEqual(self.wire.ask("GET", "/models"), {"ok": 1})
        self.assertTrue(all(line.asked == 1 and line.closed for line in dropped))
        self.assertEqual(len(Line.made), 1)           # then one fresh line, which answered
        self.assertEqual(len(self.wire._idle), 1)     # and is kept

    def test_a_line_kept_too_long_is_let_go_unused(self):
        old = Line(dead=False)
        self.keep(old, idle=wire.IDLE_FOR + 1)
        self.wire.ask("GET", "/models")
        self.assertEqual((old.asked, old.closed), (0, True))

    def test_a_recent_line_is_used_again(self):
        recent = Line(dead=False)
        self.keep(recent, idle=1)
        Line.made = []
        self.wire.ask("GET", "/models")
        self.assertEqual((recent.asked, len(Line.made)), (1, 0))

    def test_fresh_lines_that_fail_are_tried_three_times(self):
        Line.next_dead = socket.gaierror(-2, "Name does not resolve")
        with self.assertRaises(EngineError) as said:
            self.wire.ask("GET", "/models")
        self.assertEqual(len(Line.made), wire.TRIES)
        self.assertIn("could not be looked up", str(said.exception))

    def test_no_answer_in_time_is_not_asked_again(self):
        Line.next_dead = socket.timeout()
        with self.assertRaises(EngineError):
            self.wire.ask("POST", "/completions", {"x": 1}, "key")
        self.assertEqual(len(Line.made), 1)


if __name__ == "__main__":
    unittest.main()
