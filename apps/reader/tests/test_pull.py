import io
import json
import os
import subprocess
import tarfile
import tempfile
import time
import unittest

from reader.pull import Pull, unpack
from reader.state import State
from reader.store import Saved

BIN = os.path.join(os.path.dirname(__file__), "../../../bin/kindle-outbox")
UTILITY = os.path.join(os.path.dirname(__file__), "../../../bin/kindle-utility")   # the key's forced command
ART = {"url": "https://x.test/a", "title": "T", "site": "x.test", "saved": "2026-01-02T03:04:05Z", "blocks": [{"k": "p", "t": "hi"}]}


def tar_of(members):
    out = io.BytesIO()
    with tarfile.open(fileobj=out, mode="w") as tar:
        for name, data in members:
            info = tarfile.TarInfo(name)
            info.size = len(data)
            tar.addfile(info, io.BytesIO(data))
    return out.getvalue()


class Accepted(unittest.TestCase):
    def test_only_plain_hex_names(self):
        body = json.dumps(ART).encode()
        got = unpack(tar_of([("0123456789ab.json", body), ("../0123456789ac.json", body), ("sub/0123456789ad.json", body),
                               ("/etc/0123456789ae.json", body), ("./0123456789af.json", body), ("0123456789AB.json", body),
                               ("0123456789ab.txt", body), ("0123456789b0.json", b"{not json"),
                               ("folder.json.bak", b"{}"), ("x/folder.json", b"{}"), ("folder.json", b'{"safari": null, "brave": []}')]))
        self.assertEqual(list(got.articles), ["0123456789ab"])
        self.assertEqual(got.folder, {"safari": None, "brave": []})


class Pulling(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp()
        self.outbox = os.path.join(self.root, "outbox")
        os.makedirs(self.outbox)
        self.stand_in = os.path.join(self.root, "ssh")
        with open(self.stand_in, "w") as f:      # what sshd would do with the forced command
            f.write('#!/bin/sh\nSSH_ORIGINAL_COMMAND="$*" KINDLE_OUTBOX=%s KINDLE_SEEN=%s/seen.json '
                    'KINDLE_SAFARI_BOOKMARKS=/nonexistent KINDLE_BRAVE_BOOKMARKS="%s/*/Bookmarks" exec sh %s\n' % (self.outbox, self.root, self.root, UTILITY))
        self.saved = Saved(os.path.join(self.root, "saved"))
        self.state = State(os.path.join(self.root, "state.json"))
        self.pull = Pull(self.saved, self.state, "/etc/hosts", "nowhere", "sh " + self.stand_in)

    def test_pull_then_sent(self):
        for i in ("0123456789ab", "0123456789ac"):
            with open(os.path.join(self.outbox, i + ".json"), "w") as f:
                json.dump(dict(ART, id=i), f)
        os.symlink("/etc/hosts", os.path.join(self.outbox, "0123456789ad.json"))
        done = self.pull.run()
        self.assertEqual(done.fetched, 2)
        self.assertEqual(sorted(i["id"] for i in self.saved.list()), ["0123456789ab", "0123456789ac"])
        self.assertEqual(sorted(os.listdir(self.outbox)), ["0123456789ad.json"])      # the symlink was never offered
        self.assertEqual(self.pull.run().fetched, 0)

    def test_folder_json_drives_the_mirror(self):
        gone, kept = "0123456789a1", "0123456789a2"
        self.saved.add(dict(ART, id=gone, **{"from": "brave"}))
        self.saved.add(dict(ART, id=kept, **{"from": "safari"}))     # Safari unreadable in this run: kept
        self.saved.add(dict(ART, id="0123456789a3", **{"from": "news"}))
        os.makedirs(os.path.join(self.root, "Default"))
        with open(os.path.join(self.root, "Default", "Bookmarks"), "w") as f:
            json.dump({"roots": {"other": {"type": "folder", "name": "Other", "children": [
                {"type": "folder", "name": "Kindle", "children": [{"type": "url", "name": "n", "url": "http://127.0.0.1:9/x"}]}]}}}, f)
        done = self.pull.run()
        self.assertIn("Removed 1", done.message)
        self.assertEqual(sorted(i["id"] for i in self.saved.list()), [kept, "0123456789a3"])

    def test_tar_always_has_folder_json(self):
        env = dict(os.environ, KINDLE_OUTBOX=self.outbox, KINDLE_SEEN=self.root + "/seen.json",
                   KINDLE_SAFARI_BOOKMARKS="/nonexistent", KINDLE_BRAVE_BOOKMARKS="/nonexistent/*/Bookmarks")
        env.pop("SSH_ORIGINAL_COMMAND", None)
        out = subprocess.run(["python3", BIN], env=env, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout
        self.assertEqual(unpack(out).folder, {"safari": None, "brave": None})

    def test_no_key_does_nothing(self):
        quiet = Pull(self.saved, self.state, "/nonexistent/key", "nowhere", "sh " + self.stand_in)
        self.assertEqual(quiet.run().fetched, 0)
        self.assertFalse(quiet.configured())

    def test_background_pull_waits_its_delay_and_does_not_hold_the_caller(self):
        with open(os.path.join(self.outbox, "0123456789ab.json"), "w") as f:
            json.dump(ART, f)
        self.pull.in_background(0.6)
        self.assertEqual(self.saved.list(), [])               # not at launch
        for _ in range(100):
            time.sleep(0.1)
            if self.saved.list():
                break
        self.assertEqual(len(self.saved.list()), 1)

    def test_forced_command_refuses_anything_else(self):
        env = dict(os.environ, SSH_ORIGINAL_COMMAND="cat /etc/passwd", KINDLE_OUTBOX=self.outbox)
        done = subprocess.run(["python3", BIN], env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.assertEqual((done.returncode, done.stdout), (2, b""))

    def test_sent_ignores_bad_ids(self):
        keep = os.path.join(self.outbox, "0123456789ab.json")
        open(keep, "w").write("{}")
        env = dict(os.environ, SSH_ORIGINAL_COMMAND="sent ../0123456789ab 0123456789AB 0123456789ab.json x", KINDLE_OUTBOX=self.outbox)
        subprocess.run(["python3", BIN], env=env)
        self.assertTrue(os.path.exists(keep))
        env["SSH_ORIGINAL_COMMAND"] = "sent 0123456789ab"
        subprocess.run(["python3", BIN], env=env)
        self.assertFalse(os.path.exists(keep))


if __name__ == "__main__":
    unittest.main()
