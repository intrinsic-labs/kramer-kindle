"""Shared Kindle helper daemon: hosts multiple touch-app helpers in one
persistent Python process so opening an app skips the 2-3s Python cold start.

Listens on 127.0.0.1:8376 (loopback only, zero idle wakeups, authenticated by
a per-boot secret in /tmp/klinux-relayd.key, API-only — never serves static
files or wildcard CORS):
  GET /api/health                              -> {"ok": true, "pid": ..., "apps": {...}}
  GET /api/start?app=<name>&port=<p>&start=<s> -> mount or reopen <name> on <p>
  GET /api/signal?port=<p>                     -> act on /tmp/relay-<p>.want (open/shut)
  GET /api/stop?port=<p>                       -> close <p>'s listener without stopping other apps
  GET /api/replace?app=<name>&port=<p>         -> drain an old retained app, then unload it
"""
from __future__ import annotations

import hmac
import importlib
import json
import os
import sys
import threading
from urllib.parse import parse_qsl, urlsplit

from .httpd import App, _SocketServer, _handler, _read, uptime

DAEMON_PORT = int(os.environ.get("RELAY_DAEMON_PORT", "8376"))
DEPLOYED = os.environ.get("RELAY_DEPLOYED", "/var/lib/klinux/deployed")
# Stored outside /tmp/relay-*.pid so per-port helper sweeps never touch daemon metadata.
PID_FILE = os.environ.get("RELAY_DAEMON_PID", "/tmp/klinux-relayd.pid")
KEY_FILE = os.environ.get("RELAY_DAEMON_KEY", "/tmp/klinux-relayd.key")
APPS_ROOT = os.environ.get("RELAY_APPS_ROOT", os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def _mtime(path: str) -> float:
    try:
        return os.path.getmtime(path)
    except OSError:
        return 0.0


def _valid_log_path(path: str) -> bool:
    if not path:
        return True
    norm = os.path.normpath(path)
    return norm.startswith("/tmp/klinux-") and norm.endswith(".log") and "/" not in norm[len("/tmp/"):]


def _installed_app(name: str, apps_root: str) -> bool:
    if not name or not name.isidentifier() or name.startswith("_") or name in ("relay", "kit", "home"):
        return False
    return os.path.isfile(os.path.join(apps_root, name, "__main__.py"))


class Daemon:
    def __init__(self, deployed: str = DEPLOYED, apps_root: str = APPS_ROOT, allow_unlisted: bool = False):
        self._deployed = deployed
        self._apps_root = apps_root
        self._allow_unlisted = allow_unlisted
        self._boot_deployed = _mtime(deployed)
        self._lock = threading.Lock()
        self._hosted: dict = {}      # port -> {"name", "app", "server", "wake", "stop_watch"}

    def stale(self) -> bool:
        return _mtime(self._deployed) > self._boot_deployed

    def start_app(self, name: str, port: int, start: str = "", log_path: str = "", refreshed: bool = False) -> tuple:
        if not name or not name.isidentifier() or port <= 0 or port > 65535:
            return 400, {"error": "invalid app or port"}
        if not self._allow_unlisted and not _installed_app(name, self._apps_root):
            return 400, {"error": "unknown app"}
        if not _valid_log_path(log_path):
            return 400, {"error": "invalid log path"}
        if self.stale() and not refreshed:
            return 409, {"error": "daemon predates deploy"}
        with self._lock:
            slot = self._hosted.get(port)
            if slot is not None and slot["name"] == name:
                reused = True
            else:
                reused = False
        if reused:
            if start:
                os.environ["RELAY_START"] = start
            slot["wake"].set()
            return 200, {"ok": True, "reused": True, "port": port}

        os.environ["RELAY_START"] = start
        mod = importlib.import_module(name + ".__main__")
        app = mod.build(dev=False)
        try:
            app.write_marker = "/tmp/relay-%d.writing" % port
            want = "/tmp/relay-%d.want" % port
            app._launch = _read(want).partition(" ")[2] or None
            server = _SocketServer(("127.0.0.1", port), _handler(app))
        except OSError:
            app.dispose()
            return 409, {"error": "port taken"}
        except Exception:
            app.dispose()
            raise
        app._write_key()
        try:
            with open("/tmp/relay-%d.pid" % port, "w") as f:
                f.write(str(os.getpid()))
        except OSError:
            pass

        # Give each hosted app the same serialized intent/retry watcher as App.serve().
        wake = threading.Event()
        stop_watch = threading.Event()
        app._wake = wake

        def watch():
            while not stop_watch.is_set():
                wake.wait()
                wake.clear()
                if stop_watch.is_set():
                    return
                w = _read(want)
                if w:
                    app.follow(w)
                elif app.key is None:
                    app.reopen()

        watch_thread = threading.Thread(target=watch, daemon=True)
        watch_thread.start()
        with self._lock:
            self._hosted[port] = {
                "name": name, "app": app, "server": server,
                "wake": wake, "stop_watch": stop_watch, "watch_thread": watch_thread,
            }
        threading.Thread(target=server.serve_forever, daemon=True).start()
        line = "%.2f ready on %d (daemon)\n" % (uptime(), port)
        if log_path:
            try:
                with open(log_path, "a", encoding="utf-8") as f:
                    f.write(line)
            except OSError:
                pass
        print("%s: %s" % (name, line.strip()), flush=True)
        return 200, {"ok": True, "reused": False, "port": port}

    def replace_app(self, name: str, port: int, log_path: str = "") -> tuple:
        """Fence and settle the retained app before loading its deployed Python."""
        if not _valid_log_path(log_path):
            return 400, {"error": "invalid log path"}
        with self._lock:
            slot = self._hosted.get(port)
        if slot is None or slot["name"] != name:
            return 409, {"error": "helper changed"}
        if not slot["app"].reopen():
            return 409, {"error": "pending writes or reopen hook"}
        self.stop_port(port)
        for module in list(sys.modules):
            if module == name or module.startswith(name + "."):
                del sys.modules[module]
        importlib.invalidate_caches()
        return self.start_app(name, port, log_path=log_path, refreshed=True)

    def signal_port(self, port: int) -> tuple:
        with self._lock:
            slot = self._hosted.get(port)
        if slot is None:
            return 404, {"error": "not hosted"}
        slot["wake"].set()
        return 200, {"ok": True}

    def stop_port(self, port: int) -> tuple:
        with self._lock:
            slot = self._hosted.pop(port, None)
        if slot is None:
            return 200, {"ok": True, "stopped": False}
        slot["stop_watch"].set()
        slot["wake"].set()
        slot["watch_thread"].join(timeout=2.0)
        slot["server"].close()
        try:
            slot["app"].close(settle=2)
        except Exception:
            pass
        slot["app"].dispose()
        for suffix in (".pid", ".want", ".safe", ".guard"):
            try:
                os.remove("/tmp/relay-%d%s" % (port, suffix))
            except OSError:
                pass
        return 200, {"ok": True, "stopped": True}

    def health(self) -> dict:
        with self._lock:
            apps = {str(p): s["name"] for p, s in self._hosted.items()}
        return {"ok": True, "pid": os.getpid(), "stale": self.stale(), "apps": apps}


def _control_handler(daemon: Daemon, secret: str):
    """Minimal API-only control handler: no static files, no wildcard CORS, X-Relay-Key required."""

    class ControlHandler:
        def _send(self, code: int, body: dict):
            raw = json.dumps(body).encode("utf-8")
            head = (
                "HTTP/1.1 %d %s\r\n"
                "Content-Type: application/json\r\n"
                "Content-Length: %d\r\n"
                "Connection: close\r\n\r\n"
                % (code, "OK" if code == 200 else "Error", len(raw))
            ).encode("iso-8859-1")
            self.close_connection = True
            self.wfile.write(head + raw)

        def do_GET(self):
            got = self.headers.get("x-relay-key", "")
            if not hmac.compare_digest(got, secret):
                return self._send(403, {"error": "forbidden"})
            parts = urlsplit(self.path)
            q = dict(parse_qsl(parts.query))
            if parts.path == "/api/health":
                return self._send(200, daemon.health())
            if parts.path == "/api/start":
                try:
                    port = int(q.get("port") or 0)
                except ValueError:
                    return self._send(400, {"error": "invalid port"})
                code, body = daemon.start_app(q.get("app", ""), port, q.get("start", ""), q.get("log", ""))
                return self._send(code, body)
            if parts.path == "/api/signal":
                try:
                    port = int(q.get("port") or 0)
                except ValueError:
                    return self._send(400, {"error": "invalid port"})
                code, body = daemon.signal_port(port)
                return self._send(code, body)
            if parts.path == "/api/stop":
                try:
                    port = int(q.get("port") or 0)
                except ValueError:
                    return self._send(400, {"error": "invalid port"})
                code, body = daemon.stop_port(port)
                return self._send(code, body)
            if parts.path == "/api/replace":
                try:
                    port = int(q.get("port") or 0)
                except ValueError:
                    return self._send(400, {"error": "invalid port"})
                code, body = daemon.replace_app(q.get("app", ""), port, q.get("log", ""))
                return self._send(code, body)
            return self._send(404, {"error": "not found"})

        def do_POST(self):
            return self._send(405, {"error": "method not allowed"})

    return ControlHandler


def _write_secret(path: str) -> str:
    secret = os.urandom(18).hex()
    part = path + ".part"
    fd = os.open(part, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(secret)
    os.replace(part, path)
    return secret


def main() -> None:
    daemon = Daemon()
    secret = _write_secret(KEY_FILE)
    server = _SocketServer(("127.0.0.1", DAEMON_PORT), _control_handler(daemon, secret))
    try:
        with open(PID_FILE, "w") as f:
            f.write(str(os.getpid()))
    except OSError:
        pass
    print("%.2f relay daemon ready on %d" % (uptime(), DAEMON_PORT), flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
