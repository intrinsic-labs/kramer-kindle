"""Tells the Kindle that the loom is working. While the file below is fresh,
the script beside the app (device/power/busy.sh) keeps the Kindle awake and
its Wi-Fi radio out of power saving; a minute after the last touch it gives
both back. Off a Kindle this does nothing
anyone notices."""
from __future__ import annotations

import os
import threading
import time
from contextlib import contextmanager

FLAG = os.environ.get("LOOM_BUSY_FLAG") or "/tmp/klinux-busy"
EVERY = 20


def touch() -> None:
    try:
        with open(FLAG, "w") as f:
            f.write(str(int(time.time())))
    except OSError:
        pass


@contextmanager
def working():
    """Keeps the flag fresh for as long as the block runs."""
    done = threading.Event()

    def keep() -> None:
        while not done.is_set():
            touch()
            done.wait(EVERY)
    threading.Thread(target=keep, daemon=True).start()
    try:
        yield
    finally:
        done.set()
