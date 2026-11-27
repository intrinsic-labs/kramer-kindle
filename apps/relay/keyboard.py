"""Whether a keyboard is connected. The Bluetooth keyboard service
(kindle-hid-passthrough, turned on in BT Manager, never by an app) shows a
connected keyboard as one more Linux input device."""
from __future__ import annotations

BUILT_IN = ("powerkey", "-power", "goodix", "gt9xx", "accel", "hall")
DEVICES = "/proc/bus/input/devices"


def names(listing: str) -> list:
    return [line.split("=", 1)[1].strip().strip('"') for line in listing.splitlines() if line.startswith("N: Name=")]


def connected(listing: str) -> bool:
    return any(not any(part in name.lower() for part in BUILT_IN) for name in names(listing))


def here(devices: str = DEVICES) -> bool:
    try:
        with open(devices, encoding="utf-8", errors="replace") as f:
            return connected(f.read())
    except OSError:
        return False
