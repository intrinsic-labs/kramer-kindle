"""The local server every touch app runs: static files for the page and JSON
routes for its data. Listens on this device only. Each start writes a fresh
key into the page's folder (key.js); a request without it is refused, so a web
page opened in the Kindle's browser can't drive an app. `dev=True` is for a
desktop browser: it serves the page over HTTP too and asks for no key.

A helper may be kept between launches (device/launcher/webapp.sh). What the
app is doing is written to /tmp/relay-<port>.want ("open <launch>" or "shut")
by the launcher and the keeper (power/helpers.sh), who then send SIGUSR1; one
thread acts on it, one change at a time. Shut (the app has left the screen):
every request is refused from that moment and the `closing` hooks run (the app
locks its token) before pending writes are awaited and the `closed` hooks run. Opened again: the `reopened` hooks run (the app locks again),
and only then is a new key written, so the page that has just opened can do
nothing before the helper is back where a fresh one starts."""
from __future__ import annotations

import base64
import hashlib
import json
import os
import signal
import socket
import sys
import threading
import time
from typing import Callable, Dict
from urllib.parse import parse_qs, urlsplit

from .upstream import UpstreamError

_PHRASES = {200: "OK", 400: "Bad Request", 403: "Forbidden", 404: "Not Found", 500: "Internal Server Error", 502: "Bad Gateway"}


class _Headers(dict):
    """Case-insensitive header mapping (matches http.server's headers.get)."""

    def get(self, key, default=None):
        return super().get(key.lower(), default)


class _SocketServer:
    """Minimal threaded loopback HTTP server without importing http.server/email/ssl."""

    def __init__(self, addr, handler_cls):
        self.handler_cls = handler_cls
        self._stopped = False
        self._done = threading.Event()
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            sock.bind(addr)
            sock.listen(16)
        except OSError:
            sock.close()
            raise
        self._sock = sock
        self._addr = sock.getsockname()

    def close(self) -> None:
        self._stopped = True
        try:
            self._sock.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
        # Wake a thread blocked in accept() on Linux so the fd is released promptly.
        try:
            waker = socket.create_connection(self._addr, timeout=0.5)
            waker.close()
        except OSError:
            pass
        try:
            self._sock.close()
        except OSError:
            pass
        self._done.wait(2.0)

    def _serve_conn(self, conn) -> None:
        conn.settimeout(30)
        rfile = conn.makefile("rb")
        wfile = conn.makefile("wb")
        try:
            while True:
                line = rfile.readline(65537)
                if not line:
                    break
                parts = line.decode("iso-8859-1").strip().split()
                if len(parts) < 2:
                    break
                method, target = parts[0], parts[1]
                version = parts[2] if len(parts) > 2 else "HTTP/1.0"
                headers = _Headers()
                cl_count = 0
                bad_framing = 0
                while True:
                    hline = rfile.readline(65537)
                    if not hline or hline in (b"\r\n", b"\n"):
                        break
                    name, sep, val = hline.decode("iso-8859-1").partition(":")
                    if sep:
                        k, v = name.strip().lower(), val.strip()
                        if k == "transfer-encoding":
                            bad_framing = 501
                        elif k == "content-length":
                            cl_count += 1
                            if cl_count > 1:
                                bad_framing = 400
                        headers[k] = v
                h = self.handler_cls.__new__(self.handler_cls)
                h.path, h.headers, h.rfile, h.wfile = target, headers, rfile, wfile
                h.close_connection = (version != "HTTP/1.1") or (headers.get("connection", "").lower() == "close")
                h._status, h._out_headers = 200, []
                if bad_framing:
                    h.close_connection = True
                    h._send(bad_framing, {"error": "invalid framing"})
                else:
                    cl_raw = headers.get("content-length")
                    cl = 0
                    if cl_raw is not None:
                        try:
                            cl = int(cl_raw)
                            if cl < 0 or cl > 8 * 1024 * 1024:
                                raise ValueError
                        except ValueError:
                            h.close_connection = True
                            h._send(400, {"error": "bad Content-Length"})
                            wfile.flush()
                            break
                    if method == "GET":
                        if cl > 0:
                            rfile.read(cl)
                        h.do_GET()
                    elif method == "POST":
                        h.do_POST()
                    else:
                        if cl > 0:
                            rfile.read(cl)
                        h._send(404, {"error": "method not allowed"})
                wfile.flush()
                if h.close_connection:
                    break
        except (OSError, ValueError):
            pass
        finally:
            for f in (wfile, rfile, conn):
                try:
                    f.close()
                except OSError:
                    pass

    def serve_forever(self) -> None:
        try:
            while not self._stopped:
                try:
                    conn, _ = self._sock.accept()
                except OSError:
                    if self._stopped:
                        return
                    raise
                if self._stopped:
                    try:
                        conn.close()
                    except OSError:
                        pass
                    return
                threading.Thread(target=self._serve_conn, args=(conn,), daemon=True).start()
        finally:
            self._done.set()

