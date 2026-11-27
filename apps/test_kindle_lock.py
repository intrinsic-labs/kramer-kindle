"""Mac-side Kindle leases, using disposable lock directories only."""
import os
from pathlib import Path
import subprocess
import tempfile
import time
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / 'bin/kindle-lock'


class KindleLockTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.lock = Path(self.temp.name) / 'kindle.lock'
        self.env = dict(os.environ, KINDLE_LOCK=str(self.lock))

    def run_lock(self, *args, ok=True):
        result = subprocess.run([str(SCRIPT), *args], env=self.env,
                                text=True, capture_output=True, timeout=10)
        self.assertEqual(result.returncode == 0, ok, result.stdout + result.stderr)
        return result.stdout

    def owner(self, pid, age=0):
        self.lock.mkdir()
        (self.lock / 'owner').write_text('%s\n%s\nold agent\n' % (pid, int(time.time()) - age))

    def test_owner_refresh_release_and_foreign_refusal(self):
        self.run_lock('take', '--who', 'test agent')
        self.assertIn('test agent', self.run_lock('who'))
        self.run_lock('take', '--who', 'other', ok=False)
        self.run_lock('give', '--who', 'other', ok=False)
        self.run_lock('refresh', '--who', 'other', ok=False)
        self.run_lock('refresh', '--who', 'test agent')
        self.run_lock('give', '--who', 'test agent')
        self.assertEqual(self.run_lock('who'), 'unlocked\n')

    def test_a_name_is_required_to_hold(self):
        self.run_lock('take', ok=False)

    def test_the_lease_outlives_the_shell_that_took_it(self):
        # an agent's commands each run in a shell that exits: the lease must hold between them
        self.run_lock('take', '--who', 'builder')
        self.run_lock('take', '--who', 'other', ok=False)
        self.assertIn('builder', self.run_lock('who'))

    def test_taking_your_own_lease_again_renews_it(self):
        self.owner('', age=1100)
        (self.lock / 'owner').write_text('\n%s\nme\n' % (int(time.time()) - 1100))
        self.run_lock('take', '--who', 'me')
        self.env['KINDLE_LOCK_TTL'] = '600'
        self.run_lock('take', '--who', 'other', ok=False)

    def test_dead_named_pid_is_replaced(self):
        child = subprocess.Popen(['true'])
        child.wait()
        self.owner(child.pid)
        self.assertIn('old agent', self.run_lock('take', '--who', 'new'))

    def test_expired_live_owner_is_replaced(self):
        self.owner(os.getpid(), age=1201)
        self.assertIn('old agent', self.run_lock('take', '--who', 'new'))

    def test_a_bare_directory_holds_until_it_is_old(self):
        self.lock.mkdir()
        self.run_lock('take', '--who', 'new', ok=False)
        old = time.time() - 1300
        os.utime(self.lock, (old, old))
        self.run_lock('take', '--who', 'new')

    def test_refresh_renews_lease(self):
        self.owner(os.getpid(), age=1201)
        self.run_lock('refresh', '--who', 'old agent')
        self.run_lock('take', '--who', 'new', ok=False)

    def test_dead_operation_guard_is_recovered(self):
        child = subprocess.Popen(['true'])
        child.wait()
        Path(str(self.lock) + '.guard').symlink_to(str(child.pid))
        self.run_lock('take', '--who', 'new')

    def test_wait_observes_release(self):
        self.run_lock('take', '--who', 'first')
        waiter = subprocess.Popen([str(SCRIPT), 'take', '--wait', '4', '--who', 'waiter'],
                                  env=self.env, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.run_lock('give', '--who', 'first')
        out, err = waiter.communicate(timeout=10)
        self.assertEqual(waiter.returncode, 0, (out, err))
        self.assertIn('waiter', self.run_lock('who'))

    def test_parallel_takers_have_only_one_winner(self):
        takers = [subprocess.Popen([str(SCRIPT), 'take', '--who', str(i)], env=self.env,
                                  stdout=subprocess.PIPE, stderr=subprocess.PIPE) for i in range(8)]
        for taker in takers:
            taker.communicate(timeout=15)
        self.assertEqual(sum(t.returncode == 0 for t in takers), 1)
