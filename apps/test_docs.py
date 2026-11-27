"""The docs against the code: fails when the feature map or the device doc
misses something the code has, when a port is claimed twice or disagrees with
its launcher, or when a doc names a path or link that does not exist.
Run with the other helpers' tests: cd apps && python3 -B -m unittest discover -s . -t . -p 'test_*.py'"""
from __future__ import annotations

import glob
import os
import re
import unittest

from manifest import load

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAP = os.path.join(ROOT, "docs", "feature-map.md")
DEVICE = os.path.join(ROOT, "docs", "device.md")
TOP = ("apps", "bin", "device", "design", "docs", "games", "llm", "loom", "rootfs")   # a backticked path starting here must exist
ROOT_FILES = ("AGENTS.md", "README.md", "CLAUDE.md")
TICKS = re.compile(r"`([^`\n]+)`")
LINK = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")


def read(path: str) -> str:
    with open(path, encoding="utf-8") as f:
        return f.read()


def rel(path: str) -> str:
    return os.path.relpath(path, ROOT)


def docs() -> list:
    """Every Markdown file in the repository that is ours (not under an ignored build folder)."""
    found = []
    for here, dirs, files in os.walk(ROOT):
        dirs[:] = [d for d in dirs if not d.startswith(".") and d not in ("dist", "bible-out", "__pycache__", "node_modules", "private")]
        found += [os.path.join(here, f) for f in files if f.endswith(".md")]
    return sorted(found)


def slug(heading: str) -> str:
    """GitHub's anchor for a heading."""
    text = re.sub(r"[`*_]", "", heading.strip().lower())
    text = re.sub(r"[^\w\- ]", "", text)
    return text.replace(" ", "-")


def anchors(path: str) -> set:
    return {slug(line.lstrip("#")) for line in read(path).splitlines() if re.match(r"#{1,6} ", line)}


def code_ports() -> dict:
    """{port: {app, ...}} from manifests, helpers' PORT constants and the controls helper."""
    ports: dict = {}

    def claim(port, app):
        ports.setdefault(int(port), set()).add(app)

    for app in load(ROOT):
        if app.get("port") is not None:
            claim(app["port"], app["id"])
    controls = re.search(r"^PORT=(\d+)", read(os.path.join(ROOT, "device", "home", "controls.sh")), re.M)
    claim(controls.group(1), "home")
    for app, port in helper_ports().items():
        claim(port, app)
    return ports


def helper_ports() -> dict:
    """{app: port} from each Python helper's own PORT constant."""
    found = {}
    sources = glob.glob(os.path.join(ROOT, "apps", "*", "config.py")) + glob.glob(os.path.join(ROOT, "apps", "*", "__main__.py"))
    for path in sources:
        m = re.search(r"^PORT = (\d+)", read(path), re.M)
        if m:
            found[os.path.basename(os.path.dirname(path))] = int(m.group(1))
    m = re.search(r"^PORT = (\d+)", read(os.path.join(ROOT, "loom", "loomlib", "web", "server.py")), re.M)
    found["loom"] = int(m.group(1))
    return found


class FeatureMapNamesTheCode(unittest.TestCase):
    def setUp(self):
        self.map = read(MAP)

    def missing(self, names):
        return sorted(n for n in names if n not in self.map)

    def test_every_web_app_is_in_the_map(self):
        apps = ["apps/%s/" % os.path.basename(os.path.dirname(d)) for d in glob.glob(os.path.join(ROOT, "apps", "*", "static"))]
        self.assertEqual(self.missing(apps), [], "web apps with a static/ folder but no feature-map entry")

    def test_every_library_entry_is_in_the_map(self):
        entries = [rel(p) for p in glob.glob(os.path.join(ROOT, "device", "launcher", "*.sh"))]
        self.assertEqual(self.missing(entries), [], "device/launcher scripts the feature map does not name")

    def test_every_mac_script_is_in_the_map(self):
        scripts = [rel(p) for p in glob.glob(os.path.join(ROOT, "bin", "*")) if os.path.isfile(p)]
        self.assertEqual(self.missing(scripts), [], "bin/ scripts the feature map does not name")

    def test_every_game_is_in_the_map(self):
        games = ["games/%s/" % os.path.basename(os.path.dirname(d)) for d in glob.glob(os.path.join(ROOT, "games", "*", "src"))]
        self.assertTrue(games, "no games found: has games/ moved?")
        self.assertEqual(self.missing(games), [], "games the feature map does not name")

    def test_every_port_is_in_the_map_and_the_device_doc(self):
        device = read(DEVICE)
        for port in code_ports():
            self.assertIn(str(port), self.map, "port %d is in the code but not the feature map" % port)
            self.assertRegex(device, r"\| %d \|" % port, "port %d has no row in device.md's ports table" % port)


