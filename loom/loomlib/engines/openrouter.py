"""Models on openrouter.ai. The key lives in a file on this device (KEY_FILE)
or in $OPENROUTER_API_KEY; it is read when needed and never written to the
config or shown.

A loom wants the text carried on, not answered. Base models are sent the
story as a raw prompt (/completions), which their hosts continue as it
stands. Every other model is tuned to answer: sent a raw prompt, many come
back empty, repeat the story or talk about it (tried on all of DeepSeek,
Kimi and Qwen, November 2026), so they are asked, as a chat, to carry the
text on and say nothing else (in the
loom's words, or the reader's own system prompt when that is on). `style`
in the config forces one way or the other: auto | raw | chat.

A request a model refuses for a setting it will not take is sent again
without that setting, or with the thinking it insists on (thinking.py)."""
from __future__ import annotations

import os
import queue
import random
import threading
from typing import Iterator, Optional

from . import Engine, EngineError, catalog, thinking
from .refusal import refusal
from .. import busy, sysprompt

KEY_FILE = os.path.expanduser("~/.config/loom/openrouter.key")
STYLES = ("auto", "raw", "chat")
CARRY_ON = ("You are a text continuation engine inside a writing tool. The user message is the text so far. "
            "Reply with the words that come next, picking up exactly where it stops, in the same voice, tense, "
            "style and formatting. Reply with the continuation only: no preface, no quotation marks around it, "
            "no commentary, and none of the given text repeated. Stop when you run out of room, even mid-sentence.")


def read_key(key_file: str = KEY_FILE) -> str:
    key = os.environ.get("OPENROUTER_API_KEY", "").strip()
    if key:
        return key
    try:
        with open(os.path.expanduser(key_file), encoding="utf-8") as f:
            return f.read().strip()
    except OSError:
        return ""


def joined(prompt: str, text: str) -> str:
    """A chat model's continuation, with the space a raw continuation would have begun with."""
    text = text.strip("\n")
    if prompt and text and not prompt[-1].isspace() and not text[0].isspace() and (text[0].isalnum() or text[0] in "\"“'(["):
        if prompt[-1].isalnum() or prompt[-1] in ",.;:!?)]\"”'":
            return " " + text
    return text


