"""The model on this device, one llama-completion process per continuation:
what the loom falls back to where llama-server is not installed."""
from __future__ import annotations

import os
import subprocess
import tempfile
from typing import Optional

from . import Engine, EngineError

FLAGS = {"temperature": "--temp", "top_p": "--top-p", "top_k": "--top-k", "min_p": "--min-p",
         "repetition_penalty": "--repeat-penalty", "frequency_penalty": "--frequency-penalty",
         "presence_penalty": "--presence-penalty"}
OFF = {"top_p": 1, "top_k": 0, "min_p": 0}      # llama.cpp's own defaults are on: say so when the loom's are off

END_MARKS = ("[end of text]", "<|endoftext|>", "<|im_end|>")


class OneShotEngine(Engine):
    def __init__(self, binary: str, model: str, context_tokens: int = 768, cache: str = "", **_):
        self.binary, self.model, self.context_tokens = binary, model, context_tokens
        # Reading the prompt is the slow part on a Kindle (about two tokens a
        # second). The cache file keeps the model's state for the last prompt,
        # so sibling branches and the next Generate only read what is new.
        self.cache = cache
        self.name = os.path.basename(model).split("-q")[0].split(".gguf")[0]
        self._proc: Optional[subprocess.Popen] = None

    def complete(self, prompt: str, tokens: int, sampling: dict, seed: int, on_text=None) -> str:
        for needed in (self.binary, self.model):
            if not os.path.exists(needed):
                raise EngineError("missing: %s" % needed)
        # The prompt goes in a file: a story is long and full of quotes.
        with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8") as f:
            f.write(prompt)
        cmd = [self.binary, "-m", self.model, "-f", f.name, "-n", str(tokens), "-s", str(seed), "-t", "1",
               "-c", str(self.context_tokens), "-no-cnv", "--no-display-prompt",
               "--no-warmup", "-co", "off", "--simple-io"]
        for key, flag in FLAGS.items():
            if key in sampling or key in OFF:
                cmd += [flag, str(sampling.get(key, OFF.get(key)))]
        if self.cache:
            # -all saves after every run, not just the first: without it the
            # file is written once and a longer prompt is re-read every time.
            cmd += ["--prompt-cache", self.cache, "--prompt-cache-all"]
        try:
            self._proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                          stdin=subprocess.DEVNULL)
            out, _ = self._proc.communicate()
            code = self._proc.returncode
        finally:
            self._proc = None
            os.unlink(f.name)
        if code != 0:
            raise EngineError("the model stopped (exit %s)" % code)
        text = out.decode("utf-8", "replace")
        # llama.cpp announces the cache save on stdout, after the text.
        text = text.split("llama_completion:")[0].rstrip("\n")
        for mark in END_MARKS:
            text = text.split(mark)[0]
        return text

    def cancel(self) -> None:
        if self._proc is not None:
            self._proc.terminate()