class PortsAgree(unittest.TestCase):
    def test_no_two_apps_claim_a_port(self):
        shared = {port: sorted(apps) for port, apps in code_ports().items() if len(apps) > 1}
        self.assertEqual(shared, {}, "ports claimed by more than one app")

    def test_a_helper_listens_where_its_manifest_says(self):
        launched = {app["id"]: app["port"] for app in load(ROOT) if app.get("port") is not None}
        helpers = helper_ports()
        for app, port in launched.items():
            self.assertEqual(helpers.get(app), port, "%s is launched on %d but its helper says %s" % (app, port, helpers.get(app)))


class AppIdsAreLipcNames(unittest.TestCase):
    """A page's app id (config.xml) is a LIPC name, which follows D-Bus rules: parts of letters,
    digits and _, none starting with a digit. mesquite cannot take another, and the app fails to
    start ("Application Error"). webapp.sh names it net.klinux.<folder>, so the folder must match."""

    def test_every_app_id_is_a_lipc_name_and_matches_its_folder(self):
        bad = []
        for cfg in glob.glob(os.path.join(ROOT, "apps", "*", "static", "config.xml")):
            folder = cfg.split(os.sep)[-3]
            ids = re.findall(r'<widget id="([^"]+)"', read(cfg))
            if ids != ["net.klinux." + folder]:
                bad.append("%s: id %s, folder %s" % (rel(cfg), ids, folder))
            elif not all(re.match(r"^[A-Za-z_][A-Za-z0-9_]*$", part) for part in ids[0].split(".")):
                bad.append("%s: %s is not a LIPC name" % (rel(cfg), ids[0]))
        self.assertEqual(bad, [])


class DeviceDocNamesTheCode(unittest.TestCase):
    def setUp(self):
        self.device = read(DEVICE)

    def test_every_boot_job_is_in_the_device_doc(self):
        jobs = [rel(p) for p in glob.glob(os.path.join(ROOT, "device", "**", "*.conf"), recursive=True)]
        self.assertTrue(jobs, "no boot jobs found: has device/ moved?")
        self.assertEqual(sorted(j for j in jobs if j not in self.device), [], "boot jobs device.md does not name")

    def test_every_flag_file_is_in_the_device_doc(self):
        flags = set()
        for folder in ("device", "bin"):
            for here, _, files in os.walk(os.path.join(ROOT, folder)):
                for name in files:
                    try:
                        text = read(os.path.join(here, name))
                    except UnicodeDecodeError:
                        continue          # a binary asset, not a script
                    flags.update(re.findall(r"(?:/mnt/us/klinux/|\$KL/|klinux/)([a-z]+-[a-z]+)\b", text))
        self.assertTrue(flags, "no flag files found: has the pattern changed?")
        self.assertEqual(sorted(f for f in flags if "/mnt/us/klinux/" + f not in self.device), [],
                         "flag files in /mnt/us/klinux that device.md does not name")


class DocsPointAtRealThings(unittest.TestCase):
    def test_backticked_repository_paths_exist(self):
        broken = []
        for doc in docs():
            for raw in TICKS.findall(read(doc)):
                word = raw.split()[0].split("#")[0]
                if not word.startswith(tuple(t + "/" for t in TOP)) and word not in ROOT_FILES:
                    continue
                if any(c in word for c in "<>*${}|"):
                    continue          # a pattern or placeholder, not a path
                if not os.path.exists(os.path.join(ROOT, word.rstrip(":,."))):
                    broken.append("%s: `%s`" % (rel(doc), raw))
        self.assertEqual(broken, [], "paths in the docs that do not exist")

    def test_relative_links_resolve(self):
        broken = []
        for doc in docs():
            for target in LINK.findall(read(doc)):
                if re.match(r"[a-z]+:", target):
                    continue          # a URL
                path, _, anchor = target.partition("#")
                full = os.path.normpath(os.path.join(os.path.dirname(doc), path)) if path else doc
                if not os.path.exists(full):
                    broken.append("%s: %s" % (rel(doc), target))
                elif anchor and full.endswith(".md") and anchor not in anchors(full):
                    broken.append("%s: %s (no such heading)" % (rel(doc), target))
        self.assertEqual(broken, [], "links in the docs that do not resolve")


if __name__ == "__main__":
    unittest.main()
