"""Exercise deploy's actual tar excludes without invoking SSH or deploying."""
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile
import unittest


# bin/deploy runs only on the Mac, so its bundle is made by macOS's bsdtar. GNU tar reads the same --exclude flags
# by its own matching rules: run elsewhere, this would check another tar than the one that ships.
@unittest.skipUnless(sys.platform == 'darwin', "deploy's bundle is made by the Mac's bsdtar; GNU tar would test another tool")
class DeployBundle(unittest.TestCase):
    def test_only_runtime_files_enter_bundle(self):
        source = (Path(__file__).resolve().parents[1] / 'bin/deploy').read_text()
        command = next(line for line in source.splitlines() if 'tar -czf - ' in line)
        args = shlex.split(command.split('tar ', 1)[1].split('|', 1)[0])
        args = [a for a in args if a != '$CONFIG']
        args[args.index('$STAGE')] = '.'
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            wanted = ['apps/writer/helper.py', 'apps/writer/static/chat.js', 'device/run.sh', 'rootfs/guide', 'loom/run.py']
            excluded = ['apps/test_docs.py', 'apps/writer/route_test.py', 'apps/writer/test_route.py', 'apps/writer/tests/a.py',
                        'apps/writer/nested/tests/data', 'apps/something_test/a.py', 'loom/nested/foo_test/data',
                        'apps/writer/__pycache__/a.pyc', 'apps/writer/static/key.js']
            for name in wanted + excluded:
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text('synthetic')
            bundle = subprocess.run(['tar'] + args, cwd=root, check=True, capture_output=True).stdout
            names = subprocess.run(['tar', '-tzf', '-'], input=bundle, check=True, capture_output=True).stdout.decode().splitlines()
            for name in wanted:
                self.assertIn(name, names)
            for name in excluded:
                self.assertNotIn(name, names)
