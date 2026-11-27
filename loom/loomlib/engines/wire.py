"""The line to openrouter.ai: a few HTTPS connections kept open (a fresh one
costs seconds of handshake on a Kindle), and a failure to find or reach the
site tried again, since the Kindle's radio dozes and wakes. A connection kept
longer than IDLE_FOR is let go unused: by then the site or a sleeping Kindle has
usually dropped it, and writing into a dead one can wait out the whole timeout.
One that fails anyway is not counted as a try: the next goes on a fresh line."""
from __future__ import annotations

import http.client
import json
import socket
import threading
import time
from typing import List, Optional, Tuple

from . import EngineError
from .. import busy
from .refusal import refusal

HOST = "openrouter.ai"
BASE = "/api/v1"
TRIES = 3
IDLE_FOR = 30          # seconds a kept connection may wait for its next request


class Wire:
    def __init__(self, host: str = HOST, keep: int = 4):
        self.host, self.keep = host, keep
        self._idle: List[Tuple[http.client.HTTPSConnection, float]] = []      # (connection, when it was last used)
        self._lock = threading.Lock()

    def _take(self, timeout: int):
        stale = []
        try:
            with self._lock:
                while self._idle:
                    conn, used = self._idle.pop()
                    if time.monotonic() - used > IDLE_FOR:
                        stale.append(conn)
                        continue
                    if conn.sock is not None:
                        conn.sock.settimeout(timeout)
                    return conn, True
        finally:
            for conn in stale:
                conn.close()
        return http.client.HTTPSConnection(self.host, timeout=timeout), False

    def _give(self, conn) -> None:
        with self._lock:
            if len(self._idle) < self.keep:
                self._idle.append((conn, time.monotonic()))
                return
        conn.close()

    def ask(self, method: str, path: str, body=None, key: str = "", timeout: int = 60) -> dict:
        """The answer as JSON. Raises EngineError with OpenRouter's own words when it refuses."""
        headers = {"Content-Type": "application/json", "X-OpenRouter-Title": "kindle loom", "X-Title": "kindle loom"}
        if key:
            headers["Authorization"] = "Bearer " + key
        data = json.dumps(body).encode() if body is not None else None
        last: Optional[Exception] = None
        busy.touch()
        tries = 0
        while tries < TRIES:
            conn, kept = self._take(timeout)
            try:
                conn.request(method, BASE + path, data, headers)
                reply = conn.getresponse()
                raw = reply.read()
            except (OSError, http.client.HTTPException) as err:
                conn.close()
                last = err
                if isinstance(err, socket.timeout):
                    break                      # it may be writing still: asking again would pay twice
                if kept:
                    continue                   # a kept line the site had dropped: not a try, the pool only shrinks
                tries += 1
                if tries < TRIES:
                    time.sleep(2)              # the name was not found or the site not reached: the radio may be waking
                continue
            if reply.will_close:
                conn.close()
            else:
                self._give(conn)
            return self._read(reply.status, raw)
        raise EngineError("OpenRouter can't be reached (%s). Is Wi-Fi on?" % _why(last), "No connection")

    @staticmethod
    def _read(status: int, raw: bytes) -> dict:
        try:
            data = json.loads(raw or b"null")
        except ValueError:
            data = None
        error = data.get("error") if isinstance(data, dict) else None
        if status >= 400 or error:
            raise refusal(status, error)
        if not isinstance(data, dict):
            raise EngineError("OpenRouter sent an answer that is not JSON.", "Unreadable answer")
        return data


def _why(err: Optional[Exception]) -> str:
    if isinstance(err, socket.gaierror):
        return "its name could not be looked up"
    if isinstance(err, socket.timeout):
        return "no answer in time"
    return str(err) or type(err).__name__
