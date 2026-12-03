"""Real launcher, helper and lock logic against a disposable device process table."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

REPO = Path(__file__).resolve().parents[1]


class Launch(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(self.remove_root)
        self.kl = self.root / 'kl'
        self.bin = self.root / 'bin'
        self.bin.mkdir()
        for folder in ['tmp', 'image/tmp', 'image/var/lib/klinux', 'state', 'proc']:
            (self.root / folder).mkdir(parents=True)
        self.env = dict(os.environ, PATH=str(self.bin) + ':' + os.environ['PATH'], FIX=str(self.root),
                        KLINUX_PROC_ROOT=str(self.root / 'proc'))
        for name in ['launcher/webapp.sh', 'launcher/page.sh', 'power/helpers.sh',
                     'lock.sh', 'env.sh', 'games/run.sh', 'session.sh', 'launcher/Loom.sh', 'launcher/Terminal.sh', 'home/control.sh', 'home/apps.generated.sh']:
            text = (REPO / 'device' / name).read_text()
            text = text.replace('/mnt/us/klinux', str(self.kl)).replace('/var/tmp/alpine', str(self.root / 'image'))
            text = text.replace('/tmp/klinux-', str(self.root / 'tmp/klinux-')).replace('/var/local/', str(self.root / 'var/'))
            text = text.replace('/proc/uptime', str(self.root / 'uptime'))
            # Only /proc reads and signal delivery are substituted. All lock ownership,
            # helper policy, page gates and launch ordering run as shipped. Every /proc read
            # goes to the fixture (absent unless a test writes it), so a Linux host's own
            # processes, input devices and mounts read as they do on a Mac: not there.
            text = text.replace('"/proc/$1/stat"', '"$FIX/proc/$1/stat"')
            text = text.replace('"/proc/$p/cmdline"', '"$FIX/proc/$p/cmdline"')
            text = text.replace('"/proc/$1/cmdline"', '"$FIX/proc/$1/cmdline"')
            text = text.replace('/proc/bus/input/devices', '"$FIX/proc/bus/input/devices"')
            text = text.replace('/proc/mounts', '"$FIX/proc/mounts"')
            assert '/proc/' not in text.replace('$FIX/proc/', ''), name + ' reads the real /proc'
            text = text.replace('kill ', 'fake-signal ')
            self.write(self.kl / 'device' / name, text)
        registry = self.kl / 'device/home/apps.generated.sh'
        # The invented retained writer is an installed extra app: register it like staging would.
        text = registry.read_text()
        registry.write_text(text.replace('    *) return 1 ;;', "    writer) entry=Writer.sh; port=8391 ;;\n    *) return 1 ;;", 1))
        with registry.open('a') as stream:
            stream.write('\napp_retain_helper() { [ "$1" = writer ]; }\n')
            stream.write('app_activity_lease() { [ "$1" = writer ]; }\n')
        self.command('sed', '''case "$2" in "$FIX"/proc/*/stat)
  [ -f "$2" ] && exec /usr/bin/sed "$@"
  echo 'S 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 1'; exit 0 ;;
esac
exec /usr/bin/sed "$@"''')
        if sys.platform == 'darwin':      # BSD stat: the device's busybox (and GNU) stat -c %Y as stat -f %m
            self.command('stat', '''if [ "$1" = -c ] && [ "$2" = '%n:%s:%Y' ]; then exec /usr/bin/stat -f '%N:%z:%m' "$3"; fi
if [ "$1" = -c ]; then exec /usr/bin/stat -f %m "$3"; fi
exec /usr/bin/stat "$@"''')
        for name in ['mount.sh', 'power/keeper.sh', 'net/tailscale.sh']:
            self.write(self.kl / 'device' / name, 'echo "side-effect" >>"$FIX/effects"\nexit 0\n')
        self.command('sqlite3', 'cat >/dev/null; echo sqlite >>"$FIX/effects"')
        self.write(self.root / 'uptime', '100.00 0.00')
        self.command('usleep', 'sleep .001')
        self.command('pidof', 'exit 1')
        self.command('pgrep', '''if [ "$1" = mesquite ]; then
  for f in "$FIX"/state/*.pid; do [ -f "$f" ] && cat "$f"; done
else
  name=${2##*klinux}; name=${name#???}; name=${name% }
  cat "$FIX/state/$name.pid" 2>/dev/null
fi''')
        self.command('lipc-get-prop', '''if [ "$2" = activeApp ]; then cat "$FIX/state/front" 2>/dev/null || echo net.klinux.home
else echo 0; fi''')
        self.command('lipc-set-prop', '''case "$3" in app://net.klinux.*) ;; *) echo net.klinux.home >"$FIX/state/front"; exit 0 ;; esac
name=${3#app://net.klinux.}
if [ "$2" = stop ]; then
  echo "end $name" >>"$FIX/events"
  rm -f "$FIX/state/$name.pid"
else
  echo "start $name" >>"$FIX/events"
  if [ ! -e "$FIX/state/$name.pid" ]; then
    echo "$$" >"$FIX/state/$name.pid"
    mkdir -p "$FIX/proc/$$"
    printf 'mesquite -l net.klinux.%s -c file://test/\\0' "$name" >"$FIX/proc/$$/cmdline"
  fi
  echo "net.klinux.$name" >"$FIX/state/front"
fi''')
        self.command('netstat', '''for f in "$FIX"/image/tmp/*.listener; do
  [ -f "$f" ] || continue
  port=${f##*/relay-}; port=${port%.listener}
  echo "tcp 0 0 127.0.0.1:$port 0.0.0.0:* LISTEN $(cat "$f")/python"
done''')
        self.command('fake-signal', '''echo "$*" >>"$FIX/signals"
case "$1" in
-STOP) mkdir -p "$FIX/proc/$2"; echo "$2 (python) T 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 1" >"$FIX/proc/$2/stat"; exit 0 ;;
-USR1|-USR2|-CONT) exit 0 ;; esac
for f in "$FIX"/image/tmp/*.listener; do
  [ -f "$f" ] || continue
  if [ "$(cat "$f")" = "$1" ]; then rm "$f"; fi
done''')

    def remove_root(self):
        # A launch a test detached can still be writing its log as the test ends, so a single
        # rmtree can meet a directory refilled under it. Retry briefly, then fail loudly.
        for attempt in range(50):
            try:
                shutil.rmtree(self.root)
                return
            except OSError:
                if not self.root.exists():
                    return
                if attempt == 49:
                    raise
                time.sleep(0.1)

    def write(self, path, text):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)

    def command(self, name, text):
        path = self.bin / name
        self.write(path, '#!/bin/sh\n' + text + '\n')
        path.chmod(0o755)

    def run_device(self, script, *args):
        return subprocess.run(['sh', str(self.kl / 'device' / script), *args], env=self.env,
                              text=True, capture_output=True, timeout=20)

    def launch(self, name, port='', mode=''):
        return self.run_device('launcher/webapp.sh', name, port, '', mode)

    def helper(self, name, port, pid='123', guard=False):
        for suffix, value in [('pid', pid), ('listener', pid), ('name', name + '\n'), ('want', 'open launch')]:
            self.write(self.root / ('image/tmp/relay-%s.%s' % (port, suffix)), value)
        if guard:
            self.write(self.root / ('image/tmp/relay-%s.guard' % port), pid)

    def signals(self):
        f = self.root / 'signals'
        return f.read_text() if f.exists() else ''

    def preflight(self, known='loom writer'):
        source = (REPO / 'bin/deploy').read_text().split("<<'PREFLIGHT'\n", 1)[1].split('\nPREFLIGHT', 1)[0]
        source = source.replace('/var/tmp/alpine', str(self.root / 'image')).replace('/mnt/us/klinux', str(self.kl))
        source = source.replace('/tmp/klinux-', str(self.root / 'tmp/klinux-'))
        source = source.replace('kill ', 'fake-signal ').replace('"/proc/$pid/stat"', '"$FIX/proc/$pid/stat"')
        return subprocess.run(['sh', '-c', source], env=dict(self.env, KNOWN=known), text=True, capture_output=True, timeout=5)

    def test_preflight_refuses_to_orphan_a_running_helper_missing_from_the_deploy(self):
        self.helper('writer', '8391', pid='456')
        result = self.preflight(known='loom')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('writer runs on the Kindle but is not in this deploy', result.stderr)
        self.assertEqual(self.signals(), '')

    def test_upgrade_preflight_stops_idle_legacy_loom_but_keeps_writer(self):
        self.helper('loom', '8377')
        self.helper('writer', '8391', pid='456')
        result = self.preflight()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('stopping idle legacy Loom', result.stderr)
        self.assertIn('writer helper retained', result.stderr)
        self.assertTrue((self.root / 'image/tmp/relay-8391.listener').exists())
        self.assertEqual(self.signals().splitlines(), ['-STOP 123', '123', '-CONT 123'])

    def test_upgrade_preflight_blocks_busy_or_unknown_legacy_loom(self):
        self.helper('loom', '8377')
        hold = self.root / 'tmp/klinux-awake.d/busy'
        self.write(hold, '123')
        self.assertNotEqual(self.preflight().returncode, 0)
        self.assertEqual(self.signals(), '')
        hold.unlink()
        self.write(self.root / 'image/tmp/relay-8377.listener', '456')
        self.assertNotEqual(self.preflight().returncode, 0)
        self.assertEqual(self.signals(), '')

    def test_launcher_close_ignores_front_race_but_keeper_checks_it(self):
        self.assertEqual(self.launch('chess').returncode, 0)
        self.write(self.root / 'state/front', 'net.klinux.mines')
        result = self.run_device('power/helpers.sh', 'end', 'chess', 'net.klinux.home')
        self.assertNotEqual(result.returncode, 0)
        self.assertTrue((self.root / 'state/chess.pid').exists())
        result = self.run_device('power/helpers.sh', 'end', 'chess', 'launcher')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse((self.root / 'state/chess.pid').exists())

    def test_reuse_and_equal_second_deploy_invalidation(self):
        first = self.launch('chess')
        self.assertEqual(first.returncode, 0, first.stdout + first.stderr)
        pid = (self.root / 'state/chess.pid').read_text()
        self.assertIn('page reused chess pid=', self.launch('chess').stdout)
        stamp = self.root / 'image/var/lib/klinux/deployed'
        stamp.touch()
        marker = self.root / 'tmp/klinux-page-chess'
        os.utime(stamp, (int(marker.stat().st_mtime),) * 2)
        third = self.launch('chess')
        self.assertIn('page cold chess', third.stdout)
        self.assertNotEqual((self.root / 'state/chess.pid').read_text(), pid)

    def test_writer_legacy_helper_survives_switch_with_pending_write(self):
        self.assertEqual(self.launch('writer').returncode, 0)
        self.helper('writer', '8391')
        self.write(self.root / 'image/tmp/relay-8391.writing', '123')
        opened = self.launch('mines')
        self.assertEqual(opened.returncode, 0, opened.stdout + opened.stderr)
        self.assertFalse((self.root / 'state/writer.pid').exists())
        self.assertTrue((self.root / 'image/tmp/relay-8391.listener').exists())
        self.assertEqual((self.root / 'image/tmp/relay-8391.want').read_text().strip(), 'shut')
        self.assertEqual(self.signals().strip(), '-USR1 123')
        events = (self.root / 'events').read_text().splitlines()
        self.assertLess(events.index('end writer'), events.index('start mines'))

    def test_legacy_idle_loom_does_not_block_other_app(self):
        self.helper('loom', '8377')
        result = self.launch('chess')
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(self.signals().strip(), '123')

    def test_busy_legacy_loom_blocks(self):
        self.helper('loom', '8377')
        self.write(self.root / 'tmp/klinux-awake.d/busy', '123')
        result = self.launch('chess')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('switch blocked', result.stdout)
        self.assertEqual(self.signals(), '')
        self.assertFalse((self.root / 'state/chess.pid').exists())

    def test_late_loom_ack_is_honoured(self):
        self.helper('loom', '8377', guard=True)
        self.assertNotEqual(self.run_device('power/helpers.sh', 'stop', '8377').returncode, 0)
        self.write(self.root / 'image/tmp/relay-8377.safe', '123')
        self.assertEqual(self.run_device('power/helpers.sh', 'stop', '8377').returncode, 0)
        self.assertEqual(self.signals().splitlines(), ['-USR1 123', '123'])

    def test_reused_pid_is_not_signalled_after_ack_wait(self):
        self.helper('loom', '8377', guard=True)
        self.write(self.root / 'proc/123/stat', '123 (python) ' + ' '.join(['0'] * 19 + ['1']))
        self.command('usleep', '''echo '123 (other) 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 2' >"$FIX/proc/123/stat"
echo 123 >"$FIX/image/tmp/relay-8377.safe"''')
        result = self.run_device('power/helpers.sh', 'stop', '8377')
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.signals().splitlines(), ['-USR1 123'])

    def test_wrong_listener_pid_is_never_signalled(self):
        self.helper('notes', '8381')
        self.write(self.root / 'image/tmp/relay-8381.listener', '456')
        self.assertNotEqual(self.run_device('power/helpers.sh', 'stop', '8381').returncode, 0)
        self.assertEqual(self.signals(), '')

    def test_focus_on_open_writer_has_no_launch_side_effects_or_rekey(self):
        self.helper('writer', '8391')
        self.write(self.root / 'state/front', 'net.klinux.writer')
        self.write(self.kl / 'apps/writer/static/key.js', 'keep this key')
        for _ in range(2):
            result = self.launch('writer', '8391', 'resume')
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(self.signals(), '')
        self.assertFalse((self.root / 'effects').exists())
        self.assertEqual((self.kl / 'apps/writer/static/key.js').read_text(), 'keep this key')
        self.assertEqual((self.root / 'image/tmp/relay-8391.want').read_text(), 'open launch')

    def test_native_game_closes_retained_page_before_start(self):
        self.assertEqual(self.launch('chess').returncode, 0)
        self.write(self.kl / 'device/power/awake.sh', 'exit 0\n')
        game = self.root / 'game'
        game.mkdir()
        result = self.run_device('games/run.sh', str(game), 'sh', '-c', 'echo "game run" >>"$FIX/events"')
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        events = (self.root / 'events').read_text().splitlines()
        self.assertLess(events.index('end chess'), events.index('game run'))

    def test_launch_error_is_consumed_only_by_launcher_state(self):
        self.write(self.kl / 'device/home/radios.sh', 'exit 0\n')
        error = self.root / 'tmp/klinux-launch-error'
        error.write_text('Cannot open chess: cleanup is still running.')

        def request(path):
            return subprocess.run(['sh', str(self.kl / 'device/home/control.sh')],
                                  input='GET ' + path + ' HTTP/1.0\r\n\r\n',
                                  env=self.env, text=True, capture_output=True, timeout=5)

        result = request('/resume?app=notes')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(error.exists(), 'app recovery must leave the launcher message intact')
        result = request('/state')
        self.assertIn('Cannot open chess: cleanup is still running.', result.stdout)
        self.assertFalse(error.exists())
        self.assertIn('"launchError":""', request('/state').stdout)

    def test_shell_open_replaces_old_retained_helper_and_answers_app_sum(self):
        self.write(self.kl / 'apps/writer/static/index.html', 'old page')
        self.write(self.kl / 'device/power/relayd.sh', '''case "$1" in
  start) exit 0 ;;
  call) echo "$2" >>"$FIX/relay-calls"
    case "$2" in /api/replace*|/api/start*)
      echo 'fresh key' >"$FIX/kl/apps/writer/static/key.js"; exit 0 ;;
    esac ;;
esac
exit 1''')
        self.write(self.root / 'proc/meminfo', 'MemAvailable: 100000 kB\n')
        self.helper('writer', '8391')
        deployed = self.root / 'image/var/lib/klinux/deployed'
        deployed.touch()
        pid = self.root / 'image/tmp/relay-8391.pid'
        os.utime(deployed, (pid.stat().st_mtime + 10,) * 2)

        def request():
            return subprocess.run(['sh', str(self.kl / 'device/home/control.sh')],
                                  input='GET /shell-open?app=writer HTTP/1.0\r\n\r\n',
                                  env=self.env, text=True, capture_output=True, timeout=5)

        first = request()
        self.assertEqual(first.returncode, 0, first.stderr)
        self.assertIn('200 OK', first.stdout)
        self.assertIn('"sum":"', first.stdout)
        self.assertIn('/api/replace?app=writer&port=8391', (self.root / 'relay-calls').read_text())
        old_sum = first.stdout.split('"sum":"', 1)[1].split('"', 1)[0]
        self.write(self.kl / 'apps/writer/static/key.js', 'another key')
        self.assertEqual(old_sum, request().stdout.split('"sum":"', 1)[1].split('"', 1)[0])
        self.write(self.kl / 'apps/writer/static/index.html', 'newer page with more bytes')
        second = request()
        new_sum = second.stdout.split('"sum":"', 1)[1].split('"', 1)[0]
        self.assertNotEqual(old_sum, new_sum)

    def test_same_app_opening_exits_without_waiting_or_launching(self):
        lock = self.root / 'tmp/klinux-page-switch'
        lock.symlink_to('123 1 launch:chess')
        result = self.launch('chess')
        self.assertEqual(result.returncode, 0)
        self.assertIn('already opening', result.stdout)
        self.assertFalse((self.root / 'events').exists())

    def test_unregistered_app_is_refused_before_any_launch_work(self):
        result = self.launch('ghost', '9999')
        self.assertEqual(result.returncode, 1)
        self.assertIn('not in the app registry', result.stdout)
        error = self.root / 'tmp/klinux-launch-error'
        self.assertEqual(error.read_text().strip(), 'ghost is not installed')
        self.assertFalse((self.root / 'events').exists())
        self.assertFalse((self.root / 'tmp/klinux-page-switch').exists())

    def test_real_lock_recovers_dead_or_reused_owner(self):
        lock = self.root / 'tmp/klinux-page-switch'
        lock.symlink_to('123 2 launch:chess')  # process table says start=1
        self.assertEqual(self.launch('chess').returncode, 0)
        self.assertFalse(lock.exists())

    def test_rapid_different_launches_are_serial(self):
        cmd = ['sh', str(self.kl / 'device/launcher/webapp.sh')]
        # The third launch waits out the first two; a slow CI machine can pass the device's 10 s switch wait.
        env = dict(self.env, KL_SWITCH_WAIT='600')
        jobs = [subprocess.Popen(cmd + [name], env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                for name in ['chess', 'mines', 'sokoban']]
        for job in jobs:
            out, err = job.communicate(timeout=70)
            self.assertEqual(job.returncode, 0, out + err)
        self.assertEqual(len(list((self.root / 'state').glob('*.pid'))), 1)
        live = set()
        for event in (self.root / 'events').read_text().splitlines():
            action, name = event.split()
            if action == 'end':
                live.discard(name)
            else:
                live.add(name)
                self.assertLessEqual(len(live), 1)

    def spawns(self):
        self.command('setsid', 'echo "$*" >>"$FIX/spawned"')
        self.command('nice', 'exit 0')

    def spawned(self):
        """What the helper spawn ran. The launcher starts it in the background (setsid ... &), so it can land
        after the launch has returned: a launch that ends right after the spawn (a resume onto a reused page) does."""
        f = self.root / 'spawned'
        self.wait_for(f.exists, 'no helper was spawned')
        return f.read_text()

    def test_start_to_bind_focus_does_not_spawn_twice(self):
        self.spawns()
        self.assertEqual(self.launch('notes', '8381').returncode, 0)
        result = self.launch('notes', '8381', 'resume')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('helper already starting', result.stdout)
        self.assertIn('resume notes', result.stdout)
        self.assertNotIn('open notes', result.stdout)
        self.assertEqual(len(self.spawned().splitlines()), 1)
        self.assertNotIn('tailscale', self.spawned())

    def test_resume_missing_and_shut_notes_preserves_network_choice(self):
        self.spawns()
        self.assertEqual(self.launch('notes').returncode, 0)
        effects = self.root / 'effects'
        effects.unlink()
        self.assertEqual(self.launch('notes', '8381', 'resume').returncode, 0)
        # The keeper starts in the background; wait for both before checking that nothing else ran (no Tailscale).
        self.wait_for(lambda: effects.exists() and effects.read_text().count('side-effect') >= 2, 'mount and keeper never ran')
        self.assertEqual(effects.read_text().splitlines().count('side-effect'), 2)  # mount and keeper only
        (self.root / 'image/tmp/relay-8381.starting').unlink()
        self.helper('notes', '8381')
        self.write(self.root / 'image/tmp/relay-8381.want', 'shut')
        self.assertEqual(self.launch('notes', '8381', 'resume').returncode, 0)
        self.assertIn('-USR1 123', self.signals())
        self.assertTrue((self.root / 'image/tmp/relay-8381.want').read_text().startswith('open resume.'))

    def test_writer_after_deploy_replaces_only_after_fresh_key(self):
        self.spawns()
        self.helper('writer', '8391')
        self.write(self.root / 'image/var/lib/klinux/deployed', '')
        self.write(self.kl / 'apps/writer/static/key.js', 'old key cannot prove quiet')
        self.command('usleep', 'echo fresh >"$FIX/kl/apps/writer/static/key.js"')
        result = self.launch('writer', '8391')
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn('old writer helper drained and replaced', result.stdout)
        self.assertIn('123', self.signals().splitlines())
        self.assertIn('python3 -m writer', self.spawned())

    def test_writer_after_deploy_pending_write_never_killed_and_retries_keyless_open(self):
        self.spawns()
        self.helper('writer', '8391')
        self.write(self.root / 'image/var/lib/klinux/deployed', '')
        self.write(self.root / 'image/tmp/relay-8391.writing', '123')
        for _ in range(2):
            result = self.launch('writer', '8391')
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertNotIn('123', self.signals().splitlines())
        self.assertGreaterEqual(self.signals().splitlines().count('-USR1 123'), 2)
        self.assertFalse((self.root / 'spawned').exists())

    def test_busy_guarded_loom_allows_stale_return_but_blocks_switch_and_native(self):
        self.spawns()
        self.assertEqual(self.launch('loom').returncode, 0)
        self.helper('loom', '8377', guard=True)
        self.write(self.root / 'image/var/lib/klinux/deployed', '')
        self.write(self.root / 'tmp/klinux-awake.d/busy', '123')
        result = self.launch('loom', '8377')
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn('page reused loom', result.stdout)
        self.assertNotEqual(self.launch('chess').returncode, 0)
        self.assertNotEqual(self.run_device('power/helpers.sh', 'close-pages').returncode, 0)
        self.assertIn('Loom is busy: open it and press Stop', (self.root / 'tmp/klinux-launch-error').read_text())
        self.assertNotIn('123', self.signals().splitlines())

    def test_terminal_session_closes_retained_page_before_terminal(self):
        self.assertEqual(self.launch('chess').returncode, 0)
        self.write(self.kl / 'device/power/idle.sh', 'exit 0')
        self.write(self.kl / 'device/term/start.sh', 'echo terminal >>"$FIX/events"')
        self.env['MODE'] = 'keys'
        result = self.run_device('session.sh')
        events = (self.root / 'events').read_text().splitlines()
        self.assertLess(events.index('end chess'), events.index('terminal'), result.stderr)

    def test_app_lock_timeout_has_visible_message(self):
        (self.root / 'tmp/klinux-launch-chess').symlink_to('123 1 keeper')
        self.assertNotEqual(self.launch('chess').returncode, 0)
        self.assertIn('cleaned up', (self.root / 'tmp/klinux-launch-error').read_text())

    def test_keeper_skips_busy_loom_cleanup_until_hold_clears(self):
        self.assertEqual(self.launch('loom').returncode, 0)
        self.helper('loom', '8377', guard=True)
        self.write(self.root / 'tmp/klinux-awake.d/busy', '123')
        self.command('pidof', 'exit 0')
        self.write(self.root / 'state/front', 'net.klinux.home')
        for _ in range(3):
            self.assertEqual(self.run_device('power/helpers.sh', 'follow', 'net.klinux.home').returncode, 0)
        self.assertNotIn('-USR1 123', self.signals())
        self.assertNotIn('cleanup blocked', (self.root / 'tmp/klinux-page.log').read_text())
        (self.root / 'tmp/klinux-awake.d/busy').unlink()
        self.run_device('power/helpers.sh', 'follow', 'net.klinux.home')
        self.assertIn('-USR1 123', self.signals())

    def test_preflight_generate_race_unfreezes_and_refuses(self):
        self.helper('loom', '8377')
        self.command('fake-signal', '''echo "$*" >>"$FIX/signals"
if [ "$1" = -STOP ]; then mkdir -p "$FIX/proc/$2"; echo "$2 (python) T 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 1" >"$FIX/proc/$2/stat"; mkdir -p "$FIX/tmp/klinux-awake.d"; echo 123 >"$FIX/tmp/klinux-awake.d/busy"; fi''')
        result = self.preflight()
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.signals().splitlines(), ['-STOP 123', '-CONT 123'])

    def keeper_fixture(self):
        source = (REPO / 'device/power/keeper.sh').read_text()
        for old, new in [('/mnt/us/klinux', str(self.kl)), ('/tmp/klinux-', str(self.root / 'tmp/klinux-')), ('/proc/uptime', str(self.root / 'uptime'))]:
            source = source.replace(old, new)
        self.write(self.kl / 'device/power/keeper.sh', source)
        self.write(self.kl / 'device/power/awake.sh', 'exit 0')
        helper = self.kl / 'device/power/helpers.sh'
        helper.rename(helper.with_name('helpers-real.sh'))
        self.write(helper, 'echo "$*" >>"$FIX/helper-calls"\nexec sh "$(dirname "$0")/helpers-real.sh" "$@"\n')
        self.env['KLINUX_WARM_MIN'] = '1'
        self.command('sleep', '''n=$(cat "$FIX/ticks" 2>/dev/null || echo 0)
n=$((n + 1)); echo "$n" >"$FIX/ticks"
echo "$((100 + n * 60)).00 0.00" >"$FIX/uptime"
if [ "$n" -ge 3 ]; then rm -f "$FIX/state/chess.pid" "$FIX/tmp/klinux-awake.d/busy"; fi''')

    def test_real_keeper_retains_page_past_idle_stop_all_and_exits_when_gone(self):
        self.assertEqual(self.launch('chess').returncode, 0)
        self.write(self.root / 'state/front', 'net.klinux.home')
        self.keeper_fixture()
        result = self.run_device('power/keeper.sh')
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        calls = (self.root / 'helper-calls').read_text().splitlines()
        self.assertGreaterEqual(calls.count('follow net.klinux.home'), 3)
        self.assertIn('stop-all', calls)
        self.assertFalse((self.root / 'tmp/klinux-keeper.pid').exists())

    def test_real_keeper_busy_hold_counts_as_use(self):
        self.write(self.root / 'state/front', 'net.klinux.home')
        self.write(self.root / 'tmp/klinux-awake.d/busy', '123')
        self.keeper_fixture()
        result = self.run_device('power/keeper.sh')
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        calls = (self.root / 'helper-calls').read_text().splitlines()
        self.assertEqual(calls[:3], ['follow net.klinux.home'] * 3)
        self.assertEqual((self.root / 'ticks').read_text().strip(), '3')

    def test_preflight_recent_activity_covers_busy_watcher_delay(self):
        self.helper('loom', '8377')
        self.write(self.root / 'image/tmp/klinux-busy', 'recent Generate')
        self.assertNotEqual(self.preflight().returncode, 0)
        self.assertEqual(self.signals().splitlines(), ['-STOP 123', '-CONT 123'])

    def test_dead_start_marker_allows_helper_recovery(self):
        self.spawns()
        self.assertEqual(self.launch('notes').returncode, 0)
        marker = self.root / 'image/tmp/relay-8381.starting'
        self.write(marker, '123 2')
        result = self.launch('notes', '8381', 'resume')
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn('helper started', result.stdout)
        self.assertNotEqual(marker.read_text(), '123 2')      # the dead marker was replaced by the new child's
        self.assertIn('python3 -m notes', self.spawned())

    def test_native_refuses_busy_loom_even_if_page_is_missing(self):
        self.helper('loom', '8377', guard=True)
        self.write(self.root / 'tmp/klinux-awake.d/busy', '123')
        result = self.run_device('power/helpers.sh', 'close-pages')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('Stop', (self.root / 'tmp/klinux-launch-error').read_text())
        self.assertNotIn('123', self.signals().splitlines())

    def wait_for(self, predicate, message='fixture entry did not finish opening'):
        import time
        until = time.monotonic() + 5
        while not predicate():
            self.assertLess(time.monotonic(), until, message)
            time.sleep(.01)

    def test_real_loom_entry_reaches_stale_busy_page(self):
        self.assertEqual(self.launch('loom').returncode, 0)
        self.helper('loom', '8377', guard=True)
        self.write(self.root / 'tmp/klinux-awake.d/busy', '123')
        self.write(self.root / 'image/var/lib/klinux/deployed', '')
        self.command('setsid', 'exec "$@"')
        self.write(self.kl / 'device/power/busy.sh', 'exit 0')
        self.assertEqual(self.run_device('launcher/Loom.sh').returncode, 0)
        log = self.root / 'tmp/klinux-loom-launch.log'
        self.wait_for(lambda: log.exists() and 'page in front' in log.read_text())
        self.assertIn('page reused loom', log.read_text())
        self.assertNotIn('123', self.signals().splitlines())

    def test_terminal_entry_uses_session_close_gate(self):
        self.command('setsid', 'exec "$@"')
        self.write(self.kl / 'device/power/idle.sh', 'exit 0')
        self.write(self.kl / 'device/term/start.sh', 'echo terminal >>"$FIX/events"')
        self.env['MODE'] = 'keys'
        for entry in ['Terminal']:
            with self.subTest(entry=entry):
                self.assertEqual(self.launch('chess').returncode, 0)
                (self.root / 'events').unlink()
                self.assertEqual(self.run_device('launcher/' + entry + '.sh').returncode, 0)
                events = self.root / 'events'
                self.wait_for(lambda: events.exists() and 'terminal' in events.read_text())
                lines = events.read_text().splitlines()
                self.assertLess(lines.index('end chess'), lines.index('terminal'))

    def control_request(self, path):
        self.write(self.kl / 'device/home/radios.sh', 'exit 0\n')
        return subprocess.run(['sh', str(self.kl / 'device/home/control.sh')],
                              input='GET ' + path + ' HTTP/1.0\r\n\r\n',
                              env=self.env, text=True, capture_output=True, timeout=5)

    def test_open_allowlist_detaches_entry_and_preserves_error(self):
        self.command('setsid', 'echo "$*" >>"$FIX/detached"; exec "$@"')
        # Execute the real entry too: it must reach the existing serialized launcher.
        entry = (REPO / 'device/launcher/Chess.sh').read_text()
        entry = entry.replace('/mnt/us/klinux', str(self.kl)).replace('/tmp/klinux-', str(self.root / 'tmp/klinux-'))
        self.write(self.kl / 'device/launcher/Chess.sh', entry)
        error = self.root / 'tmp/klinux-launch-error'
        error.write_text('Keep this message')
        result = self.control_request('/open?app=chess')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(error.exists())
        log = self.root / 'tmp/klinux-chess-launch.log'
        self.wait_for(lambda: log.exists() and 'page in front' in log.read_text())
        self.assertIn('sh ' + str(self.kl / 'device/launcher/Chess.sh'), (self.root / 'detached').read_text())
        self.assertNotIn('page in front', result.stdout)
        # A blocking entry cannot keep the HTTP connection or inherit its input/output.
        self.write(self.kl / 'device/launcher/Chess.sh', 'read -r line || echo eof >"$FIX/entry-eof"; n=0; while [ ! -e "$FIX/entry-release" ] && [ "$n" -lt 500 ]; do sleep .01; n=$((n + 1)); done; echo leaked; echo done >"$FIX/entry-done"')
        result = self.control_request('/open?app=chess')
        self.assertFalse((self.root / 'entry-done').exists())
        self.write(self.root / 'entry-release', '')
        self.wait_for(lambda: (self.root / 'entry-done').exists())
        self.assertTrue((self.root / 'entry-eof').exists())
        self.assertNotIn('leaked', result.stdout + result.stderr)
        count = len((self.root / 'detached').read_text().splitlines())
        for name in ['unknown', '../Chess.sh', 'chess;id', 'chess&app=notes', 'chess%3Bid', 'Terminal', '']:
            self.assertIn('400 Bad Request', self.control_request('/open?app=' + name).stdout)
        self.assertEqual(len((self.root / 'detached').read_text().splitlines()), count)

    def test_books_switch_refuses_busy_loom_before_runner(self):
        self.assertEqual(self.launch('loom').returncode, 0)
        self.helper('loom', '8377', guard=True)
        self.write(self.root / 'tmp/klinux-awake.d/busy', '123')
        result = self.control_request('/switch')
        if '200 OK' in result.stdout:
            self.write(self.root / 'runner', 'Books')
        self.assertIn('409 Conflict', result.stdout)
        self.assertIn('Loom is busy: open it and press Stop', result.stdout)
        self.assertFalse((self.root / 'runner').exists())
        self.assertTrue((self.root / 'state/loom.pid').exists())
        self.assertNotIn('123', self.signals().splitlines())
        self.assertFalse((self.root / 'tmp/klinux-page-switch').exists())

    def test_books_switch_closes_idle_page_before_runner(self):
        self.assertEqual(self.launch('chess').returncode, 0)
        result = self.control_request('/switch')
        self.assertIn('200 OK', result.stdout, result.stderr)
        self.assertFalse((self.root / 'state/chess.pid').exists())
        with (self.root / 'events').open('a') as events:
            events.write('runner Books\n')
        lines = (self.root / 'events').read_text().splitlines()
        self.assertLess(lines.index('end chess'), lines.index('runner Books'))
        self.assertFalse((self.root / 'tmp/klinux-page-switch').exists())
        # Only the exact close-only endpoint can close pages; no script/path input.
        self.assertEqual(self.launch('chess').returncode, 0)
        self.control_request('/switch?app=chess')
        self.assertTrue((self.root / 'state/chess.pid').exists())

    def test_prepare_skips_shut_pageless_writer_and_stale_names(self):
        self.helper('writer', '8391')
        self.write(self.root / 'image/tmp/relay-8391.want', 'shut')
        self.write(self.root / 'image/tmp/relay-8381.name', 'notes\n')
        result = self.launch('chess')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn('page closed writer', result.stdout)
        self.assertNotIn('page closed notes', result.stdout)
        self.assertEqual(self.signals(), '')
        # An open pageless writer still needs shutting, without blocking a pending write.
        self.write(self.root / 'image/tmp/relay-8391.want', 'open launch')
        self.write(self.root / 'image/tmp/relay-8391.writing', '123')
        self.assertIn('page closed writer', self.launch('chess').stdout)
        self.assertEqual(self.signals().strip(), '-USR1 123')

    def test_show_uses_uptime_single_six_second_reask_and_fifteen_second_cap(self):
        self.command('lipc-set-prop', 'echo "$(cat "$FIX/uptime") $*" >>"$FIX/start-times"')
        self.command('lipc-get-prop', """awk '{printf "%.2f 0.00\\n", $1 + .29}' "$FIX/uptime" >"$FIX/clock-next"
 mv "$FIX/clock-next" "$FIX/uptime"
 echo net.klinux.home""")
        self.command('usleep', """awk '{printf "%.2f 0.00\\n", $1 + .2}' "$FIX/uptime" >"$FIX/clock-next"
 mv "$FIX/clock-next" "$FIX/uptime"