class OpenRouterEngine(Engine):
    def __init__(self, model: str = "", key_file: str = KEY_FILE, timeout: int = 60, style: str = "auto",
                 system_on: bool = False, effort: str = thinking.LEAST, **_):
        self.model, self.key_file, self.timeout = model, key_file, timeout
        self.style = style if style in STYLES else "auto"
        self.name = model.split("/")[-1] or "openrouter"
        self.system_on = bool(system_on)
        self.effort = effort if effort in thinking.LADDER else thinking.LEAST
        self._stopped = False
        self._must_think = False      # learned from a refusal, when the model list did not say
        self._dropped: set = set()    # settings this model refused, left out from then on

    def system(self) -> str:
        """What a chat model is told first: the reader's own prompt when it is on and written, else the loom's."""
        return (sysprompt.read() if self.system_on else "") or CARRY_ON

    def way(self, wait: bool = False) -> str:
        """raw or chat, for this model. Writing may wait for the model list (it says which); a screen does not."""
        if self.style != "auto":
            return self.style
        known = catalog.find(self.model, wait)
        if known is None:
            return "raw"
        return "raw" if known["raw"] and known.get("base") else "chat"

    def body(self, prompt: str, tokens: int, sampling: dict, seed: int, room: int = 1) -> tuple:
        """(path, body). Only the settings this model lists are sent: some refuse the rest.
        room: how many times the usual allowance a model that must think gets for it."""
        known = catalog.find(self.model, wait=True)
        takes = set(known["params"]) if known else None
        body = {"model": self.model, "max_tokens": tokens}
        for key, value in dict(sampling, seed=seed).items():
            if (takes is None or key in takes) and key not in self._dropped:
                body[key] = value
        if self.way(wait=True) == "raw":
            return "/completions", dict(body, prompt=prompt)
        think, extra = thinking.request((known or {}).get("thinks"), takes is None or "reasoning" in takes, self._must_think,
                                        thinking.LEAST if "effort" in self._dropped else self.effort)
        if think is not None and "reasoning" not in self._dropped:
            body["reasoning"] = think
        body["max_tokens"] = tokens + extra * room
        return "/chat/completions", dict(body, messages=[{"role": "system", "content": self.system() + (thinking.length(tokens) if extra else "")},
                                                         {"role": "user", "content": prompt}])

    def _adjust(self, err: EngineError, body: dict) -> bool:
        """Whether a refusal named something this loom can send differently; it is then sent again."""
        if err.code not in (400, 422):
            return False
        said = str(err)
        if "reasoning" in body and thinking.refused(err):
            if self.effort != thinking.LEAST and "effort" not in self._dropped:
                self._dropped.add("effort")        # not at the effort chosen in settings: its least, then
            elif body["reasoning"].get("effort") == "none" and not self._must_think:
                self._must_think = True            # it will not have thinking switched off
            else:
                self._dropped.add("reasoning")     # nor at the effort asked: leave it to the model
            return True
        named = [k for k in body if k in catalog.USED and k != "reasoning" and k in said]
        if "temperature" in named and "top_p" in named:
            named = ["top_p"]                      # some take one or the other, not both
        self._dropped.update(named)
        return bool(named)

    def complete(self, prompt: str, tokens: int, sampling: dict, seed: int, on_text=None) -> str:
        key = read_key(self.key_file)
        if not key:
            raise EngineError("There is no OpenRouter key on this Kindle yet.", "No key")
        if not self.model:
            raise EngineError("No OpenRouter model is chosen: More, then Model.", "No model")
        room, emptied = 1, False
        for last in (False, False, False, True):
            path, body = self.body(prompt, tokens, sampling, seed, room)
            try:
                with busy.working():
                    reply = catalog.wire.ask("POST", path, body, key, self.timeout)
            except EngineError as err:
                if last or not self._adjust(err, body):
                    raise
                continue
            text, cut = self._text(reply, path, prompt)
            if body["max_tokens"] != tokens:
                text = thinking.trimmed(text, tokens)
            if text or last or emptied:
                return text
            emptied = True                         # nothing came: a host's hiccup, asked once more
            if cut and body["max_tokens"] != tokens:
                room *= 4                          # or it thought the whole allowance away: with more room
        return ""

    @staticmethod
    def _text(reply: dict, path: str, prompt: str) -> tuple:
        """(the words, whether the answer was cut off for length)."""
        try:
            choice = reply["choices"][0]
            if choice.get("error"):
                raise refusal(choice["error"].get("code") or 502, choice["error"])    # the host failed mid-answer
            cut = choice.get("finish_reason") == "length"
            if path == "/completions":
                return choice.get("text") or "", cut
            return joined(prompt, (choice.get("message") or {}).get("content") or ""), cut
        except (KeyError, IndexError, AttributeError, TypeError):
            raise EngineError("OpenRouter sent an answer in a shape this loom does not know.", "Unreadable answer")

    def branches(self, prompt: str, count: int, tokens: int, sampling: dict, on_text=None) -> Iterator[str]:
        """All at once: each is its own request, and they come back in the order they finish."""
        self._stopped = False
        done: queue.Queue = queue.Queue()

        def one() -> None:
            try:
                done.put(self.complete(prompt, tokens, sampling, random.randrange(1, 2 ** 31)))
            except EngineError as err:
                done.put(err)
            except Exception as err:           # whatever it was, the reader below must not wait for ever
                done.put(EngineError("The request failed: %s." % (err or type(err).__name__), "Loom fault"))
        for _ in range(count):
            threading.Thread(target=one, daemon=True).start()
        failed: Optional[EngineError] = None
        got = 0
        for _ in range(count):
            result = None
            while result is None:
                if self._stopped:
                    return                     # Stop does not wait for the answers still on their way
                try:
                    result = done.get(timeout=0.5)
                except queue.Empty:
                    pass
            if isinstance(result, EngineError):
                failed = result
            else:
                got += 1
                yield result
        if failed is not None and not got:
            raise failed
        if failed is not None:             # the ones that came are kept; the reader is still told
            raise EngineError(str(failed), "%d of %d failed: %s" % (count - got, count, failed.title or "error"), failed.code)

    def cancel(self) -> None:
        self._stopped = True
