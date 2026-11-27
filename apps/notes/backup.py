"""Backing the notes up to the Mac: every note (and the trash) as one tar,
sent over ssh with the Kindle's utility key. The Mac's end is a forced command
(bin/kindle-utility, which hands `notes` to bin/kindle-notes) that keeps a
copy in one folder. One way only: nothing comes back but a line saying what
arrived. Tailscale is started for the send if it is not running, and stopped
again after if this started it. NOTES_BACKUP_SSH replaces ssh in tests."""
from __future__ import annotations

import io
import os
import shlex
import subprocess
import tarfile
import threading
import time
from typing import List

MOST = 60 * 1024 * 1024
TAILSCALED = ("mkdir -p /var/lib/tailscale /run/tailscale /var/log; "
              "setsid tailscaled --tun=userspace-networking --socks5-server=localhost:1055 "
              "--outbound-http-proxy-listen=localhost:1055 --statedir=/var/lib/tailscale "
              "--socket=/run/tailscale/tailscaled.sock >/var/log/tailscaled.log 2>&1 </dev/null &")


MANIFEST = "MANIFEST"


def pack(root: str) -> tuple:
    """(tar bytes, how many notes). Plain .md files only, at most one folder deep. Each file is read first and
    its entry sized from the bytes read, so a save landing meanwhile can't make a short or torn entry. The
    first entry, MANIFEST, lists every file and its size: the Mac checks that all of it arrived."""
    files, count = [], 0
    for folder in [""] + sorted(n for n in os.listdir(root) if os.path.isdir(os.path.join(root, n))):
        here = os.path.join(root, folder)
        for name in sorted(os.listdir(here)):
            path = os.path.join(here, name)
            if not name.endswith(".md") or os.path.islink(path) or not os.path.isfile(path):
                continue
            try:
                with open(path, "rb") as f:
                    data = f.read()
                mtime = int(os.stat(path).st_mtime)
            except OSError:
                continue      # moved or deleted this very moment: the next backup has it
            files.append(((folder + "/" if folder else "") + name, data, mtime))
            count += 0 if folder.startswith(".") else 1
    lines = "".join("%d\t%s\n" % (len(data), name) for name, data, _ in files).encode("utf-8")
    held = io.BytesIO()
    with tarfile.open(fileobj=held, mode="w") as tar:
        for name, data, mtime in [(MANIFEST, lines, int(time.time()))] + files:
            info = tarfile.TarInfo(name)
            info.size, info.mtime, info.mode = len(data), mtime, 0o600
            tar.addfile(info, io.BytesIO(data))
    return held.getvalue(), count


class Net:
    """Tailscale for the length of one send."""

    def __init__(self, run=subprocess.run):
        self.run, self.started = run, False

    def _up(self) -> bool:
        try:
            return self.run(["tailscale", "status"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=10).returncode == 0
        except (OSError, subprocess.SubprocessError):
            return False

    def __enter__(self):
        if not self._up():
            try:
                self.run(["/bin/sh", "-c", TAILSCALED], timeout=10)
                self.started = True
            except (OSError, subprocess.SubprocessError):
                return self
            for _ in range(20):
                if self._up():
                    break
                time.sleep(1.5)
        return self

    def __exit__(self, *exc) -> None:
        if self.started:
            try:
                self.run(["pkill", "-x", "tailscaled"], timeout=10)
            except (OSError, subprocess.SubprocessError):
                pass


class Backup:
    def __init__(self, root: str, key: str, mac: str, command: str = ""):
        self.root, self.key, self.mac, self.command = root, key, mac, command
        self._lock = threading.Lock()

    def _ssh(self) -> List[str]:
        if self.command:
            return shlex.split(self.command)
        return ["ssh", "-i", self.key, "-o", "BatchMode=yes", "-o", "IdentitiesOnly=yes", "-o", "ConnectTimeout=20",
                "-o", "ServerAliveInterval=10", self.mac, "notes"]

    def run(self) -> dict:
        if not self.command and not os.path.isfile(self.key):
            return {"sent": False, "said": "Backing up to the Mac is not set up on this Kindle."}
        if not self._lock.acquire(blocking=False):
            return {"sent": False, "said": "Already backing up."}
        try:
            data, count = pack(self.root)
            if len(data) > MOST:
                return {"sent": False, "said": "The notes are too large to send in one go."}
            if self.command:
                return self._send(data, count)
            with Net():
                return self._send(data, count)
        finally:
            self._lock.release()

    def _send(self, data: bytes, count: int) -> dict:
        try:
            done = subprocess.run(self._ssh(), input=data, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=180)
        except (OSError, subprocess.TimeoutExpired):
            return {"sent": False, "said": "Couldn't reach the Mac. The notes are still here."}
        if done.returncode in (2, 3) and done.stderr.strip():      # the Mac answered and refused (bin/kindle-notes); say why
            why = done.stderr.decode("utf-8", errors="replace").strip().split("\n")[-1][:160]
            return {"sent": False, "said": "The Mac kept its old copy: %s" % why}
        if done.returncode != 0 or not done.stdout.startswith(b"kept "):
            return {"sent": False, "said": "Couldn't reach the Mac. The notes are still here."}
        return {"sent": True, "at": int(time.time()), "said": "Backed up %d note%s to the Mac." % (count, "" if count == 1 else "s")}
