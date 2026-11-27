"""Where continuations come from. An engine has a `name` and
`complete(prompt, tokens, sampling, seed, on_text) -> str`: `sampling` is the
switched-on sampler settings (params.sampling), and `on_text`, when given, is
called with the text so far as it is written. `branches()` writes several
continuations of one prompt and yields each as it is finished."""
from __future__ import annotations

import random
from typing import Callable, Iterator, Optional


class EngineError(Exception):
    """Why no words came. str() is the sentence for a person; `title` is the
    short heading a screen puts above it, and `code` the HTTP status when there was one."""

    def __init__(self, message: str = "", title: str = "", code: Optional[int] = None):
        super().__init__(message)
        self.title, self.code = title, code


class Engine:
    name = ""

    def complete(self, prompt: str, tokens: int, sampling: dict, seed: int,
                 on_text: Optional[Callable[[str], None]] = None) -> str:
        raise NotImplementedError

    def branches(self, prompt: str, count: int, tokens: int, sampling: dict,
                 on_text: Optional[Callable[[int, str], None]] = None) -> Iterator[str]:
        """One after another; an engine that can write them at once overrides this."""
        for i in range(count):
            said = (lambda text, i=i: on_text(i, text)) if on_text else None
            yield self.complete(prompt, tokens, sampling, random.randrange(1, 2 ** 31), said)

    def ready(self) -> None:
        """Called when this engine is chosen: a chance to start loading."""

    def cancel(self) -> None:
        pass

    def close(self) -> None:
        """Gives back what the engine holds (a model in memory)."""

    def drop(self) -> None:
        """Gives it back at once, waiting for nothing: the loom is being closed."""


def build(settings: dict) -> Engine:
    kind = settings["engine"]
    if kind == "local":
        from .local import LocalEngine
        return LocalEngine(**settings["local"])
    if kind == "openrouter":
        from .openrouter import OpenRouterEngine
        return OpenRouterEngine(**settings["openrouter"])
    if kind == "remote":
        from .remote import RemoteEngine
        return RemoteEngine(**settings["remote"])
    if kind == "fake":
        from .fake import FakeEngine
        return FakeEngine()
    raise EngineError("unknown engine: %s" % kind)
