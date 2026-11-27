"""An engine that needs no model: for tests and for trying the interface."""
from __future__ import annotations

import os
import random
import time

from . import Engine
from .refusal import refusal

WORDS = ("the river and then a lantern over under slowly she he it went said turned "
         "light door water again nobody listened somewhere else , .").split(" ")


DELAY = float(os.environ.get("LOOM_FAKE_DELAY") or 0)
FAIL = os.environ.get("LOOM_FAKE_FAIL") or ""      # an HTTP status: every continuation is refused with it


class FakeEngine(Engine):
    name = "fake"

    def complete(self, prompt: str, tokens: int, sampling: dict, seed: int, on_text=None) -> str:
        if FAIL:
            raise refusal(int(FAIL), {"message": "Provider returned error", "code": int(FAIL),
                                      "metadata": {"raw": '{"error":{"message":"made-up words from the host"}}',
                                                   "provider_name": "Nowhere"}})
        rng = random.Random(hash((prompt[-40:], seed)))
        text, self._stopped = "", False
        for _ in range(tokens):
            word = rng.choice(WORDS)
            text += word if word in ",." else " " + word
            if on_text:
                on_text(text)
            if DELAY:
                time.sleep(DELAY)          # LOOM_FAKE_DELAY: seconds a word, to watch the page while it writes
            if self._stopped:
                break
        return text

    def cancel(self) -> None:
        self._stopped = True
