import os
import tempfile
import unittest

from loomlib.engines import catalog, thinking
from loomlib.engines.openrouter import OpenRouterEngine
from loomlib.engines.refusal import refusal

MUST = {"id": "a/must", "open": False, "raw": True, "params": ["reasoning"], "thinks": {"must": True, "efforts": ["max", "high", "low"]}}
MAY = {"id": "a/may", "open": False, "raw": True, "params": ["reasoning", "temperature", "top_p"],
       "thinks": {"must": False, "efforts": ["high", "none"]}}
OLD = {"id": "a/old", "open": False, "raw": True, "params": ["reasoning", "temperature"]}      # a list kept from before `thinks`
PLAIN = {"id": "a/plain", "open": False, "raw": True, "params": ["temperature"], "thinks": None}


def answer(text, finish="stop"):
    return {"choices": [{"message": {"content": text}, "finish_reason": finish}]}


class Wire:
    """Stands in for openrouter.ai: hands back what it was given, in turn, and keeps what was sent."""
    def __init__(self, *replies):
        self.replies, self.sent = list(replies), []

    def ask(self, method, path, body=None, key="", timeout=60):
        self.sent.append(body)
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return reply


class RequestTest(unittest.TestCase):
    def test_off_where_it_may_be_and_the_least_where_it_must(self):
        self.assertEqual(thinking.request(MAY["thinks"], True), ({"effort": "none", "exclude": True}, 0))
        self.assertEqual(thinking.request(MUST["thinks"], True), ({"exclude": True, "effort": "low"}, thinking.ROOM))
        self.assertEqual(thinking.request(None, False), (None, 0))
        self.assertEqual(thinking.request(None, True), ({"effort": "none", "exclude": True}, 0))

    def test_a_model_with_no_none_on_offer_gets_its_least(self):
        self.assertEqual(thinking.request({"must": False, "efforts": ["high", "minimal"]}, True)[0]["effort"], "minimal")

    def test_an_effort_chosen_in_settings_is_sent_where_the_model_offers_it(self):
        self.assertEqual(thinking.request(MAY["thinks"], True, wanted="high"), ({"effort": "high", "exclude": True}, 8000))
        self.assertEqual(thinking.request(MAY["thinks"], True, wanted="medium")[0]["effort"], "none")     # not offered: least
        self.assertEqual(thinking.request(None, False, wanted="high"), (None, 0))

    def test_the_efforts_offered_leave_out_what_least_already_means(self):
        self.assertEqual(thinking.choices(MUST["thinks"], True), ["least", "high", "max"])
        self.assertEqual(thinking.choices(MAY["thinks"], True), ["least", "high"])
        self.assertEqual(thinking.choices(None, True), ["least", "low", "medium", "high"])
        self.assertEqual(thinking.choices(None, False), [])

    def test_one_that_must_and_lists_no_efforts_is_left_to_itself(self):
        self.assertEqual(thinking.request({"must": True, "efforts": []}, True), ({"exclude": True}, thinking.ROOM))


class EngineTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.key = os.path.join(self.dir.name, "key")
        with open(self.key, "w") as f:
            f.write("k")
        self.held, self.wire = catalog._held, catalog.wire
        catalog._held = [MUST, MAY, OLD, PLAIN]
        os.environ.pop("OPENROUTER_API_KEY", None)

    def tearDown(self):
        catalog._held, catalog.wire = self.held, self.wire
        self.dir.cleanup()

    def run_with(self, model, *replies, sampling=None):
        catalog.wire = Wire(*replies)
        engine = OpenRouterEngine(model, key_file=self.key)
        return engine.complete("Once", 16, sampling or {}, 7), catalog.wire.sent

    def test_a_model_that_must_think_is_given_room_for_it(self):
        text, sent = self.run_with("a/must", answer("upon a time"))
        self.assertEqual(text, " upon a time")
        self.assertEqual((sent[0]["reasoning"], sent[0]["max_tokens"]), ({"exclude": True, "effort": "low"}, 16 + thinking.ROOM))

    def test_with_room_to_think_the_length_is_asked_for_and_kept_to(self):
        text, sent = self.run_with("a/must", answer("word " * 200))
        self.assertIn("Write about 12 words", sent[0]["messages"][0]["content"])
        self.assertLessEqual(len(text), 16 * 5)
        self.assertFalse(text.endswith("wor"))
        _, sent = self.run_with("a/may", answer("upon"))
        self.assertNotIn("Write about", sent[0]["messages"][0]["content"])

    def test_a_refusal_to_switch_thinking_off_is_learned_from(self):
        no = refusal(400, {"message": "Reasoning is mandatory for this endpoint and cannot be disabled.", "code": 400})
        text, sent = self.run_with("a/old", no, answer("upon"))
        self.assertEqual(text, " upon")
        self.assertEqual(sent[0]["reasoning"]["effort"], "none")
        self.assertEqual((sent[1]["reasoning"], sent[1]["max_tokens"]), ({"exclude": True}, 16 + thinking.ROOM))

    def test_a_setting_a_model_refuses_is_left_out_the_second_time(self):
        no = refusal(400, {"message": "`temperature` and `top_p` cannot both be specified for this model.", "code": 400})
        text, sent = self.run_with("a/may", no, answer("upon"), sampling={"temperature": 0.9, "top_p": 0.95})
        self.assertIn("top_p", sent[0])
        self.assertEqual(("temperature" in sent[1], "top_p" in sent[1]), (True, False))

    def test_thinking_that_ate_the_allowance_is_asked_again_with_more(self):
        text, sent = self.run_with("a/must", answer("", "length"), answer("upon"))
        self.assertEqual(text, " upon")
        self.assertEqual(sent[1]["max_tokens"], 16 + 4 * thinking.ROOM)

    def test_other_refusals_are_not_tried_again(self):
        with self.assertRaises(Exception) as caught:
            self.run_with("a/plain", refusal(402, {"message": "Insufficient credits", "code": 402}))
        self.assertEqual(caught.exception.code, 402)
        self.assertEqual(len(catalog.wire.sent), 1)


if __name__ == "__main__":
    unittest.main()
