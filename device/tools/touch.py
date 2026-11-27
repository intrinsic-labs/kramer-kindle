"""Synthetic fingers on the Kindle's touch panel, for testing apps that take the
panel for themselves (the native games), where an X tap
(bin/kindle-tap) never arrives. Run inside the Alpine image:

    sh /mnt/us/klinux/device/enter.sh python3 /mnt/us/klinux/device/tools/touch.py X Y [--hold SECONDS] [--dev /dev/input/event2]
    sh /mnt/us/klinux/device/enter.sh python3 /mnt/us/klinux/device/tools/touch.py --finger "X,Y>X,Y>..." [--finger "..."] [--step SECONDS] [--hold SECONDS]

X Y are upright screen pixels (1072x1448; a half-size bin/kindle-shot is x2),
scaled to the panel's own range as games/kindle/touch.c does. A tap writes one
multitouch contact: tracking id, position and BTN_TOUCH down, a short hold, then
up, each followed by SYN_REPORT. Checked on the Kindle 2026-11-15: the panel is
event2 (goodix-ts), its axes run 0..1072 and 0..1448 the upright way, and a tap
lands (it worked 2048's arrows).

--finger is a drag: the finger lands on the first point, moves through the others
(one --step, default 0.05 s, between points; a long way is cut into steps of at
most 12 px so the game sees a stream of moves) and rests --hold seconds on the
last before it lifts. Give --finger twice for two fingers (two slots) at once; each
runs its own path in step with the other, so "FIRE held while dragging" is
--finger "800,1000>800,1000" --finger "200,1100>200,1100>200,950". The pure part,
path(), is tested by device/tools/test_touch.py."""
from __future__ import annotations

import fcntl
import struct
import sys
import time

EV_SYN, EV_KEY, EV_ABS = 0x00, 0x01, 0x03
SYN_REPORT, BTN_TOUCH = 0x00, 0x14A
ABS_MT_SLOT, ABS_MT_POSITION_X, ABS_MT_POSITION_Y, ABS_MT_TRACKING_ID = 0x2F, 0x35, 0x36, 0x39
SCREEN_W, SCREEN_H = 1072, 1448
EVENT = "llHHi"               # struct input_event on the Kindle's 32-bit ARM: timeval, type, code, value
ABSINFO = "6i"                # struct input_absinfo: value, minimum, maximum, fuzz, flat, resolution


def panel_max(fd: int, code: int, fallback: int) -> int:
    """The panel's largest value on an axis (EVIOCGABS), or the screen's when it won't say."""
    request = (2 << 30) | (struct.calcsize(ABSINFO) << 16) | (ord("E") << 8) | (0x40 + code)
    try:
        info = struct.unpack(ABSINFO, fcntl.ioctl(fd, request, bytes(struct.calcsize(ABSINFO))))
    except OSError:
        return fallback
    return info[2] if info[2] > 0 else fallback


STEP_PX = 12


def position(x: int, y: int, landing: bool = False) -> tuple:
    """A finger's position events, in the panel's units. The kernel drops a value equal
    to the last one it passed on, so a finger landing exactly where the last one did would
    report no position at all, and a reader that opened since would see x=0 (a real finger
    never lands on the same raw spot twice). A landing therefore first says one unit off,
    then the real value, in the same frame: a reader keeps the last."""
    events = ((EV_ABS, ABS_MT_POSITION_X, x), (EV_ABS, ABS_MT_POSITION_Y, y))
    if landing:
        events = ((EV_ABS, ABS_MT_POSITION_X, x + 1 if x == 0 else x - 1),
                  (EV_ABS, ABS_MT_POSITION_Y, y + 1 if y == 0 else y - 1)) + events
    return events


def parse(spec: str) -> list[tuple[int, int]]:
    """"x,y>x,y" as [(x, y), ...]; at least one point."""
    points = [tuple(int(n) for n in part.split(",")) for part in spec.split(">")]
    if not points or any(len(p) != 2 for p in points):
        raise ValueError("a finger is x,y>x,y>...: " + spec)
    return points


def path(points: list[tuple[int, int]], reach: int = STEP_PX) -> list[tuple[int, int]]:
    """The points a finger passes through: the given ones with the gaps between them
    filled in so no step is longer than `reach` pixels."""
    out = [points[0]]
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        n = max(1, -(-max(abs(x1 - x0), abs(y1 - y0)) // reach))
        out += [(x0 + (x1 - x0) * i // n, y0 + (y1 - y0) * i // n) for i in range(1, n + 1)]
    return out


def moves(fingers: list[list[tuple[int, int]]]) -> list[list[tuple[int, int, int] | None]]:
    """Frame by frame, what each finger does: (slot, x, y) while its path lasts, then
    None; shorter paths rest on their last point (the finger stays down)."""
    frames = max(len(f) for f in fingers)
    return [[(slot, *f[min(i, len(f) - 1)]) for slot, f in enumerate(fingers)] for i in range(frames)]


def drag(fingers: list[list[tuple[int, int]]], dev: str, step: float, hold: float) -> None:
    with open(dev, "wb", buffering=0) as panel:
        fd = panel.fileno()
        mx = panel_max(fd, ABS_MT_POSITION_X, SCREEN_W - 1)
        my = panel_max(fd, ABS_MT_POSITION_Y, SCREEN_H - 1)

        def send(*events):
            now = time.time()
            for kind, code, value in events + ((EV_SYN, SYN_REPORT, 0),):
                panel.write(struct.pack(EVENT, int(now), int(now % 1 * 1e6), kind, code, value))

        def at(slot, x, y, landing=False):
            return ((EV_ABS, ABS_MT_SLOT, slot),) + position(x * mx // (SCREEN_W - 1), y * my // (SCREEN_H - 1), landing)

        frames = moves(fingers)
        for i, frame in enumerate(frames):
            events = ()
            for slot, x, y in frame:
                events += at(slot, x, y, landing=(i == 0))
                if i == 0:
                    events += ((EV_ABS, ABS_MT_TRACKING_ID, slot + 1),)
            send(*(events + ((EV_KEY, BTN_TOUCH, 1),) if i == 0 else events))
            time.sleep(hold if i == len(frames) - 1 else step)
        lift = ()
        for slot in range(len(fingers)):
            lift += ((EV_ABS, ABS_MT_SLOT, slot), (EV_ABS, ABS_MT_TRACKING_ID, -1))
        send(*lift, (EV_KEY, BTN_TOUCH, 0))


def tap(x: int, y: int, dev: str, hold: float) -> None:
    drag([[(x, y)]], dev, hold, hold)


def main(argv) -> int:
    args, dev, hold, step, fingers = list(argv), "/dev/input/event2", 0.08, 0.05, []
    for flag in ("--dev", "--hold", "--step", "--finger"):
        while flag in args:
            at = args.index(flag); value = args[at + 1]; del args[at:at + 2]
            if flag == "--dev":
                dev = value
            elif flag == "--hold":
                hold = float(value)
            elif flag == "--step":
                step = float(value)
            else:
                fingers.append(path(parse(value)))
    if fingers and not args:
        drag(fingers, dev, step, hold)
        return 0
    if len(args) != 2 or not all(a.isdigit() for a in args):
        print(__doc__.split("\n\n")[1].strip(), file=sys.stderr)
        return 2
    tap(int(args[0]), int(args[1]), dev, hold)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
