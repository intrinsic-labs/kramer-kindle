"""What is kept across launches (the shelf on disk, the page's stored copies) is drawn only by the
build that kept it: another build's views are of another shape."""
import json
import os
import tempfile
import unittest

from relay.httpd import App, build_of
from relay.shelf import Shelf


class KeptByAnotherBuild(unittest.TestCase):
    def test_a_copy_on_disk_from_another_build_is_never_answered(self):
        d = tempfile.mkdtemp()
        Shelf(d, build="old").put("chat:wl", {"blocks": ["old shape"]})
        self.assertIsNone(Shelf(d, build="new").peek("chat:wl"))
        self.assertEqual(Shelf(d, build="old").peek("chat:wl"), {"blocks": ["old shape"]})

    def test_a_copy_kept_before_builds_were_marked_is_not_answered_by_a_marked_build(self):
        d = tempfile.mkdtemp()
        Shelf(d).put("chat:wl", {"blocks": ["old shape"]})
        name = os.listdir(d)[0]
        with open(os.path.join(d, name), encoding="utf-8") as f:
            entry = json.load(f)
        del entry["build"]      # as the helper before this one wrote it
        with open(os.path.join(d, name), "w", encoding="utf-8") as f:
            json.dump(entry, f)
        self.assertIsNone(Shelf(d, build="new").peek("chat:wl"))
        self.assertEqual(Shelf(d).peek("chat:wl"), {"blocks": ["old shape"]})      # an app that marks no build: as before

    def test_the_build_is_the_code_and_the_page_reads_it(self):
        app_dir = tempfile.mkdtemp()
        static = os.path.join(app_dir, "static")
        os.makedirs(static)
        with open(os.path.join(app_dir, "view.py"), "w") as f:
            f.write("SHAPE = 1\n")
        app = App(static)
        first = app.mark_build()
        with open(os.path.join(static, "build.js")) as f:
            self.assertEqual(f.read(), "var RELAY_BUILD = %s;\n" % json.dumps(first))
        self.assertEqual(build_of(app_dir), first)      # build.js and key.js are not part of it
        with open(os.path.join(app_dir, "view.py"), "w") as f:
            f.write("SHAPE = 2\n")
        self.assertNotEqual(build_of(app_dir), first)


if __name__ == "__main__":
    unittest.main()