class Blob:
    """A route's answer that is not JSON: a picture's bytes and their type."""

    def __init__(self, body: bytes, ctype: str):
        self.body, self.ctype = body, ctype


TYPES = {".html": "text/html", ".js": "application/javascript", ".css": "text/css", ".png": "image/png", ".svg": "image/svg+xml", ".ttf": "font/ttf"}


def _new_key() -> str:
    return base64.urlsafe_b64encode(os.urandom(18)).decode()      # not `secrets`: its imports cost launch time


def uptime() -> float:
    """Seconds since the Kindle started: the clock the launch log is kept in (webapp.sh)."""
    try:
        with open("/proc/uptime") as f:
            return float(f.read().split()[0])
    except (OSError, ValueError, IndexError):
        return time.monotonic()


def build_of(app_dir: str) -> str:
    """This helper and page as deployed: a hash of the app's own code (its .py files and its page),
    taken at start. Whatever was kept by another build (the shelf on disk, the page's stored copies)
    is from views of another shape and is never drawn (shelf.py, kit.js)."""
    h = hashlib.sha1()
    for root, dirs, files in sorted(os.walk(app_dir)):
        dirs[:] = sorted(d for d in dirs if d not in ("tests", "__pycache__"))
        for name in sorted(files):
            if name.endswith((".py", ".js", ".css", ".html")) and name not in ("key.js", "build.js"):
                h.update(name.encode())
                with open(os.path.join(root, name), "rb") as f:
                    h.update(f.read())
    return h.hexdigest()[:12]


