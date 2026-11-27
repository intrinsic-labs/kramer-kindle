"""OpenRouter's list of models, kept on this device. The list on disk is shown
at once whatever its age (the picker never waits for the network once it has
been read), and a copy older than half a day is fetched again behind the
screen. Each entry is cut down to what the loom uses."""
from __future__ import annotations

import json
import os
import re
import threading
import time
from typing import List, Optional

from . import EngineError
from . import thinking
from .wire import Wire

CACHE = os.path.expanduser("~/.cache/loom/openrouter-models-5.json")
FRESH_FOR = 12 * 3600
COMPLETIONS, CHAT = "/api/v1/completions", "/api/v1/chat/completions"
USED = ("temperature", "top_p", "top_k", "min_p", "repetition_penalty", "frequency_penalty", "presence_penalty",
        "seed", "reasoning")      # the settings the loom sends, of all a model lists
_held: Optional[List[dict]] = None
_fetching = threading.Lock()
wire = Wire()


def _per_million(price) -> float:
    try:
        return round(float(price) * 1e6, 3)
    except (TypeError, ValueError):
        return 0.0


def is_base(m: dict) -> bool:
    """A model trained only to continue text (no instruction or chat tuning). OpenRouter has no field
    for it, so this goes by the name: "base" as a word, on a model that takes a raw prompt."""
    named = ("%s %s" % (m.get("id") or "", m.get("name") or "")).lower()
    return bool(re.search(r"(^|[^a-z])base([^a-z]|$)", named)) and not re.search(r"instruct|chat", named)


def slim(m: dict) -> Optional[dict]:
    ways = m.get("endpoints") or [COMPLETIONS, CHAT]
    if COMPLETIONS not in ways and CHAT not in ways:
        return None
    price = m.get("pricing") or {}
    return {"id": m["id"], "name": m.get("name") or m["id"], "ctx": m.get("context_length") or 0,
            "in": _per_million(price.get("prompt")), "out": _per_million(price.get("completion")),
            "open": bool(m.get("hugging_face_id")),          # open weights: hosts run these on the raw prompt
            "raw": COMPLETIONS in ways, "made": m.get("created") or 0,
            "base": COMPLETIONS in ways and is_base(m),
            "params": [p for p in m.get("supported_parameters") or [] if p in USED],
            "thinks": thinking.slim(m.get("reasoning")),
            "about": about(m)}


def about(m: dict) -> dict:
    """What OpenRouter says of a model beyond its price, for the page that describes it."""
    built, host = m.get("architecture") or {}, m.get("top_provider") or {}
    return {"says": " ".join(str(m.get("description") or "").split()), "weights": m.get("hugging_face_id") or "",
            "max_out": host.get("max_completion_tokens") or 0, "moderated": bool(host.get("is_moderated")),
            "cutoff": m.get("knowledge_cutoff") or "", "leaves": m.get("expiration_date") or "",
            "reads": [x for x in built.get("input_modalities") or [] if isinstance(x, str)],
            "tokenizer": built.get("tokenizer") or "", "chat": CHAT in (m.get("endpoints") or [CHAT])}


def _fetch() -> List[dict]:
    listed = wire.ask("GET", "/models", timeout=60).get("data") or []
    models = [s for s in (slim(m) for m in listed if isinstance(m, dict) and m.get("id")) if s]
    if not models:
        raise EngineError("OpenRouter sent an empty model list")
    return sorted(models, key=lambda m: m["id"])


def _store(models: List[dict]) -> None:
    global _held
    _held = models
    try:
        os.makedirs(os.path.dirname(CACHE), exist_ok=True)
        with open(CACHE + ".new", "w", encoding="utf-8") as f:
            json.dump(models, f)
        os.replace(CACHE + ".new", CACHE)
    except OSError:
        pass


def _refresh() -> None:
    if not _fetching.acquire(blocking=False):
        return
    try:
        _store(_fetch())
    except EngineError:
        pass          # the copy in hand stands
    finally:
        _fetching.release()


def age() -> float:
    try:
        return time.time() - os.path.getmtime(CACHE)
    except OSError:
        return float("inf")


def models() -> List[dict]:
    """The list: from memory, else from disk, else fetched now (the only time anyone waits)."""
    global _held
    if _held is None:
        try:
            with open(CACHE, encoding="utf-8") as f:
                _held = json.load(f)
        except (OSError, ValueError):
            _held = None
    if _held is None:
        with _fetching:
            if _held is None:
                _store(_fetch())
    elif age() > FRESH_FOR:
        threading.Thread(target=_refresh, daemon=True).start()
    return _held or []


def warm() -> None:
    """Reads the list behind the screen, so the picker has it when it is opened."""
    def read() -> None:
        try:
            models()
        except EngineError:
            pass
    threading.Thread(target=read, daemon=True).start()


def find(model: str, wait: bool = False) -> Optional[dict]:
    """The entry for a model. Unless told it may wait, only if the list is already in hand."""
    if not wait and _held is None and age() == float("inf"):
        return None
    try:
        return next((m for m in models() if m["id"] == model), None)
    except EngineError:
        return None


def providers(listed: List[dict]) -> List[tuple]:
    """[(provider, how many models)], alphabetical."""
    counts: dict = {}
    for m in listed:
        maker = m["id"].split("/")[0]
        counts[maker] = counts.get(maker, 0) + 1
    return sorted(counts.items())
