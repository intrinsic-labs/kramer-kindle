"""One site on the tailnet, reached through tailscaled's local proxy. The
Kindle has no tunnel device, so nothing can connect to a tailnet address
directly. A TLS handshake costs seconds on this CPU, so the connection is kept
open and reused.

http.client (and with it ssl) and gzip are imported at the first request, not
when the helper starts: a helper answers its first screen from the shelf, and
Notes never asks the Mac at all."""
from __future__ import annotations

import json
import select
import socket
import threading
import time
from typing import Optional

PROXY = ("localhost", 1055)
IDLE_MAX = 55       # drop idle keep-alive sockets before server/NAT expiry
SLEEP_DRIFT = 5     # wall-vs-monotonic jump indicates Kindle suspend-to-RAM


def _http():
    import http.client
    return http.client


class UpstreamError(Exception):
    def __init__(self, message: str, status: int = 502, body: Optional[dict] = None):
        super().__init__(message)
        self.status, self.body = status, body or {}


def _closed(conn) -> bool:
    """Whether the other end has closed a kept connection while it sat idle (or sent
    something unasked, which is no better): it reads as ready with nothing asked."""
    sock = getattr(conn, "sock", None)
    if sock is None:        # not open yet, or closed by http.client itself: it opens a new one
        return False
    try:
        return bool(select.select([sock], [], [], 0)[0])
    except (OSError, ValueError):
        return True


class Upstream:
    def __init__(self, host: str, timeout: int = 60, proxy=PROXY, port: int = 443, tls: bool = True, idle_max: float = IDLE_MAX):
        self.host, self.timeout, self.proxy, self.port, self.tls = host, timeout, proxy, port, tls
        self.idle_max = idle_max
        self._conn = None       # an http.client connection, kept open between requests
        self._used_mono = None
        self._used_wall = None
        self._lock = threading.Lock()

    def _stale_conn(self) -> bool:
        """True if the kept connection was closed, sat idle too long, or spanned a device sleep."""
        if self._conn is None:
            return False
        if _closed(self._conn):
            return True
        if self._used_mono is None or self._used_wall is None:
            return False
        mono_dt = time.monotonic() - self._used_mono
        wall_dt = time.time() - self._used_wall
        return mono_dt > self.idle_max or abs(wall_dt - mono_dt) > SLEEP_DRIFT

    def _connect(self):
        client = _http()
        kind = client.HTTPSConnection if self.tls else client.HTTPConnection  # plain: a test server
        if self.proxy:
            conn = kind(self.proxy[0], self.proxy[1], timeout=self.timeout)
            conn.set_tunnel(self.host, self.port)
        else:
            conn = kind(self.host, self.port, timeout=self.timeout)
        return conn

    def _once(self, method: str, path: str, data: Optional[bytes], headers: dict):
        """An error raised once the request has gone out carries `sent`: the Mac may have acted on it."""
        if self._conn is None:
            self._conn = self._connect()
        try:
            self._conn.request(method, path, data, dict(headers, **{"Accept-Encoding": "gzip"}))
        except (OSError, _http().HTTPException) as err:
            if self._conn_fresh:
                err.sent = True
            raise
        finally:
            self._conn_fresh = False
        try:
            reply = self._conn.getresponse()
            raw = reply.read()
        except (OSError, _http().HTTPException) as err:
            err.sent = True
            raise
        self._used_mono = time.monotonic()
        self._used_wall = time.time()
        if reply.getheader("Content-Encoding") == "gzip":   # a fifth of the bytes over a link that stalls on big answers
            import gzip
            raw = gzip.decompress(raw)
        return reply.status, dict(reply.getheaders()), raw

    def request(self, method: str, path: str, body=None, headers: Optional[dict] = None):
        """(status, headers, bytes). A read is tried once more on a dropped
        connection. A write is tried again only when it failed on its way out on
        a connection kept from before: nothing of it reached the Mac. Once it has
        gone out it is never sent twice; the page is told it may have gone through."""
        headers = dict(headers or {})
        data = None
        if body is not None:
            data = json.dumps(body).encode()
            headers["Content-Type"] = "application/json"
        with self._lock:
            for attempt in (1, 2):
                if self._conn is not None and self._stale_conn():
                    self._conn.close()
                    self._conn = None
                    self._used_mono = self._used_wall = None
                kept = self._conn is not None
                self._conn_fresh = not kept
                try:
                    return self._once(method, path, data, headers)
                except (OSError, _http().HTTPException) as err:
                    if self._conn is not None:
                        self._conn.close()
                    self._conn = None
                    if method != "GET" and (not kept or getattr(err, "sent", False) or isinstance(err, socket.timeout)):
                        raise UpstreamError("No answer from %s (%s). It may have gone through: look before sending it again."
                                            % (self.host, err or type(err).__name__))
                    if attempt == 2:
                        raise UpstreamError("Can't reach %s (%s). Is Wi-Fi on?" % (self.host, err or type(err).__name__))

    def json(self, method: str, path: str, body=None, headers: Optional[dict] = None):
        status, _, raw = self.request(method, path, body, headers)
        try:
            data = json.loads(raw or b"null")
        except ValueError:
            data = None
        if status >= 400:
            said = data if isinstance(data, dict) else {}
            raise UpstreamError(str(said.get("error") or said.get("reason") or "HTTP %d" % status), status, said)
        return data

    def get(self, path: str):
        return self.json("GET", path)
