import unittest

from loomlib.engines import catalog
from loomlib.web import modelcard

LISTED = {"id": "acme/storyteller-12b", "name": "Acme: Storyteller 12B", "created": 1721347200,
          "description": "A 12B model\nfor stories.", "context_length": 131072, "hugging_face_id": "acme/Storyteller-12B",
          "architecture": {"input_modalities": ["text", "image"], "tokenizer": "Mistral"},
          "pricing": {"prompt": "0.000000029", "completion": "0.00000003"},
          "top_provider": {"max_completion_tokens": 16384, "is_moderated": False},
          "supported_parameters": ["temperature", "top_p", "tools"], "knowledge_cutoff": "2024-04-30",
          "endpoints": [catalog.CHAT, catalog.COMPLETIONS]}


class ModelCardTest(unittest.TestCase):
    def setUp(self):
        self.held, catalog._held = catalog._held, [catalog.slim(LISTED)]
        self.settings = {"engine": "openrouter", "openrouter": {"model": "acme/storyteller-12b"},
                         "local": {"model": "/nowhere/tiny.gguf", "models_dir": "/nowhere"}}

    def tearDown(self):
        catalog._held = self.held

    def test_a_listed_model_is_described_from_what_openrouter_gives(self):
        card = modelcard.card(self.settings, "acme/storyteller-12b")
        facts = dict(card["facts"])
        self.assertEqual((card["name"], card["current"], card["says"]), ("Acme: Storyteller 12B", True, "A 12B model for stories."))
        self.assertEqual((facts["Made by"], facts["Released"], facts["Kind"]), ("Acme", "Jul 2024", "open weights"))
        self.assertEqual((facts["Reads up to"], facts["Writes up to"]), ("131,072 tokens", "16,384 tokens"))
        self.assertEqual(facts["Price out"], "$0.03 per million tokens")
        self.assertEqual((facts["Asked as"], facts["Also reads"]), ("raw text or chat", "image"))
        self.assertNotIn("Moderated", facts)

    def test_an_unlisted_model_has_no_card(self):
        self.assertIsNone(modelcard.card(self.settings, "acme/gone"))

    def test_a_model_file_here_is_described_too(self):
        card = modelcard.card(self.settings, "/nowhere/tiny.gguf")
        self.assertEqual((card["name"], dict(card["facts"])["Size"]), ("tiny", "file missing"))
        self.assertIsNone(modelcard.card(self.settings, "/elsewhere/other.gguf"))


if __name__ == "__main__":
    unittest.main()
