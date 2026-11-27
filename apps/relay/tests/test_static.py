"""Nested assets in dev mode stay inside the static root."""
import io
from pathlib import Path
import tempfile
import unittest
from relay.httpd import App, _handler


class Static(unittest.TestCase):
    def test_svg_nested_and_traversal(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder) / 'static'
            (root / 'icons').mkdir(parents=True)
            (root / 'icons/note.svg').write_text('<svg/>')
            outside = Path(folder) / 'outside.svg'
            outside.write_text('private')
            (root / 'icons/escape.svg').symlink_to(outside)
            handler = _handler(App(str(root), dev=True))

            def get(path):
                q = handler.__new__(handler)
                q.path, q.wfile, headers, status = path, io.BytesIO(), {}, []
                q.send_response = status.append
                q.send_header = lambda k, v: headers.update({k: v})
                q.end_headers = lambda: None
                q._send = lambda code, body: status.append(code)
                q.do_GET()
                return status[0], headers, q.wfile.getvalue()

            code, headers, body = get('/icons/note.svg')
            self.assertEqual(code, 200)
            self.assertTrue(headers['Content-Type'].startswith('image/svg+xml'))
            self.assertEqual(body, b'<svg/>')
            self.assertEqual(get('/../outside.svg')[0], 404)
            self.assertEqual(get('/icons/escape.svg')[0], 404)
            self.assertEqual(get('/icons/missing.svg')[0], 404)
