"""llama.cpp's server, kept running so the model is read from storage once and
stays in memory, and so a prompt that grows is only read where it is new (the
server keeps the last prompt's state). One model at a time: asking for another
stops the server and starts it again."""
from __future__ import annotations

import http.client
import json
import os
import socket
import subprocess
import time
from typing import Callable, Iterator, List, Optional

from . import EngineError, spawn

STARTS_IN = 240          # seconds a model may take to load on a Kindle
READ_BATCH = 32          # tokens read at a time, so reading a long prompt reports how far it is


def free_port() -> int:
    """A port no one is listening on now. Each start takes a new one, so a server
    left by someone else (another loom, one that was killed) is never taken for ours."""
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


class LlamaServer:
    def __init__(self, binary: str, port: int = 0, flags: Optional[List[str]] = None, log: str = "/tmp/loom-llama.log"):
        self.binary, self.flags, self.log = binary, list(flags or []), log
        self.fixed_port = self.port = port         # 0: a free one at each start
        self.model = ""
        self._proc: Optional[subprocess.Popen] = None
        self._talking: Optional[http.client.HTTPConnection] = None
        self._began = 0.0

    # the process -----------------------------------------------------------
    def running(self) -> bool:
        proc = self._proc
        return proc is not None and proc.poll() is None

    def stop(self) -> None:
        self.hang_up()
        proc, self._proc, self.model = self._proc, None, ""
        if proc is not None:
            proc.terminate()
            try:
                proc.wait(10)
            except subprocess.TimeoutExpired:
                proc.kill()

    def kill(self) -> None:
        """Ends the server at once, waiting for nothing: the loom is closing."""
        proc, self._proc, self.model = self._proc, None, ""
        if proc is not None and proc.poll() is None:
            proc.kill()

    def launch(self, model: str, context_tokens: int) -> None:
        """Starts the server on `model`, unless it is already on it (loaded or loading). Returns at once."""
        if self.running() and self.model == model:
            return
        self.stop()
        for needed in (self.binary, model):
            if not os.path.exists(needed):
                raise EngineError("missing: %s" % needed)
        self.port = self.fixed_port or free_port()
        cmd = [self.binary, "-m", model, "--host", "127.0.0.1", "--port", str(self.port), "-c", str(context_tokens),
               "-t", "1", "-np", "1", "--no-webui", "-cram", "0", "-b", str(READ_BATCH)] + self.flags
        with open(self.log, "ab") as log:
            self._proc = spawn.popen(cmd, stdout=log, stderr=log, stdin=subprocess.DEVNULL)
        self.model, self._began = model, time.time()

    def wait_ready(self, waiting: Callable[[int], None] = lambda seconds: None,
                   stopped: Callable[[], bool] = lambda: False) -> bool:
        """True once the model answers. False when `stopped()` comes true first: the model goes on loading."""
        while True:
            proc = self._proc
            if proc is None:
                raise EngineError("the model was put down while it loaded")
            if proc.poll() is not None:
                if self._proc is proc:
                    self._proc, self.model = None, ""
                raise EngineError("the model would not load (exit %s): see %s" % (proc.returncode, self.log))
            if self._healthy():
                return True
            if stopped():
                return False
            if time.time() - self._began > STARTS_IN:
                self.stop()
                raise EngineError("the model took too long to load")
            waiting(int(time.time() - self._began))
            time.sleep(1)

    def start(self, model: str, context_tokens: int, waiting: Callable[[int], None] = lambda seconds: None) -> None:
        """Has `model` loaded and answering when it returns."""
        self.launch(model, context_tokens)
        self.wait_ready(waiting)

    def _healthy(self) -> bool:
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        try:
            conn.request("GET", "/health")
            return conn.getresponse().status == 200
        except (OSError, http.client.HTTPException):
            return False
        finally:
            conn.close()

    # asking ----------------------------------------------------------------
    def stream(self, body: dict, timeout: int = 900) -> Iterator[dict]:
        """POSTs to /completion and yields each piece as it is written."""
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=timeout)
        self._talking = conn
        try:
            conn.request("POST", "/completion", json.dumps(dict(body, stream=True)).encode(),
                         {"Content-Type": "application/json"})
            reply = conn.getresponse()
            if reply.status != 200:
                try:
                    said = json.loads(reply.read())["error"]["message"]
                except (ValueError, KeyError, TypeError):
                    said = "HTTP %d" % reply.status
                raise EngineError("the model on this Kindle: %s" % said)
            for line in reply:
                if line.startswith(b"data: "):
                    try:
                        yield json.loads(line[6:])
                    except ValueError:
                        continue
        except (OSError, http.client.HTTPException, ValueError, AttributeError) as err:   # AttributeError: http.client, when the line is cut under it
            if self._talking is not conn:      # hung up on purpose: Stop was pressed
                return
            raise EngineError("the model on this Kindle stopped answering (%s)" % (err or type(err).__name__))
        finally:
            if self._talking is conn:
                self._talking = None
            conn.close()

    def hang_up(self) -> None:
        """Ends the answer being read; the server stops writing when the line drops."""
        conn, self._talking = self._talking, None
        if conn is not None:
            try:
                conn.sock and conn.sock.shutdown(2)
            except OSError:
                pass
            conn.close()
