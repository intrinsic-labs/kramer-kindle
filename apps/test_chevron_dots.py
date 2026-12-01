"""Exercise the real dots command loop with pipes and a stand-in X connection."""
from pathlib import Path
import select
import subprocess
import sys
import unittest

DOTS = Path(__file__).resolve().parents[1] / 'device/home/chevron/dots.py'
HARNESS = '''
import os, runpy, sys
main = runpy.run_path(sys.argv[1])['main']
class X:
    def __init__(self):
        self.read, self.write = os.pipe()
    def XConnectionNumber(self, *args): return self.read
    def XPending(self, *args): return 0
    def XMapRaised(self, *args): print('mapped', flush=True)
    def XUnmapWindow(self, *args): print('unmapped', flush=True)
    def __getattr__(self, name): return lambda *args: 1
main.__globals__['xlib'] = X
print('ready', flush=True)
main()
'''


class DotsCommands(unittest.TestCase):
    def setUp(self):
        self.child = subprocess.Popen([sys.executable, '-B', '-u', '-c', HARNESS, str(DOTS)],
                                      stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                      stderr=subprocess.PIPE, bufsize=0)
        self.addCleanup(self.cleanup)
        self.assertEqual(self.line(), b'ready\n')

    def cleanup(self):
        if self.child.poll() is None:
            self.child.terminate()
        self.child.communicate(timeout=3)

    def line(self):
        self.assertTrue(select.select([self.child.stdout], [], [], 3)[0],
                        'dots did not consume its command')
        return self.child.stdout.readline()

    def send(self, data):
        self.child.stdin.write(data)
        self.child.stdin.flush()

    def test_burst_does_not_strand_a_buffered_command(self):
        self.send(b'show\nhide\nshow\n')
        self.assertEqual([self.line() for _ in range(3)],
                         [b'mapped\n', b'unmapped\n', b'mapped\n'])

    def test_starts_hidden_and_waits_for_a_complete_command(self):
        self.send(b'hide\nunknown\nsho')
        self.assertFalse(select.select([self.child.stdout], [], [], 0.1)[0])
        self.send(b'w\nshow\nhide\nhide\n')
        self.assertEqual([self.line() for _ in range(2)], [b'mapped\n', b'unmapped\n'])
        self.assertFalse(select.select([self.child.stdout], [], [], 0.1)[0])

    def test_boot_hidden_then_recovery_show_maps_and_accepts_sleep(self):
        self.send(b'hide\n')
        self.assertFalse(select.select([self.child.stdout], [], [], 0.1)[0])
        self.send(b'show\n')
        self.assertEqual(self.line(), b'mapped\n')
        self.send(b'hide\n')
        self.assertEqual(self.line(), b'unmapped\n')

    def test_eof_exits_even_with_an_unfinished_command(self):
        self.send(b'sho')
        self.child.stdin.close()
        self.child.stdin = None
        self.assertEqual(self.child.wait(timeout=3), 0)
        self.assertEqual(self.child.stderr.read(), b'')
