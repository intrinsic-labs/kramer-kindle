"""The model on this device. With llama-server installed the model stays
loaded between continuations (llamaserver.py); without it, each one starts
llama-completion afresh (oneshot.py)."""
from __future__ import annotations

import os
import threading
from typing import List, Optional

from . import Engine, EngineError
from .llamaserver import READ_BATCH, LlamaServer
from .oneshot import END_MARKS, OneShotEngine

# llama.cpp's server switches these on by itself: the loom says what it wants for each, every time.
OFF = {"top_p": 1.0, "top_k": 0, "min_p": 0.0, "repeat_penalty": 1.0, "frequency_penalty": 0.0, "presence_penalty": 0.0}
NAMES = {"repetition_penalty": "repeat_penalty"}
SAMPLERS = ["penalties", "top_k", "top_p", "min_p", "temperature"]
_server: Optional[LlamaServer] = None      # one for the whole program: a second model in memory would not fit
_lock = threading.Lock()


def label(model: str) -> str:
    return os.path.basename(model).split(".gguf")[0].split("-q")[0].split("-Q")[0]


def reading(progress) -> str:
    """What to show before the first word: how much of the story the model has read
    (about half a second a token on the Kindle; what it read last time is not read again)."""
    if not isinstance(progress, dict):
        return ""
    new = (progress.get("total") or 0) - (progress.get("cache") or 0)
    done = (progress.get("processed") or 0) - (progress.get("cache") or 0)
    return "(reading the story: %d of %d tokens)" % (max(done, 0), new) if new > READ_BATCH else ""


class LocalEngine(Engine):
    def __init__(self, binary: str, model: str, context_tokens: int = 768, cache: str = "",
                 server: str = "", server_flags: Optional[List[str]] = None, **_):
        self.model, self.context_tokens = model, context_tokens
        self.name = label(model)
        self.server_binary = server or os.path.join(os.path.dirname(binary), "llama-server")
        self.server_flags = server_flags or []
        self._oneshot = OneShotEngine(binary, model, context_tokens, cache)
        self._stopped = False

    def _server(self) -> Optional[LlamaServer]:
        global _server
        if not os.path.exists(self.server_binary):
            return None
        if _server is None or _server.binary != self.server_binary or _server.flags != self.server_flags:
            if _server is not None:
                _server.stop()
            _server = LlamaServer(self.server_binary, flags=self.server_flags)
        return _server

    def ready(self) -> None:
        """Starts loading the model behind the screen, so the first Generate does not wait for all of it."""
        def load() -> None:
            try:
                with _lock:
                    server = self._server()
                    if server is not None:
                        server.launch(self.model, self.context_tokens)
            except EngineError:
                pass      # said again, to a person, when they generate
        threading.Thread(target=load, daemon=True).start()

    def _hold(self) -> bool:
        """Takes the model server for this continuation, unless Stop is pressed while waiting."""
        while not _lock.acquire(timeout=0.5):
            if self._stopped:
                return False
        return True

    def complete(self, prompt: str, tokens: int, sampling: dict, seed: int, on_text=None) -> str:
        if not self._hold():
            return ""
        try:
            server = self._server()
            if server is not None and not self._stopped:
                server.launch(self.model, self.context_tokens)
        finally:
            _lock.release()
        if self._stopped:
            return ""                          # stopped while waiting for the model
        if server is None:
            return self._oneshot.complete(prompt, tokens, sampling, seed, on_text)
        # The load is waited for without holding the server, so Stop and a change of model are answered at once.
        if not server.wait_ready(lambda seconds: on_text and on_text("(loading the model: %d s)" % seconds),
                                 lambda: self._stopped) or not self._hold():
            return ""
        try:
            body = dict(OFF, prompt=prompt, n_predict=tokens, seed=seed, cache_prompt=True, samplers=SAMPLERS,
                        return_progress=True)
            for key, value in sampling.items():
                body[NAMES.get(key, key)] = value
            text = ""
            for piece in server.stream(body):
                text += piece.get("content") or ""
                if on_text and not piece.get("stop"):
                    on_text(text or reading(piece.get("prompt_progress")))
                if self._stopped:
                    break
        finally:
            _lock.release()
        for mark in END_MARKS:
            text = text.split(mark)[0]
        return text

    def branches(self, prompt: str, count: int, tokens: int, sampling: dict, on_text=None):
        self._stopped = False
        return super().branches(prompt, count, tokens, sampling, on_text)

    def cancel(self) -> None:
        self._stopped = True
        self._oneshot.cancel()
        if _server is not None:
            _server.hang_up()

    def close(self) -> None:
        self.cancel()
        with _lock:                            # never under a continuation: Stop above ends it
            if _server is not None:
                _server.stop()

    def drop(self) -> None:
        self._stopped = True
        self._oneshot.cancel()
        if _server is not None:
            _server.kill()
