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
            for name in ['action.sh', 'focus.sh']:
                (directory / name).write_text((CHEVRON / name).read_text())
            (directory / 'open.sh').write_text((CHEVRON / 'open.sh').read_text().replace(
                '/mnt/us/klinux/device/enter.sh', str(directory / 'enter.sh')).replace(
                '/mnt/us/klinux/device/home/chevron/focus.sh', str(directory / 'focus.sh')))
            commands = {
                'open-card.sh': 'echo stock >>"$FIX/calls"',
                'log.sh': 'echo "$*" >>"$FIX/log"',
                'enter.sh': 'exec "$@"',
                'timeout': 'shift; exec "$@"',
                'lipc-get-prop': '''if [ -f "$FIX/checked" ] && [ "$STALE" = yes ]; then echo changed;
else echo "$FRONT"; fi
touch "$FIX/checked"''',
                'xdotool': '''echo "$*" >>"$FIX/calls"
case "$1" in
  search) [ "$FOUND" != no ] && echo 42 ;;
  windowfocus) [ "$FOCUS_FAIL" != yes ] ;;
  getwindowfocus) echo 42 ;;
esac''',
            }
            for name, body in commands.items():
                p = directory / name
                p.write_text('#!/bin/sh\n' + body + '\n')
                p.chmod(0o755)
            env = dict(os.environ, FIX=tmp, PATH=tmp + ':' + os.environ['PATH'],
                       KLINUX_REGISTRY=str(ROOT / 'device/home/apps.generated.sh'))
            cases = [
                ('net.klinux.home', {}, ['search --name (^|:)T_ID:net\\.klinux\\.home$',
                    'windowfocus --sync 42', 'getwindowfocus -f', 'key F9'], 'focused=yes'),
                ('net.klinux.notes', {'FOUND': 'no'},
                 ['search --name (^|:)T_ID:net\\.klinux\\.notes$', 'key F9'], 'key=fallback'),
                ('net.klinux.home', {'FOCUS_FAIL': 'yes'},
                 ['search --name (^|:)T_ID:net\\.klinux\\.home$',
                  'windowfocus --sync 42'], 'key=skipped'),
                ('net.klinux.home', {'STALE': 'yes'}, [], 'stale=yes'),
                ('com.lab126.KPPMainApp', {}, ['stock'], 'action=stock'),
            ]
            for front, extra, expected, diagnostic in cases:
                with self.subTest(front=front, extra=extra):
                    for name in ['calls', 'log', 'checked']:
                        (directory / name).unlink(missing_ok=True)
                    subprocess.run(['sh', str(directory / 'open.sh')],
                                   env=dict(env, FRONT=front, **extra), text=True,
                                   capture_output=True, check=True, timeout=5)
                    calls = directory / 'calls'
                    self.assertEqual(calls.read_text().splitlines() if calls.exists() else [], expected)
                    log = (directory / 'log').read_text()
                    self.assertIn('tap activeApp=' + front, log)
                    self.assertIn(diagnostic, log)

    def test_focus_search_matches_only_the_exact_app_suffix(self):
        with tempfile.TemporaryDirectory() as tmp:
            command = Path(tmp) / 'xdotool'
            command.write_text('#!/bin/sh\nif [ "$1" = search ]; then echo "$3" >"$PATTERN"; fi\n')
            command.chmod(0o755)
            pattern_file = Path(tmp) / 'pattern'
            subprocess.run(['sh', str(CHEVRON / 'focus.sh'), 'net.klinux.home'],
                           env=dict(os.environ, PATH=tmp + ':' + os.environ['PATH'],
                                    PATTERN=str(pattern_file)), check=True, capture_output=True)
            names = ('L:A_N:application_PC:T_ID:netXklinuxXhome\n'
                     'L:A_N:application_PC:T_ID:net.klinux.home.extra\n'
                     'L:A_N:application_PC:T_ID:net.klinux.home\n')
            matched = subprocess.run(['grep', '-E', pattern_file.read_text().strip()],
                                     input=names, text=True, capture_output=True, check=True)
            self.assertEqual(matched.stdout, names.splitlines()[-1] + '\n')

    def test_shell_syntax(self):
        paths = list(CHEVRON.glob('*.sh')) + [ROOT / 'device/home/show.sh',
                ROOT / 'device/home/watch.sh', ROOT / 'bin/kindle-home']
        for script in paths:
            with self.subTest(script=script.name):
                subprocess.run(['sh', '-n', str(script)], check=True)

    def test_sleep_screen_hides_and_waking_shows_the_dots(self):
        with tempfile.TemporaryDirectory() as tmp:
            for name, body in [('log.sh', ':'), ('sleep', '/bin/sleep 0.001'),
                               ('lipc-get-prop', 'echo "$STATE"'),
                               ('lipc-wait-event', 'printf "goingToScreenSaver 2 \\nbatteryLevelChanged 80 \\noutOfScreenSaver 1 \\n"')]:
                command = Path(tmp) / name
                command.write_text('#!/bin/sh\n' + body + '\n')
                command.chmod(0o755)
            env = dict(os.environ, PATH=tmp + ':' + os.environ['PATH'], KLINUX_REGISTRY=str(ROOT / 'device/home/apps.generated.sh'))
            for state, expected in [('active', ['show', 'hide', 'show']),
                                    ('screenSaver', ['hide', 'hide', 'show']),
                                    ('', ['hide', 'hide', 'show'])]:
                result = subprocess.run(['sh', '-c', 'D="$2"; . "$1"; sleep_commands', 'sh',
                                         str(CHEVRON / 'sleep.sh'), tmp], env=dict(env, STATE=state),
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


class ChevronBootRecovery(unittest.TestCase):
    def test_rechecks_are_bounded_and_stop_reading_after_active(self):
        for states, expected_reads, shows in [
                (['starting', '', 'active'], 3, 1),
                (['screenSaver'], 13, 0),
                ([''], 13, 0),
                (['active'], 1, 1)]:
            with self.subTest(states=states), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                # Timer ticks run quickly; listener stays open until the ticks finish. The count
                # is replaced atomically so the listener never reads it half-written.
                commands = {
                    'sleep': '/bin/sleep 0.005',
                    'lipc-wait-event': '''while [ "$(cat "$FIX/count" 2>/dev/null || echo 0)" -lt "$EXPECTED_READS" ]; do
  /bin/sleep 0.01
done''',
                    'log.sh': 'echo "$*" >>"$FIX/log"',
                    'lipc-get-prop': '''n=$(cat "$FIX/count" 2>/dev/null || echo 0)
n=$((n + 1)); echo "$n" >"$FIX/count.part"; mv -f "$FIX/count.part" "$FIX/count"
sed -n "${n}p" "$FIX/states"
''',
                }
                # Repeat the final state so a genuinely sleeping device stays hidden.
                (root / 'states').write_text('\n'.join(states + [states[-1]] * 13) + '\n')
                for name, body in commands.items():
                    path = root / name
                    path.write_text('#!/bin/sh\n' + body + '\n')
                    path.chmod(0o755)
                result = subprocess.run(
                    ['sh', '-c', 'D="$2"; . "$1"; sleep_commands', 'sh',
                     str(CHEVRON / 'sleep.sh'), tmp], capture_output=True, text=True,
                    env=dict(os.environ, FIX=tmp, EXPECTED_READS=str(expected_reads),
                             PATH=tmp + ':' + os.environ['PATH']),
                    check=True, timeout=5)
                self.assertEqual(int((root / 'count').read_text()), expected_reads)
                self.assertEqual(result.stdout.split().count('show'), shows)
                self.assertEqual(result.stdout.split()[0], 'show' if states[0] == 'active' else 'hide')
                log = (root / 'log').read_text()
                self.assertIn('check=initial', log)
                if shows and states[0] != 'active':
                    self.assertIn('check=recheck state=active command=show', log)

    def test_sleep_event_supersedes_boot_rechecks(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'log.sh').write_text('echo "$*" >>"$FIX/log"\n')
            command = root / 'lipc-get-prop'
            command.write_text('#!/bin/sh\necho read >>"$FIX/reads"; echo starting\n')
            command.chmod(0o755)
            # Exercise the actual stream consumer with an adversarial event order:
            # a timer tick queued after sleep must never override that sleep event.
            script = '''D="$2"; . "$1"
sleep_events() { printf 'goingToScreenSaver 2\\nboot-recheck\\noutOfScreenSaver 1\\nboot-recheck\\n'; }
sleep_commands'''
            result = subprocess.run(['sh', '-c', script, 'sh',
                                     str(CHEVRON / 'sleep.sh'), tmp],
                                    env=dict(os.environ, FIX=tmp, PATH=tmp + ':' + os.environ['PATH']),
                                    check=True, capture_output=True, text=True, timeout=3)
            self.assertEqual(result.stdout.split(), ['hide', 'hide', 'show'])
            self.assertEqual((root / 'reads').read_text().splitlines(), ['read'])

    def test_daemon_and_dots_exits_are_logged(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = (CHEVRON / 'daemon.sh').read_text().replace(
                '/mnt/us/klinux/device/enter.sh', str(root / 'enter.sh'))
            (root / 'daemon.sh').write_text(source)
            (root / 'sleep.sh').write_text('sleep_commands() { echo show; }\n')
            (root / 'enter.sh').write_text('cat >/dev/null; exit 7\n')
            (root / 'log.sh').write_text('echo "$*" >>"$FIX/log"\n')
            # Its own session, as chevron.sh's setsid gives it: a dots exit ends the group.
            result = subprocess.run(['sh', str(root / 'daemon.sh')],
                                    env=dict(os.environ, FIX=tmp), start_new_session=True,
                                    capture_output=True, timeout=3)
            self.assertEqual(result.returncode, 143)
            log = (root / 'log').read_text().splitlines()
            self.assertEqual(log, ['daemon start', 'dots.py exit status=7', 'daemon exit status=143'])

    def test_persistent_log_rotation_and_uptime(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            log = root / 'logs/chevron.log'
            # Keep the logger real; replace only firmware paths and the shared lock.
            source = (CHEVRON / 'log.sh').read_text().replace(
                '. "$D/../../lock.sh"', '. "$D/lock.sh"').replace(
                '/mnt/us/klinux/log/chevron.log', str(log)).replace(
                '/proc/uptime', str(root / 'uptime'))
            (root / 'log.sh').write_text(source)
            (root / 'lock.sh').write_text('lock_take() { :; }; lock_give() { :; }\n')
            (root / 'uptime').write_text('123.45 456.78\n')
            def write(message):
                subprocess.run(['sh', str(root / 'log.sh'), message], check=True,
                               capture_output=True, timeout=3)
            write('daemon start')
            self.assertEqual(log.read_text(), '123.45 daemon start\n')
            log.write_text('x' * 65536)
            write('dots.py exit status=1')
            self.assertEqual(log.with_suffix('.log.1').stat().st_size, 65536)
            self.assertEqual(log.read_text(), '123.45 dots.py exit status=1\n')
            write('tap activeApp=net.klinux.home\naction=key')
            self.assertEqual(len(log.read_text().splitlines()), 2)
