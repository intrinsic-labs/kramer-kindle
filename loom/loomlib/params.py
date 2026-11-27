"""The knobs a person can turn, in the order the settings screen shows them.
Each has the value that means "leave it to the model" (off), where there is one.
The names are the ones OpenRouter and llama.cpp both use."""
from __future__ import annotations

from typing import List, Optional

TOKENS = [4, 8, 12, 16, 24, 32, 48, 64, 96, 128, 192, 256]
CONTEXT = [200, 400, 600, 800, 1200, 1600, 2400, 3200, 4800, 8000, 16000]


class Knob:
    def __init__(self, key: str, label: str, low: float, high: float, step: float = 0, default: float = 0,
                 off: Optional[float] = None, ladder: Optional[List[int]] = None, hint: str = "", sampler: bool = True):
        self.key, self.label, self.low, self.high, self.step = key, label, low, high, step
        self.default, self.off, self.ladder, self.hint, self.sampler = default, off, ladder, hint, sampler
        self.whole = ladder is not None or float(step).is_integer()

    def clean(self, value) -> float:
        try:
            value = float(value)
        except (TypeError, ValueError):
            value = self.default
        value = max(self.low, min(self.high, value))
        return int(round(value)) if self.whole else round(value, 2)

    def turned(self, value, up: bool) -> float:
        value = self.clean(value)
        if self.ladder:
            rungs = self.ladder
            at = min(range(len(rungs)), key=lambda i: abs(rungs[i] - value))
            return rungs[max(0, min(len(rungs) - 1, at + (1 if up else -1)))]
        return self.clean(value + (self.step if up else -self.step))

    def shown(self, value) -> str:
        value = self.clean(value)
        if self.off is not None and value == self.off:
            return "off"
        return str(value) if self.whole else ("%.2f" % value).rstrip("0").rstrip(".")


KNOBS = [
    Knob("branches", "Branches per Generate", 1, 8, 1, 3, sampler=False),
    Knob("tokens", "Length of each", 4, 256, default=8, ladder=TOKENS, hint="tokens", sampler=False),
    Knob("context_chars", "Story the model sees", 200, 16000, default=800, ladder=CONTEXT, hint="characters", sampler=False),
    Knob("temperature", "Temperature", 0, 2, 0.1, 0.9, hint="higher is wilder"),
    Knob("top_p", "Top P", 0.05, 1, 0.05, 0.95, off=1, hint="keeps the likeliest words adding up to this"),
    Knob("top_k", "Top K", 0, 200, 10, 40, off=0, hint="keeps this many of the likeliest words"),
    Knob("min_p", "Min P", 0, 0.5, 0.01, 0.05, off=0, hint="drops words this unlikely next to the best"),
    Knob("repetition_penalty", "Repetition penalty", 1, 2, 0.05, 1, off=1),
    Knob("frequency_penalty", "Frequency penalty", -2, 2, 0.1, 0, off=0),
    Knob("presence_penalty", "Presence penalty", -2, 2, 0.1, 0, off=0),
]
BY_KEY = {k.key: k for k in KNOBS}
DEFAULTS = {k.key: k.default for k in KNOBS}


def sampling(settings: dict) -> dict:
    """The sampler settings that are switched on, cleaned: what an engine is handed."""
    out = {}
    for knob in KNOBS:
        if knob.sampler:
            value = knob.clean(settings.get(knob.key, knob.default))
            if knob.off is None or value != knob.off:
                out[knob.key] = value
    return out
