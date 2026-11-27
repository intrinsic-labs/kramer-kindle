import os
import tempfile
import unittest

from relay.upstream import UpstreamError
from reader import actions
from reader.errors import ReadError
from reader.state import State
from reader.store import Saved

ID = "0123456789ab"
OLD = [{"k": "p", "t": "Risk"}, {"k": "p", "t": "Low"}, {"k": "p", "t": "Docs and copy, internal features and flags."}]
NEW = [{"k": "table", "t": "Risk Low Docs and copy, internal features and flags.", "head": ["Risk", "Ex"], "rows": [["Low", "Docs and copy, internal features and flags."]]}]


class FakeApp:
    def __init__(self):
        self.routes = {}

    def _put(self, path):
        return lambda fn: self.routes.__setitem__(path, fn) or fn

    get = post = lambda self, path: self._put(path)


class Feed:
    def __init__(self, result):
        self.result = result

    def read(self, url):
        if isinstance(self.result, Exception):
            raise self.result
        return dict(self.result, url=url)


class Refresh(unittest.TestCase):
    def route(self, result, blocks=OLD, url="https://x.test/a"):
        d = tempfile.mkdtemp()
        self.saved = Saved(os.path.join(d, "s"))
        self.saved.add({"id": ID, "url": url, "title": "T", "site": "x.test", "saved": "2026-01-02T03:04:05Z", "blocks": blocks})
        app = FakeApp()
        actions.mount(app, self.saved, State(os.path.join(d, "st.json")), None, Feed(result), None)
        return app.routes["/api/refresh"]

    def test_an_old_save_gets_the_new_blocks_and_keeps_the_rest(self):
        out = self.route({"title": "Other", "site": "y", "blocks": NEW})({}, {"id": ID})
        got = self.saved.get(ID)
        self.assertEqual((got["blocks"], got["title"], got["site"], got["saved"]), (NEW, "T", "x.test", "2026-01-02T03:04:05Z"))
        self.assertEqual(out["blocks"], NEW)

    def test_a_page_that_shrank_or_failed_leaves_the_copy_alone(self):
        for result in ({"title": "", "site": "", "blocks": [{"k": "p", "t": "Gone."}]}, ReadError("Login required.")):
            with self.assertRaises(UpstreamError):
                self.route(result)({}, {"id": ID})
            self.assertEqual(self.saved.get(ID)["blocks"], OLD)

    def test_without_a_web_address_nothing_is_read(self):
        with self.assertRaises(UpstreamError):
            self.route({"blocks": NEW}, url="file:///x")({}, {"id": ID})


if __name__ == "__main__":
    unittest.main()
