"""Turning the screen. The Kindle's window manager reads which way up an app
wants to be from its window's title (`..._O:R` is landscape; README, "awesome
only shows windows with a structured title"), so the helper rewrites the app's
title with xprop and the page is laid out again at its new size."""
from __future__ import annotations

import os
import subprocess

WAYS = {"U": "", "R": "_O:R"}


def title(app_id: str) -> str:
    return "L:A_N:application_PC:T_ID:" + app_id


def titles(app_id: str, to: str) -> tuple:
    """The title to set, then every title the window may have now."""
    return title(app_id) + WAYS[to], [title(app_id) + mark for mark in WAYS.values()]


def commands(app_id: str, to: str) -> list:
    wanted, now = titles(app_id, to)
    return [["xprop", "-name", held, "-f", prop, kind, "-set", prop, wanted]
            for held in now for prop, kind in (("_NET_WM_NAME", "8u"), ("WM_NAME", "8s"))]


def turn(app_id: str, to, run=subprocess.run) -> dict:
    if to not in WAYS:
        return {"turned": False}
    env = dict(os.environ, DISPLAY=os.environ.get("DISPLAY", ":0"))
    turned = False
    for command in commands(app_id, to):
        try:
            done = run(command, env=env, timeout=5, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            turned = turned or done.returncode == 0
        except (OSError, subprocess.SubprocessError):
            pass
    return {"turned": turned, "to": to}
