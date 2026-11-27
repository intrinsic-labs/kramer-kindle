"""Single-file uploads through a local transport: never contacts a Kindle."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

REPO = Path(__file__).resolve().parents[1]


class KindlePlaceTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.device = self.root / 'device'
        self.device.mkdir()
        self.calls = self.root / 'calls'
        transport = self.root / 'k'
        transport.write_text('#!' + sys.executable + '\n' + '''
import os, pathlib, subprocess, sys
root = pathlib.Path(os.environ['FIX'])
source = sys.argv[1].replace('/mnt/us/klinux', str(root / 'device'))
if sys.platform == 'darwin':
    source = source.replace('stat -c %a', 'stat -f %Lp')
(root / 'calls').write_text(source)
data = sys.stdin.buffer.read()
if os.environ.get('TRUNCATE'):
    data = data[:-1]
sys.exit(subprocess.run(['sh', '-c', source], input=data).returncode)
''')
        transport.chmod(0o755)
        # Observe the actual rename, including the old target and complete staged bytes.
        mover = self.root / 'mv'
        mover.write_text('#!' + sys.executable + '\n' + '''
import json, os, pathlib, sys
source, target = map(pathlib.Path, sys.argv[-2:])
record = [str(source), str(target), source.read_text(), target.read_text()]
pathlib.Path(os.environ['FIX'], 'move.json').write_text(json.dumps(record))
os.replace(source, target)
''')
        mover.chmod(0o755)
        self.env = dict(os.environ, FIX=str(self.root), KINDLE_K=str(transport),
                        PATH=str(self.root) + ':' + os.environ['PATH'])
        self.target = self.device / 'live.js'
        self.target.write_text('old contents')

    def put(self, name, content, target='/mnt/us/klinux/live.js'):
        local = self.root / name
        local.write_text(content)
        return subprocess.run([str(REPO / 'bin/kindle-place'), str(local), target],
                              env=self.env, text=True, capture_output=True, timeout=10)

    def test_broken_js_is_refused_before_transport(self):
        result = self.put('broken.js', 'var bad = "unterminated;')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('JavaScript check failed', result.stderr)
        self.assertFalse(self.calls.exists())
        self.assertEqual(self.target.read_text(), 'old contents')

    def test_good_file_is_staged_then_moved(self):
        content = 'var good = "complete";\n'
        self.target.chmod(0o755)
        result = self.put('good.js', content)
        self.assertEqual(result.returncode, 0, result.stderr)
        staged, target, received, before = json.loads((self.root / 'move.json').read_text())
        self.assertRegex(staged, r'live\.js\.tmp\.\d+$')
        self.assertEqual(target, str(self.target))
        self.assertEqual(received, content)
        self.assertEqual(before, 'old contents')
        self.assertEqual(self.target.read_text(), content)
        self.assertEqual(self.target.stat().st_mode & 0o777, 0o755)
        self.assertFalse(Path(staged).exists())
        self.assertEqual(len(result.stdout.splitlines()), 1)

    def test_outside_paths_are_refused_before_transport(self):
        for target in ['/etc/test', '/mnt/us/klinux-other/file',
                       '/mnt/us/klinux/../file', '/mnt/us/klinux/dir/../../file']:
            with self.subTest(target=target):
                self.assertNotEqual(self.put('file.txt', 'safe', target).returncode, 0)
                self.assertFalse(self.calls.exists())

    def test_shell_and_json_validation(self):
        for name, content, valid in [('bad.sh', 'if then', False),
                                     ('bad.json', '{broken', False),
                                     ('good.sh', 'echo safe\n', True),
                                     ('good.json', '{"safe": true}', True)]:
            with self.subTest(name=name):
                self.calls.unlink(missing_ok=True)
                result = self.put(name, content)
                self.assertEqual(result.returncode == 0, valid, result.stderr)
                self.assertEqual(self.calls.exists(), valid)

    def test_truncated_transfer_leaves_target_and_cleans_temp(self):
        self.env['TRUNCATE'] = '1'
        result = self.put('file.txt', 'complete')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('size mismatch', result.stderr)
        self.assertEqual(self.target.read_text(), 'old contents')
        self.assertEqual(list(self.device.glob('*.tmp.*')), [])
        self.assertFalse((self.root / 'move.json').exists())

    def test_quoted_path_is_data(self):
        name = "it's $(touch injected).js"
        target = self.device / name
        target.write_text('old contents')
        result = self.put('good.js', 'var safe = 1;', '/mnt/us/klinux/' + name)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(target.read_text(), 'var safe = 1;')
        self.assertFalse((REPO / 'injected').exists())

    def test_symlinked_parent_outside_tree_is_refused(self):
        (self.device / 'escape').symlink_to(self.root, target_is_directory=True)
        result = self.put('file.txt', 'safe', '/mnt/us/klinux/escape/outside')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('parent resolves outside', result.stderr)
        self.assertFalse((self.root / 'outside').exists())
