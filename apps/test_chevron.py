"""Chevron dispatch and shell syntax, using commands in a disposable directory."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
CHEVRON = ROOT / 'device/home/chevron'


class Chevron(unittest.TestCase):
    def test_active_app_decision(self):
        apps = ['home', 'bible', 'notes', 'reader', 'loom', 'chess',
                'game2048', 'mines', 'sokoban']
        for app in ['net.klinux.' + name for name in apps] + [
                'net.klinux.unknown', 'com.lab126.KPPMainApp', 'doom', '']:
            with self.subTest(app=app):
                result = subprocess.run(['sh', '-c', '. "$1"; card_action "$2"',
                                         'sh', str(CHEVRON / 'action.sh'), app],
                                        capture_output=True, text=True, check=True, env=dict(os.environ, KLINUX_REGISTRY=str(ROOT / 'device/home/apps.generated.sh')))
                self.assertEqual(result.stdout.strip(), 'key' if app in [
                    'net.klinux.' + name for name in apps] else 'stock')

    def test_real_dispatch_with_stand_ins(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            for name in ['action.sh', 'open-card.sh']:
                (directory / name).write_text((CHEVRON / name).read_text())
            # Redirect every device-only path before executing the shipped script.
            (directory / 'open.sh').write_text((CHEVRON / 'open.sh').read_text().replace(
                '/mnt/us/klinux/device/enter.sh', str(directory / 'enter.sh')))
            (directory / 'open-card.sh').write_text('lipc-set-prop com.lab126.pillow customDialog stock\n')
            (directory / 'enter.sh').write_text('printf "key: %s\\n" "$*"\n')
            for name, body in [('lipc-get-prop', 'printf "%s\\n" "$FRONT"'),
                               ('lipc-set-prop', 'printf "stock: %s\\n" "$*"')]:
                p = directory / name
                p.write_text('#!/bin/sh\n' + body + '\n')
                p.chmod(0o755)
            env = dict(os.environ, PATH=tmp + ':' + os.environ['PATH'], KLINUX_REGISTRY=str(ROOT / 'device/home/apps.generated.sh'))
            for front, expected in [('net.klinux.notes', 'key: sh -c DISPLAY=:0 xdotool key F9'),
                                    ('com.lab126.KPPMainApp', 'stock: com.lab126.pillow customDialog stock')]:
                result = subprocess.run(['sh', str(directory / 'open.sh')],
                                        env=dict(env, FRONT=front), text=True,
                                        capture_output=True, check=True)
                self.assertEqual(result.stdout.strip(), expected)

    def test_shell_syntax(self):
        paths = list(CHEVRON.glob('*.sh')) + [ROOT / 'device/home/show.sh',
                ROOT / 'device/home/watch.sh', ROOT / 'bin/kindle-home']
        for script in paths:
            with self.subTest(script=script.name):
                subprocess.run(['sh', '-n', str(script)], check=True)

    def test_sleep_screen_hides_and_waking_shows_the_dots(self):
        with tempfile.TemporaryDirectory() as tmp:
            for name, body in [('lipc-get-prop', 'echo "$STATE"'),
                               ('lipc-wait-event', 'printf "goingToScreenSaver 2 \\nbatteryLevelChanged 80 \\noutOfScreenSaver 1 \\n"')]:
                command = Path(tmp) / name
                command.write_text('#!/bin/sh\n' + body + '\n')
                command.chmod(0o755)
            env = dict(os.environ, PATH=tmp + ':' + os.environ['PATH'], KLINUX_REGISTRY=str(ROOT / 'device/home/apps.generated.sh'))
            for state, expected in [('active', ['show', 'hide', 'show']),
                                    ('screenSaver', ['hide', 'hide', 'show']),
                                    ('', ['hide', 'hide', 'show'])]:
                result = subprocess.run(['sh', '-c', '. "$1"; sleep_commands', 'sh',
                                         str(CHEVRON / 'sleep.sh')], env=dict(env, STATE=state),
                                        capture_output=True, text=True, check=True)
                self.assertEqual(result.stdout.split(), expected, state)
        dots = (CHEVRON / 'dots.py').read_text()
        self.assertIn("'hide'", dots)
        self.assertIn('XUnmapWindow', dots)
        self.assertIn('sleep_commands |', (CHEVRON / 'daemon.sh').read_text())

    def test_dots_window_stays_out_of_the_app_s_way(self):
        dots = (CHEVRON / 'dots.py').read_text()
        # Override-redirect: never managed or focused, so the app keeps its keys.
        self.assertIn('CW_OVERRIDE_REDIRECT', dots)
        self.assertIn('attrs[12] = 1', dots)
        # Visibility is controlled explicitly; no unconditional raising on expose.
        self.assertNotIn('XRaiseWindow', dots)
        daemon = (CHEVRON / 'daemon.sh').read_text()
        self.assertIn('python3 -u', daemon)
        self.assertIn('"$D/open.sh"', daemon)

    def test_lifecycle_wired_without_broad_lua_kill(self):
        for name in ['show.sh', 'watch.sh']:
            self.assertIn('chevron/chevron.sh" on', (ROOT / 'device/home' / name).read_text())
        self.assertIn('chevron.sh off', (ROOT / 'bin/kindle-home').read_text())
        script = (CHEVRON / 'chevron.sh').read_text()
        self.assertNotIn('pkill', script)
        self.assertIn('kill -TERM "-$pid"', script)   # its own process group only


class ChevronDaemon(unittest.TestCase):
    """Run the real command loop with a fake process table and OS commands."""
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.run = self.root / 'run'
        self.proc = self.root / 'proc'
        self.run.mkdir()
        self.proc.mkdir()
        (self.root / 'home-launcher').touch()
        # Shared lock's real recovery/concurrency is covered by test_kindle_lock;
        # here the stand-in makes lock acquisition and release observable.
        (self.root / 'lock.sh').write_text('''lock_take() { echo take >>"$FIX/locks"; }
lock_give() { echo give >>"$FIX/locks"; }
''')
        source = (CHEVRON / 'chevron.sh').read_text().replace(
            'RUN=/tmp/chevron', 'RUN=' + str(self.run)).replace(
            '/mnt/us/klinux/home-launcher', str(self.root / 'home-launcher')).replace(
            '. "$D/../../lock.sh"', '. "$D/lock.sh"').replace('/proc/', str(self.proc) + '/')
        # A shell function overrides the builtin: no signal ever reaches a real PID.
        source = source.replace('case "$1" in\n  on)', '''kill() {
  if [ "$1" = -0 ]; then [ -f "$FIX/proc/$2/cmdline" ]; else
    [ "$1" = -TERM ] && shift; g=${1#-}
    echo "$g" >>"$FIX/kills"; rm -f "$FIX/proc/$g/cmdline"
  fi
}
case "$1" in
  on)''')
        (self.root / 'chevron.sh').write_text(source)
        commands = {
            'pidof': 'echo "$CHROME_STATE"',
            'lipc-set-prop': 'echo "$*" >>"$FIX/lipc"; [ "$FAIL_HIDE" != 1 ]',
            'usleep': 'sleep 0.01',
            'setsid': '''mkdir -p "$FIX/proc/$$"
printf 'sh /mnt/us/klinux/device/home/chevron/daemon.sh' >"$FIX/proc/$$/cmdline"
echo start >>"$FIX/starts"
''',
        }
        for name, body in commands.items():
            command = self.root / name
            command.write_text('#!/bin/sh\n' + body + '\n')
            command.chmod(0o755)

    def call(self, action, **extra):
        env = dict(os.environ, FIX=str(self.root), CHROME_STATE='100',
                   PATH=str(self.root) + ':' + os.environ['PATH'])
        return subprocess.run(['sh', str(self.root / 'chevron.sh'), action],
                              env=dict(env, **extra), capture_output=True, text=True)

    def lines(self, name):
        file = self.root / name
        return file.read_text().splitlines() if file.exists() else []

    def test_singleton_restart_fingerprint_and_targeted_stop(self):
        self.assertEqual(self.call('on').returncode, 0)
        pid = (self.run / 'daemon.pid').read_text().strip()
        self.assertEqual(self.call('on').returncode, 0)
        self.assertEqual(self.lines('starts'), ['start'])
        self.assertEqual(len(self.lines('lipc')), 1)
        self.assertEqual(self.call('on', CHROME_STATE='200').returncode, 0)
        self.assertEqual(len(self.lines('lipc')), 2)
        self.assertEqual(self.call('off').returncode, 0)
        self.assertEqual(self.lines('kills'), [pid])
        self.assertFalse((self.run / 'daemon.pid').exists())
        self.assertTrue(self.lines('lipc')[-1].endswith('configurePill 1'))
        self.assertEqual(self.lines('locks'), ['take', 'give'] * 4)

    def test_stale_foreign_pid_is_never_signalled(self):
        (self.proc / '999').mkdir()
        (self.proc / '999/cmdline').write_text('lua kaf.lua')
        (self.run / 'daemon.pid').write_text('999\n')
        self.assertEqual(self.call('off').returncode, 0)
        self.assertEqual(self.lines('kills'), [])
        self.assertTrue((self.proc / '999/cmdline').exists())
        self.assertEqual(self.call('on').returncode, 0)
        self.assertNotEqual((self.run / 'daemon.pid').read_text().strip(), '999')
        self.assertEqual(self.call('off').returncode, 0)
        self.assertNotIn('999', self.lines('kills'))

    def test_failed_hide_is_retried_without_starting_a_reader(self):
        self.assertNotEqual(self.call('on', FAIL_HIDE='1').returncode, 0)
        self.assertFalse((self.run / 'chrome').exists())
        self.assertEqual(self.lines('starts'), [])
        self.assertEqual(self.call('on').returncode, 0)
        self.assertEqual(self.lines('starts'), ['start'])
        self.assertEqual(self.call('off').returncode, 0)

    def test_unknown_chrome_fingerprint_rehides_on_each_watch(self):
        self.assertEqual(self.call('on', CHROME_STATE='').returncode, 0)
        self.assertEqual(self.call('on', CHROME_STATE='').returncode, 0)
        self.assertEqual(len(self.lines('lipc')), 2)
        self.assertEqual(self.lines('starts'), ['start'])
        self.assertEqual(self.call('off').returncode, 0)

    def test_launcher_off_ignores_a_queued_on(self):
        (self.root / 'home-launcher').unlink()
        self.assertEqual(self.call('on').returncode, 0)
        self.assertEqual(self.lines('starts'), [])
        self.assertEqual(self.lines('lipc'), [])
        self.assertFalse((self.run / 'daemon.pid').exists())
