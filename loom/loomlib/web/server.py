"""HTTP for the touch loom. Listens on this device only (127.0.0.1)."""
from __future__ import annotations

import json
import os
import signal
from urllib.parse import parse_qs, urlsplit
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from ..panel import Panel
from .service import Service

STATIC = os.path.join(os.path.dirname(__file__), "static")
TYPES = {".html": "text/html", ".js": "application/javascript", ".css": "text/css", ".ttf": "font/ttf"}
PORT = 8377
PANEL = os.environ.get("LOOM_PANEL", "/dev/input/event2")      # the touch panel, read only


def handler_for(service: Service):
    class Handler(BaseHTTPRequestHandler):
        def _send(self, code: int, body: bytes, kind: str) -> None:
            self.send_response(code)
            self.send_header("Content-Type", kind + "; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            # The Kindle app loads the page from a file, which makes these
            # cross-origin requests. The server only listens on 127.0.0.1.
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            self.wfile.write(body)

        def _json(self, data) -> None:
            self._send(200, json.dumps(data).encode(), "application/json")

        def do_GET(self) -> None:
            url = urlsplit(self.path)
            path = url.path
            asked = parse_qs(url.query)
            if path == "/api/state":
                if asked.get("wait"):
                    return self._json(service.wait(int(asked.get("have", ["0"])[0] or 0)))
                return self._json(service.reader())
            if path == "/api/below":
                return self._json(service.below())
            if path == "/api/settings":
                return self._json(service.settings())
            if path == "/api/system":
                return self._json(service.system())
            if path == "/api/map":
                return self._json(service.tree_map())
            if path == "/api/trees":
                return self._json(service.trees())
            if path == "/api/notes":
                return self._json(service.notes())
            if path == "/api/hold":
                return self._json(self.server.panel.wait(20) if getattr(self.server, "panel", None) else {})
            if path == "/api/models":
                return self._json(service.model_list(asked.get("group", [""])[0]))
            if path == "/api/model":
                return self._json(service.model_card(asked.get("id", [""])[0]))
            name = "index.html" if path == "/" else os.path.basename(path)
            full = os.path.join(STATIC, name)
            if not os.path.isfile(full):
                return self._send(404, b"not found", "text/plain")
            with open(full, "rb") as f:
                self._send(200, f.read(), TYPES.get(os.path.splitext(name)[1], "text/plain"))

        def do_POST(self) -> None:
            if not self.path.startswith("/api/do/"):
                return self._send(404, b"not found", "text/plain")
            length = int(self.headers.get("Content-Length") or 0)
            try:
                body = json.loads(self.rfile.read(length) or b"{}")
            except ValueError:
                body = {}
            self._json(service.do(self.path[len("/api/do/"):], body))

        def log_message(self, *args) -> None:
            pass

    return Handler


def serve(session, port: int = PORT) -> None:
    service = Service(session)
    server = ThreadingHTTPServer(("127.0.0.1", port), handler_for(service))
    server.daemon_threads = True
    server.panel = Panel(PANEL)          # a held finger is read from the touch panel (panel.py)
    server.panel.start()
    try:
        with open("/tmp/relay-%d.pid" % port, "w") as f:      # the launcher and power/keeper.sh stop it by this
            f.write(str(os.getpid()))
    except OSError:
        pass

    def leave(*_) -> None:
        service.leave()            # the model server is ours to stop, and at once: the next helper wants the port
        os._exit(0)
    def retire(*_) -> None:
        if service.retire():
            with open("/tmp/relay-%d.safe" % port, "w") as f:
                f.write(str(os.getpid()))

    def resume(*_) -> None:
        try:
            os.remove("/tmp/relay-%d.safe" % port)
        except FileNotFoundError:
            pass
        service.resume()  # discard the old fence before admitting generation again

    signal.signal(signal.SIGUSR1, retire)
    signal.signal(signal.SIGUSR2, resume)
    signal.signal(signal.SIGTERM, leave)
    with open("/tmp/relay-%d.guard" % port, "w") as f:
        f.write(str(os.getpid()))
    print("touch loom on http://127.0.0.1:%d" % port, flush=True)
    service.begin()                # the model loads once the page can already be answered
    try:
        server.timeout = None
        while True:
            server.handle_request()
    except KeyboardInterrupt:
        leave()
