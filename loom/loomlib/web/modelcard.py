"""One model described, for the page a tap in the picker opens: who makes it,
how much it reads and costs, what OpenRouter says of it and which of the
loom's sampling settings it takes. A model file on this device gets the
little that is known of it."""
from __future__ import annotations

import os
import time
from typing import List, Optional

from .. import models as model_choice
from .. import params
from ..engines.local import label

SAYS_UP_TO = 700          # characters of description: what fits the page under the facts


def _price(per_million: float) -> str:
    return "free" if not per_million else "$%s" % ("%.3f" % per_million).rstrip("0").rstrip(".")


def _tokens(n: int) -> str:
    return "%s tokens" % format(n, ",") if n else ""


def _maker(m: dict) -> str:
    name = m.get("name") or ""
    return name.split(":", 1)[0].strip() if ":" in name else m["id"].split("/")[0]


def _asked(m: dict, about: dict) -> str:
    ways = [w for w, on in (("raw text", m.get("raw")), ("chat", about.get("chat", True))) if on]
    return " or ".join(ways)


def _takes(m: dict) -> str:
    taken = [k.label for k in params.KNOBS if k.sampler and k.key in m.get("params", [])]
    return ", ".join(taken) if taken else "none of the loom's sampling settings"


def _remote(m: dict, now: str) -> dict:
    about = m.get("about") or {}
    made = time.strftime("%b %Y", time.gmtime(m["made"])) if m.get("made") else ""
    kind = "base model" if m.get("base") else "open weights" if m.get("open") else "closed weights"
    facts = [("Made by", _maker(m)), ("Released", made), ("Kind", kind), ("Weights", about.get("weights")),
             ("Reads up to", _tokens(m.get("ctx") or 0)), ("Writes up to", _tokens(about.get("max_out") or 0)),
             ("Price in", _price(m["in"]) + ("" if not m["in"] else " per million tokens")),
             ("Price out", _price(m["out"]) + ("" if not m["out"] else " per million tokens")),
             ("Asked as", _asked(m, about)), ("Also reads", ", ".join(x for x in about.get("reads") or [] if x != "text")),
             ("Knows up to", about.get("cutoff")), ("Leaves OpenRouter", about.get("leaves")),
             ("Moderated", "yes" if about.get("moderated") else ""), ("Sampling it takes", _takes(m))]
    return {"id": m["id"], "name": m.get("name") or m["id"], "current": m["id"] == now,
            "facts": [[k, str(v)] for k, v in facts if v], "says": (about.get("says") or "")[:SAYS_UP_TO]}


def _local(path: str, settings: dict) -> dict:
    try:
        size = "%d MB" % round(os.path.getsize(path) / 1e6)
    except OSError:
        size = "file missing"
    return {"id": path, "name": label(path), "current": settings["engine"] == "local" and settings["local"]["model"] == path,
            "facts": [["Runs", "on this Kindle, no network"], ["File", os.path.basename(path)], ["Size", size],
                      ["Sampling it takes", "every setting"]],
            "says": "The first Generate loads it and reads the story, which takes a while; after that it starts at once."}


def card(settings: dict, model: str) -> Optional[dict]:
    """The page for `model` (an OpenRouter id or a model file here); None for one that is not known."""
    if model_choice.is_local(model):
        known: List[str] = [m["path"] for m in model_choice.on_device(settings)]
        return _local(model, settings) if model in known else None
    found = model_choice.catalog().find(model, wait=True)
    return _remote(found, model_choice.current(settings)) if found else None