""")
        result = self.launch('chess')
        self.assertNotEqual(result.returncode, 0)
        starts = [float(line.split()[0]) for line in (self.root / 'start-times').read_text().splitlines()]
        self.assertEqual(len(starts), 2, result.stdout)
        self.assertGreaterEqual(starts[1] - starts[0], 6)
        self.assertLess(starts[1] - starts[0], 6.5)
        self.assertEqual(result.stdout.count('start re-asked'), 1)
        elapsed = float((self.root / 'uptime').read_text().split()[0]) - starts[0]
        self.assertGreaterEqual(elapsed, 15)
        self.assertLess(elapsed, 15.5)
        self.assertIn('page not in front after 15 s', result.stdout)

    def test_show_counts_a_page_in_front_read_past_the_cap(self):
        # The front read that lands after the cap still says the page is in front: it is recorded, not failed.
        self.command('lipc-set-prop', 'echo "$(cat "$FIX/uptime") $*" >>"$FIX/start-times"')
        self.command('lipc-get-prop', """start=$(head -1 "$FIX/start-times" 2>/dev/null | cut -d' ' -f1)
 awk '{printf "%.2f 0.00\\n", $1 + 2.5}' "$FIX/uptime" >"$FIX/clock-next"
 mv "$FIX/clock-next" "$FIX/uptime"
 if [ -n "$start" ] && awk -v s="$start" '{exit !($1 - s >= 15)}' "$FIX/uptime"; then echo net.klinux.chess; else echo net.klinux.home; fi""")
        self.command('usleep', 'true')
        result = self.launch('chess')
        self.assertIn('page in front', result.stdout)
        self.assertNotIn('page not in front', result.stdout)
