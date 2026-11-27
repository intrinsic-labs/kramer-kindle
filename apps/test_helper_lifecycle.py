"""Exercise keeper retention/fallback and safe-stop policy without device commands."""
from pathlib import Path
import subprocess
import tempfile
import unittest

SOURCE = Path(__file__).resolve().parents[1] / 'device/power/helpers.sh'


class Helpers(unittest.TestCase):
    def run_shell(self, body, command=''):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / 'tmp').mkdir()
            for port in (8377, 8391):
                (root / ('tmp/relay-%d.pid' % port)).write_text('123')
                (root / ('tmp/relay-%d.guard' % port)).write_text('123')
            functions, dispatch = SOURCE.read_text().split('\ncase "$1" in\n', 1)
            functions = functions[functions.index('holder() {'):]
            script = root / 'test.sh'
            script.write_text('ROOT="' + str(root) + '"\n' + functions + '\napp_retain_helper() { [ "$1" = writer ]; }\n' + body + '\n' + command + '\n')
            return subprocess.run(['sh', str(script)], capture_output=True, text=True, timeout=5)

    def test_loom_busy_stop_never_signals_term(self):
        result = self.run_shell('''
holder() { echo 123; }
name_of() { echo loom; }
usleep() { :; }
kill() { echo "$*"; }
''', 'stop 8377')
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(result.stdout.strip(), '-USR1 123')

    def test_home_retains_page_and_external_process_fallback_is_guarded(self):
        # Execute the real dispatch against stubs; only terminal/native
        # processes (not the transient tile runner) permit fallback closure.
        for front, native, expected in [('net.klinux.home', 0, False),
                                        ('tech.hackerdude.shell_integration.launcher', 0, False),
                                        ('tech.hackerdude.shell_integration.launcher', 1, True),
                                        ('net.klinux.bible', 0, True),
                                        ('com.lab126.screensaver', 1, False)]:
            dispatch = '\ncase "$1" in\n' + SOURCE.read_text().split('\ncase "$1" in\n', 1)[1]
            result = self.run_shell('''
lock_take() { return 0; }
lock_give() { :; }
close_others() { echo cleanup; }
pidof() { [ "$NATIVE" = 1 ]; }
NATIVE=''' + str(native) + '\nset -- follow ' + front + '\n' + dispatch)
            self.assertEqual('cleanup' in result.stdout, expected, (front, result.stderr))
