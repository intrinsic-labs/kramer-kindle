"""Unit tests for the shared Kindle relay daemon (apps/relay/daemon.py)."""
import json
import os
import socket
import sys
import tempfile
import threading
import time
import types
import unittest
import urllib.request

from relay.daemon import Daemon
from relay.httpd import App


def _free_port() -> int:
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


class DaemonTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.deployed = os.path.join(self.tmp, "deployed")
        open(self.deployed, "w").close()
        self.daemon = Daemon(deployed=self.deployed, allow_unlisted=True)
        self.mod_name = "_fake_daemon_app"
        static_dir = os.path.join(self.tmp, "static")
        os.makedirs(static_dir)

        def build(dev=False):
            app = App(static_dir, dev=dev)
            app.get("/api/ping")(lambda q: {"pong": True})
            return app

        pkg = types.ModuleType(self.mod_name)
        sub = types.ModuleType(self.mod_name + ".__main__")
        sub.build = build
        sys.modules[self.mod_name] = pkg
        sys.modules[self.mod_name + ".__main__"] = sub
        self.addCleanup(lambda: (sys.modules.pop(self.mod_name, None), sys.modules.pop(self.mod_name + ".__main__", None)))

    def test_start_reuse_and_stop_without_killing_daemon(self):
        port = _free_port()
        code, body = self.daemon.start_app(self.mod_name, port)
        self.addCleanup(lambda: self.daemon.stop_port(port))
        self.assertEqual(code, 200)
        self.assertFalse(body["reused"])
        self.assertEqual(self.daemon.health()["apps"][str(port)], self.mod_name)

        # App is hosted with a valid key and answers /api/ping directly.
        app = self.daemon._hosted[port]["app"]
        self.assertTrue(app.key)
        self.assertEqual(app.gets["/api/ping"]({}), {"pong": True})

        # Second start reuses the hosted app in-process.
        code2, body2 = self.daemon.start_app(self.mod_name, port)
        self.assertEqual(code2, 200)
        self.assertTrue(body2["reused"])

        # Stop frees the port cleanly without stopping the daemon itself.
        self.daemon.stop_port(port)
        self.assertNotIn(str(port), self.daemon.health()["apps"])

    def test_stale_daemon_refuses_new_start_after_deploy(self):
        os.utime(self.deployed, (os.path.getmtime(self.deployed) + 10, os.path.getmtime(self.deployed) + 10))
        code, _ = self.daemon.start_app(self.mod_name, _free_port())
        self.assertEqual(code, 409)

    def test_replace_waits_for_write_then_loads_new_app_code(self):
        name = "_deploy_daemon_app"
        package = os.path.join(self.tmp, name)
        os.makedirs(package)
        open(os.path.join(package, "__init__.py"), "w").close()
        source = os.path.join(package, "__main__.py")
        static = os.path.join(self.tmp, "deployed-static")
        os.makedirs(static)

        def write_version(version):
            with open(source, "w") as f:
                f.write("from relay.httpd import App\n"
                        "def build(dev=False):\n"
                        "    app = App(%r, dev=dev)\n"
                        "    app.get('/api/version')(lambda q: {'version': %r})\n"
                        "    return app\n" % (static, version))

        write_version("old")
        sys.path.insert(0, self.tmp)
        self.addCleanup(lambda: sys.path.remove(self.tmp))
        self.addCleanup(lambda: (sys.modules.pop(name, None), sys.modules.pop(name + ".__main__", None)))
        port = _free_port()
        code, _ = self.daemon.start_app(name, port)
        self.assertEqual(code, 200)
        self.addCleanup(lambda: self.daemon.stop_port(port))
        old = self.daemon._hosted[port]["app"]
        with old._quiet:
            old._writes += 1
        write_version("new code")
        os.utime(source, (os.path.getmtime(source) + 10, os.path.getmtime(source) + 10))
        os.utime(self.deployed, (os.path.getmtime(self.deployed) + 10, os.path.getmtime(self.deployed) + 10))
        released = threading.Event()

        def finish_write():
            time.sleep(0.15)
            with old._quiet:
                old._writes -= 1
                old._quiet.notify_all()
            released.set()

        worker = threading.Thread(target=finish_write)
        worker.start()
        code, body = self.daemon.replace_app(name, port)
        worker.join(2)
        self.assertTrue(released.is_set())
        self.assertEqual(code, 200, body)
        self.assertIsNot(self.daemon._hosted[port]["app"], old)
        self.assertEqual(self.daemon._hosted[port]["app"].gets["/api/version"]({}), {"version": "new code"})

    def test_replace_refuses_key_when_reopen_hook_fails(self):
        port = _free_port()
        self.assertEqual(self.daemon.start_app(self.mod_name, port)[0], 200)
        self.addCleanup(lambda: self.daemon.stop_port(port))
        old = self.daemon._hosted[port]["app"]
        old.reopened(lambda: (_ for _ in ()).throw(RuntimeError("still writing")))
        code, _ = self.daemon.replace_app(self.mod_name, port)
        self.assertEqual(code, 409)
        self.assertIs(self.daemon._hosted[port]["app"], old)
        self.assertIsNone(old.key)


if __name__ == "__main__":
    unittest.main()
