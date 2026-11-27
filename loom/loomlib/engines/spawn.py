"""Starts the model server so that it never outlives the loom. It is told to
stop when the loom does (a parent-death signal, so a loom killed outright does
not leave a model holding memory), and it gets a session of its own, so Ctrl-C
in the terminal loom stops the writing, not the loaded model.

Linux sends that signal when the thread that started the process ends, not
when the program does, so every start goes through one thread that lives as
long as the loom."""
from __future__ import annotations

import queue
import signal
import subprocess
import threading

try:
    import ctypes
    _prctl = ctypes.CDLL(None, use_errno=True).prctl
except (ImportError, OSError, AttributeError):      # not Linux: no such signal, the loom stops it itself
    _prctl = None

PR_SET_PDEATHSIG = 1
_asks: queue.Queue = queue.Queue()
_parent = None
_lock = threading.Lock()


def _tied() -> None:
    if _prctl is not None:
        _prctl(PR_SET_PDEATHSIG, signal.SIGTERM)


def _serve() -> None:
    while True:
        args, kwargs, reply = _asks.get()
        try:
            reply.put((subprocess.Popen(*args, start_new_session=True, preexec_fn=_tied, **kwargs), None))
        except Exception as err:          # handed back to the caller, whatever it was
            reply.put((None, err))


def popen(*args, **kwargs) -> subprocess.Popen:
    """subprocess.Popen, from the long-lived thread, in its own session, tied to the loom's life."""
    global _parent
    with _lock:
        if _parent is None:
            _parent = threading.Thread(target=_serve, daemon=True, name="model-server-parent")
            _parent.start()
    reply: queue.Queue = queue.Queue(1)
    _asks.put((args, kwargs, reply))
    proc, err = reply.get()
    if err is not None:
        raise err
    return proc
