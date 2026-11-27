import io
import os
import subprocess
import sys
import tarfile
import shutil
import tempfile
import threading
import unittest

from notes import reading, tags
from notes.backup import Backup, pack
from notes.library import Library, NoteError
from notes.names import clean, file_title, safe_id, title

REPO = os.path.join(os.path.dirname(__file__), "..", "..", "..")


def manifest(where: str, sizes: dict) -> str:
    path = os.path.join(where, "manifest")
    with open(path, "w") as f:
        f.write("".join("%d\t%s\n" % (n, name) for name, n in sizes.items()))
    return path


def mac_tar(where: str, files: dict, sizes=None, manifest_first=True) -> str:
    """A hand-made tar for bin/kindle-notes: a MANIFEST and the files."""
    path = os.path.join(where, "t.tar")
    with tarfile.open(path, "w") as tar:
        if manifest_first:
            tar.add(manifest(where, files and (sizes if sizes is not None else {k: len(v) for k, v in files.items()}) or {}), arcname="MANIFEST")
        for name, body in files.items():
            info = tarfile.TarInfo(name)
            info.size = len(body)
            tar.addfile(info, io.BytesIO(body))
    return path


def to_mac(tar: str, mac: str):
    with open(tar, "rb") as f:
        return subprocess.run([sys.executable, os.path.join(REPO, "bin", "kindle-notes")], stdin=f, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, env=dict(os.environ, KINDLE_NOTES=mac))


class Names(unittest.TestCase):
    def test_title_and_file(self):
        self.assertEqual(title("\n# Loom: ideas?\nmore"), "Loom: ideas?")
        self.assertEqual(clean("Loom: ideas? "), "Loom ideas")
        self.assertEqual(clean("..."), "Untitled")

    def test_ids(self):
        self.assertEqual(safe_id("Ideas/Loom.md"), "Ideas/Loom.md")
        for bad in ("../x.md", "a/b/c.md", ".trash/x.md", "x.txt", "a/../x.md", "/etc/x.md", "a\\b.md", ""):
            self.assertEqual(safe_id(bad), "", bad)


class Tags(unittest.TestCase):
    def test_found(self):
        text = "# Heading\nabout #idea and #work/kindle, not `#code` or a#b or http://x/#frag\n```\n#no\n```\n#Idea"
        self.assertEqual(tags.find(text), ["idea", "work/kindle"])
        self.assertTrue(tags.has(["work/kindle"], "work"))
        self.assertFalse(tags.has(["working"], "work"))


