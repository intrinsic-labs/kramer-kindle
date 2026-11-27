"""A model somewhere else, behind an OpenAI-compatible /v1/completions URL
(a llama.cpp server on another machine, for instance). The key, if the server
wants one, is read from an environment variable and never stored here."""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.request

from . import Engine, EngineError


class RemoteEngine(Engine):
    def __init__(self, url: str, model: str = "", api_key_env: str = "LOOM_API_KEY", timeout: int = 120):
        self.url, self.model, self.api_key_env, self.timeout = url, model, api_key_env, timeout
        self.name = model or "remote"

    def complete(self, prompt: str, tokens: int, sampling: dict, seed: int, on_text=None) -> str:
        if not self.url:
            raise EngineError("no remote URL set (remote.url in the config)")
        body = dict(sampling, prompt=prompt, max_tokens=tokens, seed=seed)
        if self.model:
            body["model"] = self.model
        headers = {"Content-Type": "application/json"}
        key = os.environ.get(self.api_key_env, "")
        if key:
            headers["Authorization"] = "Bearer " + key
        request = urllib.request.Request(self.url, json.dumps(body).encode(), headers)
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                return json.load(response)["choices"][0]["text"]
        except (urllib.error.URLError, OSError, KeyError, IndexError, ValueError) as err:
            raise EngineError("remote model: %s" % err)