class App:
    def __init__(self, static_dir: str, dev: bool = False):
        self.static_dir, self.dev = static_dir, dev
        self.build = ""      # mark_build(): the app's code as deployed, for what is kept across launches
        self.key = _new_key()
        self._reopened: list = []
        self._closed: list = []
        self._closing: list = []
        self._disposed: list = []
        self.shut, self._launch = False, None      # the app is off the screen; the open last acted on
        self._writes, self._quiet = 0, threading.Condition()     # writes being handled now
        self.write_marker = ""
        self._wake = None
        self.request = threading.local()     # .rid: the id the page gave the write being handled
        self.gets: Dict[str, Callable[[dict], object]] = {}
        self.posts: Dict[str, Callable[[dict, dict], object]] = {}

    def get(self, path: str):
        def add(fn):
            self.gets[path] = fn
            return fn
        return add

    def post(self, path: str):
        def add(fn):
            self.posts[path] = fn
            return fn
        return add

    def mark_build(self) -> str:
        """Takes this build's stamp (build_of) and writes it where the page reads it first (build.js),
        so the page's stored copies are checked against it before the helper has answered anything.
        It stays when the app closes (key.js goes); bin/deploy removes it, so a page opened after a
        deploy, before its new helper has started, has no stamp and draws nothing it kept.
        Reuses an existing build.js when it is strictly newer than every source file (stat only)."""
        app_dir = os.path.dirname(os.path.abspath(self.static_dir))
        path = os.path.join(self.static_dir, "build.js")
        cached = self._cached_build(app_dir, path)
        if cached:
            self.build = cached
            return self.build
        self.build = build_of(app_dir)
        try:
            with open(path + ".part", "w", encoding="utf-8") as f:
                f.write("var RELAY_BUILD = %s;\n" % json.dumps(self.build))
            os.replace(path + ".part", path)
        except OSError:      # a page that cannot read it draws nothing kept: slower, never wrong
            pass
        return self.build

    @staticmethod
    def _cached_build(app_dir: str, path: str) -> str:
        try:
            btime = os.path.getmtime(path)
            with open(path, encoding="utf-8") as f:
                text = f.read().strip()
            prefix = 'var RELAY_BUILD = "'
            if not (text.startswith(prefix) and text.endswith('";')):
                return ""
            stamp = text[len(prefix):-2]
            if len(stamp) != 12:
                return ""
            for root, dirs, files in os.walk(app_dir):
                dirs[:] = [d for d in dirs if d not in ("tests", "__pycache__")]
                for name in files:
                    if name.endswith((".py", ".js", ".css", ".html")) and name not in ("key.js", "build.js"):
                        if os.path.getmtime(os.path.join(root, name)) >= btime:
                            return ""
            return stamp
        except OSError:
            return ""

    def reopened(self, fn: Callable[[], None]):
        """fn() runs each time the app is opened again on this helper, before the page gets a key."""
        self._reopened.append(fn)
        return fn

    def closing(self, fn: Callable[[], None]):
        """fn() runs as soon as requests are refused, before waiting for in-flight writes."""
        self._closing.append(fn)
        return fn

    def closed(self, fn: Callable[[], None]):
        """fn() runs each time the app leaves the screen, after every request has started being refused."""
        self._closed.append(fn)
        return fn

    def on_dispose(self, fn: Callable[[], None]):
        """fn() runs only when a daemon-hosted app is permanently unloaded (stops background workers)."""
        self._disposed.append(fn)
        return fn

    def dispose(self) -> None:
        for hook in self._disposed:
            try:
                hook()
            except Exception:
                pass

    def _settle(self, settle: float) -> bool:
        with self._quiet:
            return self._quiet.wait_for(lambda: self._writes == 0, timeout=settle)

    def close(self, settle: float = 10) -> None:
        """The app left the screen. Nothing is served from here until it is opened again (a new key);
        closing hooks run immediately. A write still being handled is waited for (up to `settle` s),
        then closed hooks run. One hook failing never skips the next."""
        self.key, self.shut = None, True
        try:
            os.remove(os.path.join(self.static_dir, "key.js"))
        except OSError:
            pass
        for fn in self._closing:
            try:
                fn()
            except Exception as err:
                print("%.2f closing hook failed: %s" % (uptime(), err or type(err).__name__), file=sys.stderr, flush=True)
        self._settle(settle)
        for fn in self._closed:
            try:
                fn()
            except Exception as err:
                print("%.2f close hook failed: %s" % (uptime(), err or type(err).__name__), file=sys.stderr, flush=True)
        print("%.2f closed" % uptime(), flush=True)

    def follow(self, want: str) -> None:
        """Acts on what the launcher or keeper wrote: "shut", or "open <launch>" (once per launch)."""
        word, _, launch = want.strip().partition(" ")
        if word == "shut" and not self.shut:
            self.close()
        elif word == "open" and launch and (launch != self._launch or self.key is None):
            self._launch = launch
            self.reopen()

    def reopen(self, settle: float = 10) -> bool:
        """The app was opened again (SIGUSR1). From here every request is refused until
        the new key is written. A write still being handled finishes first, so nothing
        it sets (the app: a passcode entered just before Close) outlives the hooks. A write
        that takes longer than `settle` seconds, or a hook that fails, leaves no key: the
        page waits. The last write wakes the watcher to retry the current open intent."""
        self.key, self.shut = None, False
        quiet = self._settle(settle)
        try:
            if not quiet:
                raise TimeoutError("a write still running")
            for fn in self._reopened:
                fn()
        except Exception as err:
            print("%.2f reopen failed: %s" % (uptime(), err or type(err).__name__), file=sys.stderr, flush=True)
            return False
        self.key = _new_key()
        self._write_key()
        print("%.2f reopened" % uptime(), flush=True)
        return True

    def _watch(self, wake: int, want: str) -> None:
        while True:
            os.read(wake, 64)      # every signal sent meanwhile is answered by one look
            try:
                self.follow(_read(want))
            except Exception as err:
                print("%.2f %s: %s" % (uptime(), want, err or type(err).__name__), file=sys.stderr, flush=True)

    def _write_key(self) -> None:
        # RELAY_START is for checking a screen without tapping to it: RELAY_START=shop
        text = "var RELAY_KEY = %s;\nvar RELAY_START = %s;\n" % (json.dumps(self.key), json.dumps(os.environ.get("RELAY_START", "")))
        path = os.path.join(self.static_dir, "key.js")
        with open(path + ".part", "w", encoding="utf-8") as f:     # whole or not at all: the page may read it any moment
            f.write(text)
        os.replace(path + ".part", path)

    def serve(self, port: int) -> None:
        # The port first: a second copy started by mistake stops here, before it can
        # overwrite the key the page holds or the pid the first is found by.
        self.write_marker = "/tmp/relay-%d.writing" % port
        server = _SocketServer(("127.0.0.1", port), _handler(self))
        want = "/tmp/relay-%d.want" % port
        self._launch = _read(want).partition(" ")[2] or None     # the launch that started this copy
        wake_r, wake_w = os.pipe()
        self._wake = wake_w
        os.set_blocking(wake_w, False)
        # The handler only wakes the thread below: a second signal arriving while the first is being
        # acted on cannot start a second change halfway through the first.
        signal.signal(signal.SIGUSR1, lambda signum, frame: _poke(wake_w))
        threading.Thread(target=self._watch, args=(wake_r, want), daemon=True).start()
        self._write_key()
        with open("/tmp/relay-%d.pid" % port, "w") as f:  # the launcher and the keeper find this copy by it
            f.write(str(os.getpid()))
        print("%.2f ready on %d" % (uptime(), port), flush=True)
        server.serve_forever()


