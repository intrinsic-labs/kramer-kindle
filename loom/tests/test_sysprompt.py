import os
import tempfile
import unittest

from loomlib import sysprompt
from loomlib.engines import catalog, openrouter


class SystemPromptTest(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.file, sysprompt.FILE = sysprompt.FILE, os.path.join(self.folder.name, "deep", "system-prompt.txt")
        self.held, catalog._held = catalog._held, [{"id": "acme/chatty", "open": False, "raw": False, "params": []}]

    def tearDown(self):
        sysprompt.FILE, catalog._held = self.file, self.held
        self.folder.cleanup()

    def said(self, on):
        _, body = openrouter.OpenRouterEngine("acme/chatty", system_on=on).body("Once", 8, {}, 1)
        return body["messages"][0]["content"]

    def test_the_readers_prompt_is_sent_only_when_on_and_written(self):
        self.assertEqual(self.said(True), openrouter.CARRY_ON)        # on, but nothing written yet
        sysprompt.write("  You are a typewriter.  ")
        self.assertEqual(self.said(True), "You are a typewriter.")
        self.assertEqual(self.said(False), openrouter.CARRY_ON)

    def test_it_is_kept_to_its_limit(self):
        sysprompt.write("x" * (sysprompt.LIMIT + 50))
        self.assertEqual(len(sysprompt.read()), sysprompt.LIMIT)
        self.assertLess(len(sysprompt.STARTER), sysprompt.LIMIT)


if __name__ == "__main__":
    unittest.main()
