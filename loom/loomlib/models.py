"""Choosing which model writes: the one on this device or one on OpenRouter.
The choice is remembered in the config."""
from __future__ import annotations

import os
from typing import List, Optional

from . import config, engines, sysprompt
from .engines import thinking
from .engines.local import label

LOCAL = "local"
RAW = "raw"            # the picker's group of open-weight models that take a raw prompt
BASE = "base"          # the picker's group of base models: trained only to continue text
RECENT_KEPT = 6


def catalog():
    """OpenRouter's model list (engines/catalog.py), imported only once something asks: a loom
    writing with the model on this device starts without the OpenRouter side."""
    from .engines import catalog as listed
    return listed


def current(settings: dict) -> str:
    return settings["openrouter"]["model"] if settings["engine"] == "openrouter" else LOCAL


def on_device(settings: dict) -> List[dict]:
    """The model files on this device, the chosen one included wherever it is."""
    local = settings["local"]
    folder, chosen = local.get("models_dir") or os.path.dirname(local["model"]), local["model"]
    try:
        found = sorted(os.path.join(folder, f) for f in os.listdir(folder) if f.endswith(".gguf"))
    except OSError:
        found = []
    if chosen not in found:
        found.insert(0, chosen)
    out = []
    for path in found:
        try:
            side = "on this Kindle · %d MB" % round(os.path.getsize(path) / 1e6)
        except OSError:
            side = "on this Kindle · file missing"
        out.append({"name": label(path), "path": path, "side": side,
                    "current": settings["engine"] == "local" and path == chosen})
    return out


def taken(settings: dict) -> Optional[List[str]]:
    """The sampler settings the chosen model takes; None when every one is (or it is not known)."""
    if settings["engine"] != "openrouter":
        return None
    found = catalog().find(settings["openrouter"]["model"])
    return found["params"] if found else None


def raw_models() -> List[dict]:
    """Open-weight models OpenRouter serves on the raw-prompt endpoint, newest first."""
    return sorted((m for m in catalog().models() if m["open"] and m["raw"]), key=lambda m: -m["made"])


def base_models() -> List[dict]:
    """Models with no instruction tuning at all (catalog.is_base), newest first. OpenRouter lists few, often none."""
    return sorted((m for m in catalog().models() if m.get("base")), key=lambda m: -m["made"])


def has_key(settings: dict) -> bool:
    from .engines.openrouter import read_key
    return bool(read_key(settings["openrouter"]["key_file"]))


def recent(settings: dict) -> List[str]:
    return list(settings["openrouter"].get("recent") or [])


def is_local(model: str) -> bool:
    return model == LOCAL or model.endswith(".gguf")


def choose(session, model: str) -> None:
    """Switches the session to `model` (an OpenRouter id, LOCAL, or a model file on this device) and saves the choice."""
    settings = session.settings
    if is_local(model):
        if model != LOCAL:
            settings["local"]["model"] = model
        settings["engine"] = "local"
    else:
        remote = settings["openrouter"]
        remote["model"] = model
        remote["recent"] = ([model] + [m for m in recent(settings) if m != model])[:RECENT_KEPT]
        settings["engine"] = "openrouter"
    config.save(settings)
    session.use(engines.build(settings))
    session.engine.ready()


def style(session, to: str) -> None:
    """How OpenRouter models are asked: auto, raw or chat (anything else is left as it is)."""
    from .engines.openrouter import STYLES
    if to not in STYLES:
        return
    session.settings["openrouter"]["style"] = to
    config.save(session.settings)
    if session.settings["engine"] == "openrouter":
        session.use(engines.build(session.settings))


def system(session, on: bool, text: Optional[str] = None) -> None:
    """Turns the reader's own system prompt on or off and, given words, keeps them."""
    if text is not None:
        sysprompt.write(text)
    session.settings["openrouter"]["system_on"] = bool(on)
    config.save(session.settings)
    if session.settings["engine"] == "openrouter":
        session.use(engines.build(session.settings))


def providers() -> List[tuple]:
    return catalog().providers(catalog().models())


def by_provider(provider: str) -> List[dict]:
    return [m for m in catalog().models() if m["id"].split("/")[0] == provider]


def effort(session, to: str) -> None:
    """How hard OpenRouter chat models think before they write: least, or one of the efforts the model offers."""
    session.settings["openrouter"]["effort"] = to
    config.save(session.settings)
    if session.settings["engine"] == "openrouter":
        session.use(engines.build(session.settings))


def efforts(settings: dict) -> list:
    """The efforts to offer for the chosen model, if it is asked as a chat and thinks at all."""
    found = catalog().find(settings["openrouter"]["model"])
    if not found:
        return []
    return thinking.choices(found.get("thinks"), "reasoning" in found["params"])
