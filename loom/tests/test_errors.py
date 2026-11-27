import os
import tempfile
import time
import unittest

from loomlib import params
from loomlib.engines import catalog
from loomlib.engines.fake import FakeEngine
from loomlib.engines.refusal import refusal
from loomlib.session import Session
from loomlib.web.service import Service


class Refuses(FakeEngine):
    def complete(self, prompt, tokens, sampling, seed, on_text=None):
        raise refusal(429, {"message": "Rate limit exceeded", "code": 429})


class RefusalTest(unittest.TestCase):
    def test_a_known_status_gets_a_heading_and_the_message(self):
        err = refusal(402, {"message": "Insufficient credits", "code": 402})
        self.assertEqual((err.title, err.code), ("Out of credit (HTTP 402)", 402))
        self.assertIn("It said: Insufficient credits", str(err))

    def test_the_hosts_own_words_and_name_are_passed_on(self):
        err = refusal(502, {"message": "Provider returned error", "code": 502,
                            "metadata": {"raw": '{"error":{"message":"model overloaded"}}', "provider_name": "Acme"}})
        self.assertIn("Provider returned error: model overloaded (host: Acme)", str(err))

    def test_an_unlisted_status_and_no_body_still_read(self):
        self.assertEqual(refusal(418, None).title, "Request refused (HTTP 418)")
        self.assertEqual(refusal(599, "nonsense").title, "OpenRouter fault (HTTP 599)")

    def test_base_models_go_by_name(self):
        self.assertTrue(catalog.is_base({"id": "meta-llama/llama-3.1-405b", "name": "Meta: Llama 3.1 405B (base)"}))
        self.assertFalse(catalog.is_base({"id": "x/based-7b", "name": "Database"}))
        self.assertFalse(catalog.is_base({"id": "x/y-base-instruct", "name": "Y"}))


class NoticeTest(unittest.TestCase):
    def test_a_failed_generate_is_held_until_dismissed(self):
        with tempfile.TemporaryDirectory() as d:
            settings = dict(params.DEFAULTS, engine="fake", branches=2, tokens=3,
                            openrouter={"key_file": os.path.join(d, "none"), "model": ""})
            session = Session(os.path.join(d, "s.json"), Refuses(), settings)
            session.edit("Once ")
            service = Service(session)
            service.do("generate", {})
            for _ in range(100):
                if not service.busy:
                    break
                time.sleep(0.02)
            held = service.reader()["notice"]
            self.assertEqual(held["title"], "Too many requests (HTTP 429)")
            self.assertIn("Rate limit exceeded", held["text"])
            self.assertEqual(service.do("next", {})["notice"]["n"], held["n"])      # moving about does not lose it
            self.assertIsNone(service.do("dismiss", {})["notice"])
