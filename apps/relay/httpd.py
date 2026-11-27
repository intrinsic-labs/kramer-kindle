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
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Callable, Dict
from urllib.parse import parse_qs, urlsplit

from .upstream import UpstreamError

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
        deploy, before its new helper has started, has no stamp and draws nothing it kept."""
        self.build = build_of(os.path.dirname(os.path.abspath(self.static_dir)))
        path = os.path.join(self.static_dir, "build.js")
        try:
            with open(path + ".part", "w", encoding="utf-8") as f:
                f.write("var RELAY_BUILD = %s;\n" % json.dumps(self.build))
            os.replace(path + ".part", path)
        except OSError:      # a page that cannot read it draws nothing kept: slower, never wrong
            pass
        return self.build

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
        server = ThreadingHTTPServer(("127.0.0.1", port), _handler(self))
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
    class Handler(BaseHTTPRequestHandler):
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
