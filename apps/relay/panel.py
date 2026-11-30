"""A finger held on the Kindle's touch panel, seen from here.

The page cannot see one: the Kindle's browser hands a page nothing at all from a
contact that lasts half a second or more (and delays the end of a shorter one by
seconds), so a hold cannot be timed from the page's own events. The panel can
be read, though (/dev/input/event2, read only, never grabbed: the Kindle's own
software keeps it). `Finger` follows one contact; `Panel` reads the device on a
thread and answers the page's long poll (routes.py, /api/hold) with what the
finger did:

  hold  it stayed within SLOP px for HOLD seconds (reported while still down)
  drag  it moved more than SLOP px, and has now lifted (the click that follows
        a drag is not a tap: the page ignores it)

Only what happens while a poll is waiting is reported, so a gesture made on the
launcher, or before the page asked, is never delivered late."""
from __future__ import annotations

import fcntl
import os
import select
import struct
import sys
import threading
import time
from typing import List, Optional, Tuple

HOLD, SLOP = 0.5, 24                  # seconds; screen pixels
SCREEN_W, SCREEN_H = 1072, 1448       # the panel's axes are mapped to these (device/tools/touch.py)
EV_SYN, EV_KEY, EV_ABS = 0x00, 0x01, 0x03
SYN_REPORT = 0x00
ABS_MT_SLOT, ABS_MT_POSITION_X, ABS_MT_POSITION_Y, ABS_MT_TRACKING_ID = 0x2F, 0x35, 0x36, 0x39
EVENT = "llHHi"                       # struct input_event on the Kindle's 32-bit ARM
ABSINFO = "6i"

Gesture = Tuple[str, int, int]        # ("hold" | "drag", x, y) in screen pixels


class Finger:
    """One contact, from the panel's events. Positions are screen pixels (the caller scales them)."""

    def __init__(self, hold: float = HOLD, slop: int = SLOP):
        self.hold, self.slop = hold, slop
        self.slot, self.x, self.y = 0, 0, 0
        self.change = None            # what the frame being read says: the tracking id of slot 0, once it changes
        self.moves = False            # a position arrived in this frame
        self.down_at: Optional[float] = None
        self.start = (0, 0)
        self.moved = self.fired = self.crowded = False

    def event(self, now: float, kind: int, code: int, value: int) -> List[Gesture]:
        """Feed one input event; the gestures it completes (a frame is complete at SYN_REPORT)."""
        if kind == EV_ABS:
            if code == ABS_MT_SLOT:
                self.slot = value
            elif code == ABS_MT_TRACKING_ID:
                if self.slot == 0:
                    self.change = value
                elif value >= 0 and self.down_at is not None:
                    self.crowded = True                      # a second finger: not a hold, not a drag to name
            elif self.slot == 0 and code == ABS_MT_POSITION_X:
                self.x, self.moves = value, True
            elif self.slot == 0 and code == ABS_MT_POSITION_Y:
                self.y, self.moves = value, True
        elif kind == EV_SYN and code == SYN_REPORT:
            return self._frame(now)
        return []

    def _frame(self, now: float) -> List[Gesture]:
        out: List[Gesture] = []
        change, self.change = self.change, None
        moves, self.moves = self.moves, False
        if change is not None and change >= 0 and self.down_at is None:
            self.down_at, self.start = now, (self.x, self.y)
            self.moved = self.fired = self.crowded = False
        elif self.down_at is not None and moves and not self.moved:
            if abs(self.x - self.start[0]) > self.slop or abs(self.y - self.start[1]) > self.slop:
                self.moved = True
        if change is not None and change < 0 and self.down_at is not None:
            if self.moved and not self.crowded:
                out.append(("drag", self.x, self.y))
            self.down_at = None
        return out

    def deadline(self) -> Optional[float]:
        """When a hold falls due, or None while there is nothing to wait for."""
        if self.down_at is None or self.moved or self.fired or self.crowded:
            return None
        return self.down_at + self.hold

    def tick(self, now: float) -> List[Gesture]:
        due = self.deadline()
        if due is not None and now >= due:
            self.fired = True
            return [("hold", self.x, self.y)]
        return []


def _max(fd: int, code: int, fallback: int) -> int:
    request = (2 << 30) | (struct.calcsize(ABSINFO) << 16) | (ord("E") << 8) | (0x40 + code)
    try:
        info = struct.unpack(ABSINFO, fcntl.ioctl(fd, request, bytes(struct.calcsize(ABSINFO))))
    except OSError:
        return fallback
    return info[2] if info[2] > 0 else fallback


def _scale(value: int, top: int, screen: int) -> int:
    return value * (screen - 1) // max(1, top)


class Panel:
    """Reads the panel on a thread; `wait` is the page's long poll."""

    def __init__(self, dev: str):
        self.dev = dev
        self.cond = threading.Condition()
        self.waiting, self.seq, self.last = 0, 0, None
        self._stop = False

    def stop(self) -> None:
        self._stop = True

    def start(self) -> bool:
        if not os.path.exists(self.dev):
            return False
        self._stop = False
        threading.Thread(target=self._read, daemon=True).start()
        return True

    def _read(self) -> None:
        size = struct.calcsize(EVENT)
        while not self._stop:
            try:
                with open(self.dev, "rb", buffering=0) as f:      # read only: never EVIOCGRAB
                    mx, my = _max(f.fileno(), ABS_MT_POSITION_X, SCREEN_W - 1), _max(f.fileno(), ABS_MT_POSITION_Y, SCREEN_H - 1)
                    finger = Finger()
                    while not self._stop:
                        due = finger.deadline()
                        wait = max(0.0, due - time.monotonic()) if due is not None else 2.0
                        ready, _, _ = select.select([f], [], [], wait)
                        now = time.monotonic()
                        if ready:
                            data = f.read(size)
                            if len(data) < size:
                                break
                            _, _, kind, code, value = struct.unpack(EVENT, data)
                            if kind == EV_ABS and code == ABS_MT_POSITION_X:
                                value = _scale(value, mx, SCREEN_W)
                            elif kind == EV_ABS and code == ABS_MT_POSITION_Y:
                                value = _scale(value, my, SCREEN_H)
                            gestures = finger.event(now, kind, code, value)
                        else:
                            gestures = []
                        for g in gestures + finger.tick(now):
                            self.deliver(g)
            except OSError as err:
                print("panel: %s" % err, file=sys.stderr, flush=True)
            time.sleep(5)                                          # the device went away: look again

    def deliver(self, gesture: Gesture) -> None:
        with self.cond:
            if self.waiting:                                       # nobody asked: nobody is told, now or later
                self.seq += 1
                self.last = {"kind": gesture[0], "x": gesture[1], "y": gesture[2]}
                self.cond.notify_all()

    def wait(self, timeout: float) -> dict:
        """The next gesture seen while this poll was open, or {} after `timeout` seconds."""
        with self.cond:
            before = self.seq
            self.waiting += 1
            try:
                self.cond.wait_for(lambda: self.seq != before, timeout)
                return dict(self.last) if self.seq != before and self.last else {}
            finally:
                self.waiting -= 1
