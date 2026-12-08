"""Shipped Home scripts against disposable Upstart/LIPC shims; no device."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class LeanHandoff(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.env = dict(os.environ, FIX=str(self.root),
                        PATH=str(self.root) + ':' + os.environ['PATH'])
        for name in ('marks.sh', 'amazon.sh', 'lean.sh'):
            source = (ROOT / 'device/home' / name).read_text()
            source = source.replace('/tmp/klinux-', str(self.root / 'klinux-'))
            source = source.replace('/mnt/us/klinux', str(self.root))
            source = source.replace('/mnt/us/libkh/bin/fbink', 'fbink')
            (self.root / name).write_text(source)
        for name in ('home-launcher', 'home-lean'):
            (self.root / name).touch()
        self.write('state', 'stop/waiting')
        self.command('fbink', ':')
        self.command('lipc-set-prop', 'echo "open $3" >>"$FIX/log"')
        self.command('lipc-get-prop', '''if [ -f "$FIX/lean-test" ]; then echo net.klinux.home
else echo com.lab126.KPPMainApp; fi''')
        self.command('initctl', '''echo "status $2 $(cat "$FIX/state")" >>"$FIX/log"
if [ "$2" = framework ]; then echo "framework $(cat "$FIX/state")"
  if [ -f "$FIX/warming" ]; then echo start/running >"$FIX/state"; rm -f "$FIX/warming"; fi
else echo 'kppmainapp start/running'; fi''')
        self.command('start', '''echo "start $1 $(cat "$FIX/state")" >>"$FIX/log"
echo start/running >"$FIX/state"''')
        self.command('stop', '''echo "stop $1" >>"$FIX/log"
[ "$1" != framework ] || echo stop/waiting >"$FIX/state"
exit 0''')
        self.command('sleep', '''echo "sleep $1" >>"$FIX/log"
if [ "$1" = 1 ] && [ -f "$FIX/settle" ]; then
  echo stop/waiting >"$FIX/state"; rm -f "$FIX/settle"
fi
if [ "$1" = 15 ]; then
  test -f "$FIX/klinux-leaning" || exit 7
  echo held >>"$FIX/log"
  if [ -f "$FIX/ask" ]; then touch "$FIX/klinux-books"; fi
  if [ -f "$FIX/starting" ]; then echo start/starting >"$FIX/state"; fi
fi''')
        self.write('button.sh', '''echo "button $1" >>"$FIX/log"
[ "$1" != alive ]''')
        self.write('show.sh', 'echo back >>"$FIX/log"')

    def write(self, name, source):
        (self.root / name).write_text(source + '\n')

    def command(self, name, source):
        self.write(name, '#!/bin/sh\n' + source)
        (self.root / name).chmod(0o755)

    def run_script(self, name, *args):
        result = subprocess.run(['sh', str(self.root / name), *args],
                                env=self.env, capture_output=True, text=True, timeout=5)
        self.assertEqual(result.returncode, 0, result.stderr)
        return (self.root / 'log').read_text().splitlines()

    def test_books_and_settings_disable_lean_until_reboot(self):
        for target in ('home', 'settings'):
            with self.subTest(target=target):
                self.write('state', 'start/running')
                log = self.run_script('amazon.sh', target, 'go')
                self.assertTrue((self.root / 'klinux-nolean').exists())
                self.assertTrue((self.root / ('klinux-settings' if target == 'settings'
                                               else 'klinux-books')).exists())
                self.assertIn('open app://com.lab126.booklet.' + target, log)
                # show.sh clears the request marks, but NOLEAN must still prevent stops.
                for mark in ('klinux-books', 'klinux-settings'):
                    (self.root / mark).unlink(missing_ok=True)
                self.write('log', '')
                self.assertEqual(self.run_script('lean.sh'), [''])
                (self.root / 'klinux-nolean').unlink()

    def test_switching_home_modes_preserves_boot_mark(self):
        import sys
        transport = self.root / 'transport'
        transport.write_text('#!' + sys.executable + '\n' + """
import os, subprocess, sys
source = sys.argv[1]
if source.startswith('[ -f /etc/upstart/'):
    sys.exit(0)
# Exercise the mode's flag mutations only; never run boot/device commands.
source = source.splitlines()[0].replace('/mnt/us/klinux', os.environ['FIX'])
source = source.replace('/tmp/klinux-', os.environ['FIX'] + '/klinux-')
sys.exit(subprocess.run(['sh', '-c', source]).returncode)
""")
        transport.chmod(0o755)
        self.write('klinux-nolean', '')
        for mode in ('on', 'lean'):
            subprocess.run(['sh', str(ROOT / 'bin/kindle-home'), mode], check=True,
                           env=dict(self.env, KINDLE_K=str(transport)))
            self.assertTrue((self.root / 'klinux-nolean').exists())

    def test_waits_for_stopped_framework_before_start(self):
        self.write('state', 'stop/stopping')
        self.write('settle', '')
        log = self.run_script('amazon.sh', 'home', 'go')
        self.assertIn('status framework stop/stopping', log)
        self.assertIn('sleep 1', log)
        self.assertIn('start framework stop/waiting', log)
        self.assertNotIn('start framework stop/stopping', log)
        self.assertLess(log.index('status framework stop/waiting'),
                        log.index('start framework stop/waiting'))

    def test_stuck_stop_is_bounded_and_does_not_start_stand_in(self):
        self.write('state', 'stop/stopping')
        log = self.run_script('amazon.sh', 'home', 'go')
        self.assertEqual(log.count('sleep 1'), 60)
        self.assertIn('back', log)
        self.assertFalse(any(line.startswith('start framework') for line in log))
        # The sleep button must not stay dead once that stop finally settles.
        self.assertIn('button on', log)

    def test_framework_already_starting_is_waited_for_not_bounced(self):
        self.write('state', 'start/starting')
        self.write('warming', '')
        log = self.run_script('amazon.sh', 'home', 'go')
        self.assertNotIn('back', log)
        self.assertFalse(any(line.startswith('start framework') for line in log))
        self.assertNotIn('sleep 1', log)

    def test_retry_keeps_mark_and_yields_to_amazon_or_starting_framework(self):
        for trigger in ('ask', 'starting'):
            with self.subTest(trigger=trigger):
                self.write('log', '')
                self.write('state', 'start/running')
                self.write('lean-test', '')
                self.write(trigger, '')
                log = self.run_script('lean.sh')
                self.assertEqual(log.count('button on'), 1)
                self.assertEqual(log.count('held'), 1)
                self.assertNotIn('start framework stop/waiting', log)
                self.assertFalse((self.root / 'klinux-leaning').exists())
                (self.root / trigger).unlink()
                (self.root / 'klinux-books').unlink(missing_ok=True)

    def test_normal_retry_releases_mark_without_hitting_amazon_wait_cap(self):
        self.write('lean-test', '')
        self.write('state', 'start/running')
        log = self.run_script('lean.sh')
        self.assertEqual(log.count('held'), 2)
        self.assertEqual(log.count('button on'), 2)
        self.assertFalse((self.root / 'klinux-leaning').exists())
        self.assertTrue((self.root / 'klinux-nolean').exists())
        (self.root / 'lean-test').unlink()
        log = self.run_script('amazon.sh', 'home', 'go')
        self.assertNotIn('sleep 1', log)
