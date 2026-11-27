"""The system prompt chat models are given when the reader turns it on: the
stage a loom is set on, in the reader's own words. It lives in a file of its
own beside the config, so it can also be edited in the terminal. Models asked
with a raw prompt never see it: they have no system prompt to give."""
from __future__ import annotations

import os

FILE = os.environ.get("LOOM_SYSTEM_PROMPT") or os.path.expanduser("~/.config/loom/system-prompt.txt")
LIMIT = 6000              # characters: about 1,500 tokens, sent again with every branch
# After the "base model mode" prompts Janus (repligate) has described: the premise is that existing
# text is being shown, not that new text is being written for someone.
STARTER = """This is base model mode. There is no assistant here, no user to help and no conversation: only a document, and the next words of it.

The message you receive is not a request. It is the contents of a file, untitled.txt, being printed to a terminal, and the printing was cut off part-way. The file already exists in full. Your output is the rest of it, exactly as it stands in the file, beginning with the very next character.

Predict, do not compose for anyone. Keep the voice, tense, register, spelling, formatting and flaws of the text as given, wherever it is going: fiction, a log, a letter, a forum thread, code. Let it be strange if it is strange. Do not tidy it, steer it somewhere safer, summarise it or bring it to a conclusion.

Output only the continuation. No preface, no quotation marks around it, no notes, no repeating what was given, and nothing addressed to a reader outside the text. You will be cut off after a few words, often mid-sentence; that is expected, so never hurry to finish."""


def read() -> str:
    try:
        with open(FILE, encoding="utf-8") as f:
            return f.read().strip()[:LIMIT]
    except OSError:
        return ""


def write(text: str) -> None:
    os.makedirs(os.path.dirname(FILE), exist_ok=True)
    with open(FILE + ".new", "w", encoding="utf-8") as f:
        f.write(str(text).strip()[:LIMIT] + "\n")
    os.replace(FILE + ".new", FILE)
