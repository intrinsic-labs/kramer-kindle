"""Settings, read from ~/.config/loom/config.json over these defaults."""
from __future__ import annotations

import copy
import json
import os

from . import params, store

PATH = os.environ.get("LOOM_CONFIG") or os.path.expanduser("~/.config/loom/config.json")

DEFAULTS = {
    "engine": "local",            # local | openrouter | remote | fake
    # branches, tokens, context_chars and the sampler settings are added below, from params.py
    "local": {
        "binary": "/mnt/us/klinux/bin/llama-completion",      # llama-server is looked for beside it
        "model": "/mnt/us/klinux/models/smollm2-135m-q4_k_m.gguf",
        "models_dir": "/mnt/us/klinux/models",
        "context_tokens": 768,
        "cache": "/tmp/loom-prompt.cache",
        "server_flags": [],       # extra llama-server flags, for trying things on the device
    },
    "openrouter": {               # openrouter.ai; the key is in key_file, not here
        "model": "",
        "key_file": "~/.config/loom/openrouter.key",
        "timeout": 60,
        "style": "auto",          # auto | raw | chat: see engines/openrouter.py
        "effort": "least",        # how hard chat models think: least, or an effort (engines/thinking.py)
        "recent": [],
        "system_on": False,       # send the reader's own system prompt (sysprompt.py) to chat models
    },
    "remote": {                   # any OpenAI-compatible /v1/completions endpoint
        "url": "",
        "model": "",
        "api_key_env": "LOOM_API_KEY",
        "timeout": 120,
    },
}
DEFAULTS.update(params.DEFAULTS)


def _merge(base: dict, over: dict) -> dict:
    out = copy.deepcopy(base)          # never the defaults themselves: settings are changed in place
    for key, value in over.items():
        out[key] = _merge(base[key], value) if isinstance(value, dict) and isinstance(base.get(key), dict) else value
    return out


problem = ""      # set when the file could not be read: the loom says so once, on its first screen


def load() -> dict:
    """The settings. A file that is not settings is moved aside (config.json.bad) and the defaults used."""
    global problem
    try:
        with open(PATH, encoding="utf-8") as f:
            held = json.load(f)
        if not isinstance(held, dict):
            raise ValueError("not an object")
        return _merge(DEFAULTS, held)
    except FileNotFoundError:
        return _merge(DEFAULTS, {})
    except (OSError, ValueError, KeyError, TypeError) as err:
        aside = store.set_aside(PATH)
        problem = "The settings could not be read (%s)%s; the loom's own are used." % (
            type(err).__name__, ", kept as %s" % os.path.basename(aside) if aside else "")
        return _merge(DEFAULTS, {})


def save(settings: dict) -> None:
    os.makedirs(os.path.dirname(PATH), exist_ok=True)
    with open(PATH + ".new", "w", encoding="utf-8") as f:
        json.dump(settings, f, indent=2)
    os.replace(PATH + ".new", PATH)       # whole or not at all: a dead battery mid-write must not empty it
