"""Quiet SSH transport shared by the host-side recovery commands."""
import os
from pathlib import Path
import shlex
import subprocess

REPO = Path(__file__).resolve().parents[2]


def remote(command, data=None, output=None, source=None):
    result = subprocess.run([os.environ.get('KINDLE_K', str(REPO / 'bin/k')), command],
                            input=data, stdin=source, stdout=output or subprocess.PIPE,
                            stderr=subprocess.PIPE)
    if result.returncode:
        # Remote diagnostics can contain config values or private device addresses.
        raise ValueError('Device operation failed; no file contents displayed')
    return result.stdout


def quote(value):
    return shlex.quote(str(value))