def _read(path: str) -> str:
    try:
        with open(path, encoding="utf-8") as f:
            return f.read().strip()
    except OSError:
        return ""


def _poke(fd: int) -> None:
    try:
        os.write(fd, b"!")
    except OSError:      # the pipe is full: the thread has a wake-up waiting already
        pass


def _handler(app: App):
    class Handler:
        def send_response(self, code: int) -> None:
            self._status = code
            self._out_headers = []

        def send_header(self, name: str, value: str) -> None:
            self._out_headers.append("%s: %s\r\n" % (name, value))

        def end_headers(self) -> None:
            phrase = _PHRASES.get(self._status, "")
            head = "HTTP/1.1 %d %s\r\n%s\r\n" % (self._status, phrase, "".join(self._out_headers))
            self.wfile.write(head.encode("iso-8859-1"))
            self.wfile.flush()

        def _send(self, code: int, data) -> None:
            blob = isinstance(data, Blob)
            body = data.body if blob else json.dumps(data).encode()
            self.send_response(code)
            self.send_header("Content-Type", data.ctype if blob else "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "max-age=86400" if blob else "no-store")
            self.send_header("Access-Control-Allow-Origin", "*")  # the page is a file
            try:      # the headers go out first, flushed by end_headers: the page may be gone by then too
                self.end_headers()
                self.wfile.write(body)
            except (BrokenPipeError, ConnectionResetError):      # the page gave up on it (a catch-up it no longer wants): nothing to say, nor log
                self.close_connection = True

        def _run(self, routes: dict, *args) -> None:
            url = urlsplit(self.path)
            query = {k: v[0] for k, v in parse_qs(url.query).items()}
            if url.path not in routes:
                return self._send(404, {"error": "no such route"})
            if query.pop("k", "") != app.key and not app.dev:
                return self._send(403, {"error": "This page is out of date. Close the app and open it again."})
            try:
                self._send(200, routes[url.path](query, *args))
            except UpstreamError as err:
                self._send(err.status, {"error": str(err), "code": err.body.get("code"),
                                        **({"recorded": err.body["recorded"]} if err.body.get("recorded") else {})})
            except Exception as err:      # answered, never dropped: a dropped answer reads as "not started yet"
                self._send(500, {"error": "The app's helper hit an error (%s). Nothing more was sent." % type(err).__name__, "code": "helper"})

        def do_GET(self) -> None:
            path = urlsplit(self.path).path
            if path.startswith("/api/"):
                return self._run(app.gets)
            if not app.dev:  # on the Kindle the page is opened from its folder
                return self._send(404, {"error": "not found"})
            name = "index.html" if path == "/" else path.lstrip("/")
            # The shared language has a nested icons/ directory. Resolve within
            # the static root, including symlinks, before opening any dev asset.
            root = os.path.realpath(app.static_dir)
            full = os.path.realpath(os.path.join(root, name))
            if not full.startswith(root + os.sep):
                return self._send(404, {"error": "not found"})
            if not os.path.isfile(full):
                return self._send(404, {"error": "not found"})
            with open(full, "rb") as f:
                body = f.read()
            self.send_response(200)
            self.send_header("Content-Type", TYPES.get(os.path.splitext(name)[1], "text/plain") + "; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_POST(self) -> None:
            length = int(self.headers.get("Content-Length") or 0)
            try:
                body = json.loads(self.rfile.read(length) or b"{}")
            except ValueError:
                body = {}
            body = body if isinstance(body, dict) else {}
            app.request.rid, app.request.n = "".join(c for c in str(body.pop("rid", "")) if c.isalnum())[:24], 0
            with app._quiet:      # counted before its key is looked at: a reopen either waits for it or refuses it
                app._writes += 1
                if app.write_marker:
                    try:
                        with open(app.write_marker, "w") as f:
                            f.write(str(os.getpid()))
                    except OSError:
                        pass
            try:
                self._run(app.posts, body)
            finally:
                with app._quiet:
                    app._writes -= 1
                    if not app._writes and app.write_marker:
                        try:
                            os.remove(app.write_marker)
                        except OSError:
                            pass
                    app._quiet.notify_all()
                    # A reopen may have timed out waiting for this write. Retry
                    # through the single watcher, using its latest open/shut intent.
                    if not app._writes and not app.shut and app.key is None and app._wake is not None:
                        _poke(app._wake)

        def log_message(self, *args) -> None:
            pass

    return Handler
