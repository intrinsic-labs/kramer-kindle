import os
import socket
import tempfile
import threading
import time
import unittest

from relay.httpd import App, _handler


def key_file(app):
    path = os.path.join(app.static_dir, "key.js")
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as f:
        return f.read()


class Reopen(unittest.TestCase):
    def setUp(self):
        self.app = App(tempfile.mkdtemp())

    def test_the_hooks_run_before_a_new_key_is_written(self):
        old, seen = self.app.key, []
        self.app.reopened(lambda: seen.append(key_file(self.app)))
        self.assertTrue(self.app.reopen())
        self.assertEqual(seen, [None])                   # no key was there while the hook ran
        self.assertNotEqual(self.app.key, old)
        self.assertIn(self.app.key, key_file(self.app))

    def test_a_hook_that_fails_leaves_no_key(self):
        def broken():
            raise RuntimeError("no")
        self.app.reopened(broken)
        self.assertFalse(self.app.reopen())
        self.assertIsNone(self.app.key)
        self.assertIsNone(key_file(self.app))

    def test_a_write_being_handled_finishes_before_the_hooks(self):
        order = []
        self.app.reopened(lambda: order.append("hook"))
        with self.app._quiet:
            self.app._writes += 1

        def write():
            time.sleep(0.2)
            order.append("write")
            with self.app._quiet:
                self.app._writes -= 1
                self.app._quiet.notify_all()
        threading.Thread(target=write).start()
        self.assertTrue(self.app.reopen())
        self.assertEqual(order, ["write", "hook"])

    def test_a_write_that_does_not_finish_leaves_no_key(self):
        ran = []
        self.app.reopened(lambda: ran.append(1))
        self.app._writes = 1
        self.assertFalse(self.app.reopen(settle=0.1))
        self.assertEqual(ran, [])
        self.assertIsNone(self.app.key)
        self.assertIsNone(key_file(self.app))

    def test_last_pending_write_wakes_retry_for_same_open_intent(self):
        import io
        app = self.app
        r, w = os.pipe()
        self.addCleanup(os.close, r)
        self.addCleanup(os.close, w)
        app._wake, app._launch = w, "same-launch"
        entered, release = threading.Event(), threading.Event()
        h = _handler(app)
        q = h.__new__(h)
        q.headers, q.rfile = {}, io.BytesIO(b"")
        q._run = lambda *args: (entered.set(), release.wait(2))
        worker = threading.Thread(target=q.do_POST)
        worker.start()
        self.assertTrue(entered.wait(1))
        self.assertFalse(app.reopen(settle=0))
        release.set()
        worker.join(2)
        self.assertFalse(worker.is_alive())
        os.set_blocking(r, False)
        self.assertTrue(os.read(r, 64), "last write wakes the serialized watcher")
        app.follow("open same-launch")
        self.assertIsNotNone(app.key)
        self.assertIn(app.key, key_file(app))


class Serve(unittest.TestCase):
    def test_a_copy_that_cannot_take_the_port_writes_neither_key_nor_pid(self):
        held = socket.socket()
        held.bind(("127.0.0.1", 0))
        held.listen(1)
        port = held.getsockname()[1]
        try:
            app = App(tempfile.mkdtemp())
            with self.assertRaises(OSError):
                app.serve(port)
            self.assertIsNone(key_file(app))
            self.assertFalse(os.path.exists("/tmp/relay-%d.pid" % port))
        finally:
            held.close()


class Close(unittest.TestCase):
    def setUp(self):
        self.app = App(tempfile.mkdtemp())
        self.app._write_key()

    def test_a_closed_app_has_no_key_and_its_hooks_have_run(self):
        ran = []
        self.app.closed(lambda: ran.append(self.app.key))
        self.app.close()
        self.assertTrue(self.app.shut)
        self.assertEqual(ran, [None])                    # requests were refused before the hook ran
        self.assertIsNone(key_file(self.app))

    def test_every_hook_runs_even_if_one_fails(self):
        ran = []

        def broken():
            raise RuntimeError("no")
        self.app.closed(broken)
        self.app.closed(lambda: ran.append(1))
        self.app.close()
        self.assertEqual(ran, [1])

    def test_the_hooks_run_even_if_a_write_never_finishes(self):
        ran = []
        self.app.closed(lambda: ran.append(1))
        self.app._writes = 1
        self.app.close(settle=0.1)
        self.assertEqual(ran, [1])


class Follow(unittest.TestCase):
    def setUp(self):
        self.app = App(tempfile.mkdtemp())
        self.seen = []
        self.app.closed(lambda: self.seen.append("closed"))
        self.app.reopened(lambda: self.seen.append("reopened"))

    def test_each_launch_reopens_once_and_shut_closes_once(self):
        for want in ["open 1", "open 1", "shut", "shut", "open 2", "", "nonsense"]:
            self.app.follow(want)
        self.assertEqual(self.seen, ["reopened", "closed", "reopened"])
        self.assertFalse(self.app.shut)
        self.assertIn(self.app.key, key_file(self.app))

    def test_shut_after_open_leaves_it_shut_whatever_order_the_signals_came_in(self):
        self.app.follow("open 1")
        self.app.follow("shut")
        self.app.follow("shut")
        self.assertTrue(self.app.shut)
        self.assertIsNone(self.app.key)


class Signals(unittest.TestCase):
    def test_signals_close_together_are_acted_on_one_at_a_time(self):
        import signal
        from relay.httpd import _poke
        want = os.path.join(tempfile.mkdtemp(), "want")
        app = App(tempfile.mkdtemp())
        inside, most = [0], [0]

        def hook():
            inside[0] += 1
            most[0] = max(most[0], inside[0])
            time.sleep(0.05)
            inside[0] -= 1
        app.reopened(hook)
        app.closed(hook)
        r, w = os.pipe()
        os.set_blocking(w, False)
        old = signal.signal(signal.SIGUSR1, lambda signum, frame: _poke(w))    # as serve() installs it
        try:
            threading.Thread(target=app._watch, args=(r, want), daemon=True).start()
            for i in range(6):
                with open(want, "w") as f:
                    f.write("shut" if i % 2 else "open %d" % i)
                os.kill(os.getpid(), signal.SIGUSR1)
                time.sleep(0.01)
            time.sleep(0.6)
            self.assertEqual(most[0], 1)
            self.assertTrue(app.shut)           # the last word was shut
        finally:
            signal.signal(signal.SIGUSR1, old)


if __name__ == "__main__":
    unittest.main()


class Gone(unittest.TestCase):
    """L5: a page that gives up on an answer (a catch-up it no longer wants) leaves no traceback in the helper's log."""

    def test_an_answer_the_page_left_is_dropped_quietly(self):
        class Shut:
            def write(self, body):
                raise BrokenPipeError(32, "Broken pipe")
        h = _handler(App("/nowhere"))
        q = h.__new__(h)
        q.wfile, q.close_connection = Shut(), False
        q.send_response = q.send_header = lambda *a: None
        q.end_headers = lambda: None
        q._send(200, {"ok": True})
        self.assertTrue(q.close_connection)

    def test_gone_before_the_headers_went_is_dropped_quietly_too(self):
        def shut():
            raise BrokenPipeError(32, "Broken pipe")
        h = _handler(App("/nowhere"))
        q = h.__new__(h)
        q.wfile, q.close_connection = None, False
        q.send_response = q.send_header = lambda *a: None
        q.end_headers = shut
        q._send(200, {"ok": True})
        self.assertTrue(q.close_connection)
