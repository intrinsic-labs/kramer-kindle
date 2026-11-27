import os
import tempfile
import time
import unittest

from loomlib import params
from loomlib.engines import catalog, openrouter
from loomlib.engines.fake import FakeEngine
from loomlib.session import Session
from loomlib.web.service import Service


class KnobTest(unittest.TestCase):
    def test_steps_ladders_and_limits(self):
        temperature, tokens = params.BY_KEY["temperature"], params.BY_KEY["tokens"]
        self.assertEqual(temperature.turned(0.9, True), 1.0)
        self.assertEqual(temperature.turned(2, True), 2)
        self.assertEqual(tokens.turned(8, True), 12)
        self.assertEqual(tokens.turned(256, True), 256)
        self.assertEqual(tokens.clean("nonsense"), 8)

    def test_a_knob_at_its_off_value_is_not_sent(self):
        sent = params.sampling(dict(params.DEFAULTS, top_p=1, top_k=0, min_p=0.1))
        self.assertEqual(sent, {"temperature": 0.9, "min_p": 0.1})
        self.assertEqual(params.BY_KEY["top_k"].shown(0), "off")


class OpenRouterBodyTest(unittest.TestCase):
    def setUp(self):
        self.held, self.refresh, self.store = catalog._held, catalog._refresh, catalog._store
        # with no cache file the list looks stale, and a background refresh would swap in the
        # real catalog mid-test (it raced on CI): these tests read only the list they set. A refresh
        # an earlier test already started still ends in _store, so that is stilled too.
        catalog._refresh = lambda: None
        catalog._store = lambda models: None
        catalog._held = [
            {"id": "open/base", "open": True, "raw": True, "base": True, "params": ["temperature", "min_p", "seed"]},
            {"id": "closed/chat", "open": False, "raw": True, "params": ["reasoning"]},
        ]

    def tearDown(self):
        catalog._held, catalog._refresh, catalog._store = self.held, self.refresh, self.store

    def test_base_models_get_the_raw_prompt_and_only_settings_they_take(self):
        path, body = openrouter.OpenRouterEngine("open/base").body("Once", 8, {"temperature": 1.2, "top_k": 40, "min_p": 0.1}, 7)
        self.assertEqual(path, "/completions")
        self.assertEqual(body["prompt"], "Once")
        self.assertEqual((body["temperature"], body["min_p"], body["seed"]), (1.2, 0.1, 7))
        self.assertNotIn("top_k", body)

    def test_chat_models_are_asked_to_carry_on(self):
        path, body = openrouter.OpenRouterEngine("closed/chat").body("Once", 8, {"temperature": 1.2}, 7)
        self.assertEqual(path, "/chat/completions")
        self.assertEqual(body["messages"][-1], {"role": "user", "content": "Once"})
        self.assertNotIn("temperature", body)
        self.assertEqual(openrouter.OpenRouterEngine("closed/chat", style="raw").way(), "raw")

    def test_an_open_model_tuned_to_answer_is_asked_as_a_chat_unless_told_raw(self):
        catalog._held.append({"id": "open/instruct", "open": True, "raw": True, "base": False, "params": []})
        self.assertEqual(openrouter.OpenRouterEngine("open/instruct").way(), "chat")
        self.assertEqual(openrouter.OpenRouterEngine("open/instruct", style="raw").way(), "raw")

    def test_a_chat_reply_is_joined_with_its_space(self):
        self.assertEqual(openrouter.joined("The door", "opened"), " opened")
        self.assertEqual(openrouter.joined("The door ", "opened"), "opened")
        self.assertEqual(openrouter.joined("The door", ", then"), ", then")


class ServiceTest(unittest.TestCase):
    def test_generating_shows_progress_and_lets_the_reader_move(self):
        with tempfile.TemporaryDirectory() as d:
            settings = dict(params.DEFAULTS, engine="fake", branches=2, tokens=3,
                            openrouter={"key_file": os.path.join(d, "none"), "model": ""})
            session = Session(os.path.join(d, "s.json"), FakeEngine(), settings)
            session.edit("The door ")
            service = Service(session)
            state = service.do("generate", {})      # may already be finished: the fake engine does not wait
            for _ in range(50):
                if not state["busy"]:
                    break
                state = service.wait(state["v"], 2)
            self.assertIsNone(state["busy"])
            self.assertEqual(state["depth"], 1)             # moved to the first branch
            self.assertEqual(state["siblings"], 2)
            self.assertEqual(service.do("write", {"text": "x"})["depth"], 2)

    def test_the_tree_is_not_rewritten_while_branches_are_added(self):
        with tempfile.TemporaryDirectory() as d:
            settings = dict(params.DEFAULTS, engine="fake", openrouter={"key_file": os.path.join(d, "none"), "model": ""})
            service = Service(Session(os.path.join(d, "s.json"), FakeEngine(), settings))
            service.busy = {"done": 0, "total": 1, "text": "", "at": ""}
            self.assertIn("Stop first", service.do("delete", {})["status"])
            self.assertEqual(service.do("star", {})["starred"], True)


if __name__ == "__main__":
    unittest.main()
