import os
import subprocess
import sys
import tempfile
import threading
import time
import unittest

from loomlib.engines import EngineError, local, llamaserver, spawn
from loomlib.engines.local import LocalEngine


class Loading:
    """A model server whose model is still loading, for as long as nobody stops waiting for it."""
    def __init__(self):
        self.launched, self.stopped, self.killed = [], False, False

    def launch(self, model, context_tokens):
        self.launched.append(model)

    def wait_ready(self, waiting=lambda s: None, stopped=lambda: False):
        for _ in range(500):
            if stopped():
                return False
            time.sleep(0.01)
        raise AssertionError("never stopped")

    def hang_up(self):
        pass

    def stop(self):
        self.stopped = True

    def kill(self):
        self.killed = True


class Engine(LocalEngine):
    def __init__(self, server):
        super().__init__("/nowhere/llama-completion", "/nowhere/m.gguf")
        self.server = server

    def _server(self):
        return self.server


class LocalStopTest(unittest.TestCase):
    def setUp(self):
        self.server = Loading()
        self.held, local._server = local._server, self.server
        self.engine = Engine(self.server)

    def tearDown(self):
        local._server = self.held

    def writing(self):
        got = []
        thread = threading.Thread(target=lambda: got.append(list(self.engine.branches("Once", 2, 8, {}))))
        thread.start()
        time.sleep(0.1)
        return thread, got

    def test_stop_while_the_model_loads_ends_the_writing_at_once(self):
        thread, got = self.writing()
        began = time.time()
        self.engine.cancel()
        thread.join(2)
        self.assertFalse(thread.is_alive())
        self.assertLess(time.time() - began, 1.5)
        self.assertFalse(self.server.stopped)       # the model goes on loading for the next Generate

    def test_putting_it_down_does_not_wait_for_the_load(self):
        thread, _ = self.writing()
        began = time.time()
        self.engine.close()
        self.assertLess(time.time() - began, 1.5)
        self.assertTrue(self.server.stopped)
        thread.join(2)

    def test_stop_while_another_holds_the_server(self):
        with local._lock:
            thread, got = self.writing()
            self.engine.cancel()
            thread.join(2)
            self.assertFalse(thread.is_alive())
            self.engine.drop()                      # the loom closing: waits for nothing
        self.assertTrue(self.server.killed)


class Exited:
    returncode = 1

    def poll(self):
        return 1


class Running:
    returncode = None

    def poll(self):
        return None


class LlamaServerTest(unittest.TestCase):
    def test_a_server_someone_else_left_is_never_taken_for_ours(self):
        server = llamaserver.LlamaServer("/bin/true")
        server._proc, server._began = Exited(), time.time()
        server._healthy = lambda: True              # something answers on the port
        with self.assertRaises(EngineError):
            server.wait_ready()

    def test_each_start_takes_a_free_port(self):
        taken = []
        held = spawn.popen
        spawn.popen = lambda cmd, **kw: taken.append(cmd) or Running()
        try:
            with tempfile.NamedTemporaryFile(suffix=".gguf") as model:
                server = llamaserver.LlamaServer(sys.executable)
                server.launch(model.name, 256)
                server.launch(model.name, 256)      # loading already: not started twice
        finally:
            spawn.popen = held
        self.assertEqual(len(taken), 1)
        port = int(taken[0][taken[0].index("--port") + 1])
        self.assertEqual(port, server.port)
        self.assertNotEqual(port, 8376)

    def test_waiting_can_be_given_up_while_it_loads(self):
        server = llamaserver.LlamaServer("/bin/true")
        server._proc, server._began = Running(), time.time()
        server._healthy = lambda: False
        self.assertFalse(server.wait_ready(stopped=lambda: True))
        self.assertIsNotNone(server._proc)


class SpawnTest(unittest.TestCase):
    def test_the_model_server_has_a_session_of_its_own_and_outlives_the_thread_that_asked(self):
        got = []
        thread = threading.Thread(target=lambda: got.append(spawn.popen(["sleep", "5"])))
        thread.start()
        thread.join()
        proc = got[0]
        try:
            time.sleep(0.1)
            self.assertIsNone(proc.poll())
            self.assertEqual(os.getsid(proc.pid), proc.pid)      # Ctrl-C in the terminal does not reach it
            self.assertNotEqual(os.getsid(proc.pid), os.getsid(0))
        finally:
            proc.kill()
            proc.wait()


class StartTest(unittest.TestCase):
    def test_a_loom_on_the_local_model_starts_without_the_openrouter_side(self):
        with tempfile.TemporaryDirectory() as d:
            code = ("import sys\n"
                    "from loomlib import config, engines\n"
                    "from loomlib.session import Session\n"
                    "from loomlib.web import server\n"
                    "from loomlib.web.service import Service\n"
                    "settings = config.load()\n"
                    "service = Service(Session('t', engines.build(settings), settings))\n"
                    "service.begin(); service.reader(); service.settings(); service.system()\n"
                    "print(sorted(m for m in sys.modules if m.startswith('loomlib.engines.')))\n")
            env = dict(os.environ, LOOM_HOME=os.path.join(d, "looms"), LOOM_CONFIG=os.path.join(d, "c.json"),
                       PYTHONDONTWRITEBYTECODE="1")
            out = subprocess.run([sys.executable, "-c", code], cwd=os.path.join(os.path.dirname(__file__), ".."),
                                 env=env, capture_output=True, text=True, timeout=30)
        self.assertEqual(out.returncode, 0, out.stderr)
        for remote in ("openrouter", "catalog", "wire"):
            self.assertNotIn("loomlib.engines." + remote, out.stdout)
        self.assertIn("loomlib.engines.local", out.stdout)


if __name__ == "__main__":
    unittest.main()