class Notes(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.lib = Library(self.dir.name)

    def tearDown(self):
        self.dir.cleanup()

    def test_save_renames_with_title(self):
        made = self.lib.new()
        saved = self.lib.save(made["id"], "# First thought\nwords #idea")
        self.assertEqual(saved["id"], "First thought.md")
        self.assertEqual(self.lib.save(saved["id"], "# First thought\nmore")["id"], "First thought.md")
        other = self.lib.save(self.lib.new()["id"], "first thought\nanother")
        self.assertEqual(other["id"], "first thought 2.md")
        self.assertEqual(self.lib.save(other["id"], "first thought\nagain")["id"], "first thought 2.md")
        self.assertEqual(len(self.lib.notes()), 2)

    def test_folders_tags_search(self):
        self.lib.add_folder("Ideas")
        a = self.lib.save(self.lib.new("Ideas")["id"], "Loom\nbranching #writing")["id"]
        self.lib.save(self.lib.new()["id"], "Groceries\nmilk")
        self.assertEqual(a, "Ideas/Loom.md")
        self.assertEqual([n["title"] for n in self.lib.notes("Ideas")], ["Loom"])
        self.assertEqual([n["title"] for n in self.lib.notes("")], ["Groceries"])
        self.assertEqual([n["title"] for n in self.lib.notes(tag="writing")], ["Loom"])
        self.assertEqual([n["title"] for n in self.lib.notes(q="MILK")], ["Groceries"])
        self.assertEqual(self.lib.tags(), [{"tag": "writing", "count": 1}])
        moved = self.lib.move(a, "")["id"]
        self.assertEqual(moved, "Loom.md")
        self.assertEqual(self.lib.remove_folder("Ideas"), {"removed": "Ideas"})

    def test_delete_goes_to_trash_and_bad_ids_refused(self):
        made = self.lib.save(self.lib.new()["id"], "Gone")["id"]
        self.assertTrue(self.lib.delete(made)["deleted"])
        self.assertEqual(self.lib.notes(), [])
        self.assertEqual(len(os.listdir(os.path.join(self.dir.name, ".trash"))), 1)
        for bad in ("../x.md", ".trash/x.md"):
            with self.assertRaises(NoteError):
                self.lib.save(bad, "x")

    def test_backup_round_trip(self):
        self.lib.add_folder("Ideas")
        self.lib.save(self.lib.new("Ideas")["id"], "Loom\nwords")
        gone = self.lib.save(self.lib.new()["id"], "Old")["id"]
        with tempfile.TemporaryDirectory() as mac:
            os.environ["KINDLE_NOTES"] = mac
            send = Backup(self.dir.name, "", "", "%s %s" % (sys.executable, os.path.join(REPO, "bin", "kindle-notes")))
            self.assertEqual(send.run()["said"], "Backed up 2 notes to the Mac.")
            self.assertTrue(os.path.isfile(os.path.join(mac, "Ideas", "Loom.md")))
            self.lib.delete(gone)
            self.assertTrue(send.run()["sent"])
            self.assertFalse(os.path.exists(os.path.join(mac, "Old.md")))
            self.assertEqual(len(os.listdir(os.path.join(mac, ".trash"))), 1)
            log = subprocess.run(["git", "-C", mac, "log", "--oneline"], stdout=subprocess.PIPE).stdout.decode()
            self.assertEqual(len(log.strip().split("\n")), 2)
            del os.environ["KINDLE_NOTES"]

    def test_mac_refuses_names_outside(self):
        with tempfile.TemporaryDirectory() as mac, tempfile.TemporaryDirectory() as src:
            path = os.path.join(src, "evil.tar")
            with open(os.path.join(src, "x"), "w") as f:
                f.write("x")
            with tarfile.open(path, "w") as tar:
                tar.add(manifest(src, {"ok.md": 1}), arcname="MANIFEST")
                for name in ("../out.md", "a/b/c.md", ".git/config.md", "ok.md", "script.sh"):
                    tar.add(os.path.join(src, "x"), arcname=name)
            with open(path, "rb") as f:
                done = subprocess.run([sys.executable, os.path.join(REPO, "bin", "kindle-notes")], stdin=f,
                                      stdout=subprocess.PIPE, env=dict(os.environ, KINDLE_NOTES=mac))
            self.assertEqual(done.stdout.strip(), b"kept 1")
            self.assertEqual(sorted(n for n in os.listdir(mac) if n != ".git"), ["ok.md"])
            self.assertFalse(os.path.exists(os.path.join(mac, ".git", "config.md")))
            self.assertFalse(os.path.exists(os.path.join(os.path.dirname(mac), "out.md")))


class Safety(unittest.TestCase):
    """What must never happen to his words."""
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.root = os.path.join(self.dir.name, "notes")
        self.lib = Library(self.root)

    def tearDown(self):
        self.dir.cleanup()

    def write(self, name, raw):
        with open(os.path.join(self.root, name), "wb") as f:
            f.write(raw)

    def test_too_big_or_not_utf8_is_refused_not_cut(self):
        self.write("Big.md", b"# Big\n" + b"x" * (2 * 1024 * 1024 + 10))
        self.write("Latin.md", "# Caf\xe9\n".encode("latin-1"))
        for name in ("Big.md", "Latin.md"):
            with self.assertRaises(NoteError):
                self.lib.read(name)
        with self.assertRaises(NoteError):      # a page holding an old copy can't write over a big file either
            self.lib.save("Big.md", "short")
        self.assertEqual(os.path.getsize(os.path.join(self.root, "Big.md")), 2 * 1024 * 1024 + 16)
        self.assertEqual(sorted(n["title"] for n in self.lib.notes()), ["Big", "Caf\ufffd"])      # still listed

    def test_crlf_note_stays_crlf(self):
        self.write("Win.md", b"# Win\r\nline\r\n")
        text = self.lib.read("Win.md")["text"]
        self.assertEqual(text, "# Win\nline\n")
        self.lib.save("Win.md", text + "more\n")
        with open(os.path.join(self.root, "Win.md"), "rb") as f:
            self.assertEqual(f.read(), b"# Win\r\nline\r\nmore\r\n")
        self.lib.save(self.lib.new()["id"], "Unix\nline")
        with open(os.path.join(self.root, "Unix.md"), "rb") as f:
            self.assertNotIn(b"\r", f.read())

    def test_failed_write_leaves_the_note_and_no_part_file(self):
        saved = self.lib.save(self.lib.new()["id"], "Keep\nme")["id"]
        real = os.fsync
        os.fsync = lambda fd: (_ for _ in ()).throw(OSError(28, "No space left on device"))
        try:
            with self.assertRaises(OSError):
                self.lib.save(saved, "Keep\nme and a lot more")
        finally:
            os.fsync = real
        self.assertEqual(self.lib.read(saved)["text"], "Keep\nme")
        self.assertEqual([n for n in os.listdir(self.root) if n.endswith(".part")], [])

    def test_stale_part_files_swept_at_start(self):
        self.lib.add_folder("Ideas")
        self.write("Half.md.part", b"x")
        self.write("Ideas/Half.md.part", b"x")
        self.write("Real.md", b"# Real")
        Library(self.root)
        self.assertEqual(sorted(n for n in os.listdir(self.root) if n != "Ideas"), ["Real.md"])
        self.assertEqual(os.listdir(os.path.join(self.root, "Ideas")), [])

    def test_missing_root_fails_and_is_not_recreated(self):
        made = self.lib.save(self.lib.new()["id"], "Here")["id"]
        shutil.rmtree(self.root)
        for call in (lambda: self.lib.save(made, "words"), lambda: self.lib.new("", "words"), lambda: self.lib.add_folder("F"),
                     lambda: self.lib.delete(made)):
            try:
                call()
            except NoteError as err:
                self.assertIn("not there", str(err))
        self.assertFalse(os.path.exists(self.root))

    def test_new_with_the_same_token_is_one_note(self):
        first = self.lib.new("", "Idea\nfirst", "tok1")["id"]
        again = self.lib.new("", "Idea\nfirst and more", "tok1")["id"]
        self.assertEqual(first, again)
        self.assertEqual(len(self.lib.notes()), 1)
        self.assertEqual(self.lib.read(first)["text"], "Idea\nfirst and more")
        renamed = self.lib.save(first, "Other\ntitle")["id"]      # a rename moves the token with it
        self.assertEqual(self.lib.new("", "Other\ntitle 2", "tok1")["id"], renamed)
        self.assertEqual(len(self.lib.notes()), 1)

    def test_trash_names_never_collide(self):
        self.lib.add_folder("A")
        one = self.lib.save(self.lib.new()["id"], "Same")["id"]
        two = self.lib.save(self.lib.new("A")["id"], "Same")["id"]
        three = self.lib.save(self.lib.new()["id"], "Same")["id"]
        for i in (one, two, three):
            self.lib.delete(i)
        self.assertEqual(len(os.listdir(os.path.join(self.root, ".trash"))), 3)

    def test_remove_folder_takes_only_debris_and_holds_the_lock(self):
        self.lib.add_folder("F")
        self.write("F/x.md.part", b"x")
        self.write("F/.hidden", b"x")
        self.assertEqual(self.lib.remove_folder("F"), {"removed": "F"})
        self.lib.add_folder("G")
        self.lib.save(self.lib.new("G")["id"], "Note")
        with self.assertRaises(NoteError):
            self.lib.remove_folder("G")
        self.assertEqual(len(self.lib.notes("G")), 1)
        with self.lib.one:      # both wait for a write in progress rather than cutting into it
            t = threading.Thread(target=self.lib.add_folder, args=("H",))
            t.start()
            t.join(0.3)
            self.assertTrue(t.is_alive())
        t.join(2)
        self.assertTrue(os.path.isdir(os.path.join(self.root, "H")))

    def test_shelves_one_pass_and_cache_forgets_renamed(self):
        a = self.lib.save(self.lib.new()["id"], "Old name #t")["id"]
        self.assertEqual(self.lib.shelves()["tags"], [{"tag": "t", "count": 1}])
        self.lib.save(a, "New name #t")
        self.lib.shelves()
        self.assertEqual(len(self.lib._seen), 1)
        self.assertEqual(self.lib.shelves()["all"], 1)

    def test_pack_sizes_from_bytes_read_and_lists_a_manifest(self):
        self.lib.save(self.lib.new()["id"], "One\nwords")
        data, count = pack(self.root)
        self.assertEqual(count, 1)
        with tarfile.open(fileobj=io.BytesIO(data)) as tar:
            names = tar.getnames()
            self.assertEqual(names[0], "MANIFEST")
            self.assertIn("9\tOne.md", tar.extractfile("MANIFEST").read().decode())
            self.assertEqual(tar.extractfile("One.md").read(), b"One\nwords")


class Mac(unittest.TestCase):
    """bin/kindle-notes, against a temp folder and tars made here."""
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.mac = os.path.join(self.dir.name, "mac")
        self.src = os.path.join(self.dir.name, "src")
        os.makedirs(self.src)

    def tearDown(self):
        self.dir.cleanup()

    def send(self, files, **kw):
        return to_mac(mac_tar(self.src, files, **kw), self.mac)

    def test_no_manifest_or_a_short_tar_changes_nothing(self):
        self.assertEqual(self.send({"a.md": b"A", "b.md": b"B"}).returncode, 0)
        done = self.send({"a.md": b"A"}, manifest_first=False)
        self.assertEqual(done.returncode, 2)
        self.assertIn(b"no list of notes", done.stderr)
        done = self.send({"a.md": b"A"}, sizes={"a.md": 1, "b.md": 1})      # b.md listed, never arrived
        self.assertEqual(done.returncode, 2)
        self.assertEqual(sorted(n for n in os.listdir(self.mac) if n != ".git"), ["a.md", "b.md"])

    def test_empty_or_under_half_is_refused_and_nothing_is_removed(self):
        self.send({"%d.md" % i: b"x" for i in range(12)})
        for few in ({}, {"%d.md" % i: b"x" for i in range(5)}):
            done = self.send(few)
            self.assertEqual(done.returncode, 3)
            self.assertIn(b"refused", done.stderr)
        self.assertEqual(len([n for n in os.listdir(self.mac) if n.endswith(".md")]), 12)
        self.assertEqual(self.send({"%d.md" % i: b"x" for i in range(6)}).returncode, 0)      # half is fine
        self.assertEqual(len([n for n in os.listdir(self.mac) if n.endswith(".md")]), 6)

    def test_a_few_notes_may_be_tidied_to_one_but_not_to_none(self):
        self.send({"%d.md" % i: b"x" for i in range(4)})
        self.assertEqual(self.send({}).returncode, 3)
        self.assertEqual(self.send({"0.md": b"x"}).returncode, 0)
        self.assertEqual(len([n for n in os.listdir(self.mac) if n.endswith(".md")]), 1)

    def test_first_backup_of_nothing_is_fine(self):
        self.assertEqual(self.send({}).returncode, 0)

    def test_what_was_changed_on_the_mac_is_committed_before_it_is_written_over(self):
        self.send({"a.md": b"from kindle"})
        with open(os.path.join(self.mac, "a.md"), "wb") as f:
            f.write(b"edited on the mac")
        with open(os.path.join(self.mac, "mac only.md"), "wb") as f:
            f.write(b"written here")
        self.send({"a.md": b"from kindle", "b.md": b"B"})
        show = lambda spec: subprocess.run(["git", "-C", self.mac, "show", spec], stdout=subprocess.PIPE).stdout
        self.assertEqual(show("HEAD~1:a.md"), b"edited on the mac")
        self.assertEqual(show("HEAD~1:mac only.md"), b"written here")
        self.assertFalse(os.path.exists(os.path.join(self.mac, "mac only.md")))

    def test_backup_says_why_the_mac_refused(self):
        lib = tempfile.TemporaryDirectory()
        os.makedirs(self.mac)
        for i in range(4):
            with open(os.path.join(self.mac, "%d.md" % i), "w") as f:
                f.write("x")
        os.environ["KINDLE_NOTES"] = self.mac
        try:
            said = Backup(lib.name, "", "", "%s %s" % (sys.executable, os.path.join(REPO, "bin", "kindle-notes"))).run()
        finally:
            del os.environ["KINDLE_NOTES"]
            lib.cleanup()
        self.assertFalse(said["sent"])
        self.assertIn("kept its old copy", said["said"])


class Reading(unittest.TestCase):
    def test_plain_blocks(self):
        got = reading.blocks("\n# Old title\n\n## Not a heading\n- [ ] one\n- [ ] two\n\nlast <b>")
        self.assertEqual(got, [{"k": "title", "x": "Old title"}, {"k": "p", "x": "## Not a heading\n- [ ] one\n- [ ] two"},
                               {"k": "p", "x": "last <b>"}])
        self.assertEqual(reading.blocks(" \n"), [])

    def test_long_paragraph_is_cut(self):
        got = reading.blocks("T\n\n" + "A sentence here. " * 100)
        self.assertGreater(len(got), 2)
        self.assertTrue(all(len(b["x"]) <= reading.PIECE for b in got))


class PlainTitles(unittest.TestCase):
    def test_old_hash_title_shows_without_it(self):
        self.assertEqual(title("# Loom ideas\nmore"), "Loom ideas")

    def test_other_marks_are_just_characters(self):
        self.assertEqual(title("## Plan"), "## Plan")
        self.assertEqual(title("- [ ] buy milk"), "- [ ] buy milk")
        self.assertEqual(title("**Bold** `x`"), "**Bold** `x`")
        self.assertEqual(title("#tag first"), "#tag first")

    def test_file_names_keep_old_rule(self):
        self.assertEqual(file_title("## Plan\nx"), "Plan")
        self.assertEqual(file_title("**Bold** `x`"), "Bold x")


class StoredText(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.lib = Library(self.dir.name)

    def tearDown(self):
        self.dir.cleanup()

    def test_old_notes_keep_text_and_file_name(self):
        text = "# Old\n\n## Part\n- [ ] a\r\n**b**\n"
        path = os.path.join(self.dir.name, "Old.md")
        with open(path, "wb") as f:
            f.write(text.encode("utf-8"))
        def stored():
            with open(path, "rb") as f:
                return f.read()
        before = stored()
        self.assertEqual(self.lib.read("Old.md")["text"], text.replace("\r\n", "\n"))
        self.assertEqual(stored(), before)      # opening writes nothing
        self.assertEqual(self.lib.save("Old.md", text)["id"], "Old.md")      # saving as it is keeps the file
        listed = self.lib.notes()[0]
        self.assertEqual((listed["title"], listed["line"]), ("Old", "## Part"))

    def test_hash_two_note_is_not_renamed(self):
        lib = self.lib
        note = lib.new("", "## Plan\nx")["id"]
        self.assertEqual(note, "Plan.md")
        self.assertEqual(lib.save(note, "## Plan\nx more")["id"], "Plan.md")
        self.assertEqual(lib.notes()[0]["title"], "## Plan")

    def test_preview_is_the_next_non_empty_line(self):
        self.lib.new("", "Title\n\n\nsecond line\nthird line")
        self.assertEqual(self.lib.notes()[0]["line"], "second line")
        self.lib.new("", "Only a title")
        self.assertEqual([n["line"] for n in self.lib.notes() if n["title"] == "Only a title"], [""])


if __name__ == "__main__":
    unittest.main()
